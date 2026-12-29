"""Sitzungen leeren ihren Kontext selbst (#1178), AC-1 bis AC-10.

Spec: docs/specs/fast/kontext-selbst-leeren.md
Vorbild: tests/test_herdr_selbst_schliessen_1214.py

Festgelegte Schnittstelle des neuen Hooks `core/hooks/herdr_kontext.py`
(Aufruf immer `python3 core/hooks/herdr_kontext.py <unterbefehl>`; Hook-Eingabe als JSON
auf stdin, Exit immer 0, fail-open):
- `stop`    Stop-Hook. Ueber der wirksamen Schwelle (Messung aus `transcript_path`, Messdatei
            `.claude/context_usage/<session_id>.json`): ohne gueltigen Stand einmal je
            Ueberschreitung `{"decision": "block", "reason": ...}` auf stdout, der Grund nennt
            `herdr_kontext.py stand`; mit Stand startet der Helfer. Nichts bei
            `background_tasks` (nicht leer), ❗-Du-Zeile, letzter Textzeile mit „?“,
            `OPENSPEC_KONTEXT_LEEREN=0`, uebergebener Sitzung.
- `post`    PostToolUse-Hook (alle Werkzeuge). Ab der Schwelle einmal je Stufe
            `{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": ...}}`
            auf stdout, unter Dateisperre je Sitzung; mit `agent_id` in der Eingabe: nichts.
- `prompt`  UserPromptSubmit-Hook: setzt eine neue Marke je Terminal (laufende Helfer brechen ab).
- `start`   SessionStart-Hook: bei `source=clear` Marke „geleert“ je Terminal setzen.
- `stand`   Text auf stdin -> `~/.claude/openspec-kontext/<Terminal>.stand.md`, gueltig nur
            fuer die Sitzungs-ID aus der Umgebung `CLAUDE_CODE_SESSION_ID`.
- `helfer <terminal> <marke> <hc-pfad> <auftrag-base64>` losgeloester Helfer (der Stop-Hook
            startet ihn; mit `OPENSPEC_KONTEXT_SYNC=1` laeuft er stattdessen im selben Prozess).
Umgebung fuer die Tests:
- `OPENSPEC_KONTEXT_GERAET=<pfad>` ersetzt die Geraete-Erkennung des interaktiven `claude`.
- `OPENSPEC_KONTEXT_FRIST` Sekunden Wartezeit auf done/idle (Standard 600),
  `OPENSPEC_KONTEXT_START_FRIST` Sekunden auf `SessionStart` nach dem Leeren (Standard 20),
  `OPENSPEC_KONTEXT_TAKT` Pollabstand, `OPENSPEC_KONTEXT_LEEREN=0` schaltet ab.
- Protokoll des Helfers: `~/.openspec/kontext.log` (eine Zeile je Abbruch/Ergebnis mit Grund).
Der Helfer drueckt nur `hc keys <t> / c l e a r`, `hc keys <t> enter` und sendet den Auftrag
mit `hc send <t> <text>`; die Eingabezeile liest er ueber `hc attach <t> --observe`.
Eine frische Sitzung (angefangener Text) startet er ueber `hc`-Aufrufe, deren Argumente
`claude` und den Pfad des Stands nennen.

Kein Test spricht ein echtes `hc`/`herdr` an: PATH enthaelt nur Fake-`hc` sowie /usr/bin und /bin.
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
HOOK_PY = HOOKS_DIR / "herdr_kontext.py"
TERM = "t9"
SID = "sid-1178-a"
SID2 = "sid-1178-b"
CLEAR_KEYS = ["keys", TERM, "/", "c", "l", "e", "a", "r"]
ENTER_KEYS = ["keys", TERM, "enter"]

SEP = "─" * 40
GRAU = "\x1b[38;2;95;95;95m"


def _screen(zeilen: str) -> bytes:
    """Bildschirmausschnitt: Rauschen, Trennlinie, Eingabezeile(n), Trennlinie."""
    return (f"Antwort der Sitzung\r\n{SEP}\r\n{zeilen}\r\n{SEP}\r\n? fuer Kurzbefehle\r\n"
            ).encode("utf-8")


SCREEN_LEER = _screen("❯ ")
SCREEN_TEXT = _screen("❯ halber Satz vom PO")
SCREEN_MEHRZEILIG = _screen("❯ erste Zeile vom PO\r\n  zweite Zeile vom PO")
SCREEN_VORSCHLAG_RGB = _screen(f"❯ {GRAU}run the tests\x1b[39m")
SCREEN_VORSCHLAG_SGR2 = _screen("❯ \x1b[2mrun the tests\x1b[22m")
SCREEN_TEILWEISE_GRAU = _screen(f"❯ tippe {GRAU}rest\x1b[39m")
SCREEN_UNLESBAR = b"\xff\xfe\x00\x1b[9999;9999H kaputt ohne Trennlinien"
SCREEN_CLEAR = _screen("❯ /clear")

# --- Fake-hc -----------------------------------------------------------------------

_FAKE_HC = r'''#!{python}
"""Fake `hc`: protokolliert jeden Aufruf; Zustand in hc_plan.json, Bildschirm in screen.bin."""
import json, os, subprocess, sys, time
from pathlib import Path
base = Path({base!r})
plan_p = base / "hc_plan.json"
plan = json.loads(plan_p.read_text())
args = sys.argv[1:]
with open(base / "hc_log.jsonl", "a") as fh:
    fh.write(json.dumps({{"t": time.time(), "args": args}}) + "\n")
cmd = args[0] if args else ""
pos = [a for a in args[1:] if not a.startswith("-")]
term = pos[0] if pos else None
if cmd == "get":
    if term in (plan.get("tot") or []):
        sys.stderr.write("error: not_found\n")
        sys.exit(1)
    if term == {own!r}:
        states = plan["state"]
        state = states.pop(0) if len(states) > 1 else states[0]
        plan_p.write_text(json.dumps(plan))
    else:
        state = "done"
    print(json.dumps({{"id": term, "state": "live",
                      "status": {{"state": state, "app": plan.get("app")}},
                      "labels": (plan.get("labels") or {{}}) if term == {own!r} else {{}}}}))
elif cmd == "ls":
    print(json.dumps({{"terminals": [{{"address": "x/" + term, "id": term}}]}}))
elif cmd == "attach":
    if os.environ.get("HC_TERMINAL_ID") == term:  # wie das echte hc (Befund 19.12.2026)
        sys.stderr.write("refused: attach from another terminal\\n")
        sys.exit(1)
    sys.stdout.buffer.write((base / "screen.bin").read_bytes())
    sys.stdout.buffer.flush()
elif cmd == "keys":
    if args[2:] == ["/", "c", "l", "e", "a", "r"] and (base / "after_clear.bin").exists():
        (base / "screen.bin").write_bytes((base / "after_clear.bin").read_bytes())
    if args[2:] == ["enter"] and plan.get("sessionstart"):
        code = ("import subprocess,sys,time;time.sleep(0.3);"
                "subprocess.run(json.loads(sys.argv[1]),input=sys.argv[2],text=True)")
        subprocess.Popen([sys.executable, "-c", "import json;" + code,
                          json.dumps(plan["start_cmd"]), json.dumps(plan["start_payload"])],
                         start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if args[2:] == ["enter"] and plan.get("enter_fail"):
        sys.stderr.write(plan["enter_fail"][1] + "\n")
        sys.exit(plan["enter_fail"][0])
    if plan.get("keys_fail") and args[2:] == ["/", "c", "l", "e", "a", "r"]:
        if isinstance(plan["keys_fail"], list):
            sys.stderr.write(plan["keys_fail"][1] + "\n")
            sys.exit(plan["keys_fail"][0])
        sys.exit(1)
elif cmd == "send":
    codes = plan.get("send_exit") or []
    code = codes.pop(0) if codes else 0
    plan_p.write_text(json.dumps(plan))
    if code:
        sys.stderr.write("send refused (%d)\n" % code)
        sys.exit(code)
else:
    print(json.dumps({{"terminal": "t42", "address": "t42"}}))
'''


def tool_result(text: str, ergebnis: "dict | None", sidechain: "str | None" = None) -> dict:
    """Tool-Ergebnis-Zeile wie im echten Gespraechsprotokoll (Teilagenten: `isSidechain`,
    `agentId` des Teilagenten auf jeder Zeile)."""
    zeile = {"parentUuid": "0b1c2d3e-0000-4000-8000-000000000001", "isSidechain": bool(sidechain),
             "type": "user", "message": {"role": "user", "content": [
                 {"tool_use_id": "toolu_01FakeFakeFakeFakeFake01", "type": "tool_result",
                  "content": text}]},
             "uuid": "0b1c2d3e-0000-4000-8000-000000000002",
             "timestamp": "2026-12-21T08:00:00.000Z"}
    if sidechain:
        zeile["agentId"] = sidechain
    if ergebnis is not None:
        zeile["toolUseResult"] = ergebnis
    return zeile


def start_zeile(kennung: str, art: str = "shell", sidechain: "str | None" = None) -> dict:
    """Startbeleg: Bash mit `run_in_background` (`backgroundTaskId`) bzw. asynchroner Agent-Start
    (`isAsync`, `status: async_launched`, `agentId`), Form wie in echten Protokollen."""
    if art == "subagent":
        return tool_result(f"Async agent launched successfully.\nagentId: {kennung} (internal ID)",
                           {"isAsync": True, "status": "async_launched", "agentId": kennung,
                            "description": "Pruefer", "canContinueAgent": True,
                            "outputFile": f"/private/tmp/x/tasks/{kennung}.output"}, sidechain)
    return tool_result(f"Command running in background with ID: {kennung}. Output is being "
                       f"written to: /private/tmp/x/tasks/{kennung}.output",
                       {"stdout": "", "stderr": "", "interrupted": False, "isImage": False,
                        "noOutputExpected": False, "backgroundTaskId": kennung,
                        "backgroundOutputPath": f"/private/tmp/x/tasks/{kennung}.output"},
                       sidechain)


class Welt:
    """Simulierte neue App: Fake-`hc`, Projekt, Home, Umgebung."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.base = tmp / "welt"
        self.base.mkdir()
        self.fakebin = tmp / "bin"
        self.fakebin.mkdir()
        hc = self.fakebin / "hc"
        hc.write_text(_FAKE_HC.format(python=sys.executable, base=str(self.base), own=TERM))
        hc.chmod(0o755)
        self.home = tmp / "home"
        self.home.mkdir()
        self.proj = tmp / "proj"
        (self.proj / ".claude").mkdir(parents=True)
        (self.proj / ".claude" / "config.yaml").write_text(
            "context_budget:\n  enabled: true\n  clear_threshold_tokens: 100000\n")
        self.plan()
        self.screen(SCREEN_LEER, SCREEN_CLEAR)

    # Plan / Bildschirm
    def plan(self, **kw):
        plan = {"state": ["done"], "sessionstart": True,
                "start_cmd": [sys.executable, str(HOOK_PY), "start"],
                "start_payload": {"hook_event_name": "SessionStart", "source": "clear",
                                  "session_id": SID2}}
        plan.update(kw)
        (self.base / "hc_plan.json").write_text(json.dumps(plan))

    def screen(self, vor: bytes, nach: "bytes | None" = None):
        (self.base / "screen.bin").write_bytes(vor)
        after = self.base / "after_clear.bin"
        if nach is None:
            after.unlink(missing_ok=True)
        else:
            after.write_bytes(nach)

    # Umgebung
    def env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("HERDR_", "HC_", "OPENSPEC_", "CLAUDE_"))}
        env.update(HOME=str(self.home), CLAUDE_PROJECT_DIR=str(self.proj),
                   PATH=os.pathsep.join([str(self.fakebin), "/usr/bin", "/bin"]),
                   HC_TERMINAL_ID=TERM, CLAUDE_CODE_SESSION_ID=SID,
                   OPENSPEC_KONTEXT_GERAET=str(self.tmp / "ttys999"),
                   OPENSPEC_KONTEXT_SYNC="1", OPENSPEC_KONTEXT_FRIST="3",
                   OPENSPEC_KONTEXT_START_FRIST="3", OPENSPEC_KONTEXT_TAKT="0.05",
                   OPENSPEC_KONTEXT_RUHE="0", OPENSPEC_KONTEXT_NACHLAUF="0.3")
        env.update(extra)
        return env

    # Transcript und Messung
    def transcript(self, tokens: int, name: str = "transcript.jsonl", ids=(), agents=(),
                   zeilen=()) -> Path:
        """Protokoll mit Messzeile; `ids`/`agents`: Hintergrundbefehle/Teilagenten, die dieses
        Gespraech gestartet hat (Startzeilen wie im echten Protokoll); `zeilen`: weitere Zeilen
        (dict oder roher Text)."""
        p = self.tmp / name
        row = {"type": "assistant", "message": {"usage": {"input_tokens": tokens}}}
        alle = [json.dumps(row)] + [json.dumps(start_zeile(k)) for k in ids]
        alle += [json.dumps(start_zeile(k, "subagent")) for k in agents]
        alle += [z if isinstance(z, str) else json.dumps(z) for z in zeilen]
        p.write_text("\n".join(alle) + "\n")
        return p

    def usage(self, session: str, tokens: int = 150_000, baseline: int = 20_000):
        p = self.proj / ".claude" / "context_usage" / f"{session}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"session_id": session, "tokens": tokens,
                                 "baseline_tokens": baseline, "announced_bucket": 0,
                                 "at": "2026-12-19T10:00:00"}))

    # Aufrufe
    def hc_calls(self) -> list:
        p = self.base / "hc_log.jsonl"
        if not p.exists():
            return []
        return [json.loads(z) for z in p.read_text().splitlines() if z.strip()]

    def hc_args(self) -> list:
        return [c["args"] for c in self.hc_calls()]

    def tasten(self) -> list:
        return [a for a in self.hc_args() if a[:1] in (["keys"], ["send"])]

    def sends(self) -> list:
        return [a for a in self.hc_args() if a[:1] == ["send"]]

    def stand_pfad(self) -> Path:
        return self.home / ".claude" / "openspec-kontext" / f"{TERM}.stand.md"

    def log_text(self) -> str:
        p = self.home / ".openspec" / "kontext.log"
        return p.read_text(encoding="utf-8") if p.exists() else ""


