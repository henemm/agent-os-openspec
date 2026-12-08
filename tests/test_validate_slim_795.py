"""Issue #795: /60-validate ohne Doppelarbeit zum Adversary.

Spec: docs/specs/fast/validate-doppelarbeit.md (AC-1 bis AC-5).

Teil 1 (AC-1): `workflow.py qa-stamp` als echter Prozess gegen Wegwerf-Repos (Sandbox und
Stempel ueber echte `qa_gate.py --run`-Laeufe aus test_qa_run_require_404).
Teil 2/3 (AC-2 bis AC-5): Text-Tests auf Befehl, Hintergrund-Doku, Skill-Generat, CHANGELOG
und Version.
"""

import re
import subprocess
import sys
from pathlib import Path

from test_qa_run_require_404 import (  # noqa: E402  (tests/ liegt auf sys.path)
    MOD_B, RED_CMD, STAMP, _configure, _project, _qa_run, _run, _stamped, _state, _write,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
COMMAND = REPO_ROOT / "core" / "commands" / "60-validate.md"
BACKGROUND = REPO_ROOT / "docs" / "befehle" / "60-validate.md"
SKILL = REPO_ROOT / "skills" / "60-validate" / "SKILL.md"


def _qa_stamp(root: Path) -> "tuple[int, list]":
    r = _run("workflow.py", ["qa-stamp"], root)
    return r.returncode, [ln for ln in r.stdout.splitlines() if ln.strip()]


# --- AC-1: workflow.py qa-stamp ---------------------------------------------

def test_qa_stamp_ok_with_require_run_on_and_off(tmp_path):
    """Gueltiger Stempel -> genau `QA_STAMP=ok`, auch wenn require_run aus ist."""
    for i, require_run in enumerate((True, False, None)):
        proj = _stamped(tmp_path, f"p{i}", require_run=require_run)
        code, lines = _qa_stamp(proj)
        assert code == 0
        assert lines == ["QA_STAMP=ok"], f"require_run={require_run}: {lines}"


def test_qa_stamp_stale_red_run(tmp_path):
    proj = _project(tmp_path, cmd=RED_CMD)
    _qa_run(proj, check=False)
    assert _state(proj)[STAMP]["exit_code"] != 0
    code, lines = _qa_stamp(proj)
    assert code == 0
    assert lines[0] == "QA_STAMP=stale", lines
    assert len(lines) == 2 and lines[1].startswith("REASON=") and "rot" in lines[1], lines


def test_qa_stamp_stale_code_changed(tmp_path):
    proj = _stamped(tmp_path, require_run=False)
    _write(proj, MOD_B, "# geaendert\nVALUE = 2\n")
    code, lines = _qa_stamp(proj)
    assert code == 0
    assert lines[0] == "QA_STAMP=stale", lines
    assert lines[1].startswith("REASON=") and "Code" in lines[1], lines


def test_qa_stamp_stale_command_changed(tmp_path):
    proj = _stamped(tmp_path)
    _configure(proj, cmd="echo '4 passed in 0.1s'", require_run=True)
    code, lines = _qa_stamp(proj)
    assert code == 0
    assert lines[0] == "QA_STAMP=stale" and lines[1].startswith("REASON="), lines


def test_qa_stamp_none_without_stamp(tmp_path):
    proj = _project(tmp_path)
    assert STAMP not in _state(proj)
    assert _qa_stamp(proj) == (0, ["QA_STAMP=none"])


def test_qa_stamp_none_without_test_command(tmp_path):
    proj = _stamped(tmp_path)
    _configure(proj, cmd=None, require_run=False)
    assert _qa_stamp(proj) == (0, ["QA_STAMP=none"])


def test_qa_stamp_none_without_workflow(tmp_path):
    proj = _stamped(tmp_path)
    (proj / ".claude" / "active_workflow").unlink()
    assert _qa_stamp(proj) == (0, ["QA_STAMP=none"])


def test_qa_stamp_changes_no_state(tmp_path):
    proj = _stamped(tmp_path)
    state_file = proj / ".claude" / "workflows" / "wf-404.json"
    before = state_file.read_bytes()
    _qa_stamp(proj)
    _write(proj, MOD_B, "# geaendert\nVALUE = 3\n")
    _qa_stamp(proj)
    assert state_file.read_bytes() == before


# --- AC-2 bis AC-4: Befehlstext, slim Step 1 ---------------------------------

def _step1() -> str:
    text = COMMAND.read_text(encoding="utf-8")
    m = re.search(r"^### Step 1\b.*?(?=^### Step 2\b)", text, re.S | re.M)
    assert m, "Step 1 nicht gefunden"
    return m.group(0)


def _slim_block() -> str:
    """#823: der slim-Pfad ab dem Aufruf `workflow.py process-mode` bis zur naechsten
    Ueberschrift; Anker ist der Befehl, nicht der Ueberschriften-Wortlaut."""
    text = COMMAND.read_text(encoding="utf-8")
    m = re.search(r"workflow\.py process-mode.*?(?=^#|\Z)", text, re.S | re.M)
    assert m, "`workflow.py process-mode` fehlt in 60-validate.md"
    return m.group(0)


def test_step1_starts_no_agent():
    """AC-2: slim Step 1 startet keinen Teilagenten mehr (#823: Prosa-Verbot gestrichen)."""
    assert "Agent(" not in _slim_block()


def test_step1_uses_qa_stamp_and_runs_only_if_not_ok():
    """AC-2: qa-stamp zuerst, --run haengt am Stempel, Testzahl aus der Stempel-Datei.

    #823: ohne Regex `nur|ungleich`; die Bedingung steckt in der Zeile mit beiden Token.
    """
    block = _slim_block()
    assert "workflow.py qa-stamp" in block
    assert "QA_STAMP=ok" in block
    assert any("qa_gate.py --run" in ln and "QA_STAMP" in ln for ln in block.splitlines()), block
    assert "test-run-output.txt" in block or "output_path" in block


def test_step1_scope_check_in_main_context():
    """AC-3: Scope-Check per `git diff --stat` im Hauptkontext (#823: nur das Token)."""
    assert "git diff --stat" in _slim_block()


def test_step1_ac_proof_via_adversary_dialog():
    """AC-4: AC-Erfuellung gilt als belegt durch adversary_dialog.py validate."""
    step1 = _step1()
    assert "adversary_dialog.py validate" in step1
    assert "AC" in step1


def test_full_path_unchanged():
    """VALIDATE_AGENTS=full verweist weiter auf die Hintergrund-Doku (#823: nur Token)."""
    block = _slim_block()
    assert "VALIDATE_AGENTS=full" in block
    assert "docs/befehle/60-validate.md" in block
    assert "VALIDATE_AGENTS=full" in BACKGROUND.read_text(encoding="utf-8")


# --- AC-5: Doku, Skill-Generat, CHANGELOG, Version ---------------------------

def test_background_doc_names_qa_stamp():
    assert "qa-stamp" in BACKGROUND.read_text(encoding="utf-8")


def test_skill_matches_generator():
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
                       capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "qa-stamp" in SKILL.read_text(encoding="utf-8")


def test_changelog_names_795():
    # #817: die Minor-Untergrenze (test_version_is_minor_bump) entfaellt;
    # Versionen prueft zentral tests/test_readme_version_195.py.
    assert_changelog_mentions(795)
