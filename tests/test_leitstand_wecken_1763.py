"""Leitstand wird geweckt, wenn sein Ziel steht oder der PO nicht antwortet (#1763).

Zugende und Hintergrundprogramm laufen als eigene Prozesse gegen eine `hc`-Attrappe; Zeit
vergeht, indem der gespeicherte Zustand zurückdatiert wird. Alle Daten sind erfunden.
"""

import json
import subprocess
import sys
import time
from datetime import datetime, timezone

import pytest

from test_leitstand_auslasten_1560 import FREI, UNFREI, AuslastWelt, _gh
from test_leitstand_po_1763 import FRAGE, HOOKS, NUR_OFFEN, SPERRE

sys.path.insert(0, str(HOOKS))
from leitstand_wecken import push_faellig  # noqa: E402

DU = f"Der Umbau ist fertig.\n\n❗ Du: {FRAGE}"
ANDERE = "Fertig.\n\n❗ Du: Welche Farbe bekommt der Knopf?"
ZEITEN = ("seit", "stop", "push_zeit", "push")


class WeckWelt(AuslastWelt):
    def __init__(self, tmp):
        super().__init__(tmp)
        self.protokoll = tmp / "t.jsonl"
        self.protokoll.write_text("")
        self.leitstand("done")

    def leitstand(self, status):
        self.setze("lokal", "t1", status, labels={"openspec.rolle": "leitstand"})

    @property
    def datei(self):
        return self.home / ".claude" / "openspec-leitstand" / "t1.po.json"

    @property
    def zustand(self):
        return json.loads(self.datei.read_text())

    def stop(self, antwort, **extra):
        r = subprocess.run(
            [sys.executable, str(HOOKS / "leitstand_warte_hinweis.py")], capture_output=True, text=True,
            cwd=self.projekt, env=self.umgebung, timeout=30, input=json.dumps({
                "hook_event_name": "Stop", "transcript_path": str(self.protokoll), "cwd": str(self.projekt),
                "last_assistant_message": antwort, **extra}))
        assert "Traceback" not in r.stderr
        return r.stderr if r.returncode == 2 else ""

    def eingabe(self, prompt):
        subprocess.run([sys.executable, str(HOOKS / "leitstand_auftrag.py")], cwd=self.projekt, env=self.umgebung,
                       input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "s", "prompt": prompt}),
                       capture_output=True, text=True, timeout=30)

    def spaeter(self, minuten):
        z = self.zustand
        for k in ZEITEN:
            if k in z:
                z[k] -= minuten * 60
        if z.get("geweckt"):
            z["geweckt"][0] -= minuten * 60
        if z.get("gemeldet"):
            z["gemeldet"] = [t - minuten * 60 for t in z["gemeldet"]]
        self.datei.write_text(json.dumps(z))

    def push(self, **ergebnis):
        """Aufzeichnung eines PushNotification-Aufrufs, Aufbau wie in Claude Code 2.1.353."""
        wann = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        with open(self.protokoll, "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": wann, "message": {"content": [
                {"type": "tool_use", "id": wann, "name": "PushNotification", "input": {}}]}}) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": wann, "toolUseResult": ergebnis, "message": {
                "content": [{"type": "tool_result", "tool_use_id": wann, "content": "x"}]}}) + "\n")

    def weckt(self):
        code, _, err = self.ende()
        assert code == 2
        return err

    def stumm(self, runden=12):
        p = self.start()
        self.still(p, runden)
        ruhig = p.poll() is None
        p.kill()
        p.communicate()
        return ruhig


@pytest.fixture
def welt(tmp_path):
    w = WeckWelt(tmp_path)
    yield w
    for p in w.proz:
        if p.poll() is None:
            p.kill()
            p.communicate()


# --- Frage ohne Antwort ---------------------------------------------------------------

def test_frage_wird_nach_frist_einmal_und_nach_drei_stunden_ein_zweites_mal_gemeldet(welt):
    assert welt.stop(DU) == ""
    welt.spaeter(4)
    assert welt.stumm()
    welt.spaeter(2)
    err = welt.weckt()
    assert "PushNotification" in err and FRAGE in err and "seit 6 Min" in err
    welt.push(pushSent=True)
    assert welt.stop(DU) == ""
    welt.spaeter(150)
    assert welt.stumm()
    welt.spaeter(40)
    assert "PushNotification" in welt.weckt()
    welt.push(pushSent=True)
    welt.stop(DU)
    welt.spaeter(600)
    assert welt.stumm()          # nie ein drittes Mal


