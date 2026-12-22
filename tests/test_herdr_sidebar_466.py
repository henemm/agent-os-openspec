"""Herdr-Sidebar-Fortschritt (Issue #466) — Tests gegen ein Stub-Binary.

Spec: docs/specs/feat-466-herdr-sidebar.md (AC-1 bis AC-16).

Das Stub-Binary (Shell-Skript) schreibt pro Aufruf eine Zeile in eine Log-Datei
(Argumente NUL-getrennt). Die Bridge startet es detached, deshalb wird das Log
mit kurzem Poll gelesen; Negativ-Tests warten kurz und pruefen auf ein leeres Log.

Vertrag, den die Tests fuer `herdr_bridge.build_report(data)` festlegen (die Spec
nennt nur Eingabe und Abbildung): Rueckgabe `None` = Clear statt Report, sonst
ein dict `{"title": str, "tokens": {name: wert}}` mit den Tokens workflow, issue,
phase, step, next.

Import-Fehler (Modul fehlt) erscheinen pro Test als FAIL: das Modul wird erst in
`_bridge()` im Testkoerper importiert.
"""

import json
import os
import stat
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
PHASE_LISTENER = HOOKS_DIR / "phase_listener.py"
SESSION_BANNER = HOOKS_DIR / "session_banner.py"

# #550: Token `state` (erledigt/läuft/du) aus workflow.end_state ergaenzt
# #591: Token `spur` (nur Anzeige der Spur aus dem Auftrag)
TOKEN_NAMES = ["workflow", "issue", "phase", "step", "next", "state", "spur", "wartet",
               "wartet_bis"]  # #902
PANE = "pane-466"

# #671: Die Zeile entsteht in EINEM printf (Format vorab in einer Variablen
# gebaut; Bash-Variablen koennen kein NUL halten, das Format nur den Text `\0`).
# So landet sie mit einem einzigen write() per O_APPEND im Log und kann nicht
# stueckweise gelesen werden.
STUB_SCRIPT = r"""#!/bin/bash
fmt=''
for _ in "$@"; do fmt+='%s\0'; done
printf "${fmt}\n" "$@" >> "$STUB_LOG"
if [ -n "$STUB_META" ]; then
  sid=$(awk '{print $6}' /proc/$$/stat)
  fd0=$(readlink /proc/$$/fd/0)
  fd1=$(readlink /proc/$$/fd/1)
  fd2=$(readlink /proc/$$/fd/2)
  printf 'SID=%s\nFD0=%s\nFD1=%s\nFD2=%s\n' "$sid" "$fd0" "$fd1" "$fd2" > "$STUB_META"
fi
if [ -n "$STUB_STDOUT" ]; then
  echo "stub-stdout-noise"
  echo "stub-stderr-noise" >&2
fi
if [ -n "$STUB_SLEEP" ]; then sleep "$STUB_SLEEP"; fi
if [ -n "$STUB_RELEASE" ]; then
  # #816: blockiert, bis der Test die Freigabedatei anlegt (Obergrenze 60 s)
  for _ in $(seq 1200); do [ -e "$STUB_RELEASE" ] && break; sleep 0.05; done
  [ -n "$STUB_DONE" ] && printf 'done\n' >> "$STUB_DONE"
fi
exit "${STUB_EXIT:-0}"
"""


# --- Helpers ---------------------------------------------------------------

def _bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