@pytest.fixture
def welt(tmp_path):
    w = Welt(tmp_path)
    assert shutil.which("hc", path=w.env()["PATH"]) == str(w.fakebin / "hc"), "nie ein echtes hc"
    return w


def hook(welt, sub: str, payload=None, stdin: "str | None" = None, env=None, timeout=60):
    data = stdin if stdin is not None else json.dumps(payload or {})
    return subprocess.run([sys.executable, str(HOOK_PY), sub], input=data, capture_output=True,
                          text=True, env=env or welt.env(), cwd=str(welt.proj), timeout=timeout)


def stop_payload(welt, message="Block erledigt.\n\n⏳ Läuft noch: nichts", session=SID,
                 tokens=150_000, protokoll_ids=None, **extra) -> dict:
    """`protokoll_ids=None`: die Hintergrundaufgaben stammen aus diesem Gespraech (ihre Kennungen
    stehen im Protokoll); eine Liste setzt die Kennungen im Protokoll ausdruecklich (#1178)."""
    tasks = [t for t in extra.get("background_tasks") or [] if isinstance(t, dict) and t.get("id")]
    agents = []
    if protokoll_ids is None:
        protokoll_ids = [t["id"] for t in tasks if t.get("type") != "subagent"]
        agents = [t["id"] for t in tasks if t.get("type") == "subagent"]
    payload = {"hook_event_name": "Stop", "session_id": session,
               "transcript_path": str(welt.transcript(tokens, ids=protokoll_ids, agents=agents)),
               "last_assistant_message": message, "background_tasks": []}
    payload.update(extra)
    return payload


