"""Die Versionsangabe im README darf nicht driften (Issue #195).

Befund am 2026-09-21: `README.md` Zeile 5 nannte `3.9.0`, waehrend
`.claude-plugin/plugin.json` und `CHANGELOG.md` bei `3.27.2` standen. Achtzehn
Minor-Versionen Abstand, ueber Monate unbemerkt.

Ursache ist keine Nachlaessigkeit, sondern eine Luecke im Waechter:
`scripts/release_check.py` gleicht `plugin.json` gegen `CHANGELOG.md` ab und
laesst das README aus. Was nichts prueft, driftet — und das README ist
ausgerechnet die Datei, die ein Fremder zuerst liest.

Geprueft wird beides: die reine Extraktion (damit die Regex nicht an einer
harmlosen Umformulierung der Zeile zerbricht) und der Waechter als Ganzes
(damit die Pruefung in `main()` auch wirklich laeuft, statt nur zu
existieren).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import release_check  # noqa: E402


class TestReadmeVersionExtraction:
    def test_reads_version_from_marker_line(self):
        text = (
            "# Agent OS + OpenSpec Framework\n"
            "\n"
            "Beschreibung.\n"
            "\n"
            "**Version**: 3.27.2 · [Changelog](CHANGELOG.md)\n"
        )
        assert release_check.readme_version(text) == "3.27.2"

    def test_returns_none_without_marker(self):
        assert release_check.readme_version("# Titel\n\nkeine Versionszeile\n") is None

    def test_ignores_other_version_mentions(self):
        """Nur die Marker-Zeile zaehlt — sonst gewinnt die erstbeste Zahl aus
        einem Beispielblock und der Waechter meldet Unsinn."""
        text = (
            "# Titel\n"
            "\n"
            "Beispiel: `pip install foo==1.2.3`\n"
            "\n"
            "**Version**: 3.27.2 · [Changelog](CHANGELOG.md)\n"
        )
        assert release_check.readme_version(text) == "3.27.2"


class TestReadmeVersionCheck:
    def test_matching_version_passes(self):
        ok, _ = release_check.check_readme_version("3.27.2", "**Version**: 3.27.2\n")
        assert ok

    def test_mismatch_fails_and_names_both_numbers(self):
        ok, detail = release_check.check_readme_version("3.27.2", "**Version**: 3.9.0\n")
        assert not ok
        assert "3.9.0" in detail, "die gefundene Zahl muss in der Meldung stehen"
        assert "3.27.2" in detail, "die erwartete Zahl muss in der Meldung stehen"

    def test_missing_version_line_fails(self):
        ok, detail = release_check.check_readme_version("3.27.2", "# ohne Versionszeile\n")
        assert not ok
        assert detail.strip(), "ein Fehlschlag ohne Begruendung ist wertlos"


class TestRepositoryState:
    # Wortlaut bewusst festgeschrieben (#817): **Version**:-Zeile ist die zentrale Konsistenzpruefung, von release_check gelesen
    def test_readme_matches_plugin_manifest(self):
        """Der eigentliche Befund aus #195."""
        manifest = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
        found = release_check.readme_version((REPO_ROOT / "README.md").read_text())
        assert found == manifest["version"], (
            f"README nennt {found!r}, ausgeliefert wird {manifest['version']!r}"
        )

    # Wortlaut bewusst festgeschrieben (#817): **Version**:-Zeile ist die zentrale Konsistenzpruefung, von release_check gelesen
    def test_claude_md_matches_plugin_manifest(self):
        """AC-10 (fix-147-validierung-abstufen): CLAUDE.md Z. 5 deckt bisher kein
        Test ab — anders als README.md gibt es dafuer keinen `release_check.py`-
        Waechter, dabei ist es die erste Zeile jeder Sitzung. Wiederverwendet
        dieselbe `readme_version`-Extraktion, weil CLAUDE.md dieselbe
        `**Version**: X.Y.Z`-Marker-Zeile traegt wie README.md.

        Stand vor dieser Spec (2026-09-27): beide bei 3.32.0, dieser Test ist
        deshalb schon jetzt gruen und bleibt es nur, wenn ein kuenftiger
        Versionsbump CLAUDE.md mitzieht (AC-10 verlangt 3.33.0 ueberall)."""
        manifest = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
        found = release_check.readme_version((REPO_ROOT / "CLAUDE.md").read_text())
        assert found == manifest["version"], (
            f"CLAUDE.md nennt {found!r}, ausgeliefert wird {manifest['version']!r}"
        )

    def test_release_check_actually_runs_the_readme_check(self):
        """Eine Pruefung, die `main()` nicht aufruft, schuetzt nichts.

        Der Lauf scheitert hier an Branch/Arbeitsbaum — das ist egal. Geprueft
        wird nur, dass die README-Zeile in der Pruefliste steht.

        Gebunden an die *Zeilenform* der Pruefliste ("  OK    README  ..."),
        nicht an das blosse Vorkommen des Wortes: `README.md` taucht als
        geaenderte Datei ohnehin in der Arbeitsbaum-Zeile auf. Ein
        `"README" in stdout` war darum immer wahr — auch mit ausgebauter
        Pruefung. Belegt durch Gegenprobe: erst diese Fassung wird rot, wenn
        die Zeile aus `checks` entfernt wird.
        """
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "release_check.py"), "--no-tests"],
            cwd=str(REPO_ROOT), capture_output=True, text=True,
        )
        row = re.compile(r"^\s*(OK|FAIL)\s+README\s", re.MULTILINE)
        assert row.search(result.stdout), (
            "release_check fuehrt keine README-Pruefung aus:\n" + result.stdout
        )


class TestClaudeMdVersion279:
    """#279 Befund 2: der Versions-Header der CLAUDE.md driftete unbemerkt."""

    def test_match(self):
        ok, _ = release_check.check_claude_md_version("3.36.1", "**Version**: 3.36.1\n")
        assert ok

    def test_drift_blocks(self):
        ok, detail = release_check.check_claude_md_version("3.37.0", "**Version**: 3.36.1\n")
        assert not ok and "3.36.1" in detail

    def test_repo_claude_md_matches_plugin_json(self):
        version = release_check.plugin_manifest()["version"]
        ok, detail = release_check.check_claude_md_version(
            version, release_check.CLAUDE_MD.read_text())
        assert ok, detail


class TestChangelogTopMatchesPlugin817:
    """#817 AC-3: zentrale Pruefung oberster CHANGELOG-Abschnitt == plugin.json.

    Ersetzt die in Einzeltests kopierten Versions-Untergrenzen und Abschnitts-
    pruefungen (`## [4.x.y]` in CHANGELOG). Uebersprungen, solange der oberste
    Eintrag ein gefuellter `[Unreleased]`-Block ist (Arbeitsstand vor dem
    Release-Schnitt; dann liefert latest_changelog_version None)."""

    def test_top_changelog_version_equals_plugin_version(self):
        import pytest

        manifest = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
        top = release_check.latest_changelog_version(
            (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        if top is None or top.lower() == "unreleased":
            pytest.skip("oberster CHANGELOG-Eintrag ist ein offener [Unreleased]-Block")
        assert top == manifest["version"], (
            f"oberster CHANGELOG-Abschnitt {top!r}, plugin.json {manifest['version']!r}"
        )
