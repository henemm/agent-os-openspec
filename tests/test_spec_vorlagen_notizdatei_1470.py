"""#1470: Spec-Vorlagen verlangen Notizdatei, nie CHANGELOG/Version."""
import re
from pathlib import Path

T = Path(__file__).resolve().parent.parent / "templates"
VERBOTEN = re.compile(r"(CHANGELOG\.md\s+(aktualisier|pflegen|ergänz|ändern)|Version\s+(erhöh|pflegen|bump)|Patch-Version)", re.I)


def test_hauptvorlage_nennt_notizdatei():
    assert "changes/<Issue>-<kurzname>.md" in (T / "spec_template.md").read_text()


def test_dashboardvorlage_nennt_notizdatei():
    assert "changes/<Issue>-<kurzname>.md" in (T / "spec_template_dashboard.md").read_text()


def test_keine_vorlage_verlangt_changelog_oder_version():
    for f in T.glob("spec_template*.md"):
        assert not VERBOTEN.search(f.read_text()), f.name
