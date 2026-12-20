"""Cockpit, rechte Ansicht nach Epics (#1314, Teil 2 von #1282): Ziel aus der Zusammenfassung, Satz je Sitzung,
Kopf- und Fußtext, Texte in main.js. Logik über node; nur erfundene Daten."""
import re

import pytest

from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import BILD, COCKPIT, SHOP, antwort, epic, jsb, projekt, teil  # noqa: F401

ZIEL_TEXT = "<!-- x -->\n## Zusammenfassung\n\n**Ziel:** Kunden bezahlen mit Karte.\n\n**Warum:** egal"


def mit_ziel(e, body):
    return dict(e, body=body)


@braucht_node
class TestZiel:
    def test_ziel_aus_der_zusammenfassung(self, jsb):  # AC-1
        e = mit_ziel(epic(20, "Bezahlen", "shop", [teil(1)]), ZIEL_TEXT)
        g = jsb("return m.ausGithub(d.gh);", gh=antwort([e, epic(10, "Suche", "shop", [teil(2)])]))
        assert {x["nr"]: x["ziel"] for x in g["epics"]} == {"20": "Kunden bezahlen mit Karte.", "10": ""}

    def test_ziel_erreicht_die_epic_zeile(self, jsb):  # AC-1
        e = mit_ziel(epic(20, "Bezahlen", "shop", [teil(1)]), ZIEL_TEXT)
        zeilen = projekt(jsb(BILD, s=[sitzung("t2", status="working", ticket="1")], gh=antwort([e])), "shop")["epics"]
        assert zeilen[0]["ziel"] == "Kunden bezahlen mit Karte."

    def test_abfrage_holt_den_epic_text(self, jsb):  # AC-1
        assert "body" in jsb("return m.ABFRAGE('2026-01-01T00:00:00Z');")


SAETZE = {"Kontext": "Liest sich ein in „Gutscheine“", "Analyse": "Untersucht gerade „Gutscheine“",
          "Spezifikation": "Beschreibt die Lösung für „Gutscheine“", "Freigegeben": "Beginnt nach deiner Freigabe mit „Gutscheine“",
          "Tests": "Schreibt die Prüfungen für „Gutscheine“", "Bau": "Baut gerade „Gutscheine“",
          "Gegenprüfung": "Lässt „Gutscheine“ gegenprüfen", "Abnahme": "Prüft das Ergebnis von „Gutscheine“",
          "Auslieferung": "Liefert „Gutscheine“ aus", "": "Arbeitet an „Gutscheine“"}


@braucht_node
class TestSatz:
    def test_satz_je_schritt(self, jsb):  # AC-2
        for schritt, satz in SAETZE.items():
            s = dict(sitzung("t2", status="working"), schritt=schritt)
            assert jsb("return m.sitzungSatz(d.s);", s=s) == satz

    def test_meta_zeile(self, jsb):  # AC-2
        s = sitzung("t2", status="working", seit=12, ticket="118")
        assert jsb("return m.sitzungMeta(d.s, jetzt);", s=s) == "#118 · seit 12 Min. · iMac"


@braucht_node
class TestKopfFuss:
    def test_kopf_und_fuss(self, jsb):  # AC-3
        s = [sitzung("t1", seit=3, ticket="120"), sitzung("t2", status="working", ticket="118"), sitzung("t3", status="idle", ticket="")]
        shop = jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh));"
                   " const p = b.projekte.find(p => p.name === 'shop'); return [m.rechtsKopf(p), m.rechtsFuss(p)];", s=s, gh=SHOP)
        assert shop[0] == "3 offene Epics · 1 Frage an dich · 1 in Arbeit"
        assert shop[1] == "Heute fertig: 1 · 1 ruhende Sitzung"

    def test_mehrzahl(self, jsb):  # AC-3
        p = {"epics": [], "wartet": [1, 2], "laeuft": [], "heute": [], "sitzungen": [1, 2, 3]}
        assert jsb("return [m.rechtsKopf(d.p), m.rechtsFuss(d.p)];", p=p) == ["0 offene Epics · 2 Fragen an dich · 0 in Arbeit",
                                                                              "Heute fertig: 0 · 3 ruhende Sitzungen"]


class TestQuelle:
    def quelle(self, name):
        return (COCKPIT / name).read_text(encoding="utf-8")

    def test_alte_ansicht_ist_weg(self):  # AC-4
        main = self.quelle("main.js")
        assert "Alle Schritte" not in main and "this.ausgabe" not in main and "letzteAusgabe" not in main

    def test_texte_der_karte(self):  # AC-4
        main = self.quelle("main.js")
        for text in ("Als Nächstes:", "Unter-Epic", "öffnen ›", "Ohne Epic", "rechtsKopf", "rechtsFuss", "sitzungSatz", "sitzungMeta"):
            assert text in main, text

    def test_links_entfallen_spalten_bei_offener_schublade(self):  # AC-4
        assert re.search(r"laeuft:\s*!schublade\s*&&", self.quelle("main.js"))

    def test_unter_epic_sitzung_macht_eltern_zur_karte(self):  # AC-5
        main = self.quelle("main.js")
        assert re.search(r"z\.aktiv\s*\|\|\s*unter\.some\(u\s*=>\s*u\.aktiv\)", main), "Eltern-Epic wird Karte, wenn ein Unter-Epic aktiv ist"
        assert re.search(r"\[\.\.\.z\.wartet,\s*\.\.\.unter\.flatMap\(u\s*=>\s*u\.wartet\)\]", main), "Fragen der Unter-Epics in der Karte"
        assert re.search(r"\[\.\.\.z\.laeuft,\s*\.\.\.unter\.flatMap\(u\s*=>\s*u\.laeuft\)\]", main), "Sitzungen der Unter-Epics in der Karte"