def post_payload(welt, session=SID, tool="Read", tokens=150_000, **extra) -> dict:
    payload = {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": tool,
               "transcript_path": str(welt.transcript(tokens)), "tool_input": {},
               "tool_response": {}}
    payload.update(extra)
    return payload


def sichere_stand(welt, text="Auftrag: X\nErledigt: Y\nOffen: Z\nNaechster Schritt: W"):
    res = hook(welt, "stand", stdin=text)
    assert res.returncode == 0, res.stderr
    assert welt.stand_pfad().exists(), "stand muss den Stand schreiben"
    return res


def _block(res) -> "dict | None":
    out = res.stdout.strip()
    if not out:
        return None
    data = json.loads(out)
    return data if data.get("decision") == "block" else None


# --- AC-1 --------------------------------------------------------------------------

def test_ac1_stop_over_threshold_with_stand_clears_then_sends_order(welt):
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt))
    assert res.returncode == 0, res.stderr
    assert _block(res) is None, res.stdout
    args = welt.hc_args()
    assert CLEAR_KEYS in args, args
    assert args.count(ENTER_KEYS) == 1, args
    sends = welt.sends()
    assert len(sends) == 1 and sends[0][1] == TERM, sends
    assert str(welt.stand_pfad()) in " ".join(sends[0][2:]), sends
    assert args.index(CLEAR_KEYS) < args.index(ENTER_KEYS) < args.index(sends[0]), args
    erlaubt = {tuple(CLEAR_KEYS), tuple(ENTER_KEYS)}
    for a in welt.tasten():
        assert a[:1] == ["send"] or tuple(a) in erlaubt, f"unerlaubte Taste {a}"


def test_ac1_under_threshold_does_nothing(welt):
    welt.usage(SID, tokens=50_000)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, tokens=50_000))
    assert res.stdout.strip() == "" and welt.tasten() == []


def test_ac1_switch_off_does_nothing(welt):
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_LEEREN="0"))
    assert res.stdout.strip() == "" and welt.hc_args() == []


# --- AC-2 --------------------------------------------------------------------------

def test_ac2_no_stand_asks_exactly_once_and_never_clears(welt):
    welt.usage(SID)
    erste = hook(welt, "stop", stop_payload(welt))
    block = _block(erste)
    assert block is not None, erste.stdout
    assert "herdr_kontext.py stand" in block["reason"], block
    zweite = hook(welt, "stop", stop_payload(welt))
    assert _block(zweite) is None, "genau einmal je Ueberschreitung"
    assert welt.tasten() == [], welt.hc_args()


def test_ac2_stand_written_afterwards_clears(welt):
    welt.usage(SID)
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert CLEAR_KEYS in welt.hc_args()


def test_ac2_stand_of_other_session_is_not_valid(welt):
    welt.usage(SID)
    hook(welt, "stand", stdin="alter Stand", env=welt.env(CLAUDE_CODE_SESSION_ID="sid-fremd"))
    res = hook(welt, "stop", stop_payload(welt))
    assert _block(res) is not None, "Stand einer anderen Sitzung zaehlt nicht"
    assert welt.tasten() == []


# --- AC-3 --------------------------------------------------------------------------

def _hinweise(ergebnisse) -> int:
    return sum(1 for r in ergebnisse if "additionalContext" in r.stdout)


def test_ac3_parallel_post_hooks_give_exactly_one_hint(welt):
    welt.usage(SID)
    payload = post_payload(welt, tool="Read")
    ergebnisse = []
    lock = threading.Lock()

    def lauf():
        r = hook(welt, "post", payload)
        with lock:
            ergebnisse.append(r)

    threads = [threading.Thread(target=lauf) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert all(r.returncode == 0 for r in ergebnisse)
    assert _hinweise(ergebnisse) == 1, [r.stdout for r in ergebnisse]
    nacheinander = [hook(welt, "post", post_payload(welt, tool=t))
                    for t in ("Bash", "Edit", "Grep")]
    assert _hinweise(nacheinander) == 0


def test_ac3_subagent_calls_never_hint(welt):
    welt.usage(SID)
    res = hook(welt, "post", post_payload(welt, agent_id="agent-7"))
    assert res.returncode == 0 and "additionalContext" not in res.stdout
    spaeter = hook(welt, "post", post_payload(welt))
    assert "additionalContext" in spaeter.stdout, "der Teilagent hat die Stufe nicht verbraucht"


def test_ac3_hint_names_self_clearing_in_the_app(welt):
    welt.usage(SID)
    res = hook(welt, "post", post_payload(welt, tool="Write"))
    ctx = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "herdr_kontext.py stand" in ctx or "leer" in ctx.lower(), ctx


# --- AC-4 --------------------------------------------------------------------------

WARTEN = {
    "hintergrund": dict(background_tasks=[{"id": "b1", "type": "bash"}]),
    "du_zeile": dict(last_assistant_message="Spec steht.\n\n❗ Du: approved — Spec freigeben"),
    "frage": dict(last_assistant_message="Soll ich Variante A nehmen oder B?"),
}


@pytest.mark.parametrize("fall", sorted(WARTEN))
@pytest.mark.parametrize("mit_stand", [False, True])
def test_ac4_waiting_session_no_prompt_and_no_clear(welt, fall, mit_stand):
    welt.usage(SID)
    if mit_stand:
        sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, **WARTEN[fall]))
    assert res.returncode == 0
    assert res.stdout.strip() == "", res.stdout
    assert welt.tasten() == [], welt.hc_args()


# --- AC-5 / AC-6 -------------------------------------------------------------------

def _fresh_session_calls(welt) -> list:
    return [a for a in welt.hc_args()
            if a[:1] not in (["get"], ["ls"], ["attach"], ["keys"], ["send"])
            and "claude" in " ".join(a) and str(welt.stand_pfad()) in " ".join(a)]


@pytest.mark.parametrize("name,screen", [
    ("text", SCREEN_TEXT),
    ("mehrzeilig", SCREEN_MEHRZEILIG),
    ("unlesbar", SCREEN_UNLESBAR),
    ("teilweise_grau", SCREEN_TEILWEISE_GRAU),
    # F002: Hinter- und Unterstreichfarbe sind kein Abblenden (SGR 2)
    ("hintergrund_rgb", _screen("❯ \x1b[48;2;10;10;10mrun the tests\x1b[0m")),
    ("hintergrund_256", _screen("❯ \x1b[48;5;2mrun the tests\x1b[0m")),
    ("unterstrich_rgb", _screen("❯ \x1b[58;2;1;1;1mrun the tests\x1b[0m")),
])
def test_ac5_started_text_stays_untouched_fresh_session_takes_over(welt, name, screen):
    welt.screen(screen)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == [], f"{name}: keine Taste, nichts abschicken: {welt.hc_args()}"
    assert _fresh_session_calls(welt), f"{name}: frische Sitzung mit Auftrag fehlt"
    vorher = (len(welt.tasten()), len(_fresh_session_calls(welt)))
    hook(welt, "stop", stop_payload(welt))
    assert (len(welt.tasten()), len(_fresh_session_calls(welt))) == vorher, \
        "uebergebene Sitzung loest nicht erneut aus"


@pytest.mark.parametrize("name,screen", [
    ("rgb", SCREEN_VORSCHLAG_RGB),
    ("sgr2", SCREEN_VORSCHLAG_SGR2),
    ("leer", SCREEN_LEER),
])
def test_ac6_suggestion_counts_as_empty_and_is_cleared(welt, name, screen):
    welt.screen(screen, SCREEN_CLEAR)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, (name, args)
    assert _fresh_session_calls(welt) == []


def test_ac6_enter_only_if_line_shows_exactly_clear(welt):
    welt.screen(SCREEN_VORSCHLAG_RGB, SCREEN_TEXT)  # nach den Tasten steht etwas anderes da
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert ENTER_KEYS not in welt.hc_args()
    assert welt.sends() == []
    assert BACKSPACE_KEYS not in welt.hc_args(), "Zeile endet nicht auf /clear: nichts druecken"


