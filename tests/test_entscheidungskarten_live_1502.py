"""Entscheidungskarten sind abgeleitet, nicht gespeichert (#1502): Python-Seite, AC-1 bis AC-13.

Spec: docs/specs/fast/entscheidungskarten-live-1502.md
(Cockpit/JS-Seite: eigene Testdatei, hier nicht.)

Nur erfundene Daten (Ticket beispiel#812, Themen „Beetplan teilen“ und „Link gültig“, fremdes Ticket
fremd#5). Ablage, HOME, `hc` und `gh` wie in test_leitstand_themen_1379.py; die `hc`-Attrappe hier
beantwortet zusätzlich `get <adresse> --json` aus der Umgebungsvariable FAKE_GET
(JSON {"<adresse>": {...Antwort...} | "FAIL"}); `get <Leitstand>` mit Label openspec.rolle=leitstand bleibt.

Annahmen (die Spec lässt sie offen):
- `leitstand_warten.themen_erledigen(stand, gelesen, selbst, projekt=<frozenset von Projektnamen>)`:
  Schlüsselwort-Argument `projekt` (wie `_runde`/`lesen` es schon bekommen); Vergleich mit dem letzten
  Teil des Ticket-Repos, normalisiert (klein, `-` = `_`).
- Fehler von `entscheidung.py` stehen als `FEHLER=` auf STDERR, Exit 1 (wie bisher).
- Die Marken-Auswertung läuft im Hook (`handle`, `UserPromptSubmit`) am Terminal des Hooks (t9) und
  entfernt dort die Labels; die Tests lesen das an den `hc label <t> <label>=`-Aufrufen ab.
- Der Verlaufseintrag aus der Arbeitssitzung entsteht im selben Hook-Aufruf (`handle`), `HC_TERMINAL_ID` = Adresse.
- Tests, die schon vor der Umsetzung grün sind, tragen den Vermerk „(Bestand: darf sich nicht ändern)“.
"""

import json
import os
import sys
import time
from datetime import datetime, timedelta

import pytest

from test_leitstand_themen_1379 import (  # noqa: F401
    BEET, LINK, SATZ, TICKET, abgelegt, ablage, eingabe, frage_beet, frage_link, hook, lies, marke, protokoll,
    verlauf, text_von, hnu, wf,
)
from test_leitstand_erledigt_1489 import GH_FAKE as GH_FAKE_1489

HC_FAKE_1502 = (f"#!{sys.executable}\nimport json, os, sys\n"
                "log = os.environ['FAKE_HC_LOG']\n"
                "open(log, 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                "if sys.argv[1:2] == ['get'] and len(sys.argv) > 2:\n"
                "    tab = json.loads(os.environ.get('FAKE_GET') or '{}')\n"
                "    antwort = tab.get(sys.argv[2])\n"
                "    if antwort == 'FAIL':\n"
                "        print('hc kaputt', file=sys.stderr); sys.exit(1)\n"
                "    if antwort is not None:\n"
                "        print(json.dumps(antwort))\n"
                "    elif sys.argv[2] == os.environ.get('FAKE_LEITSTAND', 't9'):\n"
                "        print(json.dumps({'labels': {'openspec.rolle': 'leitstand'}}))\n")


def sitzung(status, turn=7, state="running"):
    return {"state": state, "turn": turn, "status": {"state": status}}


@pytest.fixture
def abl(ablage, monkeypatch):
    """Ablage aus #1379 mit der erweiterten hc-Attrappe; HC auch im eigenen Prozess (für den Hook)."""
    ablage.hc.write_text(HC_FAKE_1502, encoding="utf-8")
    monkeypatch.setenv("HC", str(ablage.hc))
    return ablage


def ablegen(abl, argv, terminal="t9", get=None):
    extra = {"FAKE_GET": json.dumps(get)} if get is not None else {}
    r = abl.ablegen(*argv, terminal=terminal, **extra)
    assert r.returncode == 0, r.stderr
    return r


def schluessel(abl, thema=BEET):
    return abl.schluessel(thema)


def thema_json(abl, thema=BEET):
    return abl.thema(thema)


def schreibe(abl, aenderung, thema=BEET):
    ordner = abl.ordner_von(thema)
    t = lies(ordner)
    aenderung(t)
    (ordner / "thema.json").write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")


