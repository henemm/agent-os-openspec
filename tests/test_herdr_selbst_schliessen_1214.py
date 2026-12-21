"""Sitzung schliesst sich nach korrektem Abschluss selbst (#1214), AC-1 bis AC-6.

Spec: docs/specs/fast/fix-1214-selbst-schliessen.md
Vorbild: tests/test_herdr_needs_you_1176.py (#1176)

Festgelegte Vertraege des neuen Hooks `core/hooks/herdr_selbst_schliessen.py`:
- `erledigt(message) -> bool`: letzte Fusszeile ausserhalb von Codeblock und Zitat ist
  „✅ Erledigt“ (Erkennung wie `herdr_needs_you._textzeilen`).
- `geraet() -> str | None`: Terminal-Geraet des interaktiven `claude` (wie
  `herdr_needs_you.geraet`); None = nicht interaktiv. Im Test ersetzt.
- `framework_disabled()`: wie in `herdr_needs_you`, im Test ersetzt.
- `sitzungs_issues() -> list[int]`: alle Issue-Nummern des eigenen Auftrags
  (`hook_utils.read_auftrag`), offen wie abgehakt; [] ohne Auftrag.
- Workflow-Endzustand ueber `workflow.read_active_workflow_fast`, `workflow.end_state`
  und `workflow.end_state_kwargs` (wie `herdr_needs_you.workflow_wartet`).
- Issue-Status ueber `gh` aus dem PATH (CLOSED/closed), Terminal ueber `hc` aus dem PATH.
- `handle(payload)`: Stop / UserPromptSubmit; startet den losgeloesten Schliesser ueber
  `_starte_schliesser(argv)` (im Test ersetzt).
- `schliessen(*argv, frist=..., takt=...) -> bool`: wartet per `hc get` auf done/idle,
  dann `OPENSPEC_SELBST_SCHLIESSEN_WARTE` Sekunden (Standard `WARTE_S = 20`), prueft
  Marke und Zustand erneut, `hc kill <t>`, `hc rm <t>`, bestaetigt per `hc get`.
  True nur, wenn das Terminal danach weg ist.
- Marken je Terminal unter `~/.claude/` (HOME im Test: tmp).

Kein Test wirkt auf ein echtes Terminal oder ein echtes `hc`/`gh`: PATH enthaelt nur ein
Temp-Verzeichnis mit Fake-Skripten sowie /usr/bin und /bin (das echte `hc` liegt nicht
dort; die Fixture prueft das).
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

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
HOOK_PY = HOOKS_DIR / "herdr_selbst_schliessen.py"
TERM = "t9"

if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))


# --- Fake-Werkzeuge ---------------------------------------------------------------

_FAKE_HC = r'''#!{python}
"""Fake `hc`: protokolliert jeden Aufruf; Zustand in plan.json."""
import json, sys, time
from pathlib import Path
base = Path({base!r})
plan_p = base / "hc_plan.json"
plan = json.loads(plan_p.read_text())
args = sys.argv[1:]
with open(base / "hc_log.jsonl", "a") as fh:
    fh.write(json.dumps({{"t": time.time(), "args": args}}) + "\n")
cmd = args[0] if args else ""
if plan.get("fail_all"):
    sys.exit(1)
pos = [a for a in args[1:] if not a.startswith("-")]
term = pos[0] if pos else None
terms = plan["terminals"]
if cmd == "get":
    if term not in terms or plan.get("fail_get"):
        sys.stderr.write("not found\n")
        sys.exit(1)
    states = terms[term]
    state = states.pop(0) if len(states) > 1 else states[0]
    plan_p.write_text(json.dumps(plan))
    print(json.dumps({{"id": term, "status": {{"state": state}}}}))
elif cmd == "ls":
    print(json.dumps([{{"id": t, "status": {{"state": s[0]}}}} for t, s in terms.items()]))
elif cmd == "kill":
    if plan.get("fail_kill") or term not in terms:
        sys.exit(1)
elif cmd == "rm":
    if plan.get("fail_rm") or term not in terms:
        sys.exit(1)
    if not plan.get("rm_keeps"):
        del terms[term]
        plan_p.write_text(json.dumps(plan))
'''

_FAKE_GH = r'''#!{python}
"""Fake `gh`: Issue-Status aus gh_plan.json; protokolliert jeden Aufruf."""
import json, re, sys
from pathlib import Path
base = Path({base!r})
plan = json.loads((base / "gh_plan.json").read_text())
args = sys.argv[1:]
with open(base / "gh_log.jsonl", "a") as fh:
    fh.write(json.dumps(args) + "\n")
if plan.get("fail"):
    sys.stderr.write("gh: error\n")
    sys.exit(1)
if plan.get("garbage"):
    print("<<kaputt>>")
    sys.exit(0)
num = None
for a in args:
    m = re.search(r"(?:^|/)(\d+)$", a)
    if m:
        num = m.group(1)
state = plan["issues"].get(num)
if state is None:
    sys.exit(1)
if "-q" in args or "--jq" in args or any(a.startswith("--jq=") for a in args):
    print(state)
elif args and args[0] == "api":
    print(json.dumps({{"number": int(num), "state": state.lower()}}))
else:
    print(json.dumps({{"number": int(num), "state": state}}))
'''


def _schreib_skript(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


class Welt:
    """Simulierte neue App mit Fake-`hc`/`gh`."""

    def __init__(self, base: Path):
        self.base = base

    def hc_plan(self, **kw):
        plan = {"terminals": {TERM: ["done"], "t3": ["idle"], "t7": ["done"]}}
        plan.update(kw)
        (self.base / "hc_plan.json").write_text(json.dumps(plan))

    def gh_plan(self, **kw):
        plan = {"issues": {"1214": "CLOSED", "1221": "CLOSED"}}
        plan.update(kw)
        (self.base / "gh_plan.json").write_text(json.dumps(plan))

    def hc_calls(self) -> list:
        p = self.base / "hc_log.jsonl"
        if not p.exists():
            return []
        return [json.loads(z) for z in p.read_text().splitlines() if z.strip()]

    def gh_calls(self) -> list:
        p = self.base / "gh_log.jsonl"
        if not p.exists():
            return []
        return [json.loads(z) for z in p.read_text().splitlines() if z.strip()]

    def entfernend(self) -> list:
        """Aufrufe von `hc kill`/`hc rm`."""
        return [c["args"] for c in self.hc_calls() if c["args"][:1] in (["kill"], ["rm"])]

    def terminals(self) -> dict:
        return json.loads((self.base / "hc_plan.json").read_text())["terminals"]


@pytest.fixture
def welt(tmp_path, monkeypatch):
    base = tmp_path / "welt"
    base.mkdir()
    fakebin = tmp_path / "bin"
    fakebin.mkdir()
    _schreib_skript(fakebin / "hc", _FAKE_HC.format(python=sys.executable, base=str(base)))
    _schreib_skript(fakebin / "gh", _FAKE_GH.format(python=sys.executable, base=str(base)))
    monkeypatch.setenv("PATH", os.pathsep.join([str(fakebin), "/usr/bin", "/bin"]))
    gefunden = shutil.which("hc")
    assert gefunden and Path(gefunden).parent == fakebin, "nie ein echtes hc"
    assert Path(shutil.which("gh")).parent == fakebin, "nie ein echtes gh"
    w = Welt(base)
    w.fakebin = fakebin
    w.hc_plan()
    w.gh_plan()
    return w


@pytest.fixture
def hss(welt, tmp_path, monkeypatch):
    """Hook-Modul in einer simulierten neuen App; Geraet, Framework, Auftrag gestubbt."""
    import herdr_selbst_schliessen as mod  # noqa: PLC0415
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.delenv("HC_TERMINAL_SOCKET", raising=False)
    monkeypatch.delenv("OPENSPEC_SELBST_SCHLIESSEN", raising=False)
    monkeypatch.setenv("HC_TERMINAL_ID", TERM)
    monkeypatch.setenv("OPENSPEC_SELBST_SCHLIESSEN_WARTE", "0.2")
    monkeypatch.setattr(mod, "framework_disabled", lambda: False)
    monkeypatch.setattr(mod, "geraet", lambda: str(tmp_path / "ttys999"))
    issues = [1214]
    monkeypatch.setattr(mod, "sitzungs_issues", lambda *a: list(issues))
    import workflow  # noqa: PLC0415 — kein echter aktiver Workflow im Test
    monkeypatch.setattr(workflow, "read_active_workflow_fast", lambda: None)
    started = []
    monkeypatch.setattr(mod, "_starte_schliesser", lambda argv: started.append(list(argv)))
    mod.started, mod.issues, mod.home, mod.welt = started, issues, home, welt
    return mod


def _workflow(monkeypatch, kind):
    import workflow  # noqa: PLC0415
    monkeypatch.setattr(workflow, "read_active_workflow_fast",
                        lambda: ("fix-test", {"phase": "phase8_complete"}))
    monkeypatch.setattr(workflow, "end_state_kwargs", lambda data: {}, raising=False)
    monkeypatch.setattr(workflow, "end_state",
                        lambda data, **kw: {"kind": kind, "line": "x", "cmd": None})


ERLEDIGT = "Version veröffentlicht, PR gemergt.\n\n✅ Erledigt: v1.2.3 ist draussen"


def _stop(mod, message=ERLEDIGT):
    mod.handle({"hook_event_name": "Stop", "last_assistant_message": message})


def _schliessen(mod, argv, frist=2.0):
    return mod.schliessen(*argv, frist=frist, takt=0.01)


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_closer_removes_own_terminal(hss):
    _stop(hss)
    assert len(hss.started) == 1
    hss.welt.hc_plan(terminals={TERM: ["working", "working", "done"], "t3": ["idle"]})
    assert _schliessen(hss, hss.started[0]) is True
    aufrufe = [c["args"] for c in hss.welt.hc_calls()]
    kills = [i for i, a in enumerate(aufrufe) if a[:1] == ["kill"]]
    rms = [i for i, a in enumerate(aufrufe) if a[:1] == ["rm"]]
    assert len(kills) == 1 and len(rms) == 1 and kills[0] < rms[0], aufrufe
    assert TERM in aufrufe[kills[0]] and TERM in aufrufe[rms[0]]
    nach_rm = [a for a in aufrufe[rms[0] + 1:] if a[:1] == ["get"] and TERM in a]
    assert nach_rm, "nach hc rm per hc get bestaetigen"
    assert TERM not in hss.welt.terminals()


def test_ac1_idle_counts_like_done(hss):
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["idle"]})
    assert _schliessen(hss, hss.started[0]) is True
    assert TERM not in hss.welt.terminals()


def test_ac1_waits_configured_pause_before_kill(hss, monkeypatch):
    monkeypatch.setenv("OPENSPEC_SELBST_SCHLIESSEN_WARTE", "0.4")
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["done"]})
    assert _schliessen(hss, hss.started[0], frist=5.0) is True
    calls = hss.welt.hc_calls()
    erst_fertig = min(c["t"] for c in calls if c["args"][:1] == ["get"])
    kill = next(c["t"] for c in calls if c["args"][:1] == ["kill"])
    assert kill - erst_fertig >= 0.35, "Abstand vor hc kill"


def test_ac1_default_pause_is_20_seconds(hss):
    assert float(hss.WARTE_S) == 20.0


def test_ac1_workflow_done_allows_closing(hss, monkeypatch):
    _workflow(monkeypatch, "done")
    _stop(hss)
    assert len(hss.started) == 1


def test_ac1_all_session_issues_must_be_closed(hss):
    hss.issues[:] = [1214, 1221]
    _stop(hss)
    assert len(hss.started) == 1
    nummern = {a for call in hss.welt.gh_calls() for a in call
               for n in ("1214", "1221") if a.endswith(n)}
    assert len(nummern) == 2, "jedes Issue der Sitzung wird geprueft"


def test_ac1_rm_does_not_remove_reports_failure(hss):
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["done"]}, rm_keeps=True)
    assert _schliessen(hss, hss.started[0]) is False, "Bestaetigung per hc get fehlt"


@pytest.mark.parametrize("message", [
    ERLEDIGT,
    "Fertig.\n\n✅️ Erledigt",
    "⏳ Läuft noch: CI\n✅ Erledigt: doch fertig",
    "```\n⏳ Läuft noch: im Code\n```\n✅ Erledigt",
])
def test_ac1_erledigt_detected(hss, message):
    assert hss.erledigt(message) is True


def test_ac1_sitzungs_issues_from_auftrag(monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    import herdr_selbst_schliessen as mod  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    monkeypatch.setattr(hook_utils, "read_auftrag", lambda *a, **k: {
        "issues": [{"n": 1214, "status": "done"}, {"n": 1221, "status": "open"}],
        "autark": False, "note": "", "spur": "", "created": "", "updated": ""})
    assert sorted(mod.sitzungs_issues()) == [1214, 1221]
    monkeypatch.setattr(hook_utils, "read_auftrag", lambda *a, **k: None)
    assert mod.sitzungs_issues() == []


# --- AC-2 ---------------------------------------------------------------------

@pytest.mark.parametrize("message", [
    "Tests laufen.\n\n⏳ Läuft noch: Testlauf",
    "Spec steht.\n\n❗ Du: approved — Spec freigeben",
    "Zitat:\n> ✅ Erledigt: alt\n\n",
    "Beispiel:\n```\n✅ Erledigt: im Code\n```\n",
    "~~~\n✅ Erledigt: Tilde-Zaun\n~~~\n",
    "Ungeschlossen:\n```\n✅ Erledigt: bis zum Ende Code\n",
    "Eingerueckt:\n\n    ✅ Erledigt: Codezeile\n",
    "✅ Erledigt: vorher\n⏳ Läuft noch: CI",
    "✅ Erledigt: vorher\n❗ Du: go",
    "Alles ✅ Erledigt im Satz",
    "",
])
def test_ac2_no_erledigt_footer_nothing_started(hss, message):
    assert hss.erledigt(message) is False
    _stop(hss, message)
    assert hss.started == []
    assert hss.welt.entfernend() == []


def test_ac2_open_issue_keeps_terminal(hss):
    hss.issues[:] = [1214, 1221]
    hss.welt.gh_plan(issues={"1214": "CLOSED", "1221": "OPEN"})
    _stop(hss)
    assert hss.started == []
    assert hss.welt.entfernend() == []


def test_ac2_unknown_issue_keeps_terminal(hss):
    hss.issues[:] = [999]
    _stop(hss)
    assert hss.started == []


def test_ac2_no_session_issues_keeps_terminal(hss):
    hss.issues[:] = []
    _stop(hss)
    assert hss.started == []
    assert hss.welt.entfernend() == []


@pytest.mark.parametrize("kind", ["you", "auto", "running", "wait"])
def test_ac2_workflow_not_done_keeps_terminal(hss, monkeypatch, kind):
    _workflow(monkeypatch, kind)
    _stop(hss)
    assert hss.started == []
    assert hss.welt.entfernend() == []


def test_ac2_prompt_submit_never_starts_closer(hss):
    hss.handle({"hook_event_name": "UserPromptSubmit", "prompt": "danke",
                "last_assistant_message": ERLEDIGT})
    assert hss.started == []


# --- AC-3 ---------------------------------------------------------------------

def test_ac3_prompt_submit_cancels_waiting_closer(hss):
    _stop(hss)
    hss.handle({"hook_event_name": "UserPromptSubmit", "prompt": "noch eine Frage"})
    assert _schliessen(hss, hss.started[0]) is False
    assert hss.welt.entfernend() == []
    assert TERM in hss.welt.terminals()


def test_ac3_prompt_during_pause_cancels(hss, monkeypatch):
    monkeypatch.setenv("OPENSPEC_SELBST_SCHLIESSEN_WARTE", "1.0")
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["done"]})
    ergebnis = []
    th = threading.Thread(target=lambda: ergebnis.append(
        _schliessen(hss, hss.started[0], frist=5.0)))
    th.start()
    time.sleep(0.3)
    hss.handle({"hook_event_name": "UserPromptSubmit", "prompt": "warte"})
    th.join(timeout=10)
    assert ergebnis == [False]
    assert hss.welt.entfernend() == []


def test_ac3_new_turn_invalidates_older_closer(hss):
    _stop(hss)
    _stop(hss, "Weiter gearbeitet.\n⏳ Läuft noch: Tests")
    assert _schliessen(hss, hss.started[0]) is False
    assert hss.welt.entfernend() == []


def test_ac3_only_newest_closer_acts(hss):
    _stop(hss)
    _stop(hss)
    assert len(hss.started) == 2
    assert _schliessen(hss, hss.started[0]) is False
    assert hss.welt.entfernend() == []
    assert _schliessen(hss, hss.started[1]) is True


def test_ac3_working_again_after_pause_cancels(hss):
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["done", "working"]})
    assert _schliessen(hss, hss.started[0]) is False, "Zustand nach Pause erneut pruefen"
    assert hss.welt.entfernend() == []


def test_ac3_never_done_gives_up(hss):
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["working"]})
    assert _schliessen(hss, hss.started[0], frist=0.3) is False
    assert hss.welt.entfernend() == []


# --- AC-4 ---------------------------------------------------------------------

@pytest.mark.parametrize("case", ["old_herdr", "no_app", "no_binary", "no_device", "disabled",
                                  "no_socket", "switch_off"])
def test_ac4_inactive_does_nothing(hss, monkeypatch, tmp_path, case):
    if case == "old_herdr":
        monkeypatch.setenv("HERDR_ENV", "1")
    elif case == "no_app":
        monkeypatch.delenv("HC_TERMINAL_ID")
    elif case == "no_binary":
        nur_gh = tmp_path / "nur_gh"
        nur_gh.mkdir()
        shutil.copy(hss.welt.fakebin / "gh", nur_gh / "gh")
        monkeypatch.setenv("PATH", os.pathsep.join([str(nur_gh), "/usr/bin", "/bin"]))
        assert shutil.which("hc") is None
    elif case == "no_device":
        monkeypatch.setattr(hss, "geraet", lambda: None)
    elif case == "disabled":
        monkeypatch.setattr(hss, "framework_disabled", lambda: True)
    elif case == "no_socket":
        monkeypatch.setenv("HC_TERMINAL_SOCKET", str(tmp_path / "fehlt.sock"))
    elif case == "switch_off":
        monkeypatch.setenv("OPENSPEC_SELBST_SCHLIESSEN", "0")
    for event in ("Stop", "UserPromptSubmit"):
        hss.handle({"hook_event_name": event, "last_assistant_message": ERLEDIGT})
    assert hss.started == []
    assert hss.welt.hc_calls() == []
    assert hss.welt.gh_calls() == []
    assert not (hss.home / ".claude").exists(), "kein Schreibzugriff"


def test_ac4_switch_off_also_stops_running_closer(hss, monkeypatch):
    _stop(hss)
    monkeypatch.setenv("OPENSPEC_SELBST_SCHLIESSEN", "0")
    assert _schliessen(hss, hss.started[0]) is False
    assert hss.welt.entfernend() == []


def test_ac4_script_exit0_silent_outside_app(welt, tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERDR_", "HC_"))}
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join([str(welt.fakebin), "/usr/bin", "/bin"])
    payload = {"hook_event_name": "Stop", "last_assistant_message": ERLEDIGT}
    for stdin in (json.dumps(payload), "kein json", ""):
        res = subprocess.run([sys.executable, str(HOOK_PY)], input=stdin, capture_output=True,
                             text=True, env=env, timeout=30)
        assert res.returncode == 0
        assert res.stdout == "" and res.stderr == ""
    assert welt.hc_calls() == [] and welt.gh_calls() == []
    assert not (tmp_path / "home" / ".claude").exists()


def test_ac4_script_noninteractive_in_app_silent(welt, tmp_path):
    """Im Test laeuft kein `claude`-Vorfahr: nicht interaktiv -> nichts."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERDR_", "HC_"))}
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join([str(welt.fakebin), "/usr/bin", "/bin"])
    env["HC_TERMINAL_ID"] = TERM
    payload = {"hook_event_name": "Stop", "last_assistant_message": ERLEDIGT}
    res = subprocess.run([sys.executable, str(HOOK_PY)], input=json.dumps(payload),
                         capture_output=True, text=True, env=env, timeout=30)
    assert res.returncode == 0
    assert res.stdout == "" and res.stderr == ""
    assert welt.entfernend() == []


