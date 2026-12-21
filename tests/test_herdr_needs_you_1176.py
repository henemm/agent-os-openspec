"""Warten auf den PO erscheint in der Herdr-App unter „Needs you“ (#1176), AC-1 bis AC-7.

Spec: docs/specs/fast/herdr-needs-you.md

Festgelegte Vertraege des neuen Hooks `core/hooks/herdr_needs_you.py`:
- `kurztext(message) -> str | None`: Text der „❗ Du:“-Zeile (ohne Codeblock- und
  Zitatzeilen), hoechstens 100 Zeichen, ohne Steuerzeichen; None ohne solche Zeile.
- `sequenz(state, msg=None) -> bytes`: ESC ]7501;state=…:app=openspec[…] ESC \\.
- `geraet_von(pid, ps)`: Geraet des Vorfahren `claude` (`ps(pid) -> (ppid, tty, args)`),
  None bei `-p`/`--print` oder ohne Terminal.
- `handle(payload)`: Ereignis Stop / UserPromptSubmit / SessionEnd; startet den
  Nachsender ueber `_starte_nachsender(argv)` (im Test ersetzt).
- `nachsenden(geraet, terminal, marke, msg_b64, binary, frist, takt) -> bool`:
  wartet per `hc_status(binary, terminal)` auf done/idle und schreibt dann.
- Marken je Terminal unter `~/.claude/openspec-needs-you/` (HOME im Test: tmp).

Kein Test wirkt auf ein echtes Terminal oder ein echtes `hc`: Geraet ist eine Temp-Datei,
`hc_binary`, `hc_status` und `_starte_nachsender` sind Stubs.
"""

import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
HOOK_PY = HOOKS_DIR / "herdr_needs_you.py"
ESC = "\x1b"

if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))


@pytest.fixture
def hnu(tmp_path, monkeypatch):
    """Hook-Modul in einer simulierten neuen App, alles nach aussen gestubbt."""
    import herdr_needs_you as mod  # noqa: PLC0415
    home = tmp_path / "home"
    home.mkdir()
    dev = tmp_path / "ttys999"
    dev.write_bytes(b"")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.delenv("HC_TERMINAL_SOCKET", raising=False)
    monkeypatch.setenv("HC_TERMINAL_ID", "t9")
    monkeypatch.setattr(mod.herdr_env, "hc_binary", lambda: "/stub/hc")
    monkeypatch.setattr(mod, "framework_disabled", lambda: False)
    monkeypatch.setattr(mod, "geraet", lambda: str(dev))
    import workflow  # noqa: PLC0415 — #1205: kein echter aktiver Workflow im Test
    monkeypatch.setattr(workflow, "read_active_workflow_fast", lambda: None)
    started = []
    monkeypatch.setattr(mod, "_starte_nachsender", lambda argv: started.append(list(argv)))
    states = []
    timeouts = []

    def status(binary, term, timeout=3.0):
        assert binary == "/stub/hc" and term == "t9", "nur das eigene Terminal fragen"
        timeouts.append(timeout)
        return states.pop(0) if len(states) > 1 else (states[0] if states else None)

    monkeypatch.setattr(mod, "hc_status", status)
    mod.dev, mod.started, mod.states, mod.home = dev, started, states, home
    mod.timeouts = timeouts
    return mod


def _stop(mod, message):
    mod.handle({"hook_event_name": "Stop", "last_assistant_message": message})


def _send(mod, argv, frist=0.5):
    """Nachsender mit den Argumenten, die der Hook ihm mitgab."""
    return mod.nachsenden(*argv, frist=frist, takt=0.01)


def _blocked_msgs(dev: Path) -> list:
    text = dev.read_bytes().decode("utf-8")
    out = []
    for part in text.split(f"{ESC}]7501;")[1:]:
        body = part.split(f"{ESC}\\")[0]
        fields = dict(f.split("=", 1) for f in body.split(":"))
        out.append(fields)
    return out


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_approved_line_is_reported_after_done(hnu):
    _stop(hnu, "Spec steht.\n\n❗ Du: approved — Spec freigeben\n⚙ /40-tdd-red")
    assert len(hnu.started) == 1
    hnu.states[:] = ["working", "working", "done"]
    assert _send(hnu, hnu.started[0]) is True
    recs = _blocked_msgs(hnu.dev)
    assert len(recs) == 1
    rec = recs[0]
    assert rec["state"] == "blocked" and rec["app"] == "openspec" and rec["kind"] == "question"
    assert base64.b64decode(rec["msg"]).decode("utf-8") == "approved — Spec freigeben"