def test_frage_wird_auch_waehrend_anderer_arbeit_gemeldet(welt):
    welt.leitstand("working")
    welt.setze("lokal", "t5", "working")
    welt.stop(DU)
    welt.spaeter(6)
    assert "PushNotification" in welt.weckt()


def test_po_am_rechner_zaehlt_nicht_als_benachrichtigt(welt):
    welt.stop(DU)
    for _ in range(6):
        welt.spaeter(31)
        assert "PushNotification" in welt.weckt()
        welt.push(pushSent=False, disabledReason="user_present")
        assert welt.stop(DU) == ""
        assert welt.stumm(6)
    welt.spaeter(600)
    assert welt.stumm()          # Obergrenze


def test_gescheiterte_benachrichtigung_wird_nicht_alle_30_minuten_wiederholt(welt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.push(pushSent=False, disabledReason="config_off")
    welt.stop(DU)
    welt.spaeter(60)
    assert welt.stumm()


def test_fehlende_benachrichtigung_wird_einmal_angemahnt(welt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    assert "nicht erfolgt" in welt.stop(DU)
    assert welt.stop(DU, stop_hook_active=True) == ""


def test_antwort_des_po_beendet_das_melden(welt):
    welt.stop(DU)
    welt.eingabe("Ja, stell heute um.")
    welt.spaeter(60)
    assert welt.stumm()


@pytest.mark.parametrize("prompt", ["Was genau ändert sich?", "weiter", "Das schaue ich mir an."])
def test_wer_gerade_schreibt_wird_nicht_sofort_benachrichtigt(welt, prompt):
    welt.stop(DU)
    welt.spaeter(60)
    welt.eingabe(prompt)
    assert welt.stumm()          # auch bevor der Leitstand geantwortet hat
    welt.stop(DU)                # die Frage bleibt offen
    welt.spaeter(6)
    assert welt.stumm()
    welt.spaeter(31)
    assert "PushNotification" in welt.weckt()


def test_nicht_eingeordnete_eingabe_haelt_die_benachrichtigung_zurueck(welt):
    welt.stop(DU)
    welt.eingabe("Das schaue ich mir an.")
    welt.spaeter(120)
    assert welt.zustand["eingang"] and welt.stumm()


def test_abgeschaltet_weckt_nicht(welt):
    welt.stop(DU)
    welt.spaeter(60)
    welt.umgebung["OPENSPEC_LEITSTAND_PO"] = "0"
    assert welt.stumm()


def test_eingabe_des_po_beendet_auch_ziel_steht(welt):
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.eingabe("Was läuft gerade?")     # danach mit Esc abgebrochen: kein Zugende
    welt.spaeter(60)
    assert welt.stumm()


def test_neue_frage_wird_fuer_sich_gemeldet(welt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.push(pushSent=True)
    welt.stop(DU)
    welt.stop("Fertig.\n\n❗ Du: Welche Farbe bekommt der Knopf?")
    welt.spaeter(6)
    assert welt.stumm()          # 30 Minuten Abstand auch zwischen zwei Fragen
    welt.spaeter(26)
    assert "Farbe" in welt.weckt()


def test_wechselnder_wortlaut_ueberhaeuft_den_po_nicht(welt):
    gemeldet = 0
    for n in range(16):                   # 16 Stunden, jede Stunde ein anderer Wortlaut
        welt.stop(f"Fertig.\n\n❗ Du: Soll der Testdienst bei Stand {n} von 9 umgestellt werden?")
        welt.spaeter(60)
        if push_faellig(welt.zustand, time.time()):
            assert "PushNotification" in welt.weckt()
            gemeldet += 1
            welt.push(pushSent=True)
    assert 1 < gemeldet <= 4


def test_frage_im_weckzug_gewechselt_wartet_den_abstand_und_erbt_nichts(welt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.push(pushSent=True)
    assert welt.stop(ANDERE) == ""
    welt.spaeter(20)
    assert welt.stumm()
    welt.spaeter(11)
    assert "Farbe" in welt.weckt()        # nicht erst nach drei Stunden


@pytest.mark.parametrize("antwort", [True, False])
def test_offene_aufforderung_gilt_nicht_fuer_die_naechste_frage(welt, antwort):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    if antwort:
        welt.eingabe("Ja, stell heute um.")
        assert welt.stop("Alles erledigt.") == ""
    assert welt.stop(ANDERE) == ""


@pytest.mark.parametrize("prompt", ["Was genau ändert sich?", "Das schaue ich mir an."])
def test_eingabe_im_weckzug_nimmt_die_aufforderung_zurueck(welt, prompt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.eingabe(prompt)                  # der PO ist da, die Frage bleibt offen
    assert welt.stop(DU) == ""
    welt.spaeter(20)
    assert welt.stumm()
    welt.spaeter(11)
    assert "PushNotification" in welt.weckt()


@pytest.mark.parametrize("prompt", ["Was genau ändert sich?", "Das schaue ich mir an."])
def test_gesendet_dann_eingabe_zaehlt_die_benachrichtigung_trotzdem(welt, prompt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.push(pushSent=True)
    welt.eingabe(prompt)                  # der PO antwortet vom Telefon, der Zug läuft noch
    assert welt.stop(DU) == ""
    assert welt.zustand["gesendet"] == 1 and len(welt.zustand["gemeldet"]) == 1
    welt.spaeter(31)
    assert welt.stumm()                   # die zweite erst nach drei Stunden


@pytest.mark.parametrize("meldung", [
    "#1781 (imac/t1m0): Danke, keine Überschneidung.", "imac/t1m0: Die Änderung ist drin.",
    "Von t1m0: Der Umbau ist durch."])
def test_meldung_ohne_umschlag_ist_keine_eingabe_des_po(welt, meldung):
    welt.stop(DU)
    welt.eingabe(meldung)
    assert not welt.zustand.get("eingang")
    welt.spaeter(6)
    assert "PushNotification" in welt.weckt()


@pytest.mark.parametrize("antwort", ["#475 ja, schalte um", "#475: Ja.", "demo#475 ist freigegeben"])
def test_antwort_mit_nummer_vorn_bleibt_eine_antwort_des_po(welt, antwort):
    welt.stop(DU)
    welt.eingabe(antwort)
    assert welt.zustand["eingang"][-1]["antwort"] == antwort
    welt.spaeter(6)
    assert welt.stumm()                   # gerade beantwortet, keine Benachrichtigung


def test_eingabe_ohne_offene_frage_hebt_die_obergrenze_auf(welt):
    welt.stop(DU)
    welt.spaeter(6)
    welt.weckt()
    welt.push(pushSent=True)
    welt.stop("Alles erledigt.")
    welt.stop("Alles erledigt.", stop_hook_active=True)
    assert welt.zustand["gemeldet"]
    welt.eingabe("Was steht heute an?")
    assert "gemeldet" not in welt.zustand


def test_nach_rueckfrage_neu_formulierte_frage_wird_nicht_sofort_gemeldet(welt):
    welt.stop(DU)
    welt.eingabe("Was genau ändert sich?")
    welt.stop("Nur die Quelle.\n\n❗ Du: Darf der Testdienst heute wechseln?")
    welt.spaeter(6)
    assert welt.stumm()


# --- Ziel steht -----------------------------------------------------------------------

def test_stehendes_ziel_weckt_mit_wachsendem_abstand(welt):
    _gh(welt, FREI)
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "36000"
    welt.setze("lokal", "t5", "working")
    assert welt.stop(NUR_OFFEN) == ""     # eine Sitzung arbeitet noch
    welt.spaeter(6)
    assert welt.stumm()
    welt.setze("lokal", "t5", "done", labels={"openspec.turn": "du"})
    err = _bis_ziel(welt)
    assert "Ziel steht: was blockiert?" in err and "Plätze frei" not in err
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.spaeter(20)
    assert welt.stumm()
    welt.spaeter(11)
    assert "Ziel steht" in welt.weckt()
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.spaeter(31)
    assert welt.stumm()                   # der zweite Abstand ist eine Stunde
    welt.stop("Alles erledigt, nichts ist offen.")
    welt.spaeter(600)
    assert welt.stumm()


def _fuenfmal_geweckt(welt):
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    for minuten in (31, 61, 121, 241):
        welt.spaeter(minuten)
        assert "Ziel steht" in welt.weckt()
        welt.stop(NUR_OFFEN, stop_hook_active=True)


@pytest.mark.parametrize("prompt", ["Ja, mach das.", None])
def test_nach_eingabe_oder_anderem_ereignis_zaehlt_der_abstand_neu(welt, prompt):
    _fuenfmal_geweckt(welt)
    if prompt:
        welt.eingabe(prompt)
    assert welt.stop(NUR_OFFEN)           # Zug, den nicht „Ziel steht“ ausgelöst hat
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.spaeter(31)
    assert "Ziel steht" in welt.weckt()


@pytest.mark.parametrize("extra", [
    {"background_tasks": [{"id": "b1", "type": "shell", "status": "running"}]}, {"session_crons": [{"id": "c1"}]}])
def test_hintergrundlauf_und_weckzeit_wecken_selbst(welt, extra):
    assert welt.stop(NUR_OFFEN, **extra) == ""
    welt.spaeter(60)
    assert welt.stumm()


def test_befolgte_weckung_wird_nicht_noch_einmal_angehalten(welt):
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.spaeter(31)
    assert "Ziel steht" in welt.weckt()
    satz = "Der Nachtlauf steht noch aus, er startet um 03:00 Uhr."
    assert welt.stop(satz) == ""
    assert "meldet nur Offenes" in welt.stop(satz)     # der nächste Zug wird wieder geprüft


def test_abstand_waechst_auch_mit_hintergrundlauf_im_weckzug_oder_zweitem_zugende(welt):
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    for runde, minuten in enumerate((31, 61, 121, 241, 241)):
        welt.spaeter(minuten - 5)
        assert welt.stumm(6)
        welt.spaeter(5)
        assert "Ziel steht" in welt.weckt()
        if runde % 2:
            assert welt.stop(NUR_OFFEN, background_tasks=[{"id": "b1", "type": "shell"}]) == ""
        assert welt.stop(NUR_OFFEN) == ""
        assert welt.stop(NUR_OFFEN, stop_hook_active=True) == ""   # ein anderer Hook hielt an


def _bis_ziel(welt):
    for _ in range(4):                    # die Wartemeldung der Sitzung selbst kommt zuerst
        err = welt.weckt()
        if "Ziel steht" in err:
            return err
    raise AssertionError(err)


@pytest.mark.parametrize("status", ["working", "blocked"])
def test_arbeitender_oder_fragender_leitstand_wird_nicht_geweckt(welt, status):
    welt.stop(NUR_OFFEN, stop_hook_active=True)
    welt.leitstand(status)
    welt.spaeter(60)
    assert welt.stumm()


def test_kaputte_zeitangaben_bringen_nichts_zum_absturz(welt):
    welt.stop(DU)
    welt.datei.write_text(json.dumps({"frage": FRAGE, "seit": "x", "ziel": 3, "geweckt": "a", "stop": []}))
    assert welt.stumm()


# --- Unlesbares gh, leere Menge ----------------------------------------------------------

def test_unlesbares_gh_weckt_einmal_mit_eigenem_text(welt):
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "1"
    (welt.home / ".local" / "bin" / "gh").write_text("#!/bin/sh\nexit 1\n")
    err = welt.weckt()
    assert "ließ sich nicht lesen" in err and "Plätze frei (" not in err
    assert welt.stumm(40)
    _gh(welt, FREI)
    assert "startbar: #7, #9" in welt.weckt()


# --- Die Nacht 30./31.12. mit erfundenen Daten --------------------------------------------

def test_nacht_sperre_fuehrt_binnen_minuten_zur_benachrichtigung(welt):
    _gh(welt, UNFREI)
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "1"
    welt.protokoll.write_text("\n".join(map(json.dumps, [
        {"type": "user", "message": {"content": "weiter"}},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a", "name": "Bash", "input": {}}]}},
        {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "a", "content": SPERRE, "is_error": True}]}}])) + "\n")
    assert "gesperrt" in welt.stop(NUR_OFFEN)              # 00:56: kein stilles Zugende
    assert welt.stop(DU, stop_hook_active=True) == ""       # stattdessen die Frage
    assert welt.stumm(40)                                   # kein „Plätze frei“ ohne startbares Teil
    welt.spaeter(6)
    assert "PushNotification" in welt.weckt()               # 01:02 statt 05:42
    assert time.time() - welt.zustand["push"] < 60


def test_rolle_darf_benachrichtigen():
    for ordner in ("core/agents", ".claude/agents"):
        kopf = (HOOKS.parent.parent / ordner / "leitstand.md").read_text().split("---")[1]
        assert "- PushNotification" in kopf