# --- F001: eigene sechs Zeichen in jedem Abbruchpfad zuruecknehmen --------------------

BACKSPACE_KEYS = ["keys", TERM] + ["backspace"] * 6


@pytest.mark.parametrize("fall", ["nicht_genau", "status_vor_enter", "keys_fehler"])
def test_f001_abort_after_typing_takes_back_six_chars(welt, fall):
    if fall == "nicht_genau":
        welt.screen(SCREEN_LEER, _screen("❯ abc/clear"))
    elif fall == "status_vor_enter":
        welt.plan(state=["done", "working"])
    else:  # #1613: Zeile zeigt nach dem Fehler nicht genau /clear (sonst enter, AC-1)
        welt.screen(SCREEN_LEER, _screen("❯ abc/clear"))
        welt.plan(keys_fail=True)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and ENTER_KEYS not in args and welt.sends() == [], args
    assert args.count(BACKSPACE_KEYS) == 1, args
    assert args.index(CLEAR_KEYS) < args.index(BACKSPACE_KEYS), args
    erlaubt = {tuple(CLEAR_KEYS), tuple(BACKSPACE_KEYS)}
    assert all(tuple(a) in erlaubt for a in welt.tasten()), welt.tasten()


# --- AC-7 --------------------------------------------------------------------------

def test_ac7_after_clear_neither_old_stand_nor_new_baseline_retrigger(welt):
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert CLEAR_KEYS in welt.hc_args()
    vorher = len(welt.hc_args())
    # neue Sitzung nach /clear: grosser Grundkontext, alter Stand der alten Sitzung liegt noch da
    res = hook(welt, "stop", stop_payload(welt, session=SID2, tokens=120_000),
               env=welt.env(CLAUDE_CODE_SESSION_ID=SID2))
    assert res.returncode == 0 and res.stdout.strip() == "", res.stdout
    assert len(welt.hc_args()) == vorher, welt.hc_args()[vorher:]
    post = hook(welt, "post", post_payload(welt, session=SID2, tokens=120_000))
    assert "additionalContext" not in post.stdout


# --- AC-8 --------------------------------------------------------------------------

def test_ac8_prompt_before_clearing_aborts_without_keys(welt):
    welt.plan(state=["working"])
    welt.usage(SID)
    sichere_stand(welt)
    env = welt.env()
    env.pop("OPENSPEC_KONTEXT_SYNC")  # losgeloester Helfer
    env["OPENSPEC_KONTEXT_FRIST"] = "4"
    hook(welt, "stop", stop_payload(welt), env=env)
    time.sleep(0.6)
    hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "prompt": "warte!"}, env=env)
    welt.plan(state=["done"])
    deadline = time.time() + 6
    while time.time() < deadline:
        time.sleep(0.3)
    assert welt.tasten() == [], welt.hc_args()
    assert any(a[:1] == ["get"] for a in welt.hc_args()), "Helfer hat gewartet"


# --- AC-10 -------------------------------------------------------------------------

def test_ac10_no_sessionstart_no_send_and_reason_logged(welt):
    welt.plan(sessionstart=False)
    welt.usage(SID)
    sichere_stand(welt)
    env = welt.env(OPENSPEC_KONTEXT_START_FRIST="1")
    hook(welt, "stop", stop_payload(welt), env=env)
    args = welt.hc_args()
    # #1613 AC-3: /clear steht noch in der Zeile, enter genau einmal wiederholt
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 2, args
    assert welt.sends() == [], "ohne SessionStart kein Auftrag"
    log = welt.log_text()
    assert "SessionStart" in log, log


def test_ac10_sessionstart_source_other_than_clear_does_not_count(welt):
    welt.plan(start_payload={"hook_event_name": "SessionStart", "source": "startup",
                             "session_id": SID2})
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_START_FRIST="1.5"))
    assert welt.sends() == []


# --- AC-9 --------------------------------------------------------------------------

def _wf_welt(tmp_path, mit_workflow=True):
    from test_feat_696_handoff_same import BUDGET, _ctx_env, _wf_project  # noqa: PLC0415
    from test_handoff_667 import _project  # noqa: PLC0415
    welt = Welt(tmp_path)
    if mit_workflow:
        proj = _wf_project(tmp_path / "wf", config=BUDGET)
    else:
        proj = _project(tmp_path / "wf", config=BUDGET, auftrag=False, phase="phase5_tdd_red")
        (proj / ".claude" / "active_workflow").unlink(missing_ok=True)
    welt.proj = proj
    welt.home = proj / "_home"
    hooks = proj / ".claude" / "hooks"
    welt.plan(start_cmd=[sys.executable, str(hooks / "herdr_kontext.py"), "start"])
    env = _ctx_env(proj, claude=True)
    env.update(welt.env(CLAUDE_PROJECT_DIR=str(proj), HOME=str(proj / "_home"),
                        CLAUDE_CODE_SESSION_ID=SID, OPENSPEC_AUTONOMY="auto"))
    env["PATH"] = os.pathsep.join([str(welt.fakebin), env["PATH"]])
    return welt, proj, env


def _same_start(proj, env):
    return subprocess.run(
        [sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"), "handoff", "--same",
         "--start"], capture_output=True, text=True, env=env, cwd=str(proj), timeout=90)


def test_ac9_same_session_continues_workflow_after_clear(tmp_path):
    from test_handoff_667 import WF  # noqa: PLC0415
    welt, proj, env = _wf_welt(tmp_path)
    res = _same_start(proj, env)
    assert res.returncode == 0, res.stderr
    assert "STARTED=yes" in res.stdout, res.stdout
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    assert _fresh_session_calls(welt) == [] and not any(
        a[:1] not in (["get"], ["ls"], ["attach"], ["keys"], ["send"]) and "claude" in " ".join(a)
        for a in args), "keine neue Sitzung"
    sends = welt.sends()
    assert len(sends) == 1 and sends[0][1] == TERM, sends
    text = " ".join(sends[0][2:])
    assert WF in text and "workflow.py resume" not in text, text  # #1712: resume entfernt
    assert "Schließe die Vorgängerin" not in text and "--close-prev" not in text, text
    state = json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())
    assert TERM not in (state.get("handed_over_panes") or []), state
    assert not any(a[:1] in (["kill"], ["rm"]) for a in args), "nichts geschlossen"


def test_ac9_without_workflow_and_without_stand_is_started_no(tmp_path):
    welt, proj, env = _wf_welt(tmp_path, mit_workflow=False)
    res = _same_start(proj, env)
    assert res.returncode == 0, res.stderr
    assert "STARTED=no" in res.stdout and "REASON=" in res.stdout, res.stdout
    reason = next(z for z in res.stdout.splitlines() if z.startswith("REASON="))
    assert "Stand" in reason, reason  # Grund: kein gesicherter Stand (nicht „Weg none“)
    assert welt.tasten() == []


# --- Registrierung -----------------------------------------------------------------

def test_registered_in_hooks_json():
    data = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())
    for event in ("Stop", "PostToolUse", "UserPromptSubmit", "SessionStart"):
        cmds = [h["command"] for g in data["hooks"][event] for h in g["hooks"]]
        assert any(c.endswith("core/hooks/herdr_kontext.py stop" if event == "Stop"
                              else "core/hooks/herdr_kontext.py " + {
                                  "PostToolUse": "post", "UserPromptSubmit": "prompt",
                                  "SessionStart": "start"}[event]) for c in cmds), (event, cmds)
    assert HOOK_PY.exists() and os.access(HOOK_PY, os.X_OK)


# --- Betriebsbefund 19.12.2026: eigenes Terminal, kein Bildschirm, Ersatzkette ----------

def test_attach_without_screen_does_nothing_and_logs_reason(welt):
    """Kein Bildschirm (hc lehnt ab/leer): keine Taste, genau eine Ersatzsitzung (kein Stillstand)."""
    welt.screen(b"")
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == [], welt.hc_args()
    assert len(_fresh_session_calls(welt)) == 1, "kein Stillstand: eine Ersatzsitzung"
    assert "kein Bildschirm" in welt.log_text()
    vorher = (len(welt.tasten()), len(_fresh_session_calls(welt)))
    hook(welt, "stop", stop_payload(welt))
    assert (len(welt.tasten()), len(_fresh_session_calls(welt))) == vorher, \
        "uebergebene Sitzung loest nicht erneut aus"


