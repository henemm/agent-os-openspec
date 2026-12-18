"""Rollen Klären, Bauen, Prüfen: Mechanik der Übergabe (#1158, Schritt 2/5 aus #1156).

Spec: docs/specs/feat-1158-rollen-uebergabe.md (AC-2 bis AC-11, AC-15).

Jeder Test laeuft gegen ein tmp-Projekt (echtes git-Repo, eigener HOME, eigener PATH).
`workflow.py` bzw. `phase_listener.py` laufen als Subprozess ueber einen kleinen
Starter (`runner.py` unter tmp_path), der nur die Aussenwelt ersetzt:

- `herdr_bridge.start_session` (und `start_session_remote`) schreiben eine Zeile in
  `starts.log` statt eine Sitzung zu starten; die Weiche `_handoff_same_route`
  bleibt dadurch echt im Pfad (Vorgabe der Spec, Test Plan).
- `herdr_bridge.eigene_sitzung` liefert ein festes Terminal, damit der Weg herdr
  ueberhaupt moeglich ist; ein `claude`-Stub liegt im PATH.
- `workflow.cmd_context` (Kontextmessung) liefert feste Zeilen, wo ein Test es verlangt.
- `workflow._current_session_model` liefert ein festes Modell (AC-8).
- Nur im Durchlauf (AC-11): `workflow._validate_transition` ist aus (die Gates fuer
  Kontext, Briefing, Dialog-Nachweis sind eigene Tests), VERIFIED setzt der Starter
  ueber `workflow.record_verdict` (dieselbe Funktion, die qa_gate per Import nutzt).

Keine echte Herdr-Sitzung wird gestartet oder beendet: HERDR_*, HC_* und CLAUDE_*
aus der Umgebung werden entfernt, HOME zeigt in tmp_path.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

N = 42
WF = f"feat-{N}-rollen"
TERMINAL = "t-1158"

PHASES = ("phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
          "phase5_tdd_red", "phase6_implement", "phase6b_adversary", "phase7_validate")

ROLE_BY_PHASE = {
    "phase1_context": "/klaeren", "phase2_analyse": "/klaeren", "phase3_spec": "/klaeren",
    "phase4_approved": "/bauen", "phase5_tdd_red": "/bauen", "phase6_implement": "/bauen",
    "phase6b_adversary": "/pruefen", "phase7_validate": "/pruefen",
}

# Heutiges Verhalten (NEXT_STEP, ohne Spec-Datei und ohne RED-Vermerk)
LEGACY_BY_PHASE = {
    "phase1_context": "/10-context", "phase2_analyse": "/20-analyse",
    "phase3_spec": "/30-write-spec", "phase4_approved": "/40-tdd-red",
    "phase5_tdd_red": "/40-tdd-red", "phase6_implement": "/50-implement",
    "phase6b_adversary": "/50-implement", "phase7_validate": "/60-validate",
}

ROLE_COMMANDS = ("/klaeren", "/bauen", "/pruefen")

CONTEXT_ON = ("CONTEXT_TOKENS=200000\nCONTEXT_CUT=on\nCONTEXT_HANDOFF=on\n"
              "CONTEXT_STOP=off")
CONTEXT_OFF = ("CONTEXT_TOKENS=1000\nCONTEXT_CUT=off\nCONTEXT_HANDOFF=off\n"
               "CONTEXT_STOP=off")

RUNNER = r'''
import json, os, sys
sys.path.insert(0, {hooks!r})
import herdr_bridge

LOG = os.environ["ROLLEN_START_LOG"]


def _start(prompt, cwd, label=None, *a, **k):
    with open(LOG, "a") as fh:
        fh.write(json.dumps({{"label": str(label), "cwd": str(cwd)}}) + "\n")
    return True, ""


def _start_remote(prompt, cwd, label=None, *a, **k):
    with open(LOG, "a") as fh:
        fh.write(json.dumps({{"label": str(label), "remote": True}}) + "\n")
    return True, ""


herdr_bridge.start_session = _start
herdr_bridge.start_session_remote = _start_remote
herdr_bridge.eigene_sitzung = lambda: {terminal!r}

import workflow

_ctx = os.environ.get("ROLLEN_CONTEXT")
if _ctx:
    def _context(args):
        print(_ctx)
    workflow.cmd_context = _context
_model = os.environ.get("ROLLEN_MODEL")
if _model:
    workflow._current_session_model = lambda: _model
if os.environ.get("ROLLEN_NO_GATES") == "1":
    workflow._validate_transition = lambda data, target: None
if os.environ.get("ROLLEN_RECHECK") == "1":
    import adversary_dialog
    adversary_dialog.recheck_due = lambda wf: True

mode = sys.argv[1]
if mode == "listener":
    import phase_listener
    phase_listener.main()
elif mode == "verify":
    workflow.record_verdict("VERIFIED", "qa_gate")
    print("VERIFIED gesetzt")
else:
    sys.argv = ["workflow.py"] + sys.argv[2:]
    workflow.main()
'''


# --- Hilfen ---------------------------------------------------------------


def _clean_path() -> str:
    """PATH ohne Ordner mit echtem `claude`, `hc` oder `herdr`."""
    keep = []
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if d and not any(os.access(os.path.join(d, exe), os.X_OK)
                         for exe in ("claude", "hc", "herdr", "herdr-app")):
            keep.append(d)
    return os.pathsep.join(keep)


def _git(proj: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(proj.parent / "home"), GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", *args], cwd=str(proj), env=env, check=True,
                   capture_output=True, timeout=60)


class Projekt:
    """tmp-Projekt mit aktivem Workflow WF und ersetzter Aussenwelt."""

    def __init__(self, root: Path, phase: str = "phase1_context", *,
                 config: str = "", **fields):
        self.root = root
        self.proj = root / "proj"
        self.proj.mkdir(parents=True)
        (root / "home").mkdir()
        _git(self.proj, "init", "-q", ".")
        bindir = root / "fakebin"
        bindir.mkdir()
        claude = bindir / "claude"
        claude.write_text("#!/bin/sh\nexit 0\n")
        claude.chmod(0o755)
        wf_dir = self.proj / ".claude" / "workflows"
        (wf_dir / "_log").mkdir(parents=True)
        (wf_dir / "_archive").mkdir()
        self.state_file = wf_dir / f"{WF}.json"
        state = {"name": WF, "workflow_type": "feature", "current_phase": phase,
                 "created": "2026-12-17T10:00:00.000000", "phase_transitions": [],
                 "phase_log": [], "fix_loop_iterations": 0, "test_artifacts": []}
        state.update(fields)
        self.state_file.write_text(json.dumps(state))
        (self.proj / ".claude" / "active_workflow").write_text(WF)
        (self.proj / ".claude" / "config.yaml").write_text(
            "po_briefing_gate: {enabled: false}\n"
            "next_suggestion: {enabled: false}\n" + config)
        self.runner = root / "runner.py"
        self.runner.write_text(RUNNER.format(hooks=str(HOOKS_DIR), terminal=TERMINAL))
        self.starts_log = root / "starts.log"

    def env(self, autonomy: str = "auto", **extra: str) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "GIT_", "CLAUDE_",
                                    "ROLLEN_", "STUB_", "FAKE_"))}
        env.update(CLAUDE_PROJECT_DIR=str(self.proj), HOME=str(self.root / "home"),
                   GIT_CONFIG_NOSYSTEM="1", OPENSPEC_ACTIVE_WORKFLOW=WF,
                   OPENSPEC_AUTONOMY=autonomy, OPENSPEC_ISSUE_CLAIM="0",
                   ROLLEN_START_LOG=str(self.starts_log),
                   PATH=str(self.root / "fakebin") + os.pathsep + _clean_path())
        env.update(extra)
        return env

    def run(self, *args: str, autonomy: str = "auto", stdin: "str | None" = None,
            **extra: str) -> subprocess.CompletedProcess:
        mode = args[0] if args and args[0] in ("listener", "verify") else "wf"
        rest = list(args[1:]) if mode != "wf" else list(args)
        return subprocess.run([sys.executable, str(self.runner), mode, *rest],
                              input=stdin, capture_output=True, text=True,
                              env=self.env(autonomy, **extra), cwd=str(self.proj),
                              timeout=120)

    def wf(self, *args: str, **kw) -> subprocess.CompletedProcess:
        res = self.run(*args, **kw)
        assert res.returncode == 0, _diag(res)
        return res

    def state(self, **fields) -> dict:
        data = json.loads(self.state_file.read_text())
        if fields:
            data.update(fields)
            self.state_file.write_text(json.dumps(data))
        return data

    def starts(self) -> int:
        if not self.starts_log.exists():
            return 0
        return len([l for l in self.starts_log.read_text().splitlines() if l.strip()])

    def handoff_text(self) -> str:
        path = self.proj / ".claude" / "workflows" / "_handoff" / f"{WF}.md"
        assert path.is_file(), f"Übergabe-Datei fehlt: {path}"
        return path.read_text(encoding="utf-8")

    def save(self) -> str:
        """Stand speichern (set-field schreibt die Übergabe-Datei), Inhalt zurueck."""
        self.wf("set-field", "rollen_probe", "x")
        return self.handoff_text()

    def endstate(self, autonomy: str = "auto") -> str:
        res = self.wf("endstate", autonomy=autonomy)
        return _kv(res.stdout, "FOOTER") or ""


def _diag(res: subprocess.CompletedProcess) -> str:
    return f"\nrc={res.returncode}\nstdout={res.stdout!r}\nstderr={res.stderr[-3000:]!r}"


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _lines(stdout: str) -> "list[str]":
    out = stdout.splitlines()
    if "PROMPT_BEGIN" in out:
        out = out[:out.index("PROMPT_BEGIN")]
    return [l for l in out if l.strip()]


def _section(text: str, title: str) -> "str | None":
    """Inhalt eines `## <title>`-Abschnitts der Übergabe-Datei, sonst None."""
    lines = text.splitlines()
    head = f"## {title}"
    if head not in lines:
        return None
    start = lines.index(head) + 1
    body = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body).strip()


def _next_section(text: str) -> str:
    sec = _section(text, "Nächster Schritt")
    assert sec is not None, text
    return sec


def _line_with(block: str, word: str) -> str:
    hits = [l for l in block.splitlines() if word in l]
    assert hits, f"keine Zeile mit {word!r} in:\n{block}"
    return hits[0]


# --- AC-2 -----------------------------------------------------------------


def test_handoff_contains_everything_for_next_role(tmp_path):
    """AC-2: Übergabe nennt Spec, Kontext, Briefing, Dateien, Testangaben, Rollenbefehl."""
    affected = [f"core/hooks/modul_{i:02d}.py" for i in range(8)]
    notes = [{"kind": "decision", "text": f"Entscheidung Nummer {i} mit etwas Begründung "
              "damit die Datei an ihre Grenzen kommt", "at": "2026-12-17T10:00:00"}
             for i in range(30)]
    p = Projekt(tmp_path, "phase4_approved", ablauf="rollen", spec_approved=True,
                spec_file="docs/specs/feat-42-rollen.md",
                context_file="docs/context/feat-42-rollen.md",
                po_briefing={"file": "docs/briefings/feat-42-rollen.md"},
                affected_files=affected, handoff_notes=notes)
    p.wf("set-field", "test_command", "pytest tests/test_x.py -n 4")
    p.wf("set-field", "test_env", "venv unter ~/.venvs/x mit pytest")
    text = p.handoff_text()

    testen = _section(text, "Testen")
    assert testen is not None, f"Abschnitt „## Testen“ fehlt:\n{text}"
    assert "pytest tests/test_x.py -n 4" in _line_with(testen, "Testbefehl"), testen
    assert "venv unter ~/.venvs/x mit pytest" in _line_with(testen, "Testumgebung"), testen
    for needle in ("docs/specs/feat-42-rollen.md", "docs/context/feat-42-rollen.md",
                   "docs/briefings/feat-42-rollen.md", affected[0]):
        assert needle in text, f"{needle} fehlt:\n{text}"
    assert f"/bauen #{N}" in _next_section(text), text
    assert len(text.splitlines()) <= 60, len(text.splitlines())
    assert len(text.encode("utf-8")) <= 4000, len(text.encode("utf-8"))


# --- AC-3 -----------------------------------------------------------------


def test_handoff_marks_missing_test_data(tmp_path):
    """AC-3: ohne Testangaben steht bei Befehl und Umgebung „nicht angegeben“."""
    p = Projekt(tmp_path, "phase2_analyse", ablauf="rollen")
    text = p.save()
    testen = _section(text, "Testen")
    assert testen is not None, f"Abschnitt „## Testen“ fehlt:\n{text}"
    assert "nicht angegeben" in _line_with(testen, "Testbefehl"), testen
    assert "nicht angegeben" in _line_with(testen, "Testumgebung"), testen


# --- AC-4 -----------------------------------------------------------------


def test_without_ablauf_nothing_changes(tmp_path):
    """AC-4: ohne `ablauf` bleibt alles wie heute, auch mit gesetztem test_command."""
    for i, phase in enumerate(PHASES):
        p = Projekt(tmp_path / f"p{i}", phase, test_command="pytest tests/",
                    test_env="venv")
        text = p.save()
        legacy = f"{LEGACY_BY_PHASE[phase]} #{N}"
        assert _next_section(text) == legacy, (phase, text)
        assert "## Testen" not in text, (phase, text)
        assert not any(cmd in text for cmd in ROLE_COMMANDS), (phase, text)
        footer = p.endstate("auto")
        assert footer.startswith(f"⏳ Läuft noch: Claude führt {legacy} selbst aus"), \
            (phase, footer)
        footer = p.endstate("manual")
        assert footer.startswith(f"❗ Du: {legacy} — "), (phase, footer)
        assert p.starts() == 0

    # chain in phase4_approved mit CONTEXT_HANDOFF=on: heute Uebergabe mit genau einem Start
    p = Projekt(tmp_path / "chain", "phase4_approved", spec_approved=True,
                test_command="pytest tests/")
    res = p.wf("chain", "40-tdd-red", ROLLEN_CONTEXT=CONTEXT_ON)
    lines = _lines(res.stdout)
    assert lines[0] == "CHAIN=handoff", _diag(res)
    assert f"NEXT=/40-tdd-red #{N}" in lines, _diag(res)
    assert p.starts() == 1, _diag(res)

    # handoff --same --start: heute genau ein Start, Vermerk im State
    p = Projekt(tmp_path / "same", "phase6_implement", spec_approved=True,
                red_test_done=True, test_command="pytest tests/")
    res = p.wf("handoff", "--same", "--start")
    assert _kv(res.stdout, "HANDOFF") == "herdr", _diag(res)
    assert _kv(res.stdout, "STARTED") == "yes", _diag(res)
    assert p.starts() == 1, _diag(res)
    assert p.state().get("handoff_same"), p.state()


# --- AC-5 -----------------------------------------------------------------


@pytest.mark.parametrize("phase", PHASES)
def test_role_step_per_phase(tmp_path, phase):
    """AC-5: Rollenbefehl je Phase, mit Issue-Nummer."""
    p = Projekt(tmp_path, phase, ablauf="rollen")
    expected = f"{ROLE_BY_PHASE[phase]} #{N}"
    assert _next_section(p.save()) == expected
    footer = p.endstate("manual")
    assert footer.startswith(f"❗ Du: {expected} — "), footer


# --- AC-6 -----------------------------------------------------------------

PRIORITY_CASES = {
    "freigabe": ("phase3_spec", {"spec_file": "docs/specs/feat-42-rollen.md"}, {}),
    "zweites_broken": ("phase6_implement", {
        "red_test_done": True, "spec_approved": True,
        "adversary_verdict": "BROKEN: b",
        "adversary_results": [{"at": "2026-12-17T10:00:00", "verdict": "BROKEN: a",
                               "source": "adversary", "spawn": 1},
                              {"at": "2026-12-17T11:00:00", "verdict": "BROKEN: b",
                               "source": "adversary", "spawn": 2}]}, {}),
    "no_build": ("phase5_tdd_red", {"no_build_reason": "PO: nichts bauen",
                                    "spec_approved": True}, {}),
    "nachpruefung": ("phase6b_adversary", {
        "red_test_done": True, "spec_approved": True, "adversary_verdict": "VERIFIED",
        "adversary_results": [{"at": "2026-12-17T10:00:00", "verdict": "VERIFIED",
                               "source": "qa_gate", "spawn": 1}]},
        {"ROLLEN_RECHECK": "1"}),
}


@pytest.mark.parametrize("case", sorted(PRIORITY_CASES))
def test_priority_steps_unchanged_in_roles(tmp_path, case):
    """AC-6: Freigabe, zweites BROKEN, no-build, Nachprüfung: derselbe Schritt wie ohne Feld."""
    phase, fields, extra = PRIORITY_CASES[case]
    results = {}
    for label, more in (("ohne", {}), ("rollen", {"ablauf": "rollen"})):
        p = Projekt(tmp_path / label, phase, **fields, **more)
        p.wf("set-field", "rollen_probe", "x", **extra)
        step = _next_section(p.handoff_text())
        res = p.wf("endstate", autonomy="manual", **extra)
        results[label] = (step, _kv(res.stdout, "FOOTER"))
    assert not any(cmd in results["ohne"][0] for cmd in ROLE_COMMANDS), results
    assert results["rollen"] == results["ohne"], results


# --- AC-7 -----------------------------------------------------------------


@pytest.mark.parametrize("ablauf,expected", [("rollen", 0), (None, 1)])
def test_approval_starts_no_session_in_roles(tmp_path, ablauf, expected):
    """AC-7: nacktes Freigabe-Wort bei CONTEXT_HANDOFF=on startet mit Rollen keine Sitzung."""
    fields = {"ablauf": ablauf} if ablauf else {}
    p = Projekt(tmp_path, "phase3_spec", context_file="docs/context/feat-42-rollen.md",
                **fields)
    res = p.run("listener", stdin=json.dumps({"prompt": "approved", "session_id": "s-1158"}),
                ROLLEN_CONTEXT=CONTEXT_ON)
    assert res.returncode == 0, _diag(res)
    state = p.state()
    assert state.get("spec_approved") is True, f"{state}{_diag(res)}"
    assert state.get("current_phase") == "phase4_approved", f"{state}{_diag(res)}"
    assert p.starts() == expected, _diag(res)


# --- AC-8 -----------------------------------------------------------------

MODEL_CFG = "autonomy:\n  session_model:\n    default: opus\n"


def _assert_no_handover(p: Projekt) -> None:
    state = p.state()
    for key in ("handoff_same", "handed_over_panes", "handover_pending"):
        assert not state.get(key), (key, state)
    assert "frische Sitzung" not in str(state.get("waiting_on") or ""), state


def test_no_start_via_handoff_or_model_switch(tmp_path):
    """AC-8: weder `handoff --same --start` noch `model-switch --start` starten bei Rollen."""
    # Gegenprobe ohne Feld: dieselbe Lage startet heute (Stubs greifen also)
    ctrl = Projekt(tmp_path / "ohne", "phase6_implement", config=MODEL_CFG,
                   red_test_done=True, spec_approved=True)
    res = ctrl.wf("model-switch", "--start", ROLLEN_MODEL="claude-sonnet-4-5")
    assert _kv(res.stdout, "SWITCH") == "yes" and ctrl.starts() == 1, _diag(res)

    p = Projekt(tmp_path / "rollen", "phase6_implement", config=MODEL_CFG,
                red_test_done=True, spec_approved=True, ablauf="rollen")
    res = p.wf("handoff", "--same", "--start", ROLLEN_MODEL="claude-sonnet-4-5")
    assert _kv(res.stdout, "STARTED") != "yes", _diag(res)
    assert p.starts() == 0, _diag(res)
    _assert_no_handover(p)
    res = p.wf("model-switch", "--start", ROLLEN_MODEL="claude-sonnet-4-5")
    assert _kv(res.stdout, "SWITCH") != "yes", _diag(res)
    assert _kv(res.stdout, "STARTED") != "yes", _diag(res)
    assert p.starts() == 0, _diag(res)
    _assert_no_handover(p)


# --- AC-9 -----------------------------------------------------------------


@pytest.mark.parametrize("context", [CONTEXT_ON, CONTEXT_OFF], ids=["handoff_on", "handoff_off"])
def test_chain_ends_after_approval(tmp_path, context):
    """AC-9: `chain 40-tdd-red` in phase4_approved, Auto-Modus: CHAIN=stop, NEXT=/bauen #N."""
    p = Projekt(tmp_path, "phase4_approved", spec_approved=True, ablauf="rollen")
    res = p.wf("chain", "40-tdd-red", ROLLEN_CONTEXT=context)
    lines = _lines(res.stdout)
    assert lines and lines[0] == "CHAIN=stop", _diag(res)
    assert f"NEXT=/bauen #{N}" in lines, _diag(res)
    assert p.starts() == 0, _diag(res)