def _make_stub(tmp_path: Path, name: str = "herdr-stub") -> Path:
    stub = tmp_path / name
    stub.write_text(STUB_SCRIPT)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def _project(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _write_wf(proj: Path, name: str, phase: str, *, active: bool = True, **fields) -> Path:
    data = {"name": name, "workflow_type": "feature", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    wf = proj / ".claude" / "workflows" / f"{name}.json"
    wf.write_text(json.dumps(data))
    if active:
        (proj / ".claude" / "active_workflow").write_text(name)
    return wf


def _env(proj: Path, log: Path, stub, *, herdr: bool = True, active: str = "",
         **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    if herdr:
        env.update({"HERDR_ENV": "1", "HERDR_PANE_ID": PANE,
                    "HERDR_BIN_PATH": str(stub), "STUB_LOG": str(log)})
    env.update(extra)
    return env


def _run(argv, env, cwd, *, stdin: str = "", timeout: float = 30):
    return subprocess.run(argv, input=stdin, capture_output=True, text=True,
                          env=env, cwd=str(cwd), timeout=timeout)


def _workflow(args, env, cwd, **kw):
    return _run([sys.executable, str(WORKFLOW_PY), *args], env, cwd, **kw)


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    out = []
    # #671: Eine letzte Zeile ohne abschliessendes \n ist noch im Schreiben und
    # zaehlt nicht als Aufruf; split() legt sie als letztes Element ab.
    for line in log.read_bytes().decode("utf-8", "replace").split("\n")[:-1]:
        if line:
            out.append(line.split("\0")[:-1] if line.endswith("\0") else line.split("\0"))
    return out


def test_calls_ignoriert_unvollstaendige_letzte_zeile(tmp_path):
    """#671 AC-2: eine letzte Zeile ohne \\n ist unvollstaendig und zaehlt nicht."""
    log = tmp_path / "log"
    log.write_bytes(b"report\0--a\0\nclear\0--tok")
    assert _calls(log) == [["report", "--a"]]
    log.write_bytes(b"report\0--a\0\nclear\0--tok\0\n")
    assert _calls(log) == [["report", "--a"], ["clear", "--tok"]]
    log.write_bytes(b"repo")
    assert _calls(log) == []


def _wait_calls(log: Path, n: int = 1, timeout: float = 3.0) -> list:
    deadline = time.monotonic() + timeout
    calls = _calls(log)
    while len(calls) < n and time.monotonic() < deadline:
        time.sleep(0.05)
        calls = _calls(log)
    return calls


def _settled_calls(log: Path, n: int = 1) -> list:
    """Wartet auf n Aufrufe, dann kurz, um ein ueberzaehliges Extra zu sehen."""
    _wait_calls(log, n)
    time.sleep(0.3)
    return _calls(log)


def _assert_no_calls(log: Path):
    time.sleep(0.5)
    assert _calls(log) == [], f"Stub wurde unerwartet aufgerufen: {_calls(log)}"


def _flag_values(args: list, flag: str) -> list:
    vals = []
    for i, a in enumerate(args):
        if a == flag and i + 1 < len(args):
            vals.append(args[i + 1])
        elif a.startswith(flag + "="):
            vals.append(a[len(flag) + 1:])
    return vals


def _tokens(args: list) -> dict:
    out = {}
    for item in _flag_values(args, "--token"):
        k, _, v = item.partition("=")
        out[k] = v
    return out


def _is_clear(args: list) -> bool:
    return "--clear-title" in args and \
        set(_flag_values(args, "--clear-token")) >= set(TOKEN_NAMES)


def _is_report(args: list) -> bool:
    return args[:2] == ["pane", "report-metadata"] and "--title" in args


def _ready_context_wf(proj: Path, name: str = "feat-466-demo", phase="phase1_context"):
    """Workflow, der ohne weitere Gates nach phase2_analyse wechseln darf."""
    return _write_wf(proj, name, phase, context_file="docs/context.md")


PO_BRIEFING_BODY = (
    "# PO-Briefing\n\n"
    "## Was gebaut wird\n\nEine kleine, klar umrissene Änderung am Modul.\n\n"
    "## Definition of Done\n\nFertig, wenn das beschriebene Verhalten sichtbar eintritt.\n\n"
    "## Wie geprüft wird\n\nEin automatischer Test prüft genau dieses Verhalten.\n\n"
    "## Kritische Anmerkungen\n\n- Keine offenen Punkte erkennbar.\n"
)


# CI-vollstaendige Spec: die Freigabe prueft die Spec seit #521 wie das CI-Gate.
SPEC_COMPLETE_521 = (
    "# Test Spec\n\n"
    "## Purpose\n\nBeliebiger Inhalt.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n\n"
)


def _spec_and_briefing(proj: Path) -> dict:
    spec = proj / "docs" / "specs" / "m" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(SPEC_COMPLETE_521)
    brief = proj / "docs" / "briefings" / "b.md"
    brief.parent.mkdir(parents=True)
    brief.write_text(PO_BRIEFING_BODY)
    return {"spec_file": "docs/specs/m/spec.md",
            "po_briefing": {"file": "docs/briefings/b.md", "created": "2026-01-01T00:00:00"}}


@pytest.fixture
def setup(tmp_path):
    proj = _project(tmp_path)
    log = tmp_path / "stub.log"
    stub = _make_stub(tmp_path)
    return proj, log, stub


# --- AC-1 bis AC-11, AC-16 (#1386) -------------------------------------------
# Die Meldung per `pane report-metadata` und `run_herdr` des alten herdr sind entfernt.
# Den Weg der neuen App (Labels `openspec.*` per `hc label`, No-op ohne Umgebung, Kill-Switch,
# haengendes Binary, unveraenderte Ausgaben, Sitzungsstart) pruefen
# tests/test_herdr_app_labels_1114.py.


# --- AC-12 ------------------------------------------------------------------

def test_phase_mapping_table():
    bridge = _bridge()
    expected = {
        "phase1_context": ("1/8", "CONTEXT"),
        "phase2_analyse": ("2/8", "ANALYSE"),
        "phase3_spec": ("3/8", "SPEC"),
        "phase4_approved": ("4/8", "APPROVED"),
        "phase5_tdd_red": ("5/8", "TDD-RED"),
        "phase6_implement": ("6/8", "IMPLEMENT"),
        "phase6b_adversary": ("6/8", "ADVERSARY"),
        "phase7_validate": ("7/8", "VALIDATE"),
    }
    for phase, (nr, step) in expected.items():
        report = bridge.build_report({"name": "feat-466-demo", "current_phase": phase})
        assert report is not None, phase
        assert report["tokens"]["phase"] == nr, phase
        assert report["tokens"]["step"] == step, phase
        assert report["title"] == f"#466 {nr} {step}", phase
        assert set(report["tokens"]) == set(TOKEN_NAMES), phase
    for phase in ("phase8_complete", "phase0_idle", "phase99_unknown"):
        assert bridge.build_report({"name": "feat-466-demo", "current_phase": phase}) is None, phase


# --- AC-13 ------------------------------------------------------------------

def test_next_token_freetext_and_length_limit():
    bridge = _bridge()
    free = bridge.build_report({"name": "feat-466-demo", "current_phase": "phase3_spec",
                                "spec_file": "docs/specs/x.md"})
    assert free["tokens"]["next"] == "approved"
    slash = bridge.build_report({"name": "feat-466-demo", "current_phase": "phase6_implement"})
    assert slash["tokens"]["next"] == "/50-implement #466"
    long_name = "feat-466-a\x07b" + "x" * 200
    rep = bridge.build_report({"name": long_name, "current_phase": "phase6_implement"})
    assert len(rep["title"]) <= 80
    for key, value in rep["tokens"].items():
        assert len(value) <= 80, (key, len(value))
        assert all(ord(c) >= 0x20 for c in value), (key, value)
    assert all(ord(c) >= 0x20 for c in rep["title"])
    assert rep["tokens"]["workflow"].startswith("feat-466-a")


# --- AC-14 ------------------------------------------------------------------

def test_title_without_issue_uses_workflow_name():
    bridge = _bridge()
    rep = bridge.build_report({"name": "demo-login", "current_phase": "phase5_tdd_red"})
    assert rep["title"] == "demo-login 5/8 TDD-RED"
    assert rep["tokens"]["issue"] == ""


# --- AC-15 ------------------------------------------------------------------

def test_conftest_strips_herdr_env(tmp_path):
    for var in ("HERDR_ENV", "HERDR_PANE_ID", "HERDR_BIN_PATH", "HERDR_SOCKET_PATH"):
        assert var not in os.environ, var
    # Nachweis der Fixture selbst: verschachtelter pytest-Lauf mit gesetzten HERDR_*
    (tmp_path / "conftest.py").write_text(textwrap.dedent(f"""
        import importlib.util
        _spec = importlib.util.spec_from_file_location("_repo_conftest",
                                                       {str(REPO_ROOT / "tests" / "conftest.py")!r})
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        globals().update({{k: v for k, v in vars(_mod).items() if not k.startswith("__")}})
    """))
    (tmp_path / "test_inner.py").write_text(textwrap.dedent("""
        import os
        def test_env_clean():
            for var in ("HERDR_ENV", "HERDR_PANE_ID", "HERDR_BIN_PATH", "HERDR_SOCKET_PATH"):
                assert var not in os.environ, var
    """))
    env = dict(os.environ)
    env.update({"HERDR_ENV": "1", "HERDR_PANE_ID": "x", "HERDR_BIN_PATH": "/bin/true",
                "HERDR_SOCKET_PATH": "/tmp/x.sock"})
    res = _run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                str(tmp_path / "test_inner.py")], env, tmp_path)
    assert res.returncode == 0, res.stdout + res.stderr
