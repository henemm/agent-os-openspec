"""Issue #800: Mini-Spec-Vorlage muss das Format erfüllen, das das Edit-Gate verlangt."""

import re
import sys
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

INTAKE = REPO_ROOT / "docs" / "befehle" / "00-intake.md"
WRITE_SPEC = REPO_ROOT / "core" / "commands" / "30-write-spec.md"

FILLER = "ein ausreichend langer Beispieltext für den Test"


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading):]
    m = re.search(r"^## ", rest, re.MULTILINE)
    return rest[: m.start()] if m else rest


def _template() -> str:
    # Codeblock steht im Abschnitt; Unterüberschriften im Block beginnen mit "## ",
    # daher den Block aus dem Volltext ab der Abschnittsüberschrift schneiden.
    text = INTAKE.read_text(encoding="utf-8")
    after = text[text.index("## Mini-Spec (Fast Track)"):]
    m = re.search(r"```markdown\n(.*?)\n```", after, re.DOTALL)
    assert m, "Kein ```markdown-Codeblock im Mini-Spec-Abschnitt"
    return m.group(1)


def _filled_template() -> str:
    return re.sub(r"\[[^\]]*\]", FILLER, _template())


def test_ac1_template_passes_extract_ac_entries():
    from hook_utils import extract_ac_entries

    entries = extract_ac_entries(_filled_template())
    assert len(entries) >= 1


def test_ac1_template_passes_edit_gate(tmp_path):
    import edit_gate

    spec_path = tmp_path / "docs" / "specs" / "fast" / "vorlage.md"
    spec_path.parent.mkdir(parents=True)
    spec_path.write_text(_filled_template(), encoding="utf-8")
    wf = {
        "name": "vorlage-800",
        "spec_file": "docs/specs/fast/vorlage.md",
        "current_phase": "phase6_implement",
    }
    orig_root = edit_gate._root
    edit_gate._root = tmp_path
    try:
        with patch("config_loader.load_config",
                   return_value={"spec_validation": {"ac_format_required_since": "2000-01-01"}}):
            result = edit_gate._check_acceptance_criteria(wf)
    finally:
        edit_gate._root = orig_root
    assert result is None, result


def test_ac2_template_names_ac_format_and_gate_hint():
    tpl = _template()
    assert "## Acceptance Criteria" in tpl
    assert "- **AC-1:**" in tpl
    # Hinweis (außerhalb oder innerhalb des Codeblocks) im Abschnitt selbst
    text = INTAKE.read_text(encoding="utf-8")
    after = text[text.index("## Mini-Spec (Fast Track)"):]
    block_end = after.index("```", after.index("```markdown") + 3) + 3
    hint_area = after[block_end:]
    hint_area = hint_area[: re.search(r"^## ", hint_area, re.MULTILINE).start()]
    assert "Edit-Gate" in hint_area
    assert "30 Zeichen" in hint_area


def test_ac3_write_spec_fast_track_names_ac_heading():
    fast = _section(WRITE_SPEC.read_text(encoding="utf-8"), "## Fast Track")
    assert "## Acceptance Criteria" in fast
    assert "**AC-N:**" in fast