# --- AC-10 ----------------------------------------------------------------

AUTO_APPROVED = {
    "spec_approved": True,
    "phase_transitions": [{"from": "phase3_spec", "to": "phase4_approved",
                           "trigger": "auto", "at": "2026-12-17T10:00:00"}],
    "approvals": [{"gate": "spec", "by": "auto", "at": "2026-12-17T10:00:00"}],
}


BOUNDARY_CASES = [(phase, lage)
                  for phase in ("phase1_context", "phase4_approved", "phase6b_adversary")
                  for lage in ("auto", "autark")] + [("phase4_approved", "auto_freigabe")]


@pytest.mark.parametrize("phase,lage", BOUNDARY_CASES)
def test_endstate_names_po_at_role_boundary(tmp_path, phase, lage):
    """AC-10: Endzeile „❗ Du: <Rollenbefehl> #N“, nie „Claude führt … selbst aus“."""
    fields = dict(ablauf="rollen")
    if phase != "phase1_context":
        fields.update(spec_approved=True, red_test_done=True)
    autonomy = "auto"
    if lage == "auto_freigabe":  # Auto-Freigabe wirkt nur in phase4_approved
        fields.update(AUTO_APPROVED)
        autonomy = "manual"
    p = Projekt(tmp_path, phase, **fields)
    if lage == "autark":
        (p.proj / ".claude" / "auftrag.json").write_text(json.dumps({
            "issues": [{"n": N, "status": "open"}, {"n": 43, "status": "open"}],
            "autark": True, "note": "", "created": "2026-12-17T10:00:00Z",
            "updated": "2026-12-17T10:00:00Z"}))
    footer = p.endstate(autonomy)
    expected = f"{ROLE_BY_PHASE[phase]} #{N}"
    assert footer.startswith(f"❗ Du: {expected} — "), footer
    assert "selbst aus" not in footer, footer