def test_replacement_session_starts_no_further_replacement(welt):
    """AC-3: eine Ersatzsitzung mit wieder angefangenem Text startet keine weitere."""
    marke = welt.stand_pfad().with_name(f"{TERM}.ersatz")
    marke.parent.mkdir(parents=True, exist_ok=True)
    marke.write_text("1")
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == []
    assert _fresh_session_calls(welt) == []
    assert "Ersatzsitzung" in welt.log_text()


# --- Betriebsbefund 4.89.1: echter Bildschirm beginnt auch mit den Terminal-Abfragen ------

ABFRAGEN = b"\x1b]10;?\x1b\\\x1b]11;?\x1b\\\x1b]12;?\x1b\\\x1b[16t\x1b[c"


def test_screen_with_leading_terminal_queries_is_a_real_screen(welt):
    """AC-1: Abfragen vor dem Bildschirm ändern nichts, die Sitzung wird geleert."""
    welt.screen(ABFRAGEN + SCREEN_LEER, ABFRAGEN + SCREEN_CLEAR)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    assert "kein Bildschirm" not in welt.log_text()


def test_only_terminal_queries_is_no_screen(welt):
    """AC-2: nur die Abfragen (so antwortet hc bei Ablehnung) ist kein Bildschirm."""
    welt.screen(ABFRAGEN)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == [] and len(_fresh_session_calls(welt)) == 1
    assert "kein Bildschirm" in welt.log_text()


# --- Befund Leitstand: Trennlinie mit Namen ---------------------------------------------

def _leitstand_screen(eingabe: str) -> bytes:
    oben = "\x1b[0m\x1b[38;2;138;138;138m" + "─" * 40 + " leitstand ─\x1b[0m"
    unten = "\x1b[0m\x1b[38;2;138;138;138m" + "─" * 52 + "\x1b[0m"
    return (f"Antwort der Sitzung\r\n{oben}\r\n{eingabe}\r\n{unten}\r\n? fuer Kurzbefehle\r\n"
            ).encode("utf-8")


@pytest.mark.parametrize("name,eingabe,erwartet", [
    ("vorschlag_sgr2", "❯\xa0\x1b[2mweiter mit der Abnahme\x1b[22m", "vorschlag"),
    ("vorschlag_rgb", f"❯\xa0{GRAU}weiter mit der Abnahme\x1b[39m", "vorschlag"),
    ("leer", "❯\xa0", "leer"),
    ("text", "❯\xa0halber Satz vom PO", "text"),
])
def test_named_separator_line_of_leitstand_is_recognised(name, eingabe, erwartet):
    """Leitstand: obere Trennlinie trägt einen Namen; Vorschlag/leer müssen trotzdem erkannt werden."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
    import herdr_kontext
    assert herdr_kontext.eingabe_art(_leitstand_screen(eingabe)) == erwartet, name


def test_replacement_session_without_screen_starts_no_further_replacement(welt):
    """AC-2: auch ohne Bildschirm startet eine Ersatzsitzung keine weitere."""
    marke = welt.stand_pfad().with_name(f"{TERM}.ersatz")
    marke.parent.mkdir(parents=True, exist_ok=True)
    marke.write_text("1")
    welt.screen(b"")
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == [] and _fresh_session_calls(welt) == []
    assert "Ersatzsitzung" in welt.log_text()


def test_after_abort_by_new_input_next_stop_starts_helper_again(welt):
    """AC-3: Abbruch durch neue Eingabe -> der naechste Zugende leert trotzdem.
    #1178 Leitstand-Runde: nur mit einem Stand, der nach der neuen Eingabe geschrieben ist."""
    welt.screen(SCREEN_LEER, SCREEN_CLEAR)
    welt.plan(state=["working"])
    welt.usage(SID)
    sichere_stand(welt)
    umfeld = welt.env()
    umfeld.pop("OPENSPEC_KONTEXT_SYNC")
    umfeld["OPENSPEC_KONTEXT_FRIST"] = "4"
    hook(welt, "stop", stop_payload(welt), env=umfeld)
    time.sleep(0.6)
    hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "prompt": "weiter"}, env=umfeld)
    time.sleep(1.0)
    assert welt.tasten() == [], "Abbruch ohne Taste"
    welt.plan(state=["done"])
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None, "alter Stand: neu fragen"
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args


# === Leitstand-Runde: docs/specs/fast/leitstand-leeren-1178.md (AC-1 bis AC-7) =============

DU_MSG = "Spec steht.\n\n❗ Du: approved — Spec freigeben"
LEITSTAND = {"openspec.rolle": "leitstand"}
FRAGE_LABEL = "openspec.frage.1766160000"


def _leitstand_welt(welt, state="blocked", app="openspec", labels=None):
    welt.plan(state=[state], app=app, labels=dict(LEITSTAND, **(labels or {})))


def _zustand(welt) -> dict:
    p = welt.stand_pfad().with_name(f"{TERM}.zustand.json")
    return json.loads(p.read_text()) if p.exists() else {}


def _warte_auf(bedingung, frist=15.0):
    ende = time.time() + frist
    while time.time() < ende and not bedingung():
        time.sleep(0.2)


def test_1178b_ac1_leitstand_waiting_for_po_still_clears(welt):
    _leitstand_welt(welt)
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, message=DU_MSG))
    assert _block(res) is None, res.stdout
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    assert len(welt.sends()) == 1, args


def test_1178b_ac1_without_leitstand_label_waiting_stays(welt):
    welt.plan(state=["blocked"], app="openspec")
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message=DU_MSG))
    assert welt.tasten() == [], welt.hc_args()


def test_1178b_ac1_without_label_helper_aborts_on_blocked(welt):
    welt.plan(state=["blocked"], app="openspec")
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.tasten() == [], welt.hc_args()
    assert "blocked" in welt.log_text()


def test_1178b_ac1_real_claude_dialog_is_never_resting(welt):
    _leitstand_welt(welt, app="claude")
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message=DU_MSG))
    assert welt.tasten() == [], welt.hc_args()
    assert "blocked" in welt.log_text()


def test_1178b_ac2_open_decision_goes_into_stand_and_order(welt):
    _leitstand_welt(welt, labels={FRAGE_LABEL: "Spec freigeben?"})
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message=DU_MSG))
    stand = welt.stand_pfad().read_text(encoding="utf-8")
    assert DU_MSG in stand, stand
    assert FRAGE_LABEL in stand and "Spec freigeben?" in stand, stand
    text = " ".join(welt.sends()[0][2:])
    assert "nicht selbst entscheiden" in text and "❗ Du" in text, text


def test_1178b_ac2_decision_remembered_while_stand_is_requested(welt):
    _leitstand_welt(welt, labels={FRAGE_LABEL: "Spec freigeben?"})
    welt.usage(SID)
    block = _block(hook(welt, "stop", stop_payload(welt, message=DU_MSG)))
    assert block is not None and "nicht selbst entscheiden" in block["reason"], block
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message="Stand gesichert."))
    stand = welt.stand_pfad().read_text(encoding="utf-8")
    assert DU_MSG in stand and FRAGE_LABEL in stand, stand
    assert "nicht selbst entscheiden" in " ".join(welt.sends()[0][2:])


def test_1178b_ac3_stand_before_last_input_is_not_used(welt):
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "prompt": "weiter",
                          "session_id": SID})
    erste = hook(welt, "stop", stop_payload(welt))
    assert _block(erste) is not None, "alter Stand: einmal neu fragen"
    assert _block(hook(welt, "stop", stop_payload(welt))) is None, "nur einmal"
    assert welt.tasten() == [], welt.hc_args()


