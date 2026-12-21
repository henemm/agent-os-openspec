"""Rechner-Auswahl in der Übersicht sichtbar (#1388): Überschrift nennt den Rechner, Kopfzahlen passen zur Auswahl,
Weg zurück zu allen. Zeichenweg über node mit nachgebildetem gpui; nur erfundene Daten."""
from test_herdr_app_cockpit_1229 import braucht_node
from test_herdr_app_cockpit_1282 import jsb  # noqa: F401
from test_herdr_app_cockpit_1334 import enthaelt, zeichnen

IMAC = "rechner:iMac|dieser Mac"


@braucht_node
class TestRechnerAuswahl:
    def test_ueberschrift_zahlen_und_hinweis(self, tmp_path):
        alle = zeichnen(tmp_path)[0]["texte"]
        x = zeichnen(tmp_path, filter=IMAC)[0]["texte"]
        enthaelt(x, "Projekte auf iMac", "2 Projekte ausgeblendet", "← Alle Projekte · esc", "2 offene Epics")
        assert "Alle Projekte" not in x and "wetter" not in x
        enthaelt(alle, "3 offene Epics")
        assert not any("3 offene Epics" in t for t in x)
        assert not any("ausgeblendet" in t for t in alle) and "Alle Projekte" in alle

    def test_zurueck_per_klick_und_esc(self, tmp_path):
        for aktion in ({"klick": "lw-alle-rechner"}, {"taste": "escape"}):
            nach = zeichnen(tmp_path, filter=IMAC, aktionen=[aktion])[1]["texte"]
            enthaelt(nach, "Alle Projekte", "wetter", "3 offene Epics")
            assert not any("ausgeblendet" in t for t in nach)

    def test_auswahl_ohne_treffer_bleibt_alle_projekte(self, tmp_path):
        x = zeichnen(tmp_path, filter="rechner:Server")[0]["texte"]
        enthaelt(x, "Alle Projekte", "wetter")
        assert not any("ausgeblendet" in t for t in x)