# --- AC-11 ----------------------------------------------------------------


def test_full_run_with_broken_return(tmp_path):
    """AC-11: Klären -> Freigabe -> Bauen -> Prüfen (BROKEN) -> Bauen -> Prüfen (VERIFIED)
    -> phase8_complete; jede Station nennt den Rollenbefehl, der Befund steht in der
    Übergabe, keine Sitzung wird gestartet."""
    p = Projekt(tmp_path, "phase1_context")
    gates = {"ROLLEN_NO_GATES": "1"}

    def station(role: str) -> str:
        text = p.save()
        assert _next_section(text) == f"{role} #{N}", (p.state().get("current_phase"), text)
        footer = p.endstate("auto")
        assert footer.startswith(f"❗ Du: {role} #{N} — "), footer
        assert p.starts() == 0
        return text

    # Klären
    p.wf("set-field", "ablauf", "rollen")
    station("/klaeren")
    p.wf("set-field", "context_file", "docs/context/feat-42-rollen.md")
    p.wf("set-field", "test_command", "pytest tests/test_x.py")
    p.wf("set-field", "test_env", "venv")
    p.wf("phase", "phase2_analyse", **gates)
    station("/klaeren")
    p.wf("phase", "phase3_spec", **gates)
    station("/klaeren")
    p.wf("note", "Spec ist geschrieben, Freigabe steht aus")
    p.wf("set-field", "spec_file", "docs/specs/feat-42-rollen.md")

    # Freigabe durch den PO (nacktes Wort, Kontext voll)
    res = p.run("listener", stdin=json.dumps({"prompt": "approved", "session_id": "s-1"}),
                ROLLEN_CONTEXT=CONTEXT_ON)
    assert res.returncode == 0, _diag(res)
    assert p.state().get("current_phase") == "phase4_approved", _diag(res)
    station("/bauen")
    res = p.wf("chain", "40-tdd-red", ROLLEN_CONTEXT=CONTEXT_ON)
    assert _lines(res.stdout)[0] == "CHAIN=stop", _diag(res)

    # Bauen
    p.wf("phase", "phase5_tdd_red", **gates)
    station("/bauen")
    p.wf("phase", "phase6_implement", **gates)
    station("/bauen")
    p.wf("phase", "phase6b_adversary", **gates)
    station("/pruefen")

    # Prüfen: BROKEN, Befund als offener Punkt, zurück ans Bauen
    p.wf("set-verdict", "BROKEN:AC-3 fehlt", "--source", "adversary")
    p.wf("note", "Befund F1: AC-3 nicht erfüllt", "--offen")
    p.wf("note", "Befunde im Detail", "--datei", "docs/artifacts/feat-42-rollen/befunde.md")
    p.wf("phase", "phase6_implement", **gates)
    text = station("/bauen")
    offen = _section(text, "Offene Punkte") or ""
    assert "Befund F1: AC-3 nicht erfüllt" in offen, text
    assert "docs/artifacts/feat-42-rollen/befunde.md" in text, text
    res = p.wf("handoff", "--same", "--start")
    assert p.starts() == 0, _diag(res)

    # Erneut Prüfen: VERIFIED, Validierung, Abschluss
    p.wf("phase", "phase6b_adversary", **gates)
    station("/pruefen")
    p.wf("verify")
    station("/pruefen")
    p.wf("phase", "phase7_validate", **gates)
    station("/pruefen")
    p.wf("phase", "phase8_complete", **gates)
    assert p.state().get("current_phase") == "phase8_complete"
    assert p.starts() == 0