def test_1178b_ac3_stand_is_used_for_exactly_one_attempt(welt):
    welt.screen(SCREEN_LEER)  # #1613: Tasten kommen nicht an, Zeile bleibt leer
    welt.plan(keys_fail=True, tot=["t42"])  # Rueckfall-Ersatzsitzung (#1613) lebt nicht
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.hc_args().count(CLEAR_KEYS) == 1
    welt.plan(tot=["t42"])
    res = hook(welt, "stop", stop_payload(welt))
    assert _block(res) is not None, "Versuch lief schon: neu fragen"
    assert welt.hc_args().count(CLEAR_KEYS) == 1, welt.hc_args()


def test_1178b_ac3_stop_of_same_turn_keeps_helper_from_leeren_starten(welt):
    welt.plan(state=["working"])
    welt.usage(SID)
    sichere_stand(welt)
    env = welt.env(OPENSPEC_KONTEXT_FRIST="8")
    env.pop("OPENSPEC_KONTEXT_SYNC")
    code = (f"import sys; sys.path.insert(0, {str(HOOKS_DIR)!r}); import herdr_kontext as h; "
            "print(h.leeren_starten(None))")
    res = subprocess.run([sys.executable, "-c", code], env=env, cwd=str(welt.proj),
                         capture_output=True, text=True, timeout=30)
    assert "'yes'" in res.stdout, res.stdout + res.stderr
    assert _block(hook(welt, "stop", stop_payload(welt), env=env)) is None
    welt.plan(state=["done"])
    _warte_auf(lambda: welt.sends())
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1 and len(welt.sends()) == 1, args


def test_1178b_ac4_enter_error_then_sessionstart_sends_and_logs(welt):
    welt.plan(enter_fail=[3, "boom enter"])
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert len(welt.sends()) == 1, welt.hc_args()
    log = welt.log_text()
    assert "boom enter" in log and "Exit 3" in log, log


def test_1178b_ac4_enter_error_without_sessionstart_takes_back_clear(welt):
    welt.plan(enter_fail=[3, "boom enter"], sessionstart=False)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_START_FRIST="1"))
    args = welt.hc_args()
    assert welt.sends() == [] and args.count(BACKSPACE_KEYS) == 1, args
    assert "boom enter" in welt.log_text()


def test_1178b_ac4_send_retried_only_on_exit_9(welt):
    welt.plan(send_exit=[9, 0])
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    sends = welt.sends()
    assert len(sends) == 2 and "--force" in sends[1], sends


def test_1178b_ac4_send_never_retried_on_other_errors(welt):
    welt.plan(send_exit=[1, 0])
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert len(welt.sends()) == 1, welt.sends()
    assert "Exit 1" in welt.log_text()


def test_1178b_ac5_after_failed_attempt_next_turn_tries_again(welt):
    welt.plan(sessionstart=False)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_START_FRIST="1"))
    assert welt.sends() == []
    welt.plan(tot=["t42"])  # #1613: Rueckfall-Ersatzsitzung lebt nicht, neuer Versuch
    welt.screen(SCREEN_LEER, SCREEN_CLEAR)  # /clear ist zurueckgenommen
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None, "neuer Versuch fragt"
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert welt.hc_args().count(CLEAR_KEYS) == 2 and len(welt.sends()) == 1, welt.hc_args()


def test_1178b_ac6_po_typing_no_key_then_clears_when_line_empty(welt):
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    proc = subprocess.Popen([sys.executable, str(HOOK_PY), "stop"], stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True,
                            env=welt.env(OPENSPEC_KONTEXT_RUHE="60"), cwd=str(welt.proj))
    proc.stdin.write(json.dumps(stop_payload(welt)))
    proc.stdin.close()
    _warte_auf(lambda: sum(a[:1] == ["attach"] for a in welt.hc_args()) >= 2)
    assert welt.tasten() == [] and _fresh_session_calls(welt) == [], welt.hc_args()
    welt.screen(SCREEN_LEER, SCREEN_CLEAR)
    proc.wait(timeout=30)
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    assert _fresh_session_calls(welt) == []


def test_1178b_ac6_unchanged_text_replacement_only_after_rest_time(welt):
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    beginn = time.time()
    hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_RUHE="1.5"))
    assert welt.tasten() == []
    starts = [c for c in welt.hc_calls() if c["args"][:1] == ["run"]]
    assert len(starts) == 1 and starts[0]["t"] - beginn >= 1.5, starts


def test_1178b_ac6_open_decision_never_starts_replacement(welt):
    _leitstand_welt(welt)
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message=DU_MSG))
    assert welt.tasten() == [] and _fresh_session_calls(welt) == [], welt.hc_args()
    assert "Entscheidung" in welt.log_text()


def test_1178b_ac7_handover_stores_id_and_holds_only_while_alive(welt):
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert _zustand(welt).get("uebergeben") == "t42", _zustand(welt)
    assert _block(hook(welt, "stop", stop_payload(welt))) is None, "Ersatz lebt: nichts"
    welt.plan(tot=["t42"])
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None, "Ersatz tot: neu"


def test_1178b_ac7_input_in_old_session_releases_and_notifies_replacement(welt):
    welt.screen(SCREEN_TEXT)
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "prompt": "doch hier",
                          "session_id": SID})
    assert not _zustand(welt).get("uebergeben"), _zustand(welt)
    an_ersatz = [a for a in welt.sends() if "t42" in a]
    assert len(an_ersatz) == 1, welt.sends()
    text = " ".join(an_ersatz[0])
    assert "nicht mehr zuständig" in text and "Stand" in text, text
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None


# === Hintergrundbefehle und automatische Meldungen (#1178, Rest) ===========================

HINTERGRUND = [{"id": "b1", "type": "bash", "command": "beobachte t5"}]
MELDUNG = ("<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n"
           "</task-notification>")


def test_1178c_leitstand_clears_despite_background_tasks_and_lists_them(welt):
    _leitstand_welt(welt, state="done")
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, background_tasks=HINTERGRUND))
    assert _block(res) is None, res.stdout
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    text = " ".join(welt.sends()[0][2:])
    assert "beobachte t5" in text and "Hintergrund" in text, text


def test_1178c_leitstand_with_background_tasks_still_asks_for_stand_once(welt):
    _leitstand_welt(welt, state="done")
    welt.usage(SID)
    assert _block(hook(welt, "stop", stop_payload(welt, background_tasks=HINTERGRUND))) is not None
    assert _block(hook(welt, "stop", stop_payload(welt, background_tasks=HINTERGRUND))) is None
    assert welt.tasten() == [], welt.hc_args()


def test_1178c_build_session_waits_for_background_and_logs_once(welt):
    welt.plan(state=["done"])
    welt.usage(SID)
    sichere_stand(welt)
    for _ in range(2):
        res = hook(welt, "stop", stop_payload(welt, background_tasks=HINTERGRUND))
        assert res.stdout.strip() == "" and welt.tasten() == []
    zeilen = [z for z in welt.log_text().splitlines() if "Hintergrund" in z]
    assert len(zeilen) == 1 and TERM in zeilen[0], welt.log_text()


@pytest.mark.parametrize("fall", ["frage", "du_zeile"])
def test_1178c_every_other_non_trigger_gets_a_log_line(welt, fall):
    welt.plan(state=["done"])
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, **WARTEN[fall]))
    assert welt.tasten() == []
    assert f"{TERM}:" in welt.log_text() and "wartet" in welt.log_text(), welt.log_text()


def test_1178c_open_decision_with_background_tasks_stays_protected(welt):
    _leitstand_welt(welt, labels={FRAGE_LABEL: "Spec freigeben?"})
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, message=DU_MSG, background_tasks=HINTERGRUND))
    stand = welt.stand_pfad().read_text(encoding="utf-8")
    assert DU_MSG in stand and "Spec freigeben?" in stand, stand
    assert "nicht selbst entscheiden" in " ".join(welt.sends()[0][2:])


def test_1178c_automatic_notification_keeps_saved_stand_valid(welt):
    welt.usage(SID)
    sichere_stand(welt)
    for text in (MELDUNG, "<system-reminder>Wartezeit vorbei</system-reminder>"):
        hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "prompt": text,
                              "session_id": SID})
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args


