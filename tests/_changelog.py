"""Gemeinsamer CHANGELOG-/Versions-Helfer fuer Tests (Issue #817).

Tests pruefen nur noch, dass ihr Issue `#NNN` irgendwo im CHANGELOG steht,
optional mit tragenden Stichwoertern im selben Eintrag (Absatz oder
Listenpunkt). Kein Versionsabschnitt, kein `[Unreleased]`-Anker, kein
Unterabschnitt, kein fester Zeilenanfang: ein Release-Schnitt oder ein
spaeterer Verweis auf dasselbe Issue bricht damit keinen Test.

Pfade sind fuer die Robustheitsprobe (tests/test_wortlaut_proben_817.py)
ueberschreibbar: `OPENSPEC_TEST_CHANGELOG`, `OPENSPEC_TEST_PLUGIN_JSON`.
"""

import json
import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _changelog_path() -> Path:
    override = os.environ.get("OPENSPEC_TEST_CHANGELOG")
    return Path(override) if override else REPO_ROOT / "CHANGELOG.md"


def _plugin_json_path() -> Path:
    override = os.environ.get("OPENSPEC_TEST_PLUGIN_JSON")
    return Path(override) if override else REPO_ROOT / ".claude-plugin" / "plugin.json"


def changelog_text() -> str:
    return _changelog_path().read_text(encoding="utf-8")


def notes_text() -> str:
    """Noch nicht veroeffentlichte Notizdateien `changes/*.md` neben dem CHANGELOG
    (#1326): bis zur Veroeffentlichung steht der Eintrag nur in der Notiz."""
    folder = _changelog_path().parent / "changes"
    if not folder.is_dir():
        return ""
    return "".join("\n\n" + note.read_text(encoding="utf-8")
                   for note in sorted(folder.glob("*.md")) if note.name != "README.md")


def plugin_version() -> str:
    return json.loads(_plugin_json_path().read_text(encoding="utf-8"))["version"]


_ITEM_START = re.compile(r"^\s*(?:[-*+]|\d+\.)\s|^#")


def _entries(text: str) -> list:
    """Absaetze und Listenpunkte (samt eingerueckter Folgezeilen)."""
    entries, current = [], []
    for line in text.splitlines():
        if not line.strip():
            if current:
                entries.append("\n".join(current))
            current = []
            continue
        if current and _ITEM_START.match(line) and not line.startswith("  "):
            entries.append("\n".join(current))
            current = []
        current.append(line)
    if current:
        entries.append("\n".join(current))
    return entries


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def assert_changelog_mentions(issue, *tokens) -> None:
    """`#<issue>` steht im CHANGELOG oder einer Notizdatei (#1326); jedes Token in
    einem Eintrag, der es nennt."""
    marker = re.compile(rf"#{int(issue)}(?!\d)")
    hits = [e for e in _entries(changelog_text() + notes_text()) if marker.search(e)]
    assert hits, f"CHANGELOG nennt #{issue} nicht"
    wanted = [_norm(t) for t in tokens]
    for entry in hits:
        body = _norm(entry)
        if all(t in body for t in wanted):
            return
    raise AssertionError(
        f"kein CHANGELOG-Eintrag zu #{issue} enthaelt alle Stichwoerter {list(tokens)}")