# =================================================================================================
# AC-1 / AC-4: Wartestelle beim Ablegen
# =================================================================================================

class TestWartestelle:
    @pytest.mark.parametrize("status", ["idle", "done", "blocked"])
    def test_wartende_sitzung_ergibt_wartestelle(self, abl, status):
        # GIVEN Sitzung t4 lebt und wartet (turn 7) / WHEN ablegen --fuer t4 / THEN wartestelle {adresse, turn}  (AC-1)
        ablegen(abl, frage_beet(fuer="t4"), get={"t4": sitzung(status, 7)})
        t = thema_json(abl)
        assert t.get("wartestelle") == {"adresse": "t4", "turn": 7}
        assert t["fuer"] == "t4"

    def test_adresse_mit_rechner_wird_wie_angegeben_gelesen(self, abl):
        # GIVEN Sitzung mbp/t4 wartet / WHEN ablegen --fuer mbp/t4 / THEN hc get mbp/t4 --json, Wartestelle mit voller Adresse (AC-1)
        ablegen(abl, frage_beet(fuer="mbp/t4"), get={"mbp/t4": sitzung("idle", 3)})
        assert ["get", "mbp/t4", "--json"] in abl.hc_aufrufe()
        assert thema_json(abl).get("wartestelle") == {"adresse": "mbp/t4", "turn": 3}

    @pytest.mark.parametrize("get", [
        {"t4": sitzung("working", 7)},              # arbeitet
        {"t4": sitzung("idle", 7, state="gone")},   # beendet
        {"t4": "FAIL"},                             # hc scheitert
    ], ids=["arbeitet", "beendet", "hc_scheitert"])
    def test_wartet_nicht_keine_wartestelle_warnung_thema_trotzdem(self, abl, get):
        # GIVEN Sitzung arbeitet / ist beendet / hc scheitert / WHEN ablegen --fuer t4
        # THEN Exit 0, Thema, Grundlage und Labels entstehen, kein Feld wartestelle, WARNUNG auf STDERR (AC-4)
        r = ablegen(abl, frage_beet(fuer="t4"), get=get)
        assert "WARNUNG=Sitzung t4 wartet nicht" in r.stderr
        assert "wartestelle" not in thema_json(abl)
        assert (abl.entscheidungen / "g1.json").is_file()
        assert any(a[:2] == ["label", "t9"] and a[2].startswith("openspec.frage.g1=") for a in abl.hc_aufrufe())

    def test_ohne_fuer_keine_wartestelle_und_keine_warnung(self, abl):
        # GIVEN eigene Frage des Leitstands / WHEN ablegen ohne --fuer / THEN weder Wartestelle noch Warnung (AC-5)
        r = ablegen(abl, frage_beet())
        assert "wartestelle" not in thema_json(abl)
        assert "WARNUNG" not in r.stderr


# =================================================================================================
# Ablegender Leitstand, Vorschlag, entfallene Felder
# =================================================================================================

class TestAblegen:
    def test_thema_speichert_ablegenden_leitstand(self, abl):
        # GIVEN Leitstand am Terminal t6 / WHEN ablegen / THEN leitstand == "t6" (AC-5)
        ablegen(abl, frage_beet(), terminal="t6")
        assert thema_json(abl)["leitstand"] == "t6"

    def test_ablegen_setzt_vorschlag_offen(self, abl):
        # GIVEN neues Thema / WHEN ablegen / THEN vorschlag "offen"
        ablegen(abl, frage_beet())
        assert thema_json(abl)["vorschlag"] == "offen"

    def test_erneutes_ablegen_setzt_vorschlag_zurueck(self, abl):
        # GIVEN Thema mit altem Vorschlag (gewählt, verworfen, po_eingetragen) / WHEN erneut ablegen (neue id)
        # THEN vorschlag "offen", gewaehlt/verworfen/po_eingetragen weg (AC-7 zweiter Teil)
        ablegen(abl, frage_beet(ident="g1", fuer="t4"), get={"t4": sitzung("idle", 7)})
        schreibe(abl, lambda t: t.update(vorschlag="gewaehlt", gewaehlt="link", po_eingetragen=7,
                                         verworfen={"grund": "x", "zeit": 1}))
        ablegen(abl, frage_beet(ident="g2", fuer="t4"), get={"t4": sitzung("idle", 8)})
        t = thema_json(abl)
        assert t["vorschlag"] == "offen"
        for feld in ("gewaehlt", "verworfen", "po_eingetragen"):
            assert feld not in t, feld
        assert t["wartestelle"] == {"adresse": "t4", "turn": 8}

    def test_ablegen_schreibt_keine_pruef_felder_mehr(self, abl):
        # GIVEN neues Thema / WHEN ablegen / THEN weder geprueft noch gemahnt noch genannt (AC-10)
        ablegen(abl, frage_beet())
        t = thema_json(abl)
        for feld in ("geprueft", "gemahnt", "genannt"):
            assert feld not in t, feld

    def test_bestand_labels_werden_weiter_gesetzt(self, abl):
        # (Bestand: darf sich nicht ändern) GIVEN ablegen / THEN beide Labels am eigenen Terminal gesetzt
        ablegen(abl, frage_beet(), terminal="t6")
        gesetzt = [a[2].split("=")[0] for a in abl.hc_aufrufe() if a[:2] == ["label", "t6"]]
        assert "openspec.frage.g1" in gesetzt and "openspec.grundlage.g1" in gesetzt


