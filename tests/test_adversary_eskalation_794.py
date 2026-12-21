"""Adversary-Rundenzähler überlebt Übergaben (Issue #794).

Spec: docs/specs/fast/fix-794-adversary-rundenzaehler.md (Abschnitt „Inline-Test“).

- `next_step()` nennt in phase6_implement/phase6b_adversary die Eskalation
  (`ESCALATION_STEP`), sobald `adversary_results` drei BROKEN hat und das letzte
  Ergebnis BROKEN ist (#1081: bei genau zwei die enge Nachprüfung
  `FIX_RECHECK_STEP`); sonst bleibt alles wie bisher.
- Endzustand ist „❗ Du“ mit Warum-Text, auch im Auto-Modus.
- Der Zustand aus `set-verdict … --source adversary` (CLI) wird erkannt.
- /50-implement schreibt BROKEN zuerst in den Zustand.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
WF = "fix-794-x"


def _load_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    if str(HOOKS_DIR) not in sys.path:
        monkeypatch.syspath_prepend(str(HOOKS_DIR))
    spec = importlib.util.spec_from_file_location("workflow_794", WORKFLOW_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def wf(tmp_path, monkeypatch):
    return _load_workflow(tmp_path, monkeypatch)


def _res(*verdicts):
    return [{"at": "2026-12-08T10:00:00", "verdict": v, "source": "adversary"}
            for v in verdicts]


def _state(phase="phase6_implement", wtype="feature-fast", results=None, **extra):
    data = {"name": WF, "workflow_type": wtype, "current_phase": phase,
            "red_test_done": True, "issue_number": "794",
            "spec_file": "docs/specs/fast/x.md"}
    if results is not None:
        data["adversary_results"] = results
    data.update(extra)
    return data


# --- next_step ---------------------------------------------------------------

@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary"])
@pytest.mark.parametrize("wtype", ["feature-fast", "feature"])
def test_drittes_broken_liefert_eskalation(wf, phase, wtype):
    data = _state(phase, wtype, _res("BROKEN: a", "BROKEN: b", "BROKEN: c"))
    assert wf.next_step(data) == wf.ESCALATION_STEP
    # #1081: beim zweiten BROKEN die enge Nachpruefung statt Eskalation
    data = _state(phase, wtype, _res("BROKEN: a", "BROKEN: b"))
    assert wf.next_step(data) == wf.FIX_RECHECK_STEP


def test_eskalation_klein_geschrieben_und_mit_leerzeichen(wf):
    data = _state(results=_res("  broken:x", "Broken", " BROKEN "))
    assert wf.next_step(data) == wf.ESCALATION_STEP


def test_eskalationsschritt_ist_freitext(wf):
    assert isinstance(wf.ESCALATION_STEP, str)
    assert not wf.ESCALATION_STEP.startswith("/")
    assert "drittem BROKEN" in wf.ESCALATION_STEP


@pytest.mark.parametrize("results", [
    None,
    [],
    _res("BROKEN"),
    _res("BROKEN", "BROKEN", "VERIFIED"),
    _res("BROKEN", "BROKEN", "AMBIGUOUS"),
    _res("VERIFIED", "BROKEN"),
    [{"verdict": "BROKEN"}, "BROKEN", None, {"verdict": 3}],
    [{"verdict": "BROKEN"}, {"at": "x"}],
    "BROKEN, BROKEN",
    {"verdict": "BROKEN"},
])
@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary"])
def test_ohne_zweites_broken_unveraendert(wf, results, phase):
    data = _state(phase, results=results)
    baseline = _state(phase)
    assert wf.next_step(data) == wf.next_step(baseline)
    assert wf.next_step(data) != wf.ESCALATION_STEP


def test_kaputte_eintraege_dazwischen_zaehlen_nicht(wf):
    # zwei gueltige BROKEN mit Muell dazwischen: zaehlt (nur dict+str-verdict)
    data = _state(results=[{"verdict": "BROKEN"}, "x", None, {"verdict": "BROKEN"},
                           {"at": "y"}, {"verdict": "BROKEN"}])
    assert wf.next_step(data) == wf.ESCALATION_STEP


@pytest.mark.parametrize("phase", ["phase7_validate", "phase8_complete", "phase5_tdd_red"])
def test_andere_phasen_unveraendert(wf, phase):
    data = _state(phase, results=_res("BROKEN", "BROKEN"))
    assert wf.next_step(data) == wf.next_step(_state(phase))


def test_phase7_nach_zwei_broken_bleibt_validate(wf):
    data = _state("phase7_validate", results=_res("BROKEN", "BROKEN"))
    assert wf.next_step(data) == "/60-validate"


def test_ein_broken_bleibt_implement(wf):
    assert wf.next_step(_state(results=_res("BROKEN"))) == "/50-implement"


def test_direkt_weg_ohne_broken_unveraendert(wf):
    data = _state(wtype="direct")
    assert wf.next_step(data) == wf.DIRECT_STEP


# --- Endzustand --------------------------------------------------------------

@pytest.mark.parametrize("kw", [
    {},
    {"auto_mode": True},
    {"self_driven": True},
    {"auto_mode": True, "self_driven": True},
])
def test_endzustand_eskalation_ist_du(wf, kw):
    data = _state(results=_res("BROKEN", "BROKEN", "BROKEN"))
    state = wf.end_state(data, **kw)
    assert state["kind"] == "you", state
    assert wf.NEXT_WHY[wf.ESCALATION_STEP] in state["line"], state
    assert "drittem BROKEN" in state["line"], state
    assert "#794" not in state["line"], state


def test_warum_text_vorhanden(wf):
    assert wf.NEXT_WHY[wf.ESCALATION_STEP] == (
        "die Prüfung ist dreimal gescheitert, du entscheidest, wie es weitergeht")


def test_fusszeilen_befehl_ohne_issue_nummer(wf):
    data = _state(results=_res("BROKEN", "BROKEN", "BROKEN"))
    assert wf.expected_footer_command(data) == wf.ESCALATION_STEP


# --- CLI Ende zu Ende --------------------------------------------------------

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "PYTHONPATH"}


def _base_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith(("GIT_", "HERDR_", "STUB_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(args, cwd):
    res = subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, text=True, env=_base_env())
    assert res.returncode == 0, f"git {args} failed: {res.stderr}"
    return res.stdout.strip()


def _repo(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    proj.mkdir()
    _git(["init", "-q"], proj)
    (proj / ".gitignore").write_text(".claude/\n_home/\n_bin/\n")
    (proj / "README.md").write_text("x\n")
    _git(["add", "-A"], proj)
    _git(["commit", "-q", "-m", "init"], proj)
    head = _git(["rev-parse", "HEAD"], proj)
    _git(["update-ref", "refs/remotes/origin/main", head], proj)
    _git(["symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], proj)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _cli_env(proj: Path) -> dict:
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    for tool, target in (("python3", sys.executable), ("git", shutil.which("git"))):
        link = bindir / tool
        if target and not link.exists():
            link.symlink_to(target)
    env["PATH"] = str(bindir)
    return env


def _cli(proj: Path, *args: str):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_cli_env(proj), cwd=str(proj), timeout=60)


def _write_state(proj: Path, data: dict) -> None:
    (proj / ".claude" / "workflows" / f"{WF}.json").write_text(json.dumps(data, indent=2))
    (proj / ".claude" / "active_workflow").write_text(WF)


def _out(r):
    return (r.stdout or "") + (r.stderr or "")


def test_cli_drei_broken_ueber_set_verdict_eskaliert(tmp_path):
    proj = _repo(tmp_path)
    _write_state(proj, {**_state(), "test_artifacts": [], "phase_transitions": [],
                        "phase_log": [], "adversary_verdict": None})

    r = _cli(proj, "endstate")
    assert r.returncode == 0, _out(r)
    assert "drittem BROKEN" not in r.stdout, r.stdout

    r = _cli(proj, "set-verdict", "BROKEN:x", "--source", "adversary")
    assert r.returncode == 0, _out(r)
    assert "Quelle adversary" in r.stdout, r.stdout
    r = _cli(proj, "endstate")
    assert "drittem BROKEN" not in r.stdout, r.stdout

    r = _cli(proj, "set-verdict", "BROKEN:y", "--source", "adversary")
    assert r.returncode == 0, _out(r)
    r = _cli(proj, "endstate")  # #1081: nach dem zweiten BROKEN enge Nachpruefung
    assert "ENDSTATE=waiting" in r.stdout and "drittem BROKEN" not in r.stdout, r.stdout

    r = _cli(proj, "set-verdict", "BROKEN:z", "--source", "adversary")
    assert r.returncode == 0, _out(r)

    saved = json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())
    assert [e["source"] for e in saved["adversary_results"]] == ["adversary"] * 3

    # neuer Prozess = "Neustart": Zustand allein traegt die Eskalation
    r = _cli(proj, "endstate")
    assert r.returncode == 0, _out(r)
    assert "ENDSTATE=you" in r.stdout, r.stdout
    footer = next(l for l in r.stdout.splitlines() if l.startswith("FOOTER="))
    assert "❗" in footer and "drittem BROKEN" in footer, footer


def test_cli_usage_nennt_adversary(tmp_path):
    proj = _repo(tmp_path)
    _write_state(proj, _state())
    r = _cli(proj, "set-verdict")
    assert r.returncode != 0
    assert "--source validate|adversary" in _out(r), _out(r)


# --- Befehlstext -------------------------------------------------------------

@pytest.mark.parametrize("path", [
    REPO_ROOT / "core" / "commands" / "50-implement.md",
    REPO_ROOT / "skills" / "50-implement" / "SKILL.md",
])
def test_befehl_schreibt_broken_vor_dem_fix(path):
    text = path.read_text(encoding="utf-8")
    assert "set-verdict BROKEN" in text
    assert "--source adversary" in text
    marker = text.index("**Bei BROKEN:**")
    tail = text[marker:]
    assert tail.index("set-verdict BROKEN") < tail.index("SendMessage")  # #808: Fortsetzung statt Neustart


def test_herdr_next_token_nicht_approved(tmp_path, monkeypatch):
    _load_workflow(tmp_path, monkeypatch)
    monkeypatch.delitem(sys.modules, "workflow", raising=False)
    spec = importlib.util.spec_from_file_location("herdr_bridge_794",
                                                  HOOKS_DIR / "herdr_bridge.py")
    hb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hb)
    rep = hb.build_report(_state(results=_res("BROKEN", "BROKEN", "BROKEN")))
    assert rep["tokens"]["next"] != "approved", rep
    assert rep["tokens"]["state"] == hb.STATE_TOKENS["you"], rep
    rep = hb.build_report(_state(results=_res("BROKEN", "BROKEN")))  # #1081
    assert rep["tokens"]["next"] == "auto", rep
    rep = hb.build_report(_state("phase3_spec", "feature"))
    assert rep["tokens"]["next"] == "approved", rep


# --- F001: ein Prueflauf wird nicht doppelt gezaehlt -------------------------

def _inproc(tmp_path, monkeypatch, **extra):
    """Workflow-Zustand in tmp_path, workflow.py und qa_gate.py im Prozess geladen."""
    proj = _repo(tmp_path)
    _write_state(proj, {**_state(**extra), "test_artifacts": [],
                        "phase_transitions": [], "phase_log": [],
                        "adversary_verdict": None})
    monkeypatch.chdir(proj)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF)
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    for mod in ("workflow", "hook_utils"):
        monkeypatch.delitem(sys.modules, mod, raising=False)
    spec = importlib.util.spec_from_file_location("workflow_794_f001", WORKFLOW_PY)
    wfm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wfm)
    spec = importlib.util.spec_from_file_location("qa_gate_794_f001",
                                                  HOOKS_DIR / "qa_gate.py")
    qa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qa)
    return proj, wfm, qa


def _saved(proj):
    return json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())


def test_f001_set_verdict_und_qa_gate_derselbe_lauf_zaehlt_einmal(tmp_path, monkeypatch):
    proj, wfm, qa = _inproc(tmp_path, monkeypatch, adversary_spawns=1)
    wfm.record_verdict("BROKEN:x", "adversary")
    qa._set_verdict("BROKEN:x", record=True)
    saved = _saved(proj)
    assert len(saved["adversary_results"]) == 1, saved["adversary_results"]
    assert saved["adversary_verdict"] == "BROKEN:x"
    assert wfm.next_step(saved) != wfm.FIX_RECHECK_STEP


def test_f001_zwei_laeufe_ueber_set_verdict_eskalieren(tmp_path, monkeypatch):
    proj, wfm, _qa = _inproc(tmp_path, monkeypatch, adversary_spawns=1)
    wfm.record_verdict("BROKEN:x", "adversary")
    wfm.cmd_record_spawn(["--adversary"])
    wfm.record_verdict("BROKEN:y", "adversary")
    saved = _saved(proj)
    assert len(saved["adversary_results"]) == 2
    assert wfm.next_step(saved) == wfm.FIX_RECHECK_STEP  # #1081: zwei gezaehlte BROKEN


def test_f001_neuer_spawn_dann_qa_gate_zaehlt(tmp_path, monkeypatch):
    proj, wfm, qa = _inproc(tmp_path, monkeypatch, adversary_spawns=1)
    wfm.record_verdict("BROKEN:x", "adversary")
    wfm.cmd_record_spawn(["--adversary"])
    qa._set_verdict("BROKEN:y", record=True)
    saved = _saved(proj)
    assert len(saved["adversary_results"]) == 2
    assert [e["spawn"] for e in saved["adversary_results"]] == [1, 2]
    assert wfm.next_step(saved) == wfm.FIX_RECHECK_STEP  # #1081: zwei gezaehlte BROKEN


def test_f001_altbestand_ohne_spawn_wird_nicht_dedupliziert(tmp_path, monkeypatch):
    proj, wfm, qa = _inproc(tmp_path, monkeypatch, results=_res("BROKEN:alt"))
    qa._set_verdict("BROKEN:neu", record=True)
    saved = _saved(proj)
    assert len(saved["adversary_results"]) == 2
    assert wfm.next_step(saved) == wfm.FIX_RECHECK_STEP  # #1081: zwei gezaehlte BROKEN


def test_f001_gleiche_quelle_zweimal_zaehlt_doppelt(tmp_path, monkeypatch):
    proj, wfm, _qa = _inproc(tmp_path, monkeypatch, adversary_spawns=1)
    wfm.record_verdict("BROKEN:x", "adversary")
    wfm.record_verdict("BROKEN:x", "adversary")
    assert len(_saved(proj)["adversary_results"]) == 2