# --- AC-15 ----------------------------------------------------------------


def test_state_test_command_is_never_executed(tmp_path):
    """AC-15: `test_command` im State wird weder von qa-stamp noch von qa_gate --run benutzt."""
    outputs = {}
    for label in ("ohne", "mit"):
        root = tmp_path / label
        marker = root / "AUSGEFUEHRT"
        fields = {"ablauf": "rollen", "spec_approved": True, "red_test_done": True}
        if label == "mit":
            fields["test_command"] = f"touch {marker}"
            fields["test_env"] = "venv"
        p = Projekt(root, "phase6b_adversary", **fields)
        stamp = p.wf("qa-stamp")
        qa = subprocess.run([sys.executable, str(HOOKS_DIR / "qa_gate.py"), "--run"],
                            capture_output=True, text=True, env=p.env("auto"),
                            cwd=str(p.proj), timeout=120)
        assert not marker.exists(), f"State-Befehl wurde ausgeführt{_diag(qa)}"
        outputs[label] = (stamp.stdout.strip(), qa.returncode,
                          qa.stdout.replace(str(root), "<root>"),
                          qa.stderr.replace(str(root), "<root>"))
    assert outputs["mit"][0] == "QA_STAMP=none", outputs
    assert outputs["mit"] == outputs["ohne"], outputs