# =================================================================================================
# AC-8: verwerfen
# =================================================================================================

class TestVerwerfen:
    def test_verwerfen_setzt_vorschlag_verlauf_und_leert_labels(self, abl):
        # GIVEN offenes Thema / WHEN verwerfen --grund / THEN vorschlag verworfen, verworfen{grund,zeit},
        # Verlaufseintrag Leitstand, Labels leer, VERWORFEN=<k>, zustand offen
        ablegen(abl, frage_beet(), terminal="t6")
        k = schluessel(abl)
        vor = time.time()
        r = abl.befehl("verwerfen", k, "--grund", "Der PO will es ganz anders.", terminal="t6")
        assert r.returncode == 0, r.stderr
        assert f"VERWORFEN={k}" in r.stdout
        t = thema_json(abl)
        assert t["vorschlag"] == "verworfen" and t["zustand"] == "offen"
        assert t["verworfen"]["grund"] == "Der PO will es ganz anders."
        assert "zeit" in t["verworfen"]
        assert verlauf(t)[-1]["von"] == "Leitstand"
        assert verlauf(t)[-1]["text"] == "Vorschlag verworfen: Der PO will es ganz anders."
        assert abl.geleert("openspec.frage.g1", "t6") and abl.geleert("openspec.grundlage.g1", "t6")
        assert time.time() >= vor

    @pytest.mark.parametrize("argv", [
        ["--grund", ""], [], ["--grund", "Zeile eins\nZeile zwei"],
    ], ids=["leer", "ohne_grund", "zeilenumbruch"])
    def test_verwerfen_ohne_brauchbaren_grund_fehler_nichts_geaendert(self, abl, argv):
        # GIVEN offenes Thema / WHEN verwerfen ohne / mit leerem / mehrzeiligem Grund / THEN FEHLER=, Exit 1, Thema unverändert
        ablegen(abl, frage_beet())
        k = schluessel(abl)
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        r = abl.befehl("verwerfen", k, *argv)
        assert r.returncode == 1 and "FEHLER=" in r.stderr
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_verwerfen_unbekanntes_thema_fehler(self, abl):
        # GIVEN kein Thema / WHEN verwerfen / THEN FEHLER=, Exit 1
        r = abl.befehl("verwerfen", "gibt-es-nicht", "--grund", "egal")
        assert r.returncode == 1 and "FEHLER=" in r.stderr

    def test_verwerfen_nicht_offenes_thema_fehler(self, abl):
        # GIVEN entschiedenes Thema / WHEN verwerfen / THEN FEHLER=, Exit 1
        ablegen(abl, frage_beet())
        assert abl.schliessen(SATZ).returncode == 0
        r = abl.befehl("verwerfen", schluessel(abl), "--grund", "zu spät")
        assert r.returncode == 1 and "FEHLER=" in r.stderr

    def test_nach_verwerfen_zeigt_neues_ablegen_wieder_vorschlag_offen(self, abl):
        # GIVEN verworfenes Thema / WHEN erneut ablegen / THEN vorschlag offen, verworfen weg (AC-7)
        ablegen(abl, frage_beet(ident="g1"))
        assert abl.befehl("verwerfen", schluessel(abl), "--grund", "Alles neu.").returncode == 0
        ablegen(abl, frage_beet(ident="g2"))
        t = thema_json(abl)
        assert t["vorschlag"] == "offen" and "verworfen" not in t


