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
    states = plan["state"]
    state = states.pop(0) if len(states) > 1 else states[0]
    plan_p.write_text(json.dumps(plan))
    print(json.dumps({{"id": term, "status": {{"state": state}}}}))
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
    if plan.get("keys_fail") and args[2:] == ["/", "c", "l", "e", "a", "r"]:
        sys.exit(1)
else:
    print(json.dumps({{"terminal": "t42"}}))
'''


class Welt:
    """Simulierte neue App: Fake-`hc`, Projekt, Home, Umgebung."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.base = tmp / "welt"
        self.base.mkdir()
        self.fakebin = tmp / "bin"
        self.fakebin.mkdir()
        hc = self.fakebin / "hc"
        hc.write_text(_FAKE_HC.format(python=sys.executable, base=str(self.base)))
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
                   OPENSPEC_KONTEXT_START_FRIST="3", OPENSPEC_KONTEXT_TAKT="0.05")
        env.update(extra)
        return env

    # Transcript und Messung
    def transcript(self, tokens: int, name: str = "transcript.jsonl") -> Path:
        p = self.tmp / name
        row = {"type": "assistant", "message": {"usage": {"input_tokens": tokens}}}
        p.write_text(json.dumps(row) + "\n")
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
                 tokens=150_000, **extra) -> dict:
    payload = {"hook_event_name": "Stop", "session_id": session,
               "transcript_path": str(welt.transcript(tokens)),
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
    vorher = len(welt.hc_args())
    hook(welt, "stop", stop_payload(welt))
    assert len(welt.hc_args()) == vorher, "uebergebene Sitzung loest nicht erneut aus"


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
    else:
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
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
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
    assert f"workflow.py resume {WF}" in text, text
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
    vorher = len(welt.hc_args())
    hook(welt, "stop", stop_payload(welt))
    assert len(welt.hc_args()) == vorher, "uebergebene Sitzung loest nicht erneut aus"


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
    """AC-3: Abbruch durch neue Eingabe -> der naechste Zugende leert trotzdem."""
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
    hook(welt, "stop", stop_payload(welt))
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, args
