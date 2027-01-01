"""Fast Track als Standard, schlanke Validierung (Issue #742, Epic #734 D).

Spec: docs/specs/feat-742-fast-track-standard.md — Tests zu AC-1 bis AC-8 und AC-10
(AC-9 sind die angepassten Bestandstests in test_autonomy_kette_472.py und
test_foreground_checkers_83.py sowie test_commands_slim_740.py).

Festgelegte Vertraege:
- `/00-intake` (Befehl und Skill) nennt im Ausgabeformat je Risikofrage
  (Datenverlust, Sicherheit, Kundenwirkung) eine Zeile `<Frage>: Ja|Nein`, den Aufruf
  `workflow.py process-mode` und die Rückfallregel `INTAKE_RULE=score`. Keine Prosa,
  keine Tabellenköpfe, keine Überschriften als Anker (#827).
- `/60-validate` Step 1: Testlauf `qa_gate.py --run` im Hauptkontext; die vier alten
  Agenten stehen nur noch in `docs/befehle/60-validate.md`.
- CLI `workflow.py process-mode`: genau zwei Zeilen `INTAKE_RULE=risk|score` und
  `VALIDATE_AGENTS=slim|full`, Exit immer 0; nur die exakten Strings `score`/`full`
  schalten um.
"""

import importlib.util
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
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

RISK_TERMS = ["Datenverlust", "Sicherheit", "Kundenwirkung"]
OLD_AGENTS = ["TEST CHECK", "SPEC COMPLIANCE", "REGRESSION CHECK", "SCOPE CHECK"]


# --- Helfer: Text -------------------------------------------------------------

def _sources(name: str):
    return [COMMANDS / f"{name}.md", SKILLS / name / "SKILL.md"]


def _params(*names):
    return [pytest.param(p, id=f"{p.parent.name}/{p.name}")
            for n in names for p in _sources(n)]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _has_cmd(text: str, sub: str) -> bool:
    """Befehle stehen als `workflow.py <sub>`; sync_skills schreibt sie als `$WF <sub>`."""
    return f"workflow.py {sub}" in text or f"$WF {sub}" in text


def _section(text: str, heading_start: str) -> str:
    """Abschnitt ab der Überschrift (Zeile beginnt mit heading_start) bis zur nächsten
    Überschrift derselben oder höheren Ebene."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(heading_start):
            level = len(line) - len(line.lstrip("#"))
            out = [line]
            for nxt in lines[i + 1:]:
                if nxt.startswith("#"):
                    lvl = len(nxt) - len(nxt.lstrip("#"))
                    if lvl <= level and nxt[lvl:lvl + 1] == " ":
                        break
                out.append(nxt)
            return "\n".join(out)
    raise AssertionError(f"Abschnitt {heading_start!r} fehlt")


# --- Helfer: CLI ----------------------------------------------------------------

def _project(tmp_path: Path, config_text=None) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    if config_text is not None:
        (proj / "openspec.yaml").write_text(config_text)
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return env


def _process_mode(proj: Path):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "process-mode"],
                          capture_output=True, text=True, env=_env(proj),
                          cwd=str(proj), timeout=60)


def _lines(res) -> list:
    return [l for l in res.stdout.splitlines() if l.strip()]


DEFAULT = ["INTAKE_RULE=risk", "VALIDATE_AGENTS=slim"]


# --- AC-5 ---------------------------------------------------------------------


# --- AC-6 ---------------------------------------------------------------------


# --- AC-7 ---------------------------------------------------------------------

BAD_VALUES = ['"Score"', '" score"', "true", "1", "[score]"]
BAD_FULL = ['"Full"', '" full"', "true", "1", "[full]"]


def _load_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    if str(HOOKS_DIR) not in sys.path:
        monkeypatch.syspath_prepend(str(HOOKS_DIR))
    spec = importlib.util.spec_from_file_location("workflow_742", WORKFLOW_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- AC-8 ---------------------------------------------------------------------

def test_skills_synchron():
    """AC-8: Skills sind synchron zu core/commands."""
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert res.returncode == 0, res.stdout + res.stderr


# --- AC-10 --------------------------------------------------------------------

def test_root_config_unveraendert():
    """AC-10: Root-config.yaml gegenüber origin/main unverändert."""
    probe = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "origin/main"],
                           capture_output=True, text=True, cwd=str(REPO_ROOT))
    if probe.returncode != 0:
        pytest.skip("origin/main nicht auflösbar")
    # Vergleich der geparsten Werte: reine Kommentar-Aenderungen (z. B. der
    # auskommentierte Beispielblock aus #759) zaehlen nicht als Abweichung.
    import yaml  # noqa: PLC0415
    res = subprocess.run(["git", "show", "origin/main:config.yaml"],
                         capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert res.returncode == 0, res.stderr
    now = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))
    # #770 / #765: gewollte Aenderungen (handoff_ort, plan_pane.machines).
    old = yaml.safe_load(res.stdout)
    for cfg_ in (now, old):
        cfg_["herdr"]["plan_pane"].pop("machines", None)  # #765: gewollte Einstellung
        cfg_["herdr"]["plan_pane"].pop("enabled", None)  # #1383: Plan-Pane entfernt
        cfg_["herdr"]["plan_pane"].pop("ratio", None)  # #1383: Plan-Pane entfernt
        cfg_["herdr"].pop("auto_clear", None)  # #1387: wirkungsloser Block gestrichen
        (cfg_.get("autonomy") or {}).pop("handoff_ort", None)  # #770 auf origin/main
        (cfg_.get("autonomy") or {}).pop("session_model", None)  # #782: gewollt
        (cfg_.get("qa_gate") or {}).pop("serial_run", None)  # #1033: gewollt
        (cfg_.get("qa_gate") or {}).pop("test_command", None)  # #1589: gewollt
        (cfg_.get("stop_lock") or {}).pop("resume_keywords", None)  # #754: gewollt
        cfg_.pop("main_folder", None)  # #1069: gewollt
        muster = cfg_["secrets_guard"]["sensitive_patterns"]  # #1693: Mod-Aufrufe sind keine Datei
        cfg_["secrets_guard"]["sensitive_patterns"] = [m.removeprefix("(?<!\\$)(?<!\\$\\\\)") for m in muster]
        for key in ("approval_phrases", "green_phrases"):  # #1712: Freigabewoerter entfernt
            (cfg_.get("workflow") or {}).pop(key, None)
        if not cfg_.get("autonomy"):
            cfg_["autonomy"] = None
    assert now == old, "config.yaml weicht von origin/main ab"
