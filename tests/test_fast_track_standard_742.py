"""Fast Track als Standard, schlanke Validierung (Issue #742, Epic #734 D).

Spec: docs/specs/feat-742-fast-track-standard.md — Tests zu AC-1 bis AC-8 und AC-10
(AC-9 sind die angepassten Bestandstests in test_autonomy_kette_472.py und
test_foreground_checkers_83.py sowie test_commands_slim_740.py).

Festgelegte Vertraege:
- `/00-intake` (Befehl und Skill) nennt die drei Risikofragen Datenverlust,
  Sicherheit, Kundenwirkung in einer Tabelle mit je einem Beispiel „voller Prozess“
  und „Fast Track“, den Ankersatz „Fast Track ist Standard“, den Aufruf
  `workflow.py process-mode`, die Rückfallregel `INTAKE_RULE=score` („Fast Track nur
  bei Summe 0“) und im Ausgabeformat je Risikofrage eine Ja/Nein-Zeile.
- `/60-validate` Step 1: genau ein Agent `SPEC UND SCOPE CHECK` (Haiku, Vordergrund),
  Testlauf `qa_gate.py --run` im Hauptkontext; die vier alten Agenten stehen nur noch
  in `docs/befehle/60-validate.md`, Abschnitt „Step 1: Voller Umfang
  (`VALIDATE_AGENTS=full`)“.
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


def _cells(line: str):
    return [c.strip() for c in line.strip().strip("|").split("|")]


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


# --- AC-1 ---------------------------------------------------------------------

@pytest.mark.parametrize("path", _params("00-intake"))
def test_intake_nennt_risikofragen_und_standard(path):
    """AC-1: drei Risikofragen mit je einem Beispiel „voller Prozess“/„Fast Track“,
    Ankersatz „Fast Track ist Standard“."""
    text = _text(path)
    assert "Fast Track ist Standard" in text, "Ankersatz 'Fast Track ist Standard' fehlt"

    rows = [l for l in text.splitlines() if l.lstrip().startswith("|")]
    headers = [l for l in rows if "voller Prozess" in l and "Fast Track" in l]
    assert headers, "Tabellenkopf mit Spalten 'voller Prozess' und 'Fast Track' fehlt"
    ncols = len(_cells(headers[0]))
    for term in RISK_TERMS:
        hits = [l for l in rows if term in l and l not in headers]
        assert hits, f"Risikofrage {term!r} fehlt als Tabellenzeile"
        cells = _cells(hits[0])
        assert len(cells) >= ncols and all(cells[:ncols]), (
            f"Risikofrage {term!r}: nicht jede Spalte (Beispiele) gefüllt: {hits[0]!r}")


# --- AC-2 ---------------------------------------------------------------------

@pytest.mark.parametrize("path", _params("00-intake"))
def test_intake_process_mode_und_score_rueckfall(path):
    """AC-2: Aufruf `workflow.py process-mode`, Rückfallregel INTAKE_RULE=score,
    je Risikofrage eine Ja/Nein-Zeile im Ausgabeformat."""
    text = _text(path)
    assert _has_cmd(text, "process-mode"), "Aufruf 'workflow.py process-mode' fehlt"
    assert "INTAKE_RULE=score" in text, "Rückfallregel INTAKE_RULE=score fehlt"
    idx = text.index("INTAKE_RULE=score")
    near = text[max(0, idx - 600):idx + 600]
    assert "Fast Track nur bei Summe 0" in near, (
        "'Fast Track nur bei Summe 0' steht nicht bei der score-Rückfallregel")

    start = text.index("## Intake-Bewertung")
    end = text.find("```", start)
    block = text[start:end if end != -1 else len(text)]
    for term in RISK_TERMS:
        lines = [l for l in block.splitlines() if term in l]
        assert lines, f"Ausgabeformat: Zeile für Risikofrage {term!r} fehlt"
        assert any(("Ja" in l or "Nein" in l) for l in lines), (
            f"Ausgabeformat: Zeile zu {term!r} ohne Ja/Nein: {lines!r}")


# --- AC-3 ---------------------------------------------------------------------

@pytest.mark.parametrize("path", _params("60-validate"))
def test_validate_ein_agent_und_testlauf_im_hauptkontext(path):
    """AC-3: Step 1 mit genau einem Agent (SPEC UND SCOPE CHECK, Haiku, Vordergrund),
    Testlauf qa_gate.py --run im Hauptkontext, keine der vier alten Beschreibungen."""
    text = _text(path)
    step1 = _section(text, "### Step 1")
    assert step1.count("Agent(") == 1, (
        f"Step 1 startet {step1.count('Agent(')} Agenten statt genau einem")
    m = re.search(r'Agent\(subagent_type="general-purpose", model="haiku", '
                  r'description="SPEC UND SCOPE CHECK", run_in_background=(\w+)', step1)
    assert m, "Agent-Zeile 'SPEC UND SCOPE CHECK' fehlt in Step 1"
    assert m.group(1) == "false", m.group(0)

    # Testlauf im Hauptkontext: qa_gate.py --run steht in Step 1, nicht im Agent-Prompt.
    agent_line = next(l for l in step1.splitlines() if "Agent(" in l)
    outside = step1.replace(agent_line, "")
    assert "qa_gate.py --run" in outside, "Testlauf 'qa_gate.py --run' im Hauptkontext fehlt"

    for name in OLD_AGENTS:
        assert f'description="{name}"' not in text, f"alter Agent {name!r} steht noch im Text"
    assert not re.search(r"TEST CHECK|SPEC COMPLIANCE|REGRESSION CHECK|(?<!UND )SCOPE CHECK",
                         step1), "alte Agent-Beschreibung steht noch in Step 1"


# --- AC-4 ---------------------------------------------------------------------

def test_vier_agenten_nur_in_hintergrund_doku():
    """AC-4: die vier alten Agenten stehen in docs/befehle/60-validate.md, Abschnitt
    „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“; der Befehl verweist dorthin."""
    section = _section(doku("60-validate"), "## Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)")
    for name in OLD_AGENTS:
        assert f'description="{name}"' in section, f"{name!r} fehlt im Abschnitt 'Voller Umfang'"
    for path in _sources("60-validate"):
        text = _text(path)
        assert "VALIDATE_AGENTS=full" in text, f"{path}: Verweis für VALIDATE_AGENTS=full fehlt"
        assert "docs/befehle/60-validate.md" in text, f"{path}: Verweis auf die Doku fehlt"
        assert _has_cmd(text, "process-mode"), f"{path}: Aufruf 'workflow.py process-mode' fehlt"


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

@pytest.mark.parametrize("config_text", [None, "project:\n  name: x\n"],
                         ids=["ohne-config-datei", "ohne-abschnitte"])
def test_process_mode_standard_ohne_config(tmp_path, config_text):
    """AC-5: ohne Einstellung genau `INTAKE_RULE=risk` und `VALIDATE_AGENTS=slim`, Exit 0."""
    proj = _project(tmp_path, config_text)
    res = _process_mode(proj)
    assert res.returncode == 0, res.stderr
    assert _lines(res) == DEFAULT, res.stdout + res.stderr


# --- AC-6 ---------------------------------------------------------------------

@pytest.mark.parametrize("config_text,expected", [
    ("intake:\n  track_rule: score\nvalidate:\n  agents: full\n",
     ["INTAKE_RULE=score", "VALIDATE_AGENTS=full"]),
    ("intake:\n  track_rule: score\n",
     ["INTAKE_RULE=score", "VALIDATE_AGENTS=slim"]),
    ("validate:\n  agents: full\n",
     ["INTAKE_RULE=risk", "VALIDATE_AGENTS=full"]),
], ids=["beide", "nur-intake", "nur-validate"])
def test_process_mode_score_und_full(tmp_path, config_text, expected):
    """AC-6: `score`/`full` schalten um, jeder Schlüssel einzeln."""
    proj = _project(tmp_path, config_text)
    res = _process_mode(proj)
    assert res.returncode == 0, res.stderr
    assert _lines(res) == expected, res.stdout + res.stderr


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


def test_process_mode_kaputte_werte_ergeben_standard(tmp_path, monkeypatch, capsys):
    """AC-7: kaputte Werte, Nicht-dict-Abschnitte, unlesbare Config, Fehler in
    trusted_config() → risk/slim, Exit 0, kein Wurf."""
    failures = []

    # 1) CLI: kaputte Werte je Schlüssel
    configs = []
    for bad, badf in zip(BAD_VALUES, BAD_FULL):
        configs.append(f"intake:\n  track_rule: {bad}\nvalidate:\n  agents: {badf}\n")
    # 2) Abschnitte, die kein dict sind
    configs += ["intake: score\nvalidate: full\n",
                "intake: [score]\nvalidate: [full]\n",
                "intake: 5\nvalidate: true\n"]
    # 3) unlesbare Config
    configs += ["intake: {track_rule: score\n  :: kaputt ][\n"]
    for i, cfg in enumerate(configs):
        proj = _project(tmp_path / f"c{i}", cfg)
        res = _process_mode(proj)
        if res.returncode != 0 or _lines(res) != DEFAULT:
            failures.append((cfg, res.returncode, res.stdout.strip(), res.stderr.strip()[-200:]))

    # 4) In-Process: trusted_config() liefert None bzw. wirft
    wf = _load_workflow(tmp_path, monkeypatch)
    for fn_name in ("intake_track_rule", "validate_agents_mode", "cmd_process_mode"):
        assert hasattr(wf, fn_name), f"workflow.{fn_name} fehlt"

    def boom():
        raise RuntimeError("config kaputt")

    for name, repl in (("None", lambda: None), ("wirft", boom),
                       ("liste", lambda: ["intake"])):
        monkeypatch.setattr(wf, "trusted_config", repl)
        try:
            got = (wf.intake_track_rule(), wf.validate_agents_mode())
        except Exception as exc:  # noqa: BLE001
            failures.append((name, "wirft", repr(exc)))
            continue
        if got != ("risk", "slim"):
            failures.append((name, got))
        capsys.readouterr()
        try:
            wf.cmd_process_mode([])
        except BaseException as exc:  # noqa: BLE001 — auch SystemExit ist ein Fehler
            failures.append((name, "cmd wirft", repr(exc)))
            continue
        out = [l for l in capsys.readouterr().out.splitlines() if l.strip()]
        if out != DEFAULT:
            failures.append((name, "cmd", out))

    # Gegenprobe: der exakte String wirkt (kein Dauer-Standard)
    monkeypatch.setattr(wf, "trusted_config",
                        lambda: {"intake": {"track_rule": "score"},
                                 "validate": {"agents": "full"}})
    assert (wf.intake_track_rule(), wf.validate_agents_mode()) == ("score", "full")
    assert not failures, failures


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
        (cfg_.get("autonomy") or {}).pop("handoff_ort", None)  # #770 auf origin/main
        (cfg_.get("autonomy") or {}).pop("session_model", None)  # #782: gewollt
        if not cfg_.get("autonomy"):
            cfg_["autonomy"] = None
    assert now == old, "config.yaml weicht von origin/main ab"
