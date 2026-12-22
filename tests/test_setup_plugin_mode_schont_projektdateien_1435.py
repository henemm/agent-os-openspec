"""#1435: `setup.py --plugin-mode` darf Projektdateien nicht überschreiben und
schreibt keine wirkungslosen `${CLAUDE_PLUGIN_ROOT}`-Hooks in die Projekt-settings.json."""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import setup as setup_py  # noqa: E402


def test_vorhandene_projektdateien_bleiben_unberuehrt(tmp_path, capsys):
    (tmp_path / "openspec.yaml").write_text("qa_gate:\n  test_command: make test\n")
    (tmp_path / "CLAUDE.md").write_text("# Mein Projekt\n")
    (tmp_path / "docs" / "specs").mkdir(parents=True)
    (tmp_path / "docs" / "specs" / "_template.md").write_text("eigene Vorlage\n")

    setup_py.install_plugin_mode(tmp_path, [])
    capsys.readouterr()

    assert (tmp_path / "openspec.yaml").read_text() == "qa_gate:\n  test_command: make test\n"
    assert (tmp_path / "CLAUDE.md").read_text() == "# Mein Projekt\n"
    assert (tmp_path / "docs" / "specs" / "_template.md").read_text() == "eigene Vorlage\n"


def test_settings_enthaelt_nur_aktivierung_ohne_plugin_root_hooks(tmp_path, capsys):
    setup_py.install_plugin_mode(tmp_path, [])
    capsys.readouterr()

    raw = (tmp_path / ".claude" / "settings.json").read_text()
    assert "CLAUDE_PLUGIN_ROOT" not in raw
    data = json.loads(raw)
    assert "hooks" not in data
    assert data["enabledPlugins"] == {"agent-os-openspec@henemm-private": True}


def test_vorhandene_settings_bleibt_bis_auf_aktivierung(tmp_path, capsys):
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "settings.json").write_text(
        json.dumps({"env": {"X": "1"}, "enabledPlugins": {"anderes@m": True}})
    )

    setup_py.install_plugin_mode(tmp_path, [])
    setup_py.install_plugin_mode(tmp_path, [])  # zweiter Lauf ändert nichts mehr
    capsys.readouterr()

    data = json.loads((claude / "settings.json").read_text())
    assert data["env"] == {"X": "1"}
    assert data["enabledPlugins"] == {"anderes@m": True, "agent-os-openspec@henemm-private": True}


def test_neues_projekt_bekommt_weiter_vorlagen(tmp_path, capsys):
    setup_py.install_plugin_mode(tmp_path, [])
    capsys.readouterr()

    assert (tmp_path / "openspec.yaml").exists()
    assert (tmp_path / "CLAUDE.md").exists()
    assert (tmp_path / "docs" / "specs" / "_template.md").exists()
