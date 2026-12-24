"""#842: Agent-Dateien des Moduls home-assistant brauchen gültiges Frontmatter.

Claude Code lädt Agenten nur mit YAML-Frontmatter (name, description, tools).
setup.py kopiert die Dateien nach .claude/agents/ des Projekts.
"""
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
AGENTS = REPO / "modules" / "home-assistant" / "agents"
NAMES = ["automation-tester", "ha-validator", "implementation-validator", "lovelace-validator"]


def _frontmatter(path: Path) -> dict:
    text = path.read_text()
    assert text.startswith("---\n"), f"{path.name}: kein Frontmatter"
    return yaml.safe_load(text.split("---\n", 2)[1])


def test_frontmatter_gueltig():
    for n in NAMES:
        fm = _frontmatter(AGENTS / f"{n}.md")
        assert fm["name"] == n
        assert isinstance(fm["description"], str) and fm["description"].strip()
        assert isinstance(fm["tools"], list) and "Read" in fm["tools"]


def test_validator_ohne_claude_md_mit_projektregeln():
    p = AGENTS / "implementation-validator.md"
    assert _frontmatter(p)["omitClaudeMd"] is True
    assert "## Projektregeln" in p.read_text()


def test_setup_kopiert_ladbare_agenten():
    sys.path.insert(0, str(REPO))
    import setup as repo_setup
    with tempfile.TemporaryDirectory() as d:
        proj = Path(d)
        (proj / ".claude" / "agents").mkdir(parents=True)
        assert repo_setup.install_module(proj, "home-assistant") is not False
        for n in NAMES:
            fm = _frontmatter(proj / ".claude" / "agents" / f"{n}.md")
            assert fm["name"] == n and fm["description"]
