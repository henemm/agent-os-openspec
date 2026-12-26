"""Labels in der neuen Herdr-App (Issue #1114) — Tests gegen ein Stub-`hc`.

Spec: docs/specs/fast/feat-1114-herdr-app-labels.md (AC-1 bis AC-7; AC-8 ist ein
Beleg in der echten App).

Das Stub-`hc` liegt im PATH und schreibt je Aufruf eine Zeile (Argumente
NUL-getrennt) ins Log. Module werden erst im Testkoerper importiert, damit ein
fehlendes Modul pro Test als FAIL erscheint.
"""

import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
NAME = "feat-1114-demo"
TERMINAL = "t5"
KEYS = ["ticket", "phase", "step", "next", "turn", "briefing"]  # briefing: #1344
CLEAR_CALL = ["label", TERMINAL, *[f"openspec.{k}=" for k in KEYS]]

# STUB_DELAY_FIRST verzoegert nur den ersten Aufruf VOR dem Schreiben ins Log.
STUB_SCRIPT = r"""#!/bin/bash
if [ -n "$STUB_DELAY_FIRST" ] && mkdir "$STUB_LOG.first" 2>/dev/null; then
  sleep "$STUB_DELAY_FIRST"
fi
fmt=''
for _ in "$@"; do fmt+='%s\0'; done
printf "${fmt}\n" "$@" >> "$STUB_LOG"
echo "stub-stdout-noise"
echo "stub-stderr-noise" >&2
if [ -n "$STUB_SLEEP" ]; then exec sleep "$STUB_SLEEP"; fi
exit "${STUB_EXIT:-0}"
"""

SPEC = (
    "# Test Spec\n\n## Purpose\n\nBeliebiger Inhalt.\n\n## Scope\n\n- Eine Datei.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n\n"
)
BRIEFING = (
    "# PO-Briefing\n\n"
    "## Was gebaut wird\n\nEine kleine, klar umrissene Änderung am Modul.\n\n"
    "## Definition of Done\n\nFertig, wenn das beschriebene Verhalten sichtbar eintritt.\n\n"
    "## Wie geprüft wird\n\nEin automatischer Test prüft genau dieses Verhalten.\n\n"
    "## Kritische Anmerkungen\n\n- Keine offenen Punkte erkennbar.\n"
)


# --- Helfer -----------------------------------------------------------------

def _modul(name: str):
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    return importlib.import_module(name)


