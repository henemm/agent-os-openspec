"""Überholte Entscheidungen verschwinden (#1480): Leitstand-Verweis auf eine laufende Arbeitssitzung, vom Hook
angenommene Freigabe, lokaler Kurzbefehl nach der Fußzeile. Logik über node; nur erfundene Daten."""
from test_herdr_app_cockpit_1229 import JETZT, MIN, STAPEL, braucht_node, js  # noqa: F401

BLOCK = "Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter."
RELOAD = "❯ /reload-plugins --force\n  ⎿  Reloaded: 1 plugin · 19 skills · 22 agents\n     plugin LSP servers\n"
UNTEN = "\n────────────────\n❯ \n────────────────\n  maschine | zweig\n"


def sitzung(adresse, status="done", ticket="", zug=7, **labels):
    return {"address": adresse, "pane": "p" + adresse, "status": status, "since": JETZT - 30 * MIN, "ticket": ticket,
            "titel": "Probe", "schritt": "", "rechner": "Rechner", "projekt": "kiosk",
            "terminal": {"address": adresse, "turn": zug, "status": status, "report": {"app": "claude-code"},
                         "labels": {"openspec." + k: v for k, v in labels.items()}}}


def leitstand(adresse="t1"):
    return sitzung(adresse, rolle="leitstand")


def gelesen(adresse, text, turn=7):
    return {adresse: {"turn": turn, "status": "idle", "msg": "", "text": text}}


VERWEIS = "❯ wie steht es?\n⏺ Die Spec ist angepasst.\n  ❗ Du: Tippe „approved“ in die Arbeitssitzung zu #77, sobald sie die Spec zeigt\n" + UNTEN


def adressen(js, s, lesen):
    return [x["sitzung"]["address"] for x in js(STAPEL, s=s, lesen=lesen)]


@braucht_node
class TestLeitstandVerweis:
    def test_verweis_auf_laufende_arbeitssitzung_ist_keine_karte(self, js):  # AC-1
        arbeit = sitzung("t2", status="working", ticket="77")
        assert adressen(js, [leitstand(), arbeit], gelesen("t1", VERWEIS)) == []

    def test_ohne_arbeitssitzung_bleibt_die_frage(self, js):  # AC-1
        assert adressen(js, [leitstand()], gelesen("t1", VERWEIS)) == ["t1"]

    def test_wartende_arbeitssitzung_hat_ihre_eigene_karte(self, js):  # AC-1
        arbeit = sitzung("t2", ticket="77")
        lesen = {**gelesen("t1", VERWEIS), **gelesen("t2", "❯ los\n  ❗ Du: approved — Spec für #77 freigeben" + UNTEN)}
        assert adressen(js, [leitstand(), arbeit], lesen) == ["t2"]

    def test_abgelegte_frage_des_leitstands_bleibt(self, js):  # R1
        s = leitstand()
        s["terminal"]["labels"]["openspec.frage.1700000000"] = "Soll #77 vor #78 kommen?"
        arbeit = sitzung("t2", status="working", ticket="77")
        assert [x["frage"] for x in js(STAPEL, s=[s, arbeit], lesen=gelesen("t1", VERWEIS))] == ["Soll #77 vor #78 kommen?"]

    def test_gleiche_nummer_in_anderem_projekt_blendet_nicht_aus(self, js):  # R1 K1: nur dasselbe Projekt
        arbeit = sitzung("t2", status="working", ticket="77")
        arbeit["projekt"] = "anderes"
        assert adressen(js, [leitstand(), arbeit], gelesen("t1", VERWEIS)) == ["t1"]

    def test_ruhende_fertige_sitzung_blendet_nicht_aus(self, js):  # R1 K1: nur arbeitend, blockiert oder mit Karte
        arbeit = sitzung("t2", ticket="77")
        lesen = {**gelesen("t1", VERWEIS), **gelesen("t2", "❯ los\n  ✅ Erledigt: #77 ist ausgeliefert" + UNTEN)}
        assert adressen(js, [leitstand(), arbeit], lesen) == ["t1"]

    def test_normale_sitzung_mit_fremdem_ticket_bleibt(self, js):  # R1 gilt nur für Leitstände
        s = sitzung("t1")
        arbeit = sitzung("t2", status="working", ticket="77")
        assert adressen(js, [s, arbeit], gelesen("t1", VERWEIS)) == ["t1"]


