"""Cockpit-Übersicht Variante A (#1334, Baustein 1: modell.js): beauftragte Epics aus Terminal-Labels, Zählungen je Epic,
Kopfzeile der Landkarte, Daten der Leiste „Jetzt gerade“ je Auswahl. Logik über node; nur erfundene Daten."""
from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import SHOP, antwort, epic, jsb, nrs, projekt, teil, BEZAHLEN, GUTSCHEINE, SUCHE, HEUTE  # noqa: F401

WETTER = epic(70, "Warnungen", "wetter", [teil(76), teil(78)])
GH = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, WETTER], HEUTE)
BILD = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t ?? []));"
        " b.stapel = s.length; return b;")


def leitstand(stand, projekt="shop", adresse="imac/t6s", **kw):
    return {"address": adresse, "state": "live", "labels": {"openspec.rolle": "leitstand", "openspec.stand": stand, "openspec.projekt": projekt}, **kw}


def dirigent(ziel, adresse="t9"):
    return {"address": adresse, "state": "live", "labels": {"openspec.dirigent": ziel}}


def sitzungen():
    return [dict(sitzung("t1", seit=3, ticket="120"), schritt="Spezifikation"),
            dict(sitzung("t2", status="working", seit=12, ticket="118"), schritt="Bau")]


def zeilen(b, name="shop"):
    return {z["nr"]: z for z in projekt(b, name)["epics"]}


@braucht_node
class TestBeauftragt:
    def test_liest_leitstand_und_dirigent_nur_lebende(self, jsb):  # AC-1
        t = [leitstand("20"), leitstand("10, 11", adresse="t3"), dirigent("shop#30"),
             dict(leitstand("40", adresse="t4"), state="finished"),
             {"address": "t5", "state": "live", "labels": {"openspec.rolle": "", "openspec.stand": "50", "openspec.projekt": "shop"}},
             leitstand("abc", adresse="t6")]
        erg = jsb("return m.beauftragt(d.t);", t=t)
        nr = sorted(x["nr"] for x in erg)
        assert nr == ["10", "11", "20", "30"]
        assert next(x for x in erg if x["nr"] == "20")["projekt"] == "shop"
        assert next(x for x in erg if x["nr"] == "30")["repo"] == "shop"

    def test_unlesbare_eingabe_ist_leer(self, jsb):  # AC-1
        assert jsb("return m.beauftragt(d.t);", t=None) == []
        assert jsb("return m.beauftragt(d.t);", t=[{"address": "x"}]) == []


@braucht_node
class TestZeilen:
    def test_epic_und_fuehrendes_teil_gelten_als_beauftragt(self, jsb):  # AC-2
        z = zeilen(jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("20")]))
        assert z["20"]["beauftragt"] is True and z["10"]["beauftragt"] is False
        assert z["130"]["beauftragt"] is False  # Unter-Epic ist nicht mitbeauftragt
        z = zeilen(jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("118")]))
        assert z["20"]["beauftragt"] is True  # führendes Issue ist ein offenes Teil des Epics

    def test_beauftragte_epics_zuerst_und_projekte_mit_auftrag_zuerst(self, jsb):  # AC-2
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("10")])
        assert nrs(projekt(b, "shop")["epics"])[0] == "10"
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[dirigent("wetter#70")])
        assert [p["name"] for p in b["projekte"]][0] == "wetter"
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[])
        assert [p["name"] for p in b["projekte"]][0] == "shop"

    def test_zahl_der_sitzungen_und_fragen_je_epic(self, jsb):  # AC-2
        s = sitzungen() + [dict(sitzung("t3", status="working", seit=5, ticket="132"), schritt="Bau")]
        z = zeilen(jsb(BILD, s=s, gh=GH, t=[]))
        assert (z["20"]["sitzungenAnzahl"], z["20"]["fragenAnzahl"]) == (2, 1)  # Unter-Epic zählt beim Epic darüber
        assert (z["130"]["sitzungenAnzahl"], z["130"]["fragenAnzahl"]) == (1, 0)
        assert z["10"]["sitzungenAnzahl"] == 0