def test_1178c_real_input_still_invalidates_saved_stand(welt):
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "prompt", {"hook_event_name": "UserPromptSubmit", "session_id": SID,
                          "prompt": "mach lieber B\n" + MELDUNG})
    assert _block(hook(welt, "stop", stop_payload(welt))) is not None
    assert welt.tasten() == [], welt.hc_args()


# === Phantom-Hintergrundaufgaben nach /clear (#1178, Meditationstimer t7p) ==================
# Erfundene Kennungen in der Form der echten (Shell `b` + 8 Zeichen, Teilagent `a` + 16 Hex).

FERTIG = [{"id": "bq3k7m2xa", "type": "shell", "status": "completed", "command": "pytest tests/"},
          {"id": "a5f0c9e1d2b3a4c56", "type": "subagent", "status": "failed",
           "description": "Adversary"}]


def _geleert_mit(welt, *texte):
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
    text = " ".join(welt.sends()[0][2:])
    assert "Hintergrund" in text and all(t in text for t in texte), text


@pytest.mark.parametrize("protokoll_ids", [[], None], ids=["altes_gespraech", "dieses"])
def test_1178d_ac1_finished_tasks_do_not_hold_build_session(welt, protokoll_ids):
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, background_tasks=FERTIG,
                                          protokoll_ids=protokoll_ids))
    assert _block(res) is None, res.stdout
    _geleert_mit(welt, "pytest tests/", "Adversary")


@pytest.mark.parametrize("status", ["running", None])
def test_1178d_ac2_running_task_unknown_to_transcript_does_not_hold(welt, status):
    task = {"id": "bz8w4n1qe", "type": "shell", "command": "beobachte t5"}
    if status:
        task["status"] = status
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, background_tasks=[task], protokoll_ids=["bq3k7m2xa"]))
    _geleert_mit(welt, "beobachte t5")


def test_1178d_ac2_order_in_new_transcript_does_not_revive_phantoms(welt):
    """Der Fortsetzungsauftrag steht im Protokoll des neuen Gespraechs: er darf die Kennungen
    der Phantome nicht nennen, sonst halten sie beim naechsten Stop wieder auf."""
    phantome = [{"id": "bz8w4n1qe", "type": "shell", "status": "running",
                 "command": "beobachte t5"},
                {"id": "a5f0c9e1d2b3a4c58", "type": "subagent", "status": "running"}]
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, background_tasks=phantome, protokoll_ids=[]))
    _geleert_mit(welt, "beobachte t5")
    auftrag = welt.sends()[0][-1]
    assert all(t["id"] not in auftrag for t in phantome), auftrag
    # Lauf 2: neues Gespraech, dessen Protokoll den Auftrag als Nutzernachricht enthaelt
    env2 = welt.env(CLAUDE_CODE_SESSION_ID=SID2)
    welt.usage(SID2)
    assert hook(welt, "stand", stdin="Auftrag: X\nOffen: Z", env=env2).returncode == 0
    protokoll = welt.transcript(150_000, name="transcript2.jsonl")
    with protokoll.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "user", "message": {"content": auftrag}}) + "\n")
    welt.screen(SCREEN_LEER, SCREEN_CLEAR)
    hook(welt, "stop", stop_payload(welt, session=SID2, background_tasks=phantome,
                                    transcript_path=str(protokoll)), env=env2)
    assert "Hintergrundbefehle laufen" not in welt.log_text(), welt.log_text()
    assert welt.hc_args().count(CLEAR_KEYS) == 2 and len(welt.sends()) == 2, welt.hc_args()


@pytest.mark.parametrize("status", ["running", None])
def test_1178d_ac3_running_task_of_this_conversation_holds(welt, status):
    task = {"id": "bz8w4n1qe", "type": "shell", "command": "beobachte t5"}
    if status:
        task["status"] = status
    welt.usage(SID)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, background_tasks=[task] + FERTIG))
    assert res.stdout.strip() == "" and welt.tasten() == [], welt.hc_args()
    assert "nicht geleert, Hintergrundbefehle laufen" in welt.log_text(), welt.log_text()


def _aufhaltend(tasks, transcript):
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_kontext
    return herdr_kontext._aufhaltend(tasks, transcript)


def test_1178d_ac4_unreadable_transcript_counts_running_as_holding(tmp_path):
    laufend = {"id": "bz8w4n1qe", "type": "shell", "status": "running"}
    ohne = {"id": "b4r9t2y6u", "type": "shell"}
    alle = [laufend, ohne] + FERTIG
    assert _aufhaltend(alle, None) == [laufend, ohne]
    assert _aufhaltend(alle, str(tmp_path / "fehlt.jsonl")) == [laufend, ohne]
    assert _aufhaltend(alle, str(tmp_path)) == [laufend, ohne]  # Verzeichnis: nicht lesbar


def test_1178d_ac4_running_task_without_id_holds(welt):
    task = {"type": "subagent", "status": "running", "description": "Tester"}
    assert _aufhaltend([task], str(welt.transcript(150_000, ids=["bq3k7m2xa"]))) == [task]
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, background_tasks=[task], protokoll_ids=["bq3k7m2xa"]))
    assert welt.tasten() == [], welt.hc_args()
    assert "Hintergrundbefehle laufen (subagent/running/-)" in welt.log_text(), welt.log_text()


def test_1178d_ac5_log_names_type_status_id_of_holding_tasks(welt):
    laufend = [{"id": f"b7y5ugb3{i}", "type": "shell", "status": "running"} for i in range(6)]
    laufend.append({"id": "a5f0c9e1d2b3a4c57", "type": "subagent"})
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt, background_tasks=FERTIG + laufend))
    zeilen = [z for z in welt.log_text().splitlines() if "Hintergrundbefehle laufen" in z]
    assert len(zeilen) == 1, welt.log_text()
    erwartet = ", ".join(f"shell/running/b7y5ugb3{i}" for i in range(5))
    assert f"Hintergrundbefehle laufen ({erwartet})" in zeilen[0], zeilen[0]
    assert "b7y5ugb35" not in zeilen[0] and "bq3k7m2xa" not in zeilen[0], zeilen[0]


def test_1178d_ac6_keys_error_logs_exit_code_and_text(welt):
    welt.screen(SCREEN_LEER)  # #1613: Tasten kommen nicht an, Zeile bleibt leer
    welt.plan(keys_fail=[3, "terminal t9 nicht erreichbar"])
    welt.usage(SID)
    sichere_stand(welt)
    hook(welt, "stop", stop_payload(welt))
    assert ("hc keys /clear fehlgeschlagen (Exit 3: terminal t9 nicht erreichbar)"
            in welt.log_text()), welt.log_text()
    assert ENTER_KEYS not in welt.hc_args() and welt.sends() == []


# --- Startbelege statt Erwaehnungen; Teilagenten-Protokolle (#1178, Pruefbefunde F001/F002) ---

SHELL_PH = {"id": "bz8w4n1qe", "type": "shell", "status": "running", "command": "beobachte t5"}
AGENT_PH = {"id": "a5f0c9e1d2b3a4c59", "type": "subagent", "status": "running",
            "description": "Pruefer"}
TEILAGENT = "a1b2c3d4e5f6a7b8c"


def _teilagent_protokoll(welt, *zeilen, name="transcript") -> Path:
    """`<Protokoll ohne .jsonl>/subagents/agent-<id>.jsonl` wie in der echten Ablage."""
    p = welt.tmp / name / "subagents" / f"agent-{TEILAGENT}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(json.dumps(z) for z in zeilen) + "\n")
    return p


def _stop_mit(welt, tasks, zeilen=(), **extra):
    """Stop mit genau diesem Hauptprotokoll (Messzeile + `zeilen`, keine eigenen Startbelege)."""
    welt.usage(SID)
    sichere_stand(welt)
    payload = stop_payload(welt, background_tasks=tasks, protokoll_ids=[], **extra)
    assert payload["transcript_path"] == str(welt.transcript(150_000, zeilen=zeilen))
    return hook(welt, "stop", payload)