# --- AC-5 ---------------------------------------------------------------------

@pytest.mark.parametrize("gh", ["missing", "fail", "garbage"])
def test_ac5_gh_problems_start_nothing(hss, monkeypatch, tmp_path, gh):
    if gh == "missing":
        nur_hc = tmp_path / "nur_hc"
        nur_hc.mkdir()
        shutil.copy(hss.welt.fakebin / "hc", nur_hc / "hc")
        monkeypatch.setenv("PATH", str(nur_hc))
        assert shutil.which("gh") is None
    elif gh == "fail":
        hss.welt.gh_plan(fail=True)
    else:
        hss.welt.gh_plan(garbage=True)
    _stop(hss)
    assert hss.started == []
    assert hss.welt.entfernend() == []


def test_ac5_status_query_fails_nothing_removed(hss):
    _stop(hss)
    hss.welt.hc_plan(fail_get=True)
    assert _schliessen(hss, hss.started[0], frist=0.3) is False
    assert hss.welt.entfernend() == []


def test_ac5_hc_broken_nothing_removed(hss):
    _stop(hss)
    hss.welt.hc_plan(fail_all=True)
    assert _schliessen(hss, hss.started[0], frist=0.3) is False
    assert TERM in hss.welt.terminals()


def test_ac5_kill_fails_no_rm(hss):
    _stop(hss)
    hss.welt.hc_plan(terminals={TERM: ["done"]}, fail_kill=True)
    assert _schliessen(hss, hss.started[0]) is False
    assert [a for a in hss.welt.entfernend() if a[:1] == ["rm"]] == []
    assert TERM in hss.welt.terminals()


