"""Repo-eigene Alias-Dateien und Doku-Formulierungen (Issue #147, Haelfte 1).

Zwei Luecken, die vor dieser Spec ungeprueft blieben:

(a) `tests/test_setup_alias_sync_150.py::test_generated_aliases_match_alias_sync_exactly`
    (Z. 51-64) vergleicht `setup.generate_command_aliases()` nur gegen FRISCH
    ERZEUGTE Dateien in `tmp_path` — nie gegen die tatsaechlich in diesem
    Repository liegenden `.claude/commands/*.md`. `scripts/release_check.py`
    (`check_skills_sync`, Z. 190-203) prueft ebenfalls nur `skills/` gegen
    `core/commands/`, nie die Alias-Kopien. In genau dieser Luecke sind die
    Vollkopien fuer `50-implement`/`60-validate` unbemerkt verrottet: Beide
    tragen noch den Versions-Marker `3.30.0`, waehrend die zugehoerigen
    Skills laengst bei `3.32.0` stehen — gemessen am 2026-09-27 vor dieser
    Spec. `alias_sync.find_stale_aliases()` ist bereits fuer genau den Fall
    gebaut, dass ein Skill von gesperrt auf entsperrt wechselt (Docstring
    dort), wird aber nirgends gegen die echten Repo-Dateien aufgerufen.

(b) AC-9 (verbotene Doku-Formulierungen) ist erfuellt; die drei Verbots-Tests
    sind mit #826 gestrichen (Begruendung in
    docs/artifacts/wortlaut-tests-826/streichungen.md).

Zusaetzlich AC-1 (Frontmatter-Flag-Flip): thematisch naheliegend hier statt
in einer eigenen Datei, weil AC-1 dieselbe Zwei-Skills-Aufzaehlung wie (a)
betrifft und `find_stale_aliases()` in (a) erst dann sinnvoll leer werden
kann, wenn der Flag-Flip vollzogen ist.
"""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import alias_sync  # noqa: E402

SKILLS_DIR = REPO_ROOT / "skills"
COMMANDS_DIR = REPO_ROOT / ".claude" / "commands"

FLIPPED_SKILLS = ["50-implement", "60-validate"]


# --- AC-1: Flag-Flip in den beiden betroffenen Skills --------------------------

@pytest.mark.parametrize("name", FLIPPED_SKILLS)
def test_skill_allows_model_invocation_after_flip(name):
    skill_text = (SKILLS_DIR / name / "SKILL.md").read_text()
    assert "disable-model-invocation: false" in skill_text, (
        f"skills/{name}/SKILL.md sperrt weiterhin den Skill-Tool-Selbstaufruf "
        f"(disable-model-invocation fehlt oder ist noch 'true') — AC-1 verlangt "
        f"'false'."
    )
    assert "disable-model-invocation: true" not in skill_text, (
        f"skills/{name}/SKILL.md enthaelt noch 'disable-model-invocation: true' — "
        f"AC-1 verlangt, dass dieser Wert vollstaendig durch 'false' ersetzt wurde."
    )


# --- AC-7: repo-eigene Alias-Dateien entsprechen ihrem Soll --------------------

def test_no_stale_aliases_in_this_repository():
    """`find_stale_aliases` gegen die ECHTEN Dateien dieses Repos, nicht gegen
    `tmp_path`. Vor dieser Spec liefert der Aufruf gemessen (2026-09-27):
    ['50-implement', '60-validate', '70-deploy', '80-workflow',
    '81-add-artifact', '99-reset'] — alle sechs Vollkopien tragen den
    Versions-Marker 3.30.0, die zugehoerigen Skills 3.32.0.
    """
    stale = alias_sync.find_stale_aliases(SKILLS_DIR, COMMANDS_DIR, loaded_version=None)
    assert stale == [], (
        "Repo-eigene Alias-Dateien unter .claude/commands/ weichen vom Soll "
        f"(alias_sync.alias_content) ab: {stale}. Reparatur laut Spec-Reihenfolge: "
        "1) Flag-Flip + Chaining in core/commands/, 2) python3 scripts/sync_skills.py, "
        "3) Versionsbump, 4) python3 scripts/sync_skills.py erneut, "
        "5) python3 setup.py . --refresh-aliases."
    )