# =================================================================================================
# AC-6 / AC-7 / AC-9: Marken-Auswertung im Hook
# =================================================================================================

class TestMarkenAuswertung:
    def test_wahl_mit_exaktem_titel(self, hook, abl, protokoll):
        # GIVEN offenes Thema (Möglichkeit „Teilen per Link“) / WHEN „[Thema k] Ich wähle: Teilen per Link“
        # THEN vorschlag gewaehlt, gewaehlt link, Labels am Terminal des Hooks leer (AC-6)
        ablegen(abl, frage_beet())
        k = schluessel(abl)
        eingabe(hook, protokoll, marke(k, "Ich wähle: Teilen per Link"))
        t = thema_json(abl)
        assert t["vorschlag"] == "gewaehlt" and t["gewaehlt"] == "link"
        assert abl.geleert("openspec.frage.g1", "t9") and abl.geleert("openspec.grundlage.g1", "t9")

    def test_wahl_titel_wird_gestrippt(self, hook, abl, protokoll):
        # GIVEN offenes Thema / WHEN Titel mit Leerzeichen am Rand / THEN trotzdem gewählt (AC-6)
        ablegen(abl, frage_beet())
        eingabe(hook, protokoll, marke(schluessel(abl), "Ich wähle:   Nur mit Konto  "))
        assert thema_json(abl)["gewaehlt"] == "konto"

    @pytest.mark.parametrize("text", ["Keine davon", "keine davon", "KEINE DAVON", "  Keine davon  "])
    def test_keine_davon_verwirft(self, hook, abl, protokoll, text):
        # GIVEN offenes Thema / WHEN „[Thema k] keine davon“ (Schreibweise egal) / THEN vorschlag verworfen mit Standardgrund, Labels leer (AC-7)
        ablegen(abl, frage_beet())
        eingabe(hook, protokoll, marke(schluessel(abl), text))
        t = thema_json(abl)
        assert t["vorschlag"] == "verworfen"
        assert t["verworfen"]["grund"] == "Der PO hat keine der Möglichkeiten gewählt"
        assert abl.geleert("openspec.frage.g1", "t9")

    @pytest.mark.parametrize("text", [
        "Können Gäste den Plan auch ausdrucken?",
        "Ich wähle: Etwas ganz anderes",
        "Ich wähle: Teilen per",
        "Keine davon, aber was wäre mit Papier?",
    ], ids=["nachfrage", "unbekannter_titel", "titel_unvollstaendig", "keine_davon_mit_zusatz"])
    def test_andere_eingaben_mit_marke_aendern_vorschlag_nicht(self, hook, abl, protokoll, text):
        # GIVEN offenes Thema / WHEN Nachfrage oder „Ich wähle:“ mit unbekanntem Titel / THEN vorschlag offen, Labels bleiben (AC-9)
        ablegen(abl, frage_beet())
        eingabe(hook, protokoll, marke(schluessel(abl), text))
        t = thema_json(abl)
        assert t["vorschlag"] == "offen"
        assert "gewaehlt" not in t and "verworfen" not in t
        assert not abl.geleert("openspec.frage.g1", "t9")

    def test_nachfrage_wird_weiter_als_po_eintrag_gefuehrt(self, hook, abl, protokoll):
        # (Bestand: darf sich nicht ändern) GIVEN offenes Thema / WHEN Nachfrage mit Marke / THEN Eintrag „PO“
        ablegen(abl, frage_beet())
        eingabe(hook, protokoll, marke(schluessel(abl), "Können Gäste den Plan auch ausdrucken?"))
        assert verlauf(thema_json(abl))[-1]["von"] == "PO"

    @pytest.mark.parametrize("zustand", ["verworfen", "gewaehlt"])
    def test_nur_bei_vorschlag_offen(self, hook, abl, protokoll, zustand):
        # GIVEN Vorschlag schon verworfen / gewählt / WHEN „Ich wähle: …“ oder „Keine davon“ / THEN Vorschlagsfelder unverändert
        ablegen(abl, frage_beet())
        schreibe(abl, lambda t: t.update(vorschlag=zustand, **({"gewaehlt": "konto"} if zustand == "gewaehlt" else {})))
        k = schluessel(abl)
        eingabe(hook, protokoll, marke(k, "Ich wähle: Teilen per Link"))
        eingabe(hook, protokoll, marke(k, "Keine davon"))
        t = thema_json(abl)
        assert t["vorschlag"] == zustand
        assert t.get("gewaehlt") == ("konto" if zustand == "gewaehlt" else None)
        assert "verworfen" not in t

    def test_unbekannte_marke_ohne_wirkung(self, hook, abl, protokoll):
        # (Bestand: darf sich nicht ändern) GIVEN Marke eines unbekannten Themas / WHEN Hook / THEN kein Fehler, Thema unverändert
        ablegen(abl, frage_beet())
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        eingabe(hook, protokoll, marke("beispiel-812-gibt-es-nicht", "Keine davon"))
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-2: Eintrag „PO“ aus der Arbeitssitzung
# =================================================================================================

