"""Cockpit, Hineinzoomen (#1317, Schritt 1): Issue-Zeilen je Epic mit Stand, Phase und Wer, Klartext des Stands,
Zoomstufen in main.js. Logik über node; nur erfundene Daten."""
import re

from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import BILD, COCKPIT, SHOP, jsb, projekt  # noqa: F401


def lage(jsb):
    s = [dict(sitzung("t1", seit=3, ticket="120"), schritt="Spezifikation"),
         dict(sitzung("t2", status="working", seit=12, ticket="118"), schritt="Bau")]
    p = projekt(jsb(BILD, s=s, gh=SHOP), "shop")
    return {z["nr"]: z for z in p["epics"]}, p


@braucht_node
class TestSchritte:
    def test_stand_phase_wer_je_issue(self, jsb):  # AC-1
        epics, _ = lage(jsb)
        issues = {str(i["nr"]): i for i in epics["20"]["schritte"]}
        assert (issues["120"]["stand"], issues["120"]["phase"]) == ("wartet", "Spezifikation")
        assert (issues["118"]["stand"], issues["118"]["phase"]) == ("laeuft", "Bau")
        assert issues["118"]["wer"]["rechner"] == "iMac" and issues["118"]["wer"]["since"]
        assert (issues["121"]["stand"], issues["121"]["phase"]) == ("offen", "") and not issues["121"]["wer"]
        assert (issues["115"]["stand"], issues["115"]["phase"]) == ("fertig", "") and not issues["115"]["wer"]

    def test_zahlen_stimmen_mit_der_uebersicht(self, jsb):  # AC-1
        epics, _ = lage(jsb)
        z = epics["20"]
        assert sum(1 for i in z["schritte"] if i["stand"] == "fertig") == 3
        assert (z["fertig"], z["gesamt"]) == (4, 10)  # Blätter, wie Übersicht und Backlog

    def test_keine_frage_und_keine_sitzung_geht_verloren(self, jsb):  # AC-4
        _, p = lage(jsb)
        in_epics = sum(len(z["wartet"]) for z in p["epics"]) + len(p["ohneEpic"]["wartet"])
        assert in_epics == len(p["wartet"]) == 1
        assert sum(len(z["laeuft"]) for z in p["epics"]) + len(p["ohneEpic"]["laeuft"]) == len(p["laeuft"]) == 1


@braucht_node
class TestStandText:
    def test_klartext(self, jsb):  # AC-2
        t = lambda i: jsb("return m.standText(d.i);", i=i)  # noqa: E731
        assert t({"stand": "wartet", "phase": "Spezifikation"}) == "wartet auf dich · Spezifikation"
        assert t({"stand": "wartet", "phase": ""}) == "wartet auf dich"
        assert t({"stand": "laeuft", "phase": "Bau"}) == "Bau"
        assert t({"stand": "offen", "phase": ""}) == "offen"
        assert t({"stand": "fertig", "phase": ""}) == "fertig"


class TestQuelle:
    def main(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8")

    def test_texte_der_stufen(self):  # AC-3
        main = self.main()
        for text in ("‹ Zurück · esc", "Alle Projekte", "Ruhen · kein Issue in Arbeit", "Epic / Fortschritt / Braucht dich / Läuft gerade",
                     "Nr. / Issue / Stand / Wer arbeitet daran", "Antworten", "Heute fertig:", "weitere offene Issues",
                     "Klick auf ein Epic zeigt seine Issues", "Zurück zeigt wieder das ganze Projekt", "standText", "von"):
            assert text in main, text

    def test_esc_geht_eine_stufe_zurueck(self):  # AC-3
        assert re.search(r"Escape", self.main()) and re.search(r"zoom", self.main(), re.I)
