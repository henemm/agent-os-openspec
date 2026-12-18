"""Rueckbau der Liste „Braucht dich“ (#1240): `herdr_app_projekte.py einrichten` raeumt eine alte Installation weg."""
import json

import pytest

from test_herdr_app_projekte_1207 import OPENSPEC, ROOT, TICKETS, app, skript, stand  # noqa: F401

ALT = "braucht-dich"


def alt_installieren(home, vorher="asks", merker=True, gezeigt=ALT):
    (home / "mods" / ALT).mkdir()
    (home / "mods" / ALT / "main.js").write_text("// Liste")
    if merker:
        (home / "mods" / ALT / "installation.json").write_text(json.dumps({"vorher": vorher}))
    (home / f"layouts/{ALT}.json").write_text(json.dumps(OPENSPEC))
    (home / "layouts/asks.json").write_text("{}")
    (home / "gezeigt.txt").write_text(gezeigt)


def merker(home):
    return json.loads((home / "mods/openspec-projekte/installation.json").read_text())


def weg(home):
    return not (home / "mods" / ALT).exists() and not (home / f"layouts/{ALT}.json").exists()


def test_quellen_sind_entfernt():
    assert not (ROOT / "core/herdr-app" / ALT).exists()
    assert not (ROOT / "scripts/herdr_app_braucht_dich.py").exists()


@pytest.mark.parametrize("vorher, erwartet", [("asks", "asks"), ("projekte", "openspec"), (ALT, "openspec"),
                                              (None, "openspec"), ("geloescht", "openspec")])
def test_wer_die_liste_zeigt_landet_auf_projekte(app, vorher, erwartet):  # noqa: F811
    alt_installieren(app, vorher)
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert (app / "gezeigt.txt").read_text() == "projekte"
    assert weg(app)
    assert merker(app)["vorher"] == erwartet
    layout = json.loads((app / "layouts/projekte.json").read_text())
    assert layout["children"][-1] == TICKETS, "rechte Spalte enthaelt nur die Tickets"
    assert skript("entfernen").returncode == 0
    assert (app / "gezeigt.txt").read_text() == erwartet


def test_bestehende_leiste_merkt_sich_nicht_laenger_die_liste(app):  # noqa: F811
    """Wie am 18.12.2026 installiert: „Projekte“ wird gezeigt, gemerkt ist „braucht-dich“."""
    assert skript("einrichten").returncode == 0
    alt_installieren(app, gezeigt="projekte")
    datei = app / "mods/openspec-projekte/installation.json"
    datei.write_text(json.dumps(dict(merker(app), vorher=ALT)))
    assert skript("einrichten").returncode == 0
    assert weg(app) and merker(app)["vorher"] == "asks"
    vorher = stand(app)
    assert skript("einrichten").returncode == 0
    assert stand(app) == vorher, "zweiter Lauf aendert nichts"


def test_fremdes_gleichnamiges_bleibt(app):  # noqa: F811
    alt_installieren(app, merker=False, gezeigt="openspec")
    assert skript("einrichten").returncode == 0
    assert (app / "mods" / ALT / "main.js").exists() and (app / f"layouts/{ALT}.json").exists()


def test_umschalten_scheitert_dann_bleibt_die_liste(app):  # noqa: F811
    """Wird die Liste noch gezeigt, wird ihr Layout nicht unter der laufenden App geloescht."""
    alt_installieren(app)
    stub = app.parent / "bin/herdr-app"
    stub.write_text(stub.read_text().replace('gezeigt.write_text(json.loads(args[2])["name"])', "sys.exit(1)"))
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert not weg(app) and "Braucht dich" in lauf.stdout