@pytest.mark.parametrize("ablauf", ["rollen", None])
def test_post_implementation_gate_without_go_in_roles(tmp_path, ablauf):
    """F003 (#1158, PO-Entscheidung "Ohne go"): Im Rollenablauf fragt Bauen nie
    nach `go`, also blockt das Gate auch einen abgelaufenen Lock nicht. Ohne das
    Feld bleibt der Block (manual-Modus) unverändert."""
    proj = tmp_path / "p"
    (proj / ".git").mkdir(parents=True)
    wf_dir = proj / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    created = "2026-12-17T10:00:00.000000"
    state = {"name": WF, "workflow_type": "feature",
             "current_phase": "phase6_implement", "created": created}
    if ablauf:
        state["ablauf"] = ablauf
    (wf_dir / f"{WF}.json").write_text(json.dumps(state))
    lock = proj / ".claude" / f"pending_validation_{WF}.json"
    lock.write_text(json.dumps({"workflow": WF, "workflow_created": created,
                                "created": 1000.0, "created_iso": "x"}))
    env = dict(os.environ)
    env.pop("OPENSPEC_AUTONOMY", None)
    env.update({"CLAUDE_PROJECT_DIR": str(proj), "OPENSPEC_ACTIVE_WORKFLOW": WF,
                "HOME": str(tmp_path / "home")})
    res = subprocess.run(
        [sys.executable, str(HOOKS_DIR / "post_implementation_gate.py")],
        input=json.dumps({"tool_input": {"file_path": "src/foo.py"}}),
        capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    if ablauf == "rollen":
        assert res.returncode == 0, _diag(res)
        assert "BLOCKED" not in res.stderr
    else:
        assert res.returncode == 2, _diag(res)
        assert "BLOCKED" in res.stderr


@pytest.mark.parametrize("vorher", [None, "rollen"])
def test_ablauf_frozen_after_approval(tmp_path, vorher):
    """F007 (#1158): `ablauf` schaltet im Post-Implementation-Gate das `go` ab.
    Nach der Freigabe darf es daher nicht mehr per set-field gesetzt oder
    geändert werden; das bestehende Feld bleibt unverändert."""
    fields = {"spec_approved": True}
    if vorher:
        fields["ablauf"] = vorher
    p = Projekt(tmp_path, "phase6_implement", **fields)
    neu = "standard" if vorher else "rollen"
    res = p.run("set-field", "ablauf", neu)
    assert res.returncode != 0, _diag(res)
    assert "BLOCKED" in res.stderr, _diag(res)
    assert p.state().get("ablauf") == vorher


def test_ablauf_frozen_after_return_to_spec(tmp_path):
    """F009 (#1158): Der Rücksprung auf phase3_spec setzt spec_approved zurück.
    Das Feld bleibt trotzdem gesperrt, weil der Workflow schon freigegeben war."""
    p = Projekt(tmp_path, "phase6_implement", spec_approved=True)
    p.wf("phase", "phase3_spec")
    assert not p.state().get("spec_approved")
    res = p.run("set-field", "ablauf", "rollen")
    assert res.returncode != 0, _diag(res)
    assert "BLOCKED" in res.stderr, _diag(res)
    assert p.state().get("ablauf") is None


def test_ablauf_settable_before_approval(tmp_path):
    """F007 (#1158): Vor der Freigabe setzt /klaeren das Feld wie bisher."""
    p = Projekt(tmp_path, "phase3_spec")
    p.wf("set-field", "ablauf", "rollen")
    assert p.state().get("ablauf") == "rollen"
