"""#1368: Nach jeder Plugin-Aktualisierung wird die Leitstand-Vorlage neu erzeugt."""
import importlib.util
import json
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "core/hooks/plugin_refresh.py"


def laden(monkeypatch, home):
    monkeypatch.setenv("HOME", str(home))
    spec = importlib.util.spec_from_file_location("plugin_refresh_1368", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def installation(home, root, version):
    pfad = home / ".claude/plugins/installed_plugins.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps({"plugins": {"agent-os-openspec@x": [
        {"scope": "user", "version": version, "installPath": str(root)}]}}))


def test_vorlage_wird_aus_neuester_installation_erzeugt(tmp_path, monkeypatch):
    root = tmp_path / "plugin"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts/herdr_app_leitstand.py").write_text(
        "import sys, pathlib\n"
        f"pathlib.Path({str(tmp_path / 'marke')!r}).write_text(' '.join(sys.argv[1:]))\n")
    installation(tmp_path, root, "9.9.9")
    mod = laden(monkeypatch, tmp_path)
    assert mod.sync_leitstand() is True
    assert (tmp_path / "marke").read_text() == "einrichten"


def test_ohne_skript_kein_absturz(tmp_path, monkeypatch):
    installation(tmp_path, tmp_path / "leer", "9.9.9")
    mod = laden(monkeypatch, tmp_path)
    assert mod.sync_leitstand() is False