class TestEintragAusArbeitssitzung:
    @pytest.fixture
    def arbeit(self, hook, abl, monkeypatch):
        """Thema, gebunden an t4 (wartet, turn 7); der Hook läuft danach am Terminal t4 (kein Leitstand)."""
        def lege(fuer="t4", turn=7):
            ablegen(abl, frage_beet(fuer=fuer), get={fuer: sitzung("idle", turn)})
            monkeypatch.setenv("HC_TERMINAL_ID", "t4")
        return lege

    @pytest.mark.parametrize("fuer", ["t4", "mbp/t4"])
    def test_antwort_wird_po_eintrag_mit_turn(self, hook, abl, protokoll, arbeit, fuer):
        # GIVEN offenes Thema mit wartestelle t4 (auch mbp/t4), Hook in t4 ohne Leitstand-Rolle
        # WHEN der PO dort ohne Marke antwortet / THEN Eintrag „PO“ mit dem Text, po_eingetragen == turn (AC-2)
        arbeit(fuer)
        eingabe(hook, protokoll, "Ja, nimm den Link.")
        t = thema_json(abl)
        assert verlauf(t)[-1]["von"] == "PO" and text_von(verlauf(t)[-1]) == "Ja, nimm den Link."
        assert t["po_eingetragen"] == 7

    def test_je_wartestelle_nur_einmal(self, hook, abl, protokoll, arbeit):
        # GIVEN Eintrag zu turn 7 geschrieben / WHEN zweite Eingabe, turn weiter 7 / THEN kein zweiter Eintrag (AC-2)
        arbeit()
        eingabe(hook, protokoll, "Ja, nimm den Link.")
        n = len(verlauf(thema_json(abl)))
        eingabe(hook, protokoll, "Und noch etwas.")
        assert len(verlauf(thema_json(abl))) == n

    def test_neue_wartestelle_neuer_eintrag(self, hook, abl, protokoll, arbeit):
        # GIVEN Eintrag zu turn 7 / WHEN erneut abgelegt (turn 9) und der PO antwortet wieder / THEN zweiter Eintrag (AC-2)
        arbeit()
        eingabe(hook, protokoll, "Ja, nimm den Link.")
        ablegen(abl, frage_beet(ident="g2", fuer="t4"), get={"t4": sitzung("idle", 9)})
        eingabe(hook, protokoll, "Doch lieber Konto.")
        t = thema_json(abl)
        assert text_von(verlauf(t)[-1]) == "Doch lieber Konto." and t["po_eingetragen"] == 9

    @pytest.mark.parametrize("prompt", ["", "<system-reminder>Hinweis</system-reminder>",
                                        "<hc from=\"t2\">Nachricht</hc>"], ids=["leer", "fremd", "hc_nachricht"])
    def test_leere_und_fremde_eingabe_ohne_eintrag(self, hook, abl, protokoll, arbeit, prompt):
        # GIVEN wie oben / WHEN leere oder fremde Eingabe (FREMD) / THEN kein Eintrag, po_eingetragen nicht gesetzt (AC-2)
        arbeit()
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        eingabe(hook, protokoll, prompt)
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_andere_adresse_ohne_eintrag(self, hook, abl, protokoll, arbeit, monkeypatch):
        # GIVEN Thema an t4 gebunden / WHEN der PO in t5 antwortet / THEN kein Eintrag (AC-2)
        arbeit()
        monkeypatch.setenv("HC_TERMINAL_ID", "t5")
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        eingabe(hook, protokoll, "Ja, nimm den Link.")
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_thema_ohne_wartestelle_ohne_eintrag(self, hook, abl, protokoll, monkeypatch):
        # GIVEN Thema ohne wartestelle (Sitzung arbeitete) / WHEN Eingabe in t4 / THEN kein Eintrag (AC-12)
        ablegen(abl, frage_beet(fuer="t4"), get={"t4": sitzung("working", 7)})
        monkeypatch.setenv("HC_TERMINAL_ID", "t4")
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        eingabe(hook, protokoll, "Ja, nimm den Link.")
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-13: schliessen --wahl
# =================================================================================================