@braucht_node
class TestKopf:
    def kopf(self, jsb, t, s=None, projekt=None):
        return jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
                   " return m.landkartenKopf(b, d.p);", s=sitzungen() if s is None else s, gh=GH, t=t, p=projekt)

    def test_worte_je_zahl(self, jsb):  # AC-3
        assert self.kopf(jsb, [leitstand("20")])["auftrag"] == "1 Epic beauftragt, daran wird gearbeitet"
        assert self.kopf(jsb, [leitstand("10")])["auftrag"] == "1 Epic beauftragt, an keinem wird gearbeitet"
        assert self.kopf(jsb, [leitstand("20"), leitstand("10", adresse="t3")])["auftrag"] == "2 Epics beauftragt, an 1 wird gearbeitet"
        assert self.kopf(jsb, [leitstand("10"), leitstand("70", projekt="wetter", adresse="t3")], s=[])["auftrag"] == "2 Epics beauftragt, an keinem wird gearbeitet"
        assert self.kopf(jsb, [])["auftrag"] == ""

    def test_offene_epics_und_fertige_issues(self, jsb):  # AC-3
        k = self.kopf(jsb, [], projekt="shop")
        assert (k["offen"], k["fertig"]) == ("2 offene Epics", "5 von 11 Issues fertig")
        assert self.kopf(jsb, [], projekt="wetter")["offen"] == "1 offenes Epic"


@braucht_node
class TestJetzt:
    def lauf(self, jsb, wahl, s=None, t=None):
        return jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
                   " return m.jetztGerade(b, d.w);", s=sitzungen() if s is None else s, gh=GH, t=t or [], w=wahl)

    def test_alle_projekte(self, jsb):  # AC-4
        j = self.lauf(jsb, {}, t=[leitstand("20")])
        assert (len(j["braucht"]), len(j["laeuft"]), len(j["heute"])) == (1, 1, 2)
        assert j["anderswo"] == {"fragen": 0, "sitzungen": 0}
        assert [x["nr"] for x in j["naechstes"]] == ["121"]  # nur beauftragte Epics
        assert j["rechner"] == [{"name": "iMac", "n": 1}]

    def test_projekt_und_epic_schneiden_aus_und_zaehlen_den_rest_als_anderswo(self, jsb):  # AC-4
        j = self.lauf(jsb, {"projekt": "wetter"})
        assert (len(j["braucht"]), len(j["laeuft"])) == (0, 0) and j["anderswo"] == {"fragen": 1, "sitzungen": 1}
        j = self.lauf(jsb, {"projekt": "shop", "epic": "130"})
        assert (len(j["braucht"]), len(j["laeuft"])) == (0, 0) and j["anderswo"] == {"fragen": 1, "sitzungen": 1}
        j = self.lauf(jsb, {"projekt": "shop", "epic": "20"})
        assert (len(j["braucht"]), len(j["laeuft"]), len(j["heute"])) == (1, 1, 1)
        assert [x["nr"] for x in j["naechstes"]] == ["121"]

    def test_nichts_geht_verloren_auch_ohne_epic(self, jsb):  # AC-4
        s = sitzungen() + [dict(sitzung("t4", status="working", seit=2, ticket="999"), schritt="Bau")]
        gesamt = (1, 2)
        for wahl in ({}, {"projekt": "shop"}, {"projekt": "shop", "epic": "20"}, {"projekt": "wetter"}):
            j = self.lauf(jsb, wahl, s=s)
            assert len(j["braucht"]) + j["anderswo"]["fragen"] == gesamt[0], wahl
            assert len(j["laeuft"]) + j["anderswo"]["sitzungen"] == gesamt[1], wahl
        assert len(self.lauf(jsb, {"projekt": "shop"}, s=s)["laeuft"]) == 2  # „Ohne Epic“ gehört zum Projekt

    def test_leer_texte(self, jsb):  # AC-4
        j = self.lauf(jsb, {}, s=[], t=[leitstand("20"), leitstand("10", adresse="t3")])
        assert j["leer"]["braucht"] == "Nichts. Keine Frage ist offen."
        assert j["leer"]["laeuft"] == "Keine Sitzung arbeitet, obwohl 2 Epics beauftragt sind."
        assert self.lauf(jsb, {}, s=[])["leer"]["laeuft"] == ""
        assert self.lauf(jsb, {})["leer"] == {"braucht": "", "laeuft": ""}