def test_ac5_hc_missing_in_closer(hss, monkeypatch, tmp_path):
    _stop(hss)
    leer = tmp_path / "leer"
    leer.mkdir()
    monkeypatch.setenv("PATH", os.pathsep.join([str(leer), "/usr/bin", "/bin"]))
    argv = list(hss.started[0])
    argv = [a if not str(a).endswith(os.sep + "hc") else str(leer / "hc") for a in argv]
    assert _schliessen(hss, argv, frist=0.3) is False
    assert TERM in hss.welt.terminals()


def test_ac5_workflow_error_fail_open(hss, monkeypatch):
    import workflow  # noqa: PLC0415

    def kaputt():
        raise RuntimeError("Zustand unlesbar")
    monkeypatch.setattr(workflow, "read_active_workflow_fast", kaputt)
    _stop(hss)  # darf nicht werfen
    assert hss.welt.entfernend() == []


def test_ac5_closer_cli_exit0_on_bad_args(welt, tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERDR_", "HC_"))}
    env["HOME"] = str(tmp_path / "home")
    env["PATH"] = os.pathsep.join([str(welt.fakebin), "/usr/bin", "/bin"])
    res = subprocess.run([sys.executable, str(HOOK_PY), "schliessen", "kaputt"],
                         input="", capture_output=True, text=True, env=env, timeout=30)
    assert res.returncode == 0
    assert res.stdout == "" and res.stderr == ""
    assert welt.entfernend() == []


# --- AC-6 ---------------------------------------------------------------------

def _terminal_args(args: list) -> set:
    return {a for a in args[1:] if not a.startswith("-")}


def test_ac6_only_own_terminal_touched(hss):
    hss.welt.hc_plan(terminals={TERM: ["done"], "t3": ["idle"], "t7": ["done"],
                                "t1": ["done"]})
    _stop(hss)
    assert _schliessen(hss, hss.started[0]) is True
    for args in hss.welt.entfernend():
        assert _terminal_args(args) == {TERM}, args
    for c in hss.welt.hc_calls():
        if c["args"][:1] == ["get"]:
            assert _terminal_args(c["args"]) == {TERM}, c["args"]
    rest = hss.welt.terminals()
    assert set(rest) == {"t3", "t7", "t1"}


def test_ac6_terminal_from_env_not_payload(hss):
    hss.handle({"hook_event_name": "Stop", "last_assistant_message": ERLEDIGT,
                "terminal_id": "t7", "session_id": "fremd"})
    assert len(hss.started) == 1
    assert TERM in hss.started[0] and "t7" not in hss.started[0]
    assert _schliessen(hss, hss.started[0]) is True
    assert "t7" in hss.welt.terminals()


# --- Registrierung ---------------------------------------------------------------

def test_registered_in_hooks_json():
    data = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())
    for event in ("Stop", "UserPromptSubmit"):
        cmds = [h["command"] for g in data["hooks"][event] for h in g["hooks"]]
        assert "${CLAUDE_PLUGIN_ROOT}/core/hooks/herdr_selbst_schliessen.py" in cmds, event
    assert os.access(HOOK_PY, os.X_OK)