@braucht_node
class TestFreigabeVomHookAngenommen:
    def test_block_satz_nach_fusszeile(self, js):  # AC-2
        s = sitzung("t1", turn="du", next="approved")
        text = "⏺ Spec steht.\n  ❗ Du: approved — Anforderungen freigeben\n  ⎿  UserPromptSubmit operation blocked by hook:\n     " + BLOCK + UNTEN
        assert adressen(js, [s], gelesen("t1", text)) == []

    def test_block_satz_nach_sichtbarer_eingabe(self, js):  # AC-2
        s = sitzung("t1", turn="du", next="approved")
        text = "  ❗ Du: approved — Anforderungen freigeben\n\n❯ approved\n  ⎿  " + BLOCK + UNTEN
        assert adressen(js, [s], gelesen("t1", text)) == []

    def test_spaetere_neue_frage_gilt_wieder(self, js):  # R2: nur nach der letzten Fußzeile
        s = sitzung("t1")
        text = "  ❗ Du: approved\n❯ approved\n  ⎿  " + BLOCK + "\n❯ weiter\n⏺ fertig\n  ❗ Du: override — Sperre aufheben" + UNTEN
        assert [x["antworten"][0]["wort"] for x in js(STAPEL, s=[s], lesen=gelesen("t1", text))] == ["override"]


@braucht_node
class TestKurzbefehlNachFusszeile:
    WARTET = "⏺ Tests vorbereitet.\n  ⏳ Läuft noch: Warte auf „GO t2“ vom Leitstand t9\n\n" + RELOAD + "\n" + RELOAD + UNTEN

    def test_kurzbefehl_verdeckt_die_wartezeile_nicht(self, js):  # AC-3
        s = sitzung("t2", turn="du", next="approved")
        assert adressen(js, [s], gelesen("t2", self.WARTET)) == []

    def test_frage_vor_dem_kurzbefehl_bleibt(self, js):  # AC-3
        s = sitzung("t2", turn="du", next="approved")
        text = "  ❗ Du: approved — Spec freigeben\n\n" + RELOAD + UNTEN
        assert [x["antworten"][0]["wort"] for x in js(STAPEL, s=[s], lesen=gelesen("t2", text))] == ["approved"]

    def test_skill_aufruf_mit_antwort_zaehlt_als_eingabe(self, js):  # AC-4
        s = sitzung("t2")
        text = "  ❗ Du: approved — Spec freigeben\n❯ /50-implement #5\n⏺ Ich setze um.\n  ⎿  Read 3 files\n⏺ Fertig." + UNTEN
        assert adressen(js, [s], gelesen("t2", text)) == []


@braucht_node
def test_nachbild_der_sechs_faelle(js):  # AC-5: nur die wirklich offene Frage bleibt
    s = [leitstand("a/t1"), sitzung("a/t2", status="working", ticket="77"),
         sitzung("b/t3", turn="du", next="approved"), sitzung("c/t4", turn="du", next="approved"),
         sitzung("c/t5", turn="du", next="/50-implement #8"), sitzung("d/t6"), sitzung("e/t7")]
    lesen = {**gelesen("a/t1", VERWEIS),
             **gelesen("b/t3", "  ❗ Du: approved\n❯ approved\n  ⎿  " + BLOCK + UNTEN),
             **gelesen("c/t4", TestKurzbefehlNachFusszeile.WARTET),
             **gelesen("c/t5", "  ✅ Erledigt: Teilschritt ist ausgeliefert\n\n" + RELOAD + UNTEN),
             **gelesen("d/t6", "❯ ja, gern\n⏺ Notiert." + UNTEN),
             **gelesen("e/t7", "❯ los\n  ❗ Du: Logo wählen — Welches Logo soll es sein?" + UNTEN)}
    assert adressen(js, s, lesen) == ["e/t7"]
