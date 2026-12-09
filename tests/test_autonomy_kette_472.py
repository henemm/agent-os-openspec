"""Autonomie D: Workflow-Kette, Intake und Commit+Push (Issue #472, Teil D von #468).

Textassertions auf core/commands/*.md UND die generierten skills/*/SKILL.md
(beide muessen dasselbe sagen — sync_skills.py erzeugt die Skills aus den
Befehlen), plus CLI-Tests fuer `workflow.py approvals` (nur Anzeige, Exit 0).

Festgelegte Vertraege:
- Jede Verzweigung nennt den Schalter woertlich als `AUTONOMY=auto` und die
  Abfrage `workflow.py autonomy`.
- `workflow.py approvals [--auto]`: erste Zeile `APPROVALS=<n>`, danach je
  Eintrag `- <gate> | <by> | <at> | <reason>`; ohne aktiven Workflow
  `APPROVALS=0`. Exit immer 0.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _befehl_doku import doku  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

def _sources(name: str):
    return [COMMANDS / f"{name}.md", SKILLS / name / "SKILL.md"]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _has_cmd(text: str, sub: str) -> bool:
    """Befehle stehen als `workflow.py <sub>`; sync_skills schreibt sie als `$WF <sub>`."""
    return f"workflow.py {sub}" in text or f"$WF {sub}" in text


def _params(*names):
    return [pytest.param(p, id=f"{p.parent.name}/{p.name}")
            for n in names for p in _sources(n)]


# --- Gemeinsam: Verzweigung + menschliche Gates -----------------------------

@pytest.mark.parametrize("path", _params("00-intake", "10-context", "20-analyse",
                                         "60-validate"))
def test_auto_branch_present(path):
    text = _text(path)
    assert "AUTONOMY=auto" in text
    if path.parent.name in ("10-context", "20-analyse") or path.stem in ("10-context",
                                                                        "20-analyse"):
        # #740: das Phasenende fragt die Autonomie über `workflow.py chain` ab.
        assert _has_cmd(text, "chain")
    else:
        assert _has_cmd(text, "autonomy")


# #825: test_human_gates_named gestrichen — die Zeile „Immer menschlich …“ ist eine
# Anweisung an Claude, kein Ausgabeblock; die Gates selbst erzwingen und testen die Hooks
# (Begründung: docs/artifacts/wortlaut-tests-825/streichungen.md).


# --- 00-intake ---------------------------------------------------------------

@pytest.mark.parametrize("path", _params("00-intake"))
def test_intake_auto_starts_without_question(path):
    # #825: nur Schnittstellen — Marker `AUTONOMY=auto` und der Aufruf `workflow.py start`.
    text = _text(path)
    assert "AUTONOMY=auto" in text
    assert _has_cmd(text, "start")


@pytest.mark.parametrize("path", _params("00-intake"))
def test_intake_auto_keeps_bug_stop(path):
    # #825: nur der Marker `STOP` (Bug-Vorprüfung) im Intake, ohne Zeichenfenster.
    assert "STOP" in _text(path)


# --- 10/20: Kette selbst weiter -------------------------------------------------

@pytest.mark.parametrize("path,nxt", [
    *[(p, "20-analyse") for p in _sources("10-context")],
    *[(p, "30-write-spec") for p in _sources("20-analyse")],
])
def test_context_analyse_chain_self_invokes(path, nxt):
    # #825: Phasenende ruft `workflow.py chain <nxt>` auf, ❗Du-Zeile `/<nxt> #<N>`.
    text = _text(path)
    assert f"/{nxt} #<N>" in text
    assert _has_cmd(text, f"chain {nxt}")


@pytest.mark.parametrize("path", _params("20-analyse"))
def test_analyse_open_questions_still_stop(path):
    # #825: Anker ist der Aufruf `workflow.py chain 30-write-spec` (Halt per `CHAIN=wait`/
    # `stop` liefert workflow.py chain, getestet in test_chain_740.py); Prosa-Fenster weg.
    assert _has_cmd(_text(path), "chain 30-write-spec")


# --- 40: Kette besteht schon -------------------------------------------------------

@pytest.mark.parametrize("path", _params("40-tdd-red"))
def test_tdd_red_chain_exists(path):
    assert _has_cmd(_text(path), "chain 50-implement")


# --- 60-validate ----------------------------------------------------------------

def _auslieferung_doku():
    """#740 Regel (b): die Auslieferungs-Einzelheiten des Auto-Modus stehen in
    docs/befehle/60-validate.md. #825: kein Prosa-Anker, kein Zeichenfenster; den
    Auto-Block schneidet `_after_auto` am Befehl `workflow.py auto-ship`."""
    text = doku("60-validate")
    return [pytest.param(text, id="docs/befehle/60-validate.md")]


def _after_auto(text: str) -> str:
    """Der Auto-Block: ab dem Befehl `workflow.py auto-ship` (Punkt 1 des Auto-Modus) bis zur
    nächsten Markdown-Überschrift. #825: Anker ist der Befehl, nicht das erste `AUTONOMY=auto`
    — davor liegen Archivabschnitte („Wortlaut vor #678“) mit denselben Tokens."""
    assert "AUTONOMY=auto" in text, "Marker `AUTONOMY=auto` fehlt"
    assert "workflow.py auto-ship" in text, "Befehl `workflow.py auto-ship` fehlt"
    rest = text[text.index("workflow.py auto-ship"):]
    m = re.search(r"^#{1,6} ", rest, re.MULTILINE)
    return rest[:m.start()] if m else rest


@pytest.mark.parametrize("text", _auslieferung_doku())
def test_validate_auto_commit_and_push_feature_branch(text):
    rest = _after_auto(text)
    assert "git push" in rest
    assert "`main`" in rest and "`master`" in rest


@pytest.mark.parametrize("text", _auslieferung_doku())
def test_validate_auto_push_skips_remote_default_branch(text):
    rest = _after_auto(text)
    assert "git symbolic-ref --short refs/remotes/origin/HEAD" in rest
    assert "`main`" in rest and "`master`" in rest


@pytest.mark.parametrize("text", _auslieferung_doku())
def test_validate_auto_never_deploys(text):
    assert "deploy.autonomous" in _after_auto(text)


@pytest.mark.parametrize("path", _params("60-validate"))
def test_validate_lists_auto_approvals(path):
    # #825: nur der Befehl `workflow.py approvals --auto` (Ausgabeformat: CLI-Tests unten).
    assert _has_cmd(_text(path), "approvals --auto")


# --- CLI: workflow.py approvals ----------------------------------------------------

def _project(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _cli(args, proj: Path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env,
                          cwd=str(proj), timeout=60)


def _write_wf(proj: Path, name: str, approvals):
    data = {"name": name, "workflow_type": "feature",
            "current_phase": "phase7_validate", "phase_transitions": [],
            "phase_log": [], "spec_approved": True, "approvals": approvals}
    (proj / ".claude" / "workflows" / f"{name}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(name)


ENTRIES = [
    {"gate": "spec", "by": "auto", "mode": "auto", "at": "2026-10-28T10:00:00",
     "reason": "Ampel gruen im PO-Briefing", "evidence": {}},
    {"gate": "green", "by": "user", "mode": "auto", "at": "2026-10-28T11:00:00",
     "reason": "go", "evidence": None},
]


def test_cli_approvals_lists_entries(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ENTRIES)
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=2"
    assert "- spec | auto | 2026-10-28T10:00:00 | Ampel gruen im PO-Briefing" in lines
    assert "- green | user | 2026-10-28T11:00:00 | go" in lines


def test_cli_approvals_auto_filter(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ENTRIES)
    r = _cli(["approvals", "--auto"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=1"
    assert any(l.startswith("- spec | auto |") for l in lines)
    assert not any("| user |" in l for l in lines)


def test_cli_approvals_empty(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", [])
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == "APPROVALS=0"
    assert not any(l.startswith("- ") for l in r.stdout.splitlines())


def test_cli_approvals_without_field_or_garbage(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ["kaputt", {"gate": "spec", "by": "auto",
                                          "at": "x", "reason": "a\nb"}])
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=1"
    assert "- spec | auto | x | a b" in lines


def test_cli_approvals_no_active_workflow(tmp_path):
    proj = _project(tmp_path)
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == "APPROVALS=0"