def test_ac1_idle_counts_like_done(hnu):
    _stop(hnu, "❗ Du: go")
    hnu.states[:] = ["idle"]
    assert _send(hnu, hnu.started[0]) is True
    assert len(_blocked_msgs(hnu.dev)) == 1


def test_ac1_kurztext_short_and_without_control_chars(hnu):
    lang = "❗ Du: approved — " + "x" * 300 + "\x07\x1b[31m"
    text = hnu.kurztext(lang)
    assert text.startswith("approved — ")
    assert len(text) <= 100
    assert not any(ord(c) < 32 or ord(c) == 127 for c in text)
    assert hnu.kurztext("Text\n‼️ Du: override — Gate\n") == "override — Gate"


def test_ac1_sequence_format(hnu):
    seq = hnu.sequenz("blocked", "approved").decode("utf-8")
    b64 = base64.b64encode("approved".encode()).decode()
    assert seq == f"{ESC}]7501;state=blocked:app=openspec:kind=question:msg={b64}{ESC}\\"
    assert hnu.sequenz("clear").decode() == f"{ESC}]7501;state=clear:app=openspec{ESC}\\"


def test_ac1_no_send_on_timeout(hnu):
    _stop(hnu, "❗ Du: approved")
    hnu.states[:] = ["working"]
    assert _send(hnu, hnu.started[0], frist=0.1) is False
    assert hnu.dev.read_bytes() == b""


# --- AC-2 ---------------------------------------------------------------------

@pytest.mark.parametrize("message", [
    "Tests laufen.\n\n⏳ Läuft noch: Testlauf",
    "Fertig.\n\n✅ Erledigt: Version veröffentlicht",
    "Zitat:\n> ❗ Du: approved — alt\n\n⏳ Läuft noch: CI",
    "Beispiel:\n```\n❗ Du: approved — im Code\n```\n✅ Erledigt",
    "",
    "~~~\n❗ Du: approved — Tilde-Zaun\n~~~\n",
    "````\n```\n❗ Du: approved — innerer Zaun schliesst nicht\n```\n````\n",
    "Ungeschlossen:\n```\n❗ Du: approved — bis zum Ende Code\n",
    "Eingerueckt:\n\n    ❗ Du: approved — Codezeile\n",
    "Tab:\n\n\t❗ Du: approved — Codezeile\n",
    "❗ Du: approved — vorher\n✅ Erledigt: doch fertig",            # F005
    "❗ Du: approved — vorher\n⏳ Läuft noch: CI",                   # F005
])
def test_ac2_nothing_without_du_line(hnu, message):
    assert hnu.kurztext(message) is None
    _stop(hnu, message)
    assert hnu.started == []
    assert hnu.dev.read_bytes() == b""


def test_ac2_du_line_counts_outside_code(hnu):
    assert hnu.kurztext("Siehe ``` im Satz.\n❗ Du: approved — echt") == "approved — echt"
    assert hnu.kurztext("```\ncode\n```\n❗ Du: go") == "go"
    assert hnu.kurztext("⏳ Läuft noch: alt\n❗ Du: override — neu") == "override — neu"


def test_f008_fence_after_list_marker(hnu):
    assert hnu.kurztext("- ```\n  code\n  ```\n\n❗ Du: go — echt") == "go — echt"
    assert hnu.kurztext("1. ```\n   ❗ Du: approved — nur im Code\n   ```") is None
    assert hnu.kurztext("2) ~~~bash\n   ❗ Du: approved — Code\n   ~~~\n❗ Du: go") == "go"


# --- AC-3 ---------------------------------------------------------------------

def test_ac3_newer_turn_invalidates_older_sender(hnu):
    _stop(hnu, "❗ Du: approved — erste")
    _stop(hnu, "Weiter gearbeitet.\n⏳ Läuft noch: Tests")  # Stop ohne ❗-Zeile
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert hnu.dev.read_bytes() == b""


