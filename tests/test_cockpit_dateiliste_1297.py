"""#1297: jede Datei des Cockpit-Mod-Ordners steht in der Einrichtungsliste (sonst bricht `einrichten` am Import)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_alle_cockpit_dateien_sind_in_der_einrichtungsliste():
    spec = importlib.util.spec_from_file_location("herdr_app_cockpit", ROOT / "scripts/herdr_app_cockpit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    vorhanden = {p.name for p in (ROOT / "core/herdr-app/openspec-cockpit").iterdir() if p.suffix in (".js", ".json")}
    assert vorhanden <= set(mod.DATEIEN), sorted(vorhanden - set(mod.DATEIEN))


def test_leiste_js_wird_mitkopiert():  # #1334: die Leiste „Jetzt gerade“ liegt in einer eigenen Datei
    spec = importlib.util.spec_from_file_location("herdr_app_cockpit", ROOT / "scripts/herdr_app_cockpit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.DATEIEN["leiste.js"] == ROOT / "core/herdr-app/openspec-cockpit/leiste.js"