class TestSchliessenWahl:
    def schliesse(self, abl, *extra):
        return abl.befehl("schliessen", "--ticket", TICKET, "--thema", BEET, "--satz", SATZ, *extra)

    def test_wahl_wird_gespeichert(self, abl):
        # GIVEN offenes Thema / WHEN schliessen --wahl konto / THEN entschieden mit wahl konto
        ablegen(abl, frage_beet())
        r = self.schliesse(abl, "--wahl", "konto")
        assert r.returncode == 0, r.stderr
        t = thema_json(abl)
        assert t["zustand"] == "entschieden" and t["wahl"] == "konto"

    def test_ohne_wahl_gilt_gewaehlt(self, hook, abl, protokoll):
        # GIVEN der PO wählte im Cockpit „Nur mit Konto“ / WHEN schliessen ohne --wahl / THEN wahl == gewaehlt
        ablegen(abl, frage_beet())
        eingabe(hook, protokoll, marke(schluessel(abl), "Ich wähle: Nur mit Konto"))
        r = self.schliesse(abl)
        assert r.returncode == 0, r.stderr
        assert thema_json(abl)["wahl"] == "konto"

    def test_unbekannte_id_fehler_thema_bleibt_offen(self, abl):
        # GIVEN offenes Thema / WHEN --wahl mit unbekannter id / THEN FEHLER=, Exit 1, nichts geschrieben, kein Kommentar
        ablegen(abl, frage_beet())
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        r = self.schliesse(abl, "--wahl", "gibt-es-nicht")
        assert r.returncode == 1 and "FEHLER=" in r.stderr
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher
        assert abl.gh_aufrufe() == []

    def test_ohne_wahl_und_ohne_gewaehlt_kein_feld(self, abl):
        # (Bestand: darf sich nicht ändern) GIVEN schliessen ohne --wahl, nichts gewählt / THEN entschieden, kein Feld wahl
        ablegen(abl, frage_beet())
        assert self.schliesse(abl).returncode == 0
        t = thema_json(abl)
        assert t["zustand"] == "entschieden" and "wahl" not in t


# =================================================================================================
# AC-10: geprueft ohne Wirkung
# =================================================================================================

