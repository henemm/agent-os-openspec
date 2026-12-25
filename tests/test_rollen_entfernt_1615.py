"""#1615: Rollen-Sitzungen /klaeren, /bauen, /pruefen sind entfernt (AC-1 bis AC-5)."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import alias_sync  # noqa: E402
import workflow  # noqa: E402

ROLLEN = ("klaeren", "bauen", "pruefen")


def test_rollen_dateien_entfernt():
    """AC-1: keine Rollen-Befehle in core/commands, skills, .claude/commands, docs."""
    gefunden = []
    for name in ROLLEN:
        for rel in (f"core/commands/{name}.md", f"skills/{name}",
                    f".claude/commands/{name}.md"):
            if (REPO_ROOT / rel).exists():
                gefunden.append(rel)
    if (REPO_ROOT / "docs/befehle/rollen.md").exists():
        gefunden.append("docs/befehle/rollen.md")
    assert gefunden == []


def test_alter_rollenstand_laeuft_mit_normalen_befehlen():
    """AC-2: ablauf=rollen in phase4_approved liefert /40-tdd-red, nie /bauen."""
    data = {"current_phase": "phase4_approved", "ablauf": "rollen",
            "workflow_type": "feature", "issue": "1615"}
    step = workflow.next_step(data)
    assert step == "/40-tdd-red"
    footer = workflow.expected_footer_command(data) or ""
    assert "/bauen" not in footer and "/klaeren" not in footer and "/pruefen" not in footer
    assert not hasattr(workflow, "_chain_role_next")


def test_rollen_code_entfernt():
    """AC-3: Rollen-Symbole kommen in workflow.py und handoff_file.py nicht mehr vor."""
    wf = (REPO_ROOT / "core/hooks/workflow.py").read_text(encoding="utf-8")
    hf = (REPO_ROOT / "core/hooks/handoff_file.py").read_text(encoding="utf-8")
    for symbol in ("roles_mode", "ROLE_STEP_BY_PHASE"):
        assert symbol not in wf, symbol
    assert "_testing_lines" not in hf


def test_markierte_alias_kopien_werden_geloescht(tmp_path):
    """AC-4: markierte Kopien weg, unmarkierte projekteigene bleiben."""
    skills = tmp_path / "skills"
    skills.mkdir()
    eins = tmp_path / "p1" / ".claude" / "commands"
    zwei = tmp_path / "p2" / ".claude" / "commands"
    eins.mkdir(parents=True)
    zwei.mkdir(parents=True)
    for name in ROLLEN:
        (eins / f"{name}.md").write_text(alias_sync.alias_content(name, ""), encoding="utf-8")
    eigen = zwei / "bauen.md"
    eigen.write_text("# Mein eigener Befehl\n", encoding="utf-8")
    for name in ROLLEN:
        assert (eins / f"{name}.md").is_file()
        assert alias_sync.is_alias_file((eins / f"{name}.md").read_text(encoding="utf-8"))
    alias_sync.refresh_aliases(skills, eins, None)
    alias_sync.refresh_aliases(skills, zwei, None)
    assert [p.name for p in eins.iterdir()] == []
    assert eigen.read_text(encoding="utf-8") == "# Mein eigener Befehl\n"


def test_anleitung_ohne_rollen():
    """AC-5: bedienung.md und README.md nennen die Rollen-Befehle nicht mehr."""
    for rel in ("docs/bedienung.md", "README.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        for name in ROLLEN:
            assert f"/{name}" not in text, f"{rel}: /{name}"
