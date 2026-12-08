"""Selbsttest des gemeinsamen CHANGELOG-Helfers tests/_changelog.py (Issue #817).

Der Helfer ersetzt in den Kategorie-A-Tests die Pruefung fester
Versionsabschnitte, des `[Unreleased]`-Ankers, eines `### Added`-Unterabschnitts
und des Zeilenanfangs `- **#NNN`: geprueft wird nur noch, dass `#NNN` irgendwo
im CHANGELOG steht, optional mit tragenden Stichwoertern im selben Eintrag
(Absatz oder Listenpunkt).

Pfade sind fuer die Robustheits- und Versionsprobe ueberschreibbar:
`OPENSPEC_TEST_CHANGELOG` (CHANGELOG-Kopie), `OPENSPEC_TEST_PLUGIN_JSON`
(plugin.json-Kopie).
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _changelog  # noqa: E402  (existiert erst nach /50-implement -> RED)


FIXTURE = """\
# Changelog

## [9.9.9] - 2026-12-08

### Fixed

- **Erster Eintrag (#12)**: Worktree   Schutz
  greift jetzt auch ueber
  Zeilen hinweg.
- Zweiter Eintrag #123 mit qa_gate.

Absatz ohne Liste nennt #77 und den Migrationshinweis.

Anderer Absatz nennt base_commit.

- Spaeterer Verweis auf #77 mit required-files.
"""

FIXTURE_OHNE_ANKER = """\
Kein Titel, keine Versionsueberschrift, kein Unreleased.

Hier steht #501 mitten im Satz.
"""


@pytest.fixture
def changelog_file(tmp_path, monkeypatch):
    def _write(text: str) -> Path:
        path = tmp_path / "CHANGELOG.md"
        path.write_text(text, encoding="utf-8")
        monkeypatch.setenv("OPENSPEC_TEST_CHANGELOG", str(path))
        return path
    return _write


# --- changelog_text ----------------------------------------------------------

def test_changelog_text_reads_repo_changelog_by_default(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_CHANGELOG", raising=False)
    assert _changelog.changelog_text() == (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_changelog_text_reads_override_file(changelog_file):
    changelog_file(FIXTURE)
    assert _changelog.changelog_text() == FIXTURE


# --- assert_changelog_mentions: Nummer ----------------------------------------

@pytest.mark.parametrize("issue", [12, 123, 77])
def test_finds_issue_number_anywhere(changelog_file, issue):
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(issue)


def test_finds_issue_without_any_anchor_or_version_heading(changelog_file):
    changelog_file(FIXTURE_OHNE_ANKER)
    _changelog.assert_changelog_mentions(501)


def test_missing_issue_number_fails(changelog_file):
    changelog_file(FIXTURE)
    with pytest.raises(AssertionError):
        _changelog.assert_changelog_mentions(999)


def test_shorter_number_not_satisfied_by_longer_one(changelog_file):
    changelog_file("# Changelog\n\n- Nur #123 und #1200 stehen hier.\n")
    with pytest.raises(AssertionError):
        _changelog.assert_changelog_mentions(12)


def test_assertion_message_names_issue(changelog_file):
    changelog_file(FIXTURE)
    with pytest.raises(AssertionError) as info:
        _changelog.assert_changelog_mentions(999)
    assert "#999" in str(info.value)


# --- assert_changelog_mentions: Stichwoerter ----------------------------------

def test_token_in_same_list_item_case_insensitive(changelog_file):
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(12, "WORKTREE schutz")


def test_token_whitespace_and_linebreak_insensitive(changelog_file):
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(12, "ueber Zeilen hinweg")


def test_multiple_tokens_in_same_entry(changelog_file):
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(12, "worktree", "greift jetzt")


def test_token_in_same_paragraph(changelog_file):
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(77, "migrationshinweis")


def test_token_in_any_entry_naming_the_issue(changelog_file):
    """#77 steht in zwei Eintraegen; das Stichwort darf in jedem davon stehen."""
    changelog_file(FIXTURE)
    _changelog.assert_changelog_mentions(77, "required-files")


def test_token_in_other_list_item_fails(changelog_file):
    changelog_file(FIXTURE)
    with pytest.raises(AssertionError):
        _changelog.assert_changelog_mentions(12, "qa_gate")


def test_token_in_other_paragraph_fails(changelog_file):
    changelog_file(FIXTURE)
    with pytest.raises(AssertionError):
        _changelog.assert_changelog_mentions(77, "base_commit")


def test_missing_token_fails(changelog_file):
    changelog_file(FIXTURE)
    with pytest.raises(AssertionError):
        _changelog.assert_changelog_mentions(123, "gibt es nirgends")


# --- plugin_version ------------------------------------------------------------

def test_plugin_version_reads_repo_plugin_json_by_default(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_PLUGIN_JSON", raising=False)
    expected = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    assert _changelog.plugin_version() == expected


def test_plugin_version_reads_override_file(tmp_path, monkeypatch):
    copy = tmp_path / "plugin.json"
    copy.write_text(json.dumps({"name": "x", "version": "5.0.0"}), encoding="utf-8")
    monkeypatch.setenv("OPENSPEC_TEST_PLUGIN_JSON", str(copy))
    assert _changelog.plugin_version() == "5.0.0"
