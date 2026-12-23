"""Cockpit-Seite der Entscheidungskarten live (#1502, Spec docs/specs/fast/entscheidungskarten-live-1502.md, Abschnitt 3).

Logik über node aus themen.js und entscheidungen.js; main.js per Quelltext-Prüfung und das Leseskript
THEMEN_LESEN mit einer hc-Attrappe. Nur erfundene Daten, nie echtes hc.

Annahmen (legen den Vertrag fest):

* `live` kommt je Thema im rohen Datensatz mit: roh = { <rechner>: [ { schluessel, text, live } ] }. `live` steht neben
  `schluessel`/`text` (nicht im Thema-JSON); `zeilen` findet ihn am Datensatz zum Thema.
  Mit Wartestelle: live = {state, turn, status} (status ist der String aus `hc get`.status.state, z. B. "idle");
  ohne `fuer`: live = {state, rolle}; Fehler: null.
* Das Thema nennt die Arbeitssitzung in `fuer` und die Wartestelle in `wartestelle: {adresse, turn}`;
  `leitstand` nennt den ablegenden Leitstand.
* `wartetAufPO(d, live)` bekommt das geparste Thema (nicht den Datensatz) und `live`.
* Jede offene Zeile hat `grundlage` (Feld `grundlage` des Themas). `weg` ist ein Array oder Set von
  "<rechner>/<schlüssel>/<grundlage>"; `zeilen(roh, jetzt, vorn, weg)`.
* „Für dich entschieden“: Zeilen haben zusätzlich `titel` ("<Thema>: <Titel der Wahl>" bzw. "<Thema>") neben `satz`
  (unverändert, klein darunter).
* `lebend` bei `stapel`: Array/Set der Grundlage-Kennungen (die Zeit hinter `openspec.frage.`).

Bereits grün (Absicherung „Was darf sich nicht ändern“) sind die mit ABSICHERUNG markierten Tests.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from test_herdr_app_cockpit_1229 import CORE, JETZT as JETZT_STAPEL, NODE, braucht_node as braucht_node_1229, sitzung, FRAGE, GELESEN
from test_herdr_app_uebersicht_1380 import (  # noqa: F401
    COCKPIT, JETZT, MAIN, SCHLUESSEL_A, SCHLUESSEL_B, braucht_node, datei, entschieden, js, offen,
)

SCHLUESSEL_C = "beispiel-812-farbe-wahl-123abc"


def live_fuer(**mehr):
    return {"state": "running", "turn": 7, "status": "idle", **mehr}


def thema(**mehr):
    """Offenes Thema einer Arbeitssitzung, das auf Zug 7 wartet."""
    return offen(**{"fuer": "imac/t3", "wartestelle": {"adresse": "t3", "turn": 7}, "leitstand": "t6", **mehr})


def eigene_frage(**mehr):
    return offen(leitstand="t6", **mehr)


def warte(js, d, live):
    return js("return th.wartetAufPO(d.d, d.live);", d=d, live=live)


def zeilen(js, roh, vorn=None, weg=None):
    return js("return th.zeilen(d.roh, jetzt, d.vorn, d.weg === null ? undefined : new Set(d.weg));", roh=roh, vorn=vorn, weg=weg)


def roh_mit(d, live, schluessel=SCHLUESSEL_A):
    return {"imac": [{**datei(schluessel, d), "live": live}]}


# --- wartetAufPO (AC-1, AC-2, AC-3, AC-5, AC-12) ------------------------------------------------------------

@braucht_node
class TestWartetAufPO:
    def test_ac1_wartende_sitzung_gleicher_zug(self, js):
        # GIVEN Thema mit fuer, Wartestelle Zug 7 / WHEN live idle, Zug 7 / THEN wahr
        assert warte(js, thema(), live_fuer()) is True

    @pytest.mark.parametrize("status", ["done", "blocked"])
    def test_ac1_done_und_blocked_warten_auch(self, js, status):
        assert warte(js, thema(), live_fuer(status=status)) is True

    def test_ac3_arbeitende_sitzung_wartet_nicht(self, js):
        assert warte(js, thema(), live_fuer(status="working")) is False

    def test_ac2_neuer_zug_beendet_die_karte(self, js):
        # GIVEN Wartestelle Zug 7 / WHEN die Sitzung Zug 8 hat (PO hat dort geantwortet) / THEN falsch
        assert warte(js, thema(), live_fuer(turn=8)) is False

    def test_ac3_gone_und_fehlendes_live(self, js):
        assert warte(js, thema(), live_fuer(state="gone")) is False
        assert warte(js, thema(), None) is False

    def test_ac3_wartestelle_turn_keine_zahl(self, js):
        assert warte(js, thema(wartestelle={"adresse": "t3", "turn": "7"}), live_fuer()) is False
        assert warte(js, thema(wartestelle={"adresse": "t3"}), live_fuer()) is False

    def test_ac5_eigene_frage_des_leitstands_laeuft(self, js):
        assert warte(js, eigene_frage(), {"state": "running", "rolle": "leitstand"}) is True

    def test_ac5_eigene_frage_verliert_rolle_oder_endet(self, js):
        assert warte(js, eigene_frage(), {"state": "running", "rolle": "arbeit"}) is False
        assert warte(js, eigene_frage(), {"state": "running"}) is False
        assert warte(js, eigene_frage(), {"state": "gone", "rolle": "leitstand"}) is False
        assert warte(js, eigene_frage(), None) is False

    @pytest.mark.parametrize("vorschlag", ["gewaehlt", "verworfen"])
    def test_ac6_ac7_vorschlag_entschieden_oder_verworfen_ist_keine_karte(self, js, vorschlag):
        assert warte(js, thema(vorschlag=vorschlag), live_fuer()) is False
        assert warte(js, eigene_frage(vorschlag=vorschlag), {"state": "running", "rolle": "leitstand"}) is False

    def test_ac7_vorschlag_offen_oder_fehlend_zaehlt(self, js):
        assert warte(js, thema(vorschlag="offen"), live_fuer()) is True
        assert warte(js, thema(), live_fuer()) is True

    @pytest.mark.parametrize("zustand", ["entschieden", "erledigt"])
    def test_zustand_nicht_offen_ist_keine_karte(self, js, zustand):
        assert warte(js, {**thema(), "zustand": zustand}, live_fuer()) is False

    def test_ac12_altes_thema_ohne_wartestelle_und_leitstand(self, js):
        # GIVEN Thema von vor #1502 / WHEN ein Leitstand laeuft / THEN keine Karte (im Zweifel weg)
        assert warte(js, offen(), {"state": "running", "rolle": "leitstand"}) is False
        assert warte(js, offen(), live_fuer()) is False


# --- zeilen (AC-1, AC-3, AC-6, AC-7, AC-10, AC-12) ------------------------------------------------------------

@braucht_node
class TestZeilen:
    def test_ac1_nur_wartende_themen_sind_offen(self, js):
        roh = {"imac": [{**datei(SCHLUESSEL_A, thema()), "live": live_fuer()},
                        {**datei(SCHLUESSEL_B, thema()), "live": live_fuer(status="working")},
                        {**datei(SCHLUESSEL_C, thema()), "live": None}]}
        assert [x["schluessel"] for x in zeilen(js, roh)["offen"]] == [SCHLUESSEL_A]

    def test_ac12_ohne_live_und_altes_thema_keine_zeile(self, js):
        assert zeilen(js, {"imac": [datei(SCHLUESSEL_A, offen())]})["offen"] == []
        assert zeilen(js, roh_mit(offen(), {"state": "running", "rolle": "leitstand"}))["offen"] == []

    def test_po_meldung_entschieden_durch_po_ist_keine_karte_auch_fremdes_projekt(self, js):
        # PO 2026-12-23: „Die Fragen bleiben stehen, auch wenn sie schon geklärt sind“ (henemm-buchfuhrung#22).
        # Thema auf fremdem Rechner, zustand=entschieden von PO, Sitzung wartet noch (live) → weder offen noch „Für dich entschieden“.
        fremd = {"mbp": [{**datei(SCHLUESSEL_A, {**thema(), "zustand": "entschieden", "entschieden_von": "PO",
                                                 "entschieden": "2026-12-23 10:30"}), "live": live_fuer()},
                         {**datei(SCHLUESSEL_B, {**eigene_frage(), "zustand": "entschieden", "entschieden_von": "PO"}),
                          "live": {"state": "running", "rolle": "leitstand"}}]}
        z = zeilen(js, fremd)
        assert z["offen"] == [] and z["entschieden"] == []

    def test_po_meldung_thema_weg_oder_label_weg_ist_keine_karte(self, js):
        assert zeilen(js, {"mbp": []}) == {"offen": [], "entschieden": []}
        assert zeilen(js, {"mbp": [{"schluessel": SCHLUESSEL_A, "text": None, "live": live_fuer()}]})["offen"] == []

    def test_ac10_aelter_als_4_stunden_bleibt_sichtbar(self, js):
        x, = zeilen(js, roh_mit(thema(minuten=5 * 60), live_fuer()))["offen"]
        assert x["schluessel"] == SCHLUESSEL_A and x["wartet"] == 5 * 3600 * 1000

    def test_ac10_geprueft_blendet_nicht_mehr_aus(self, js):
        alt = JETZT / 1000 - 10 * 3600
        assert len(zeilen(js, roh_mit(thema(minuten=600, geprueft=alt), live_fuer()))["offen"]) == 1

    def test_jede_offene_zeile_traegt_grundlage(self, js):
        x, = zeilen(js, roh_mit(thema(), live_fuer()))["offen"]
        assert x["grundlage"] == "g1"

    def test_ac6_ac7_weg_blendet_die_zeile_sofort_aus(self, js):
        roh = {"imac": [{**datei(SCHLUESSEL_A, thema()), "live": live_fuer()},
                        {**datei(SCHLUESSEL_B, thema()), "live": live_fuer()}]}
        z = zeilen(js, roh, weg=[f"imac/{SCHLUESSEL_A}/g1"])
        assert [x["schluessel"] for x in z["offen"]] == [SCHLUESSEL_B]

    def test_ac7_weg_gilt_nur_fuer_diese_grundlage(self, js):
        # GIVEN Zeile weg / WHEN der Leitstand neu ablegt (neue Grundlage) / THEN erscheint die Karte wieder
        z = zeilen(js, roh_mit({**thema(), "grundlage": "g2"}, live_fuer()), weg=[f"imac/{SCHLUESSEL_A}/g1"])
        assert [x["grundlage"] for x in z["offen"]] == ["g2"]
        assert len(zeilen(js, roh_mit(thema(), live_fuer()), weg=[f"andere/{SCHLUESSEL_A}/g1"])["offen"]) == 1

    def test_absicherung_zeilen_ohne_weg_funktioniert(self, js):
        # ABSICHERUNG (grün): Aufruf ohne vierten Parameter bleibt erlaubt
        assert len(zeilen(js, roh_mit(thema(), live_fuer()))["offen"]) == 1


# --- „Für dich entschieden“ (AC-13) ---------------------------------------------------------------------------

@braucht_node
class TestEntschieden:
    def zeile(self, js, **mehr):
        x, = zeilen(js, {"imac": [datei(SCHLUESSEL_B, {**entschieden(von="Leitstand"), **mehr})]})["entschieden"]
        return x

    def test_ac13_wahl_nennt_titel_der_moeglichkeit(self, js):
        x = self.zeile(js, wahl="konto")
        assert x["titel"] == "Link gültig: Nur mit Konto" and x["satz"] == "Der Link gilt 30 Tage."

    def test_ac13_ohne_wahl_ist_das_thema_der_titel(self, js):
        x = self.zeile(js)
        assert x["titel"] == "Link gültig" and x["satz"] == "Der Link gilt 30 Tage."

    def test_ac13_unbekannte_wahl_wie_ohne_wahl(self, js):
        assert self.zeile(js, wahl="gibt-es-nicht")["titel"] == "Link gültig"

    def test_absicherung_satz_und_ticket_bleiben(self, js):
        # ABSICHERUNG (grün): bisherige Felder
        x = self.zeile(js)
        assert (x["satz"], x["ticket"], x["thema"]) == ("Der Link gilt 30 Tage.", "beispiel#812", "Link gültig")


# --- keineText (AC-7) -----------------------------------------------------------------------------------------

@braucht_node
class TestKeineText:
    def test_ac7_text(self, js):
        assert js("return th.keineText(d.s);", s=SCHLUESSEL_A) == f"[Thema {SCHLUESSEL_A}] Keine davon"


# --- stapel mit lebend (AC-1, AC-3) ---------------------------------------------------------------------------

@pytest.fixture
def ejs(tmp_path):
    for name, quelle in {"entscheidungen.js": "openspec-cockpit/entscheidungen.js", "modell.js": "openspec-cockpit/modell.js",
                         "backlog.js": "openspec-cockpit/backlog.js", "balken.js": "openspec-cockpit/balken.js",
                         "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as e from './entscheidungen.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT_STAPEL};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


KARTE_ID = "1700000000"
OPTION = "{ jetzt, lebend: d.lebend === null ? undefined : new Set(d.lebend) }"
STAPEL = f"return e.stapel(d.s, d.lesen ?? {{}}, {OPTION}).map(x => ({{ label: x.label ?? null, art: x.art, dialog: x.dialog }}));"


def label_sitzung():
    return sitzung("t6", status="working", report=None, **{f"frage.{KARTE_ID}": "Soll der Gutschein im Sale gelten?"})


@braucht_node_1229
class TestStapelLebend:
    def test_ac1_karte_nur_wenn_lebend_die_id_enthaelt(self, ejs):
        k, = ejs(STAPEL, s=[label_sitzung()], lebend=[KARTE_ID])
        assert k["label"] == f"openspec.frage.{KARTE_ID}"

    def test_ac3_lebend_ohne_die_id_keine_karte(self, ejs):
        assert ejs(STAPEL, s=[label_sitzung()], lebend=["1700000099"]) == []
        assert ejs(STAPEL, s=[label_sitzung()], lebend=[]) == []

    def test_ac3_fehlt_lebend_keine_karte(self, ejs):
        assert ejs(STAPEL, s=[label_sitzung()], lebend=None) == []

    def test_absicherung_dialog_bleibt_ohne_lebend(self, ejs):
        # ABSICHERUNG (grün): Dialog-Karte unabhängig von lebend
        k, = ejs(STAPEL, s=[sitzung(report=FRAGE)], lesen=GELESEN, lebend=None)
        assert k["dialog"] is True

    def test_absicherung_fusszeilen_karte_bleibt_ohne_lebend(self, ejs):
        # ABSICHERUNG (grün): `eintrag` aus Label turn=du / next=approved, kein Abgelegtes
        s = sitzung("t2", status="idle", report=None, next="approved")
        s["terminal"]["labels"]["openspec.turn"] = "du"  # `turn` ist bei sitzung() schon ein Parameter
        k, = ejs(STAPEL, s=[s], lebend=None)
        assert k["label"] is None and k["art"] == "Freigabe"


# --- main.js, Quelltext (AC-6, AC-7) --------------------------------------------------------------------------

def main_text():
    return MAIN.read_text(encoding="utf-8")


def themen_lesen_quelle():
    t = main_text()
    m = re.search(r"const THEMEN_LESEN = (\[.*?\]\.join\(\"\\n\"\));", t, re.S)
    assert m, "THEMEN_LESEN nicht gefunden"
    return m.group(1)


class TestMainQuelltext:
    def test_ac1_leseskript_ruft_hc_get_mit_zeitgrenze_5s(self):
        q = themen_lesen_quelle()
        assert "get" in q and "--json" in q
        assert re.search(r"timeout\s*=\s*5\b", q)

    def test_ac1_leseskript_findet_hc_ueber_env_pfad_und_local_bin(self):
        q = themen_lesen_quelle()
        assert "HC" in q and "which" in q and ".local/bin/hc" in q

    def test_ac1_leseskript_liefert_live_mit(self):
        assert "'live'" in themen_lesen_quelle() or '"live"' in themen_lesen_quelle()

    def test_ac7_knopf_keine_davon_in_zeile_und_ansicht(self):
        t = main_text()
        assert t.count("Keine davon") >= 2
        assert "keineText" in t and re.search(r"import \{[^}]*keineText[^}]*\} from \"\./themen\.js\"", t)

    def test_ac6_ac7_klick_merkt_zeile_in_weg(self):
        t = main_text()
        assert re.search(r"this\.themaWeg\b|this\.weggeklickt\b|this\.themenWeg\b", t) or t.count("grundlage") >= 2
        assert re.search(r"themenZeilen\([^)]*,\s*this\.\w*[Ww]eg\w*\)", t), "zeilen bekommt `weg` als vierten Parameter"

    def test_ac1_stapel_bekommt_lebend(self):
        assert re.search(r"lebend\s*[:,]", main_text())

    def test_absicherung_nachfragen_knopf_bleibt(self):
        # ABSICHERUNG (grün)
        assert "Nachfragen" in main_text() and "Ich wähle" in main_text() or "wahlText" in main_text()


# --- Leseskript mit hc-Attrappe (AC-1, AC-3, AC-5) ------------------------------------------------------------

@pytest.fixture
def lesen(tmp_path):
    """Führt THEMEN_LESEN (aus main.js, per node ausgegeben) mit Wegwerf-Themenordner und hc-Attrappe aus."""
    skript = tmp_path / "themen_lesen.py"
    r = subprocess.run([NODE, "-e", f"console.log({themen_lesen_quelle()})"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    skript.write_text(r.stdout, encoding="utf-8")
    ordner, log = tmp_path / "themen", tmp_path / "hc.log"
    ordner.mkdir()
    hc = tmp_path / "hc"
    hc.write_text(f"#!{sys.executable}\nimport json, os, sys\n"
                  f"open({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                  "if os.environ.get('HC_FEHLER'): sys.exit(3)\n"
                  "if sys.argv[2] == 't3': print(json.dumps({'state': 'running', 'turn': 7, 'status': {'state': 'idle'}}))\n"
                  "else: print(json.dumps({'state': 'running', 'status': {'state': 'working'}, 'labels': {'openspec.rolle': 'leitstand'}}))\n",
                  encoding="utf-8")
    hc.chmod(0o755)

    def lauf(themen, **extra):
        for schluessel, d in themen.items():
            (ordner / schluessel).mkdir(exist_ok=True)
            (ordner / schluessel / "thema.json").write_text(json.dumps(d), encoding="utf-8")
        env = dict(os.environ, OPENSPEC_THEMEN_DIR=str(ordner), HC=str(hc), HOME=str(tmp_path), **extra)
        r = subprocess.run([sys.executable, str(skript)], capture_output=True, text=True, timeout=60, env=env)
        assert r.returncode == 0, r.stderr
        aufrufe = [json.loads(z) for z in log.read_text().splitlines()] if log.exists() else []
        return {x["schluessel"]: x for x in json.loads(r.stdout)}, aufrufe
    return lauf


class TestLeseskript:
    def test_ac1_wartestelle_liefert_live_der_arbeitssitzung(self, lesen):
        # GIVEN Thema mit Wartestelle t3 / WHEN gelesen / THEN live = {state, turn, status}
        erg, aufrufe = lesen({SCHLUESSEL_A: thema()})
        assert erg[SCHLUESSEL_A]["live"] == {"state": "running", "turn": 7, "status": "idle"}
        assert ["get", "t3", "--json"] in aufrufe

    def test_ac5_eigene_frage_liefert_state_und_rolle(self, lesen):
        erg, aufrufe = lesen({SCHLUESSEL_A: eigene_frage()})
        assert erg[SCHLUESSEL_A]["live"] == {"state": "running", "rolle": "leitstand"}
        assert ["get", "t6", "--json"] in aufrufe  # Terminal aus dem Feld `leitstand`

    def test_ac3_hc_scheitert_live_null(self, lesen):
        erg, _ = lesen({SCHLUESSEL_A: thema()}, HC_FEHLER="1")
        assert erg[SCHLUESSEL_A]["live"] is None

    def test_kein_hc_aufruf_fuer_nicht_offene_oder_entschiedene_vorschlaege(self, lesen):
        erg, aufrufe = lesen({SCHLUESSEL_A: {**thema(), "zustand": "entschieden"}, SCHLUESSEL_B: thema(vorschlag="gewaehlt"),
                              SCHLUESSEL_C: thema(vorschlag="verworfen")})
        assert aufrufe == []
        assert all(not x.get("live") for x in erg.values())
