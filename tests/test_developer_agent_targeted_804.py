"""TDD RED — Issue #804: Entwickler-Agent ohne volle Testsuite.

Spec: docs/specs/fast/implement-tokens-804.md

Doku-Tests (heute rot):
- core/agents/developer-agent.md nennt `green-targeted.txt` und verbietet die volle
  Suite: jede Zeile mit `qa_gate.py --run` bzw. `pytest tests/` traegt ein Verbotswort
  (nie/nicht/kein/niemals/verboten/never); kein Codeblock ruft `qa_gate.py --run` auf.
- core/commands/50-implement.md Step 4 registriert `green-targeted.txt`; Step 8d enthaelt
  weiter `qa_gate.py --run` (Regressionswaechter, heute gruen).

Funktionstests (dokumentieren Verhalten): eine gezielte pytest-Ausgabe ohne `-q` besteht
`qa_gate.validate_test_output(..., trusted=False)` (Pruefung von `workflow.py auto-green`);
eine reine `-q`-Ausgabe weniger Tests ist zu klein (< 100 Byte) und reicht NICHT.
"""

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
DEV_AGENT = REPO_ROOT / "core" / "agents" / "developer-agent.md"
IMPLEMENT_CMD = REPO_ROOT / "core" / "commands" / "50-implement.md"

sys.path.insert(0, str(HOOKS_DIR))

BAN_WORDS = re.compile(r"\b(nie|niemals|nicht|kein|keine|keinen|verboten|never|not)\b",
                       re.IGNORECASE)


def _section(text: str, start_pattern: str, end_pattern: str) -> str:
    m = re.search(start_pattern, text, re.MULTILINE)
    assert m, f"Abschnitt {start_pattern!r} fehlt"
    rest = text[m.end():]
    e = re.search(end_pattern, rest, re.MULTILINE)
    return rest[: e.start()] if e else rest


def _code_blocks(text: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)```", text, re.DOTALL)


# ---------------------------------------------------------------- Doku: developer-agent.md

def test_developer_agent_names_green_targeted_artifact():
    text = DEV_AGENT.read_text()
    assert "green-targeted.txt" in text


def test_developer_agent_does_not_run_qa_gate_in_code_block():
    text = DEV_AGENT.read_text()
    for block in _code_blocks(text):
        assert "qa_gate.py --run" not in block, (
            "developer-agent.md darf `qa_gate.py --run` nicht als auszufuehrenden Befehl zeigen")


def test_developer_agent_forbids_qa_gate_run():
    text = DEV_AGENT.read_text()
    lines = [ln for ln in text.splitlines() if "qa_gate.py --run" in ln]
    assert lines, "developer-agent.md muss `qa_gate.py --run` ausdruecklich ausschliessen"
    for ln in lines:
        assert BAN_WORDS.search(ln), f"Zeile ohne Verbot: {ln!r}"


def test_developer_agent_forbids_full_pytest():
    text = DEV_AGENT.read_text()
    lines = [ln for ln in text.splitlines() if "pytest tests/" in ln]
    assert lines, "developer-agent.md muss `pytest tests/` (volle Suite) ausdruecklich ausschliessen"
    for ln in lines:
        assert BAN_WORDS.search(ln), f"Zeile ohne Verbot: {ln!r}"


def test_developer_agent_explains_cache_reason():
    text = DEV_AGENT.read_text()
    assert re.search(r"cache", text, re.IGNORECASE), "Begruendung (Cache-Ablauf) fehlt"


# ---------------------------------------------------------------- Doku: 50-implement.md

def test_implement_step4_registers_green_targeted():
    step4 = _section(IMPLEMENT_CMD.read_text(), r"^### Step 4\b", r"^###? ")
    assert "green-targeted.txt" in step4
    assert "add-artifact" in step4


def test_implement_step8d_keeps_qa_gate_run():
    text = IMPLEMENT_CMD.read_text()
    m = re.search(r"^#### 8d\..*$", text, re.MULTILINE)
    assert m, "Step 8d fehlt"
    step8d = m.group(0) + _section(text, r"^#### 8d\..*$", r"^(#{2,4} |\*\*Verdict)")
    assert "qa_gate.py --run" in step8d


# ---------------------------------------------------------------- Funktion: auto-green-Pruefung

TARGETED_OUTPUT = """\
============================= test session starts ==============================
platform darwin -- Python 3.12.4, pytest-8.3.2, pluggy-1.5.0
rootdir: /work/repo
collected 5 items

tests/test_developer_agent_targeted_804.py .....                         [100%]

============================== 5 passed in 1.23s ===============================
"""

QUIET_OUTPUT = """\
.....                                                                    [100%]
5 passed in 1.23s
"""


def test_targeted_pytest_output_passes_auto_green_validation(tmp_path):
    import qa_gate
    f = tmp_path / "green-targeted.txt"
    f.write_text(TARGETED_OUTPUT)
    valid, msg = qa_gate.validate_test_output(str(f), trusted=False)
    assert valid, msg


def test_quiet_pytest_output_is_not_enough(tmp_path):
    """Dokumentiert: `pytest -q` mit wenigen Tests ist < 100 Byte und faellt durch."""
    import qa_gate
    f = tmp_path / "green-targeted.txt"
    f.write_text("5 passed in 1.23s\n")
    valid, _ = qa_gate.validate_test_output(str(f), trusted=False)
    assert not valid
    f.write_text(QUIET_OUTPUT)
    valid, msg = qa_gate.validate_test_output(str(f), trusted=False)
    assert not valid, msg


# ---------------------------------------------------------------- Befund F001/F002 (Adversary)

def _step3_bash_blocks() -> list[str]:
    step3 = _section(DEV_AGENT.read_text(), r"^### 3\.", r"^### ")
    blocks = re.findall(r"```bash\n(.*?)```", step3, re.DOTALL)
    assert blocks, "Step 3 braucht einen Bash-Codeblock fuer den gezielten Lauf"
    return blocks


def test_step3_block_has_no_full_suite_or_quiet_or_placeholder():
    """F001: Vorlage erbt nicht qa_gate.test_command (volle Suite, -q)."""
    for block in _step3_bash_blocks():
        tokens = block.split()
        assert "[test_command]" not in block, block
        assert "tests/" not in tokens and "tests" not in tokens, block
        assert "-q" not in tokens and "--no-header" not in tokens, block
        assert "green-targeted.txt" in block, block


def test_step3_reads_only_tail_into_context():
    """F002: aus green-targeted.txt nur die letzten Zeilen in den Kontext (#793)."""
    step3 = _section(DEV_AGENT.read_text(), r"^### 3\.", r"^### ")
    assert re.search(r"tail -n \d+", step3), "Step 3 nennt kein `tail -n N`"
