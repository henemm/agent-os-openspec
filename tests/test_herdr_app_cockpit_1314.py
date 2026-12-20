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
        assert shop[0] == "2 offene Epics · 1 Frage an dich · 1 in Arbeit"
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
        main = self.quelle("main.js") + self.quelle("leiste.js")  # #1334: die Karte ging in die Leiste „Jetzt gerade“ auf
        for text in ("Als Nächstes", "Unter-Epic", "öffnen ›", "Ohne Epic", "sitzungSatz"):
            assert text in main, text

    def test_schublade_entfaellt(self):  # #1334: statt der Schublade ist die Leiste „Jetzt gerade“ immer da
        assert "schublade" not in self.quelle("main.js") and "jetzt(t, bild, p, rechts, stapelt)" in self.quelle("main.js")

    def test_unter_epic_sitzung_macht_eltern_zur_karte(self):  # AC-5, seit #1334 in der Landkarte
        leiste = self.quelle("leiste.js")
        assert re.search(r"\[g\.z,\s*\.\.\.g\.unter\]\.some\(arbeit\)", leiste), "Epic steht oben, wenn ein Unter-Epic arbeitet"
        assert "z.fragenAnzahl" in leiste and "z.sitzungenAnzahl" in leiste, "Fragen und Sitzungen der Unter-Epics zählen beim Epic (modell.js)"