class TestGeprueft:
    def test_geprueft_gibt_aus_und_aendert_nichts(self, abl):
        # GIVEN offenes Thema / WHEN geprueft <k> / THEN GEPRUEFT=<k>, thema.json byte-gleich
        ablegen(abl, frage_beet())
        k = schluessel(abl)
        vorher = (abl.ordner_von(BEET) / "thema.json").read_bytes()
        r = abl.befehl("geprueft", k)
        assert r.returncode == 0 and f"GEPRUEFT={k}" in r.stdout
        assert (abl.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-10 / AC-11: leitstand_warten.themen_erledigen
# =================================================================================================

STUNDE = 3600


@pytest.fixture
def takt(abl, monkeypatch):
    """In-process-Aufruf von themen_erledigen mit Attrappen (gh beantwortet `issue view` aus FAKE_GH_STATE)."""
    abl.gh.write_text(GH_FAKE_1489, encoding="utf-8")
    monkeypatch.setenv("GH", str(abl.gh))
    monkeypatch.setenv("FAKE_GH_LOG", str(abl.gh_log))
    monkeypatch.setenv("HC_TERMINAL_ID", "t1")
    import leitstand_warten  # noqa: PLC0415

    def runde(stand=None, gelesen=None, projekt=frozenset({"beispiel"})):
        return leitstand_warten.themen_erledigen(stand or {}, gelesen if gelesen is not None else {"": {}}, "t1",
                                                 projekt=projekt)
    return runde


class TestLeitstandWarten:
    def test_altes_offenes_thema_keine_meldung_keine_felder(self, abl, takt):
        # GIVEN offenes, an t4 gebundenes Thema, 5 Stunden alt, Sitzung t4 nicht mehr im Lesestand
        # WHEN der Leitstand-Takt läuft (auch zweimal) / THEN keine 4-Stunden-, keine „selbst schliessen“-Meldung,
        # weder gemahnt noch genannt geschrieben (AC-10)
        ablegen(abl, frage_beet(fuer="t4"), get={"t4": sitzung("idle", 7)})

        def altern(t):
            t["abgelegt"] = time.time() - 5 * STUNDE
        schreibe(abl, altern)
        zeilen = takt() + takt()
        text = "\n".join(zeilen)
        assert "4 Stunden" not in text and "selbst schliessen" not in text
        t = thema_json(abl)
        assert "gemahnt" not in t and "genannt" not in t and t["zustand"] == "offen"

    def _projekt(self, tmp_path, name, nr, wann):
        """Projekt-Hauptordner mit Zustandsdatei, in der der PO freigegeben hat; liefert den Worktree-Pfad."""
        haupt = tmp_path / name
        wf_ordner = haupt / ".claude" / "workflows"
        wf_ordner.mkdir(parents=True)
        (wf_ordner / f"thema-{nr}.json").write_text(json.dumps({
            "name": f"thema-{nr}", "current_phase": "phase4_approved", "issue_number": nr,
            "approvals": [{"gate": "spec", "by": "po", "at": wann}]}), encoding="utf-8")
        return haupt / ".claude" / "worktrees" / f"issue-{nr}-x"

    def test_freigabe_beleg_nur_fuer_themen_des_eigenen_projekts(self, abl, takt, tmp_path):
        # GIVEN zwei offene Themen (beispiel#812 und fremd#5), beide mit Freigabe des PO in ihrem Projekt
        # WHEN der Takt des Leitstands für Projekt „beispiel“ läuft / THEN nur das eigene wird erledigt und
        # gemeldet; das fremde bleibt byte-gleich und unerwähnt (AC-11)
        ablegen(abl, frage_beet(fuer="t4"), get={"t4": sitzung("idle", 7)})
        ablegen(abl, frage_link(ticket="fremd#5", thema="Fremdes Thema", ident="g2", **{"--fuer": "t8"}),
                get={"t8": sitzung("idle", 2)})
        spaeter = (datetime.now() + timedelta(hours=1)).isoformat(timespec="seconds")
        eigen = self._projekt(tmp_path, "beispiel", 812, spaeter)
        fremd = self._projekt(tmp_path, "fremd", 5, spaeter)
        fremd_vorher = (abl.ordner_von("Fremdes Thema") / "thema.json").read_bytes()
        gelesen = {"": {"t4": {"cwd": str(eigen), "wartet": None}, "t8": {"cwd": str(fremd), "wartet": None}}}
        zeilen = takt(gelesen=gelesen)
        text = "\n".join(zeilen)
        assert thema_json(abl)["zustand"] == "erledigt"
        assert "der PO hat dort freigegeben" in text and "Beetplan teilen" in text
        assert "Fremdes Thema" not in text
        assert (abl.ordner_von("Fremdes Thema") / "thema.json").read_bytes() == fremd_vorher

    def test_ticketabgleich_nur_fuer_themen_des_eigenen_projekts(self, abl, takt, monkeypatch):
        # GIVEN zwei offene Themen (beispiel#812, fremd#5), beide Tickets in GitHub geschlossen
        # WHEN der Takt für Projekt „beispiel“ läuft / THEN nur das eigene wird erledigt, das fremde bleibt offen (AC-11)
        ablegen(abl, frage_beet())
        ablegen(abl, frage_link(ticket="fremd#5", thema="Fremdes Thema", ident="g2"))
        fremd_vorher = (abl.ordner_von("Fremdes Thema") / "thema.json").read_bytes()
        monkeypatch.setenv("FAKE_GH_STATE", "CLOSED")
        zeilen = takt()
        assert thema_json(abl)["zustand"] == "erledigt"
        assert (abl.ordner_von("Fremdes Thema") / "thema.json").read_bytes() == fremd_vorher
        assert "Fremdes Thema" not in "\n".join(zeilen)