def test_ac3_only_newest_sender_reports(hnu):
    _stop(hnu, "❗ Du: approved — erste")
    _stop(hnu, "❗ Du: go — zweite")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert _send(hnu, hnu.started[1]) is True
    recs = _blocked_msgs(hnu.dev)
    assert [base64.b64decode(r["msg"]).decode() for r in recs] == ["go — zweite"]


def test_ac3_claude_keeps_working_sends_nothing(hnu):
    _stop(hnu, "❗ Du: approved")
    hnu.states[:] = ["working"]  # anderer Stop-Hook blockierte, Claude arbeitet weiter
    assert _send(hnu, hnu.started[0], frist=0.1) is False
    assert hnu.dev.read_bytes() == b""


# --- AC-4 ---------------------------------------------------------------------

@pytest.mark.parametrize("case", ["old_herdr", "no_app", "no_binary", "no_device", "disabled",
                                  "no_socket"])
def test_ac4_inactive_does_nothing(hnu, monkeypatch, tmp_path, case):
    if case == "old_herdr":
        monkeypatch.setenv("HERDR_ENV", "1")
    elif case == "no_app":
        monkeypatch.delenv("HC_TERMINAL_ID")
    elif case == "no_binary":
        monkeypatch.setattr(hnu.herdr_env, "hc_binary", lambda: None)
    elif case == "no_device":
        monkeypatch.setattr(hnu, "geraet", lambda: None)
    elif case == "disabled":
        monkeypatch.setattr(hnu, "framework_disabled", lambda: True)
    elif case == "no_socket":
        monkeypatch.setenv("HC_TERMINAL_SOCKET", str(tmp_path / "fehlt.sock"))
    for event in ("Stop", "UserPromptSubmit", "SessionEnd"):
        hnu.handle({"hook_event_name": event, "last_assistant_message": "❗ Du: approved"})
    assert hnu.started == []
    assert hnu.dev.read_bytes() == b""
    assert not (hnu.home / ".claude").exists(), "kein Schreibzugriff"


_KETTE = {10: (9, "ttys003", "/bin/sh -c hook"), 9: (1, "ttys003", "claude --resume x")}


def _argv(argv):
    return lambda pid: argv


def test_ac4_device_of_claude_ancestor(hnu):
    assert hnu.geraet_von(10, _KETTE, _argv(["claude", "--resume", "x"])) == "/dev/ttys003"
    linux = {10: (8, "pts/3", "sh -c x"), 8: (7, "pts/3", "bash"),
             7: (1, "pts/3", "/home/u/.local/bin/claude")}
    assert hnu.geraet_von(10, linux, _argv(["/home/u/.local/bin/claude"])) == "/dev/pts/3"


@pytest.mark.parametrize("argv", [
    ["claude", "fix den -p Schalter"],          # F003: Start-Prompt enthaelt "-p"
    ["claude", "--", "-p"],                     # nach "--" nur noch Prompt
])
def test_ac4_prompt_with_dash_p_stays_interactive(hnu, argv):
    assert hnu.geraet_von(10, _KETTE, _argv(argv)) == "/dev/ttys003"


@pytest.mark.parametrize("table,argv", [
    (_KETTE, ["claude", "-p", "hallo"]),
    (_KETTE, ["claude", "--print", "hallo"]),
    (_KETTE, ["claude", "--print=text"]),
    ({10: (9, "??", "sh -c x"), 9: (1, "??", "claude")}, ["claude"]),
    ({10: (9, "?", "sh -c x"), 9: (1, "?", "claude")}, ["claude"]),
    ({10: (9, "ttys003", "sh -c x"), 9: (1, "ttys003", "zsh")}, ["zsh"]),
])
def test_ac4_no_device_when_not_interactive(hnu, table, argv):
    assert hnu.geraet_von(10, table, _argv(argv)) is None


def test_ac4_no_device_when_argv_unreadable(hnu):
    def kaputt(pid):
        raise OSError("weg")
    assert hnu.geraet_von(10, _KETTE, kaputt) is None