def _haelt(welt) -> bool:
    return welt.tasten() == [] and "Hintergrundbefehle laufen" in welt.log_text()


def test_1178e_f001_shell_started_by_subagent_holds(welt):
    _teilagent_protokoll(welt, start_zeile(SHELL_PH["id"], sidechain=TEILAGENT))
    _stop_mit(welt, [SHELL_PH])
    assert _haelt(welt), welt.hc_args()
    assert "shell/running/bz8w4n1qe" in welt.log_text(), welt.log_text()


def test_1178e_f001_agent_started_by_subagent_holds(welt):
    _teilagent_protokoll(welt, start_zeile(AGENT_PH["id"], "subagent", sidechain=TEILAGENT))
    _stop_mit(welt, [AGENT_PH])
    assert _haelt(welt), welt.hc_args()


ZITATE = {
    "nutzertext": {"type": "user", "message": {"role": "user", "content":
                   "Beobachter bz8w4n1qe und Pruefer a5f0c9e1d2b3a4c59 laufen noch?"}},
    "gesicherter_stand": tool_result(
        "1\tOffen: Beobachter bz8w4n1qe, Pruefer a5f0c9e1d2b3a4c59",
        {"type": "text", "file": {"filePath": "/x/t9.stand.md", "content":
                                  "Offen: Beobachter bz8w4n1qe, Pruefer a5f0c9e1d2b3a4c59"}}),
    "fertigmeldung_queue": {"type": "queue-operation", "operation": "enqueue",
                            "timestamp": "2026-12-21T08:00:01.000Z", "content":
                            "<task-notification>\n<task-id>bz8w4n1qe</task-id>\n<status>"
                            "completed</status>\n</task-notification>\n<task-notification>\n"
                            "<task-id>a5f0c9e1d2b3a4c59</task-id>\n<status>completed</status>\n"
                            "</task-notification>"},
    "ausgabe_anderer_befehl": tool_result(
        "Command running in background with ID: bz8w4n1qe.\nagentId: a5f0c9e1d2b3a4c59",
        {"stdout": "Command running in background with ID: bz8w4n1qe.\n"
                   "\"backgroundTaskId\":\"bz8w4n1qe\" agentId: a5f0c9e1d2b3a4c59",
         "stderr": "", "interrupted": False, "isImage": False, "noOutputExpected": False}),
    "assistententext": {"type": "assistant", "isSidechain": False, "message": {
        "role": "assistant", "content": [{"type": "text", "text":
                                          "bz8w4n1qe und a5f0c9e1d2b3a4c59 laufen."}]}},
    "befehl_eines_anderen": {"type": "assistant", "isSidechain": False, "message": {
        "role": "assistant", "content": [{"type": "tool_use", "id": "toolu_01FakeFakeFake2",
                                          "name": "Bash", "input": {"command":
                                          "until grep -q OK /tmp/tasks/bz8w4n1qe.output; do "
                                          "sleep 5; done", "run_in_background": True}}]}},
}


@pytest.mark.parametrize("fall", sorted(ZITATE))
def test_1178e_f002_mentions_are_no_start_proof(welt, fall):
    _teilagent_protokoll(welt, dict(ZITATE[fall], isSidechain=True, agentId=TEILAGENT))
    _stop_mit(welt, [SHELL_PH, AGENT_PH], zeilen=[ZITATE[fall], "{kaputte Zeile", "[1, 2]"])
    assert "Hintergrundbefehle laufen" not in welt.log_text(), welt.log_text()
    assert CLEAR_KEYS in welt.hc_args() and welt.hc_args().count(ENTER_KEYS) == 1


SENDMESSAGE = tool_result("Resuming agent a5f0c9e", {
    "success": True, "message": "Resuming agent a5f0c9e", "resumedAgentId": "a5f0c9e1d2b3a4c59",
    "revivedAgentId": "a5f0c9e1d2b3a4c59"})


@pytest.mark.parametrize("zeile", [start_zeile("a5f0c9e1d2b3a4c59", "subagent"), SENDMESSAGE],
                         ids=["agent_async", "sendmessage_fortgesetzt"])
def test_1178e_f002_structured_agent_start_holds(welt, zeile):
    _stop_mit(welt, [AGENT_PH], zeilen=["{kaputte Zeile", zeile])
    assert _haelt(welt), welt.hc_args()


def test_1178e_f002_completed_synchronous_agent_is_no_start(welt):
    fertig = tool_result("Bericht", {"status": "completed", "agentId": "a5f0c9e1d2b3a4c59",
                                     "agentType": "general-purpose"})
    _stop_mit(welt, [AGENT_PH], zeilen=[fertig])
    assert "Hintergrundbefehle laufen" not in welt.log_text(), welt.log_text()


def test_1178e_other_type_keeps_substring_search(welt):
    monitor = {"id": "b6a7w0ujm", "type": "monitor", "status": "running"}
    _stop_mit(welt, [monitor], zeilen=[ZITATE["nutzertext"] | {"message": {
        "role": "user", "content": "Monitor b6a7w0ujm"}}])
    assert _haelt(welt), welt.hc_args()


def test_1178e_broken_lines_and_unreadable_subagent_file(welt):
    protokoll = welt.transcript(150_000, zeilen=["{kaputt", "null", "\"text\"",
                                                 start_zeile(SHELL_PH["id"])])
    assert _aufhaltend([SHELL_PH, AGENT_PH], str(protokoll)) == [SHELL_PH]
    (welt.tmp / "transcript" / "subagents" / "agent-kaputt.jsonl").mkdir(parents=True)
    assert _aufhaltend([SHELL_PH, AGENT_PH], str(protokoll)) == [SHELL_PH, AGENT_PH]


# --- #1358/#1372: Titel-Trennlinie `<Titel>… ─` ---------------------------------------

def _hk():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_kontext
    return herdr_kontext


def test_1372_title_rule_recognised_indented_draft_not():
    """AC-6. GIVEN Titel-Trennlinie (höchstens ein führendes Leerzeichen) bzw. eingerückte
    Entwurfszeile WHEN `_trennlinie` THEN True bzw. False (wie `plugin_refresh._is_rule`)."""
    hk = _hk()
    assert hk._trennlinie("  Entwurf der Antwort endet hier lang genug für die Prüfung… ─") is False
    assert hk._trennlinie(" Ich sehe jetzt zum ersten mal die neuen Ansichten… ─") is True


def _titel_screen(eingabe: str) -> bytes:
    oben = "\x1b[0m\x1b[38;2;138;138;138mfix-1358-titelrahmen Ruhende Sitzung nachladen… ─\x1b[0m"
    unten = "\x1b[0m\x1b[38;2;138;138;138m" + "─" * 52 + "\x1b[0m"
    return (f"Antwort der Sitzung\r\n{oben}\r\n{eingabe}\r\n{unten}\r\n? fuer Kurzbefehle\r\n"
            ).encode("utf-8")


@pytest.mark.parametrize("eingabe,erwartet", [
    ("❯\xa0", "leer"),
    ("❯ ", "leer"),
    ("❯\xa0halber Satz vom PO", "text"),
])
def test_1372_input_under_title_rule_is_read(eingabe, erwartet):
    """AC-6. GIVEN Eingabezeile unter der Titel-Trennlinie WHEN gelesen THEN leer bzw. Text
    erkannt (`_eingabe` liefert die Zeichen, nicht None)."""
    hk = _hk()
    daten = _titel_screen(eingabe)
    assert hk._eingabe(daten) is not None
    assert hk.eingabe_art(daten) == erwartet


def test_1372_f003_tab_or_nbsp_indent_is_no_title_rule():
    """F003. GIVEN Titel-Linie mit Tab oder NBSP als Einzug WHEN `_trennlinie` THEN False."""
    hk = _hk()
    titel = "Ich sehe jetzt zum ersten mal die neuen Ansichten… ─"
    assert hk._trennlinie("\t" + titel) is False
    assert hk._trennlinie("\xa0" + titel) is False