def _stub(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(STUB_SCRIPT)
    path.chmod(0o755)
    return path


def _write_wf(proj: Path, phase: str, name: str = NAME, **fields) -> Path:
    data = {"name": name, "workflow_type": "feature", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    wf = proj / ".claude" / "workflows" / f"{name}.json"
    wf.write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(name)
    return wf


class Welt:
    """Projekt, Stub-`hc` im PATH, Socket-Datei und Log."""

    def __init__(self, root: Path):
        self.root = root
        self.proj = root / "proj"
        (self.proj / ".git").mkdir(parents=True)
        (self.proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
        (self.proj / "_home").mkdir()
        self.log = root / "hc.log"
        self.old_log = root / "herdr.log"
        self.hc = _stub(root / "bin" / "hc")
        self.socket = root / "hc.sock"
        self.socket.write_text("")

    def vars(self, **extra) -> dict:
        """Variablen der neuen App; ein Wert None entfernt die Variable."""
        out = {"PATH": f"{self.hc.parent}:/usr/bin:/bin", "STUB_LOG": str(self.log),
               "CLAUDE_PROJECT_DIR": str(self.proj), "HOME": str(self.proj / "_home"),
               "OPENSPEC_ISSUE_CLAIM": "0", "OPENSPEC_SIM_CLEANUP": "0",
               "HC_TERMINAL_ID": TERMINAL, "HC_TERMINAL_SOCKET": str(self.socket)}
        out.update(extra)
        return out

    def env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("HERDR_", "HC_", "OPENSPEC_", "STUB_"))}
        env.update(self.vars(**extra))
        return {k: v for k, v in env.items() if v is not None}

    def apply(self, monkeypatch, **extra) -> None:
        for key, value in self.vars(**extra).items():
            if value is None:
                monkeypatch.delenv(key, raising=False)
            else:
                monkeypatch.setenv(key, value)

    def run(self, argv, stdin: str = "", **extra):
        return subprocess.run([sys.executable, *map(str, argv)], input=stdin,
                              capture_output=True, text=True, cwd=str(self.proj),
                              env=self.env(**extra), timeout=60)

    def workflow(self, *args, **extra):
        return self.run([WORKFLOW_PY, *args], **extra)

    def old_herdr(self) -> dict:
        """Variablen des alten herdr mit eigenem Stub, der ins selbe Log schreibt."""
        return {"HERDR_ENV": "1", "HERDR_PANE_ID": "pane-1",
                "HERDR_BIN_PATH": str(_stub(self.root / "old" / "herdr"))}


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    return [line.split("\0")[:-1] for line in log.read_text().split("\n")[:-1] if line]


def _settled(log: Path) -> list:
    """Kurz warten, damit auch ein ueberzaehliger, abgeloester Aufruf sichtbar wird."""
    time.sleep(0.4)
    return _calls(log)


def _labels(**werte) -> list:
    werte.setdefault("briefing", "")  # #1344: leer ohne offene Anforderungs-Freigabe
    return ["label", TERMINAL, *[f"openspec.{k}={werte[k]}" for k in KEYS]]


def _freigabe_dateien(proj: Path) -> dict:
    (proj / "docs").mkdir()
    (proj / "docs" / "spec.md").write_text(SPEC)
    (proj / "docs" / "briefings").mkdir()
    (proj / "docs" / "briefings" / "b.md").write_text(BRIEFING)
    return {"spec_file": "docs/spec.md", "context_file": "docs/context.md",
            "po_briefing": {"file": "docs/briefings/b.md", "created": "2026-01-01T00:00:00"}}


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


# --- umgebung() -------------------------------------------------------------

@pytest.mark.parametrize("herdr, terminal, umgebung, ident", [
    (None, None, None, None),
    ("1", None, "herdr", None),
    ("1", "t5", "herdr", "t5"),
    ("0", "t5", "hc", "t5"),
    (None, "t5", "hc", "t5"),
    (None, " t5\n", "hc", "t5"),
    (None, "a/b:c.d_e-1", "hc", "a/b:c.d_e-1"),
    (None, "", None, None),
    (None, "   ", None, None),
    (None, "--x", None, None),
    (None, "t5 t6", None, None),
    (None, "t5;ls", None, None),
    (None, "a" * 128, "hc", "a" * 128),
    (None, "a" * 129, None, None),
])
def test_umgebung_wahrheitstabelle(monkeypatch, herdr, terminal, umgebung, ident):
    for key, value in (("HERDR_ENV", herdr), ("HC_TERMINAL_ID", terminal)):
        if value is not None:
            monkeypatch.setenv(key, value)
    env = _modul("herdr_env")
    assert env.umgebung() == umgebung
    assert env.hc_terminal() == ident


def test_binary_und_socket(monkeypatch, welt):
    env = _modul("herdr_env")
    welt.apply(monkeypatch)
    assert env.hc_binary() == str(welt.hc)
    assert env.hc_socket_da() is True
    monkeypatch.setenv("HC_TERMINAL_SOCKET", str(welt.root / "weg.sock"))
    assert env.hc_socket_da() is False
    monkeypatch.setenv("HC_TERMINAL_SOCKET", "")
    assert env.hc_socket_da() is True
    monkeypatch.delenv("HC_TERMINAL_SOCKET")
    assert env.hc_socket_da() is True
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    assert env.hc_binary() is None


# --- AC-1 -------------------------------------------------------------------

def test_start_meldet_alle_fuenf_labels(welt):
    res = welt.workflow("start", NAME, OPENSPEC_AUTONOMY="auto")
    assert res.returncode == 0, res.stderr
    assert _settled(welt.log) == [_labels(
        ticket="1114", phase="1/8", step="CONTEXT", next="/10-context #1114",
        turn="claude")]


def test_phasenwechsel_meldet_exakte_werte(welt):
    _write_wf(welt.proj, "phase4_approved", spec_approved=True, red_test_done=True,
              **_freigabe_dateien(welt.proj))
    res = welt.workflow("phase", "phase5_tdd_red", OPENSPEC_AUTONOMY="auto")
    assert res.returncode == 0, res.stderr
    assert _settled(welt.log) == [_labels(
        ticket="1114", phase="5/8", step="TDD-RED", next="/50-implement #1114",
        turn="claude")]


def test_freigabe_ueber_phase_listener(welt):
    wf = _write_wf(welt.proj, "phase3_spec", spec_approved=False,
                   **_freigabe_dateien(welt.proj))
    res = welt.run([HOOKS_DIR / "phase_listener.py"], stdin=json.dumps({"prompt": "approved"}),
                   OPENSPEC_ACTIVE_WORKFLOW=NAME)
    assert res.returncode == 0, res.stderr
    assert json.loads(wf.read_text())["current_phase"] == "phase4_approved"
    calls = _settled(welt.log)
    assert len(calls) == 1, calls
    assert "openspec.phase=4/8" in calls[0] and "openspec.step=APPROVED" in calls[0]


def test_ticket_leer_ohne_issue(welt):
    res = welt.workflow("start", "nur-ein-name")
    assert res.returncode == 0, res.stderr
    calls = _settled(welt.log)
    assert len(calls) == 1 and "openspec.ticket=" in calls[0], calls


# --- AC-2 -------------------------------------------------------------------

def test_abandon_entfernt_nur_die_fuenf_labels(welt):
    _write_wf(welt.proj, "phase5_tdd_red")
    res = welt.workflow("abandon", "--reason", "Test")
    assert res.returncode == 0, res.stderr
    assert _settled(welt.log) == [CLEAR_CALL]


def test_complete_entfernt_die_labels(welt):
    _write_wf(welt.proj, "phase7_validate")
    (welt.proj / ".claude" / "workflows" / "_log" / f"x_{NAME}.yaml").write_text("x: 1\n")
    # Phase-8-Gates per Prozess-Patch umgangen: hier zaehlt nur die Meldung
    code = (f"import sys; sys.path.insert(0, {str(HOOKS_DIR)!r}); import workflow; "
            "workflow._validate_transition = lambda data, target: None; "
            "sys.argv = ['workflow.py', 'complete']; workflow.main()")
    res = welt.run(["-c", code])
    assert res.returncode == 0, res.stderr
    calls = _settled(welt.log)
    assert calls and calls[-1] == CLEAR_CALL, calls


def test_sitzungsstart_ohne_workflow_raeumt(welt):
    res = welt.run([HOOKS_DIR / "session_banner.py"],
                   stdin=json.dumps({"source": "startup", "cwd": str(welt.proj)}))
    assert res.returncode == 0, res.stderr
    # #1652: das geerbte Ticket einer Nachfolgerin bleibt stehen
    assert _settled(welt.log) == [[a for a in CLEAR_CALL if a != "openspec.ticket="]]


def test_sitzungsstart_mit_workflow_meldet(welt):
    _write_wf(welt.proj, "phase5_tdd_red")
    res = welt.run([HOOKS_DIR / "session_banner.py"],
                   stdin=json.dumps({"source": "startup", "cwd": str(welt.proj)}))
    assert res.returncode == 0, res.stderr
    calls = _settled(welt.log)
    assert len(calls) == 1 and "openspec.phase=5/8" in calls[0], calls


def test_clear_nach_langsamer_meldung_kommt_zuletzt_an(monkeypatch, welt):
    welt.apply(monkeypatch, STUB_DELAY_FIRST="0.4")
    bridge = _modul("herdr_bridge")
    bridge.report_workflow({"name": NAME, "current_phase": "phase5_tdd_red"})
    bridge.clear()
    time.sleep(0.4)
    calls = _settled(welt.log)
    assert len(calls) == 2 and calls[-1] == CLEAR_CALL, calls


# --- AC-3 -------------------------------------------------------------------

@pytest.mark.parametrize("autonomy, data, turn", [
    ("auto", {"current_phase": "phase6_implement", "waiting_on": "CI",
              "waiting_at": "2026-12-17T10:00:00+00:00"}, "wartet"),
    ("auto", {"current_phase": "phase6_implement"}, "claude"),
    ("manual", {"current_phase": "phase3_spec", "spec_file": "docs/spec.md"}, "du"),
    # Auslieferung gescheitert: der Vermerk zaehlt im Endzustand nicht, der PO ist dran
    ("manual", {"current_phase": "phase8_complete", "ship_status": "failed",
                "ship_at": "2026-12-17T11:00:00+00:00", "waiting_on": "CI",
                "waiting_at": "2026-12-17T10:00:00+00:00"}, "du"),
])
def test_wer_ist_am_zug(monkeypatch, welt, autonomy, data, turn):
    welt.apply(monkeypatch, OPENSPEC_AUTONOMY=autonomy)
    _modul("herdr_bridge").report_workflow({"name": NAME, "workflow_type": "feature", **data})
    calls = _calls(welt.log)
    assert len(calls) == 1 and f"openspec.turn={turn}" in calls[0], calls


@pytest.mark.parametrize("tokens, turn", [
    ({"wartet": "CI", "state": "läuft"}, "wartet"),
    ({"wartet": "", "state": "läuft"}, "claude"),
    ({"wartet": "", "state": "du"}, "du"),
    ({"wartet": "CI", "state": "du"}, "du"),
    ({"wartet": "", "state": "erledigt"}, "du"),
])
def test_turn_abbildung(tokens, turn):
    assert _modul("herdr_bridge")._app_turn(tokens) == turn


# --- AC-4 / AC-5 ------------------------------------------------------------

def test_beide_umgebungen_melden_nichts(welt):
    """#1386: die Meldung ans alte herdr ist entfernt; mit beiden Umgebungen gilt weiter das
    alte herdr (`herdr_env.umgebung`), also meldet die Bruecke gar nicht."""
    (welt.proj / "config.yaml").write_text("herdr:\n  plan_pane:\n    enabled: false\n")
    res = welt.workflow("start", NAME, **welt.old_herdr())
    assert res.returncode == 0, res.stderr
    time.sleep(0.4)
    assert _settled(welt.log) == []


def test_ohne_umgebung_kein_aufruf(welt):
    ohne = {"HC_TERMINAL_ID": None, "HC_TERMINAL_SOCKET": None}
    for args in (("start", NAME), ("abandon", "--reason", "Test")):
        res = welt.workflow(*args, **ohne)
        assert res.returncode == 0, res.stderr
    assert _settled(welt.log) == []


# --- AC-6 -------------------------------------------------------------------

def _ergebnis(root: Path, config: str = "", **extra):
    """(Exit, stdout, stderr) eines Phasenwechsels, Pfade normalisiert; dazu die Aufrufe."""
    welt = Welt(root)
    if config:
        (welt.proj / "config.yaml").write_text(config)
    _write_wf(welt.proj, "phase1_context", context_file="docs/context.md")
    res = welt.workflow("phase", "phase2_analyse", **extra)
    norm = [t.replace(str(root), "<R>") for t in (res.stdout, res.stderr)]
    return (res.returncode, *norm), _settled(welt.log)


@pytest.mark.parametrize("fall, config, extra, aufrufe", [
    ("fehlt", "", {"PATH": "/usr/bin:/bin"}, 0),
    ("haengt", "", {"STUB_SLEEP": "30"}, 1),
    ("fehler", "", {"STUB_EXIT": "1"}, 1),
    ("socket-fehlt", "", {"HC_TERMINAL_SOCKET": "/nicht/da.sock"}, 0),
    ("abgeschaltet", "herdr:\n  enabled: false\n", {}, 0),
])
def test_befehl_bleibt_bei_stoerung_gleich(tmp_path, fall, config, extra, aufrufe):
    soll, ohne = _ergebnis(tmp_path / "ohne", HC_TERMINAL_ID=None)
    assert soll[0] == 0 and ohne == [], soll
    ist, calls = _ergebnis(tmp_path / fall, config, **extra)
    assert ist == soll
    assert len(calls) == aufrufe, calls


def test_haengendes_hc_kostet_rund_eine_sekunde(monkeypatch, welt):
    welt.apply(monkeypatch, STUB_SLEEP="30")
    start = time.monotonic()
    _modul("herdr_bridge").clear()
    dauer = time.monotonic() - start
    assert _calls(welt.log) == [CLEAR_CALL]
    assert dauer < 15, f"Meldung blockierte {dauer:.1f} s"


# --- AC-7 -------------------------------------------------------------------

@pytest.mark.parametrize("env, reach", [
    ({"HC_TERMINAL_ID": "t5"}, "Herdr-App t5"),
    ({"HC_TERMINAL_ID": "t5", "HERDR_ENV": "1"}, "herdr"),
    ({"HERDR_ENV": "1"}, "herdr"),
    ({"HC_TERMINAL_ID": "t5", "CLAUDE_CODE_REMOTE": "true"}, "Herdr-App t5"),
    ({"CLAUDE_CODE_REMOTE": "true"}, "Sitzungsliste des Claude-Kontos, Antwort am Issue"),
    ({"HC_TERMINAL_ID": "--x"}, "Terminal"),
    ({}, "Terminal"),
])
def test_erreichbarkeit_in_der_registrierung(monkeypatch, env, reach):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    claim = _modul("issue_claim")
    place, ist = claim.detect_location("iMac")
    assert ist == reach
    body = claim.build_comment({"token": "abc", "status": "aktiv", "session": "s",
                                "place": place, "reach": ist, "began": "b", "phase": "p"})
    assert reach in body