def test_ac4_script_exit0_silent_outside_app(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERDR_", "HC_"))}
    env["HOME"] = str(tmp_path)
    payload = {"hook_event_name": "Stop", "last_assistant_message": "❗ Du: approved"}
    for stdin in (json.dumps(payload), "kein json"):
        res = subprocess.run([sys.executable, str(HOOK_PY)], input=stdin, capture_output=True,
                             text=True, env=env, timeout=30)
        assert res.returncode == 0
        assert res.stdout == "" and res.stderr == ""
    assert not (tmp_path / ".claude").exists()


# --- AC-5 ---------------------------------------------------------------------

def test_ac5_human_from_auto_approve_stays_claude_turn_1348(tmp_path, monkeypatch):
    import test_spec_ampel_470 as t470  # noqa: PLC0415
    proj = t470._project(tmp_path)
    spec = proj / t470.REL_SPEC
    spec.write_text(spec.read_text().replace("Ein Feature, das etwas tut.",
                                             "Ein Feature, das etwas anderes tut."))

    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("HOME", str(proj / "_home"))
    import config_loader  # noqa: PLC0415
    import herdr_bridge  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    import workflow  # noqa: PLC0415

    def tokens():
        for mod in (config_loader, hook_utils):
            for obj in vars(mod).values():
                clear = getattr(obj, "cache_clear", None)
                if callable(clear):
                    clear()
        data = t470._state(proj)
        toks = herdr_bridge.build_report(data)["tokens"]
        return toks, herdr_bridge._app_turn(toks), workflow.next_step(data)

    toks, turn, _ = tokens()
    assert toks["next"] == "auto", "Vorbedingung: Ampel gruen im Auto-Modus"

    verdict, res = t470._auto_approve(proj)
    assert verdict == "human", res.stdout
    toks, turn, step = tokens()
    assert step == workflow.AUTO_FIX_STEP  # #1348: gruen, Claude behebt den Grund
    assert toks["next"] == "auto"
    assert turn != "du"

    res = t470._cli(["set-briefing", t470.REL_BRIEFING], proj)
    assert res.returncode == 0, res.stderr
    toks, turn, step = tokens()
    assert step == workflow.AUTO_APPROVAL_STEP, "neues Briefing hebt den Vermerk auf"
    assert toks["next"] == "auto"


# --- AC-6 ---------------------------------------------------------------------

def test_ac6_session_end_clears_and_invalidates(hnu):
    _stop(hnu, "❗ Du: approved")
    hnu.handle({"hook_event_name": "SessionEnd", "reason": "clear"})
    recs = _blocked_msgs(hnu.dev)
    assert [r["state"] for r in recs] == ["clear"]
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["clear"]


def test_ac6_session_end_after_report_clears(hnu):
    _stop(hnu, "❗ Du: approved")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    hnu.handle({"hook_event_name": "SessionEnd", "reason": "prompt_input_exit"})
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["blocked", "clear"]


# --- AC-7 ---------------------------------------------------------------------

def test_ac7_prompt_submit_invalidates_sender(hnu):
    _stop(hnu, "❗ Du: approved")
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert hnu.dev.read_bytes() == b"", "Claudes eigenes working ersetzt den Eintrag"


def test_ac7_blocked_prompt_clears_entry(hnu):
    """F001: Prompt ohne Modell-Zug (Freigabe-Uebergabe) - Status bleibt blocked -> clear."""
    _stop(hnu, "❗ Du: approved")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    hnu.states[:] = ["blocked"]
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["blocked", "clear"]
    assert hnu.timeouts and hnu.timeouts[-1] <= 2.0, "UserPromptSubmit bleibt kurz"
    hnu.handle({"hook_event_name": "SessionEnd", "reason": "other"})
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["blocked", "clear"]


def test_ac7_prompt_keeps_offen_for_session_end(hnu):
    """F001: normaler Zug (working) -> kein clear, aber SessionEnd raeumt noch."""
    _stop(hnu, "❗ Du: approved")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    hnu.states[:] = ["working"]
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["blocked"]
    hnu.handle({"hook_event_name": "SessionEnd", "reason": "other"})
    assert [r["state"] for r in _blocked_msgs(hnu.dev)] == ["blocked", "clear"]


# --- Registrierung ---------------------------------------------------------------

def test_registered_in_hooks_json():
    data = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())
    for event in ("Stop", "UserPromptSubmit", "SessionEnd"):
        cmds = [h["command"] for g in data["hooks"][event] for h in g["hooks"]]
        assert "${CLAUDE_PLUGIN_ROOT}/core/hooks/herdr_needs_you.py" in cmds, event
    assert os.access(HOOK_PY, os.X_OK)
