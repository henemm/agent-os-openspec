"""Leitstand steht nicht still, weil ein Ja fehlt (#1763): Zugende und Antworten des PO.

Die Hooks laufen als eigener Prozess gegen eine `hc`-Attrappe mit Wegwerf-HOME. Alle Texte
und Aufzeichnungen sind erfunden; ihr Aufbau folgt echten Nutzlasten (Claude Code 2.1.353).
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
SPERRE = ("Permission for this action was denied by the Claude Code auto mode classifier. "
          "Reason: erfundener Grund.")
FRAGE = "Soll der Testdienst heute auf die neue Datenquelle umgestellt werden?"
NUR_OFFEN = "Der Umbau ist fertig. Offen ist die Umstellung des Testdienstes."

HC = """#!/bin/sh
case "$1" in
  ls) cat "$FAKE/ls.json" ;;
  get) cat "$FAKE/get-$2.json" ;;
  *) exit 0 ;;
esac
"""


class Welt:
    def __init__(self, tmp: Path):
        self.home, self.fake, self.projekt = tmp / "home", tmp / "fake", tmp / "demo"
        bin_ = self.home / ".local" / "bin"
        for d in (bin_, self.fake, self.projekt):
            d.mkdir(parents=True)
        (bin_ / "hc").write_text(HC)
        (bin_ / "hc").chmod(0o755)
        self.protokoll = tmp / "t.jsonl"
        self.umgebung = {k: v for k, v in os.environ.items()
                         if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "CLAUDE"))}
        self.umgebung.update(HOME=str(self.home), FAKE=str(self.fake), HC_TERMINAL_ID="t1",
                             PATH=f"{bin_}:{os.environ['PATH']}")
        self.terms = []
        self.setze("t1", "working", {"openspec.rolle": "leitstand", "openspec.projekt": "demo"})
        self.zug()

    def setze(self, t, status, labels=None, cwd=None):
        daten = {"address": t, "agent": "claude", "where": f"{t} / 1", "cwd": str(cwd or self.projekt),
                 "status": {"state": status, "msg": None}}
        (self.fake / f"get-{t}.json").write_text(json.dumps(dict(daten, labels=labels or {})))
        self.terms = [x for x in self.terms if x["address"] != t] + [daten]
        (self.fake / "ls.json").write_text(json.dumps({"terminals": self.terms}))

    def zug(self, *ergebnisse, eingabe="weiter"):
        """Aufzeichnung eines Zuges: Eingabe, je Ergebnis (Text, Fehler) ein Werkzeugaufruf."""
        zeilen = [{"type": "user", "message": {"role": "user", "content": eingabe}}]
        for i, (text, fehler) in enumerate(ergebnisse):
            zeilen.append({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": f"u{i}", "name": "Bash", "input": {}}]}})
            zeilen.append({"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": f"u{i}", "content": text, "is_error": fehler}]}})
        self.protokoll.write_text("\n".join(map(json.dumps, zeilen)) + "\n")

    def _hook(self, name, payload):
        return subprocess.run([sys.executable, str(HOOKS / name)], input=json.dumps(payload),
                              capture_output=True, text=True, cwd=self.projekt, env=self.umgebung,
                              timeout=30)

    def stop(self, antwort, **extra):
        r = self._hook("leitstand_warte_hinweis.py", {
            "hook_event_name": "Stop", "transcript_path": str(self.protokoll), "cwd": str(self.projekt),
            "last_assistant_message": antwort, "background_tasks": [], "session_crons": [], **extra})
        assert r.returncode in (0, 2), r.stderr
        assert "Traceback" not in r.stderr
        return r.stderr if r.returncode == 2 else ""

    def eingabe(self, prompt):
        r = self._hook("leitstand_auftrag.py", {"hook_event_name": "UserPromptSubmit",
                                                "session_id": "s1", "prompt": prompt})
        assert r.returncode == 0, r.stderr

    def start(self, quelle="clear"):
        r = self._hook("leitstand_auftrag.py", {"hook_event_name": "SessionStart",
                                                "session_id": "s2", "source": quelle})
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""

    @property
    def datei(self):
        return self.home / ".claude" / "openspec-leitstand" / "t1.po.json"

    @property
    def zustand(self):
        z = json.loads(self.datei.read_text()) if self.datei.exists() else {}
        z.pop("projekt", None)
        return z


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


# --- Nur Offenes gemeldet, niemand arbeitet -------------------------------------------

@pytest.mark.parametrize("text", [
    NUR_OFFEN,
    "Es fehlt noch die Umstellung.",
    "Die Umstellung steht weiterhin aus.",
    "**Offen:** die Umstellung",
    "Unverändert, kein Start möglich.",
    "Keine neuen Fehler, die Umstellung steht noch aus.",
    "Ich habe nichts umgestellt und die Freigabe steht aus.",
    "Keine Sitzung arbeitet und die Umstellung ist offen.",
    "Offene Punkte: die Umstellung.", "**Offen**\n- Umstellung des Testdienstes",
    "Die Umstellung wartet auf deine Freigabe.", "Ich warte auf dein Ja zur Umstellung.",
    "Ich brauche dein Ja zum Umschalten.", "Dafür brauche ich dein ausdrückliches Ja.",
    "Es fehlt ein kurzes Ja.", "Zum Umschalten fehlt das Ja.", "Unverändert.",
    "Ohne deine Freigabe geht es nicht weiter.", "Die Umstellung wartet auf den PO.",
    "Stand: Umstellung offen.", "Die Umstellung ist gesperrt und damit offen.", "Die Umstellung liegt bei dir.",
    "Dein Ja zur Umstellung fehlt.", "Die Umstellung ist weiterhin nicht freigegeben.",
])
def test_nur_offenes_ohne_arbeit_wird_angehalten(welt, text):
    grund = welt.stop(text)
    # erst nachsehen, dann selbst entscheiden, zuletzt fragen
    assert 0 < grund.index("Liegt das Ja schon vor") < grund.index("selbst entscheiden") < grund.index("frag den PO")


@pytest.mark.parametrize("text", [
    "Alles ist fertig und geprüft.", "Es ist nichts mehr offen.", "Keine Frage ist offen.",
    "Es steht nichts mehr aus.", "Beispiel:\n```\noffen ist die Umstellung\n```\nFertig.",
    "Der Code bleibt unverändert.", "Alles erledigt, offen ist nichts.", "Offen ist nichts mehr.",
    "Unverändert: alle Tests grün.", "Der Stand ist unverändert gut, alles erledigt.",
    "Was noch offen war, ist jetzt erledigt.", "Offen: -", "Das fehlt ja auch in der Anleitung, ich habe es ergänzt.", "**Offen:** –", "Dafür brauche ich keine Freigabe.",
    "Die Kosten stehen nicht aus.", "Das steht so in der Regel aus dem Issue.",
])
def test_nichts_offen_bleibt_frei(welt, text):
    assert welt.stop(text) == ""
    assert not welt.datei.exists()


def test_arbeitende_projektsitzung_haelt_nicht_an(welt):
    welt.setze("t5", "working", {"openspec.turn": "claude"})
    assert welt.stop(NUR_OFFEN) == ""


@pytest.mark.parametrize("status, turn, ordner", [
    ("done", "claude", None), ("working", "wartet", None), ("working", "claude", "/anderes/projekt")])
def test_ruhende_wartende_und_fremde_sitzung_zaehlt_nicht(welt, status, turn, ordner):
    welt.setze("t5", status, {"openspec.turn": turn}, cwd=ordner)
    assert "niemand arbeitet" in welt.stop(NUR_OFFEN)


@pytest.mark.parametrize("extra", [
    {"background_tasks": [{"id": "b1", "type": "shell", "status": "running"}]},
    {"session_crons": [{"id": "c1"}]}, {"stop_hook_active": True}])
def test_hintergrundlauf_weckzeit_und_zweites_zugende_frei(welt, extra):
    assert welt.stop(NUR_OFFEN, **extra) == ""


def test_andere_rolle_frei(welt):
    welt.setze("t1", "working", {"openspec.projekt": "demo"})
    assert welt.stop(NUR_OFFEN) == ""
    assert welt.stop(f"❗ Du: {FRAGE}") == "" and not welt.datei.exists()
    welt.zug((SPERRE, True))
    assert welt.stop(NUR_OFFEN) == ""


def test_hoechstens_ein_halt_je_zug_auch_nach_sperre(welt):
    welt.zug((SPERRE, True))
    assert "Umgeh die Sperre nicht" in welt.stop(NUR_OFFEN)
    assert welt.stop(NUR_OFFEN, stop_hook_active=True) == ""


@pytest.mark.parametrize("wert", ["0", "off", " False "])
def test_abschaltbar_per_umgebungsvariable(welt, wert):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja, am Montag.")
    welt.stop(f"❗ Du: {FRAGE}")
    vorher = welt.datei.read_text()
    assert "Ja, am Montag." in welt.start()
    welt.umgebung["OPENSPEC_LEITSTAND_PO"] = wert
    welt.zug((SPERRE, True))
    assert welt.stop(NUR_OFFEN) == "" and welt.stop("Alles fertig.") == ""
    welt.eingabe("Nein.")
    assert "Ja, am Montag." not in welt.start() and welt.datei.read_text() == vorher


def _ssh(welt, skript):
    (welt.home / ".openspec").mkdir()
    (welt.home / ".openspec" / "leitstand.json").write_text('{"rechner": ["fern"]}')
    ssh = welt.home / ".local" / "bin" / "ssh"
    ssh.write_text("#!/bin/sh\n" + skript)
    ssh.chmod(0o755)


def test_haengender_rechner_gilt_als_unbekannt_und_haelt_nicht_auf(welt):
    _ssh(welt, "exec sleep 25\n")
    start = time.time()
    assert welt.stop(NUR_OFFEN) == ""
    assert time.time() - start < 12  # Hook-Frist 15 s


def test_nicht_erreichbarer_rechner_verdeckt_den_stillstand_nicht(welt):
    _ssh(welt, "exit 255\n")
    assert "niemand arbeitet" in welt.stop(NUR_OFFEN)


def test_leitstand_mit_mehreren_repos_sieht_alle_bauenden_sitzungen(welt):
    welt.setze("t1", "working", {"openspec.rolle": "leitstand", "openspec.projekt": "demo,repo-b"})
    welt.setze("t5", "working", {"openspec.turn": "claude"}, cwd="/x/repo-b")
    assert welt.stop(NUR_OFFEN) == ""


def test_viele_ruhende_sitzungen_auf_langsamem_rechner_verdecken_den_stillstand_nicht(welt):
    for i in range(5, 15):
        welt.setze(f"t{i}", "done", {"openspec.turn": "claude"})
    welt.setze("t1", "done", {"openspec.rolle": "leitstand", "openspec.projekt": "demo"})
    _ssh(welt, 'sleep 1; cat "$FAKE/ls.json"\n')
    assert "niemand arbeitet" in welt.stop(NUR_OFFEN)


def test_unlesbare_liste_des_eigenen_rechners_haelt_nicht_an(welt):
    hc = welt.home / ".local" / "bin" / "hc"
    hc.write_text(HC.replace('ls) cat "$FAKE/ls.json"', "ls) exit 1"))
    assert welt.stop(NUR_OFFEN) == ""


def test_viele_langsam_gelesene_bauende_sitzungen_zaehlen(welt):
    for i in range(5, 13):
        welt.setze(f"t{i}", "working", {"openspec.turn": "claude"})
    hc = welt.home / ".local" / "bin" / "hc"
    hc.write_text(HC.replace("get) ", "get) sleep 0.5; "))
    assert welt.stop(NUR_OFFEN) == ""


# --- Sperre der Sicherheitsprüfung -------------------------------------------------------

def test_sperre_haelt_auch_bei_arbeitender_sitzung_an(welt):
    welt.setze("t5", "working", {"openspec.turn": "claude"})
    welt.zug((SPERRE, True), ("ok", False))
    grund = welt.stop(NUR_OFFEN)
    assert "Umgeh die Sperre nicht" in grund and "❗ Du:" in grund


def test_sperre_aus_frueherem_zug_oder_nur_zitiert_zaehlt_nicht(welt):
    welt.setze("t5", "working", {"openspec.turn": "claude"})
    welt.zug((SPERRE, True))
    alt = welt.protokoll.read_text()
    welt.zug((SPERRE, False), ("Treffer in Datei x: " + SPERRE, False))
    welt.protokoll.write_text(alt + welt.protokoll.read_text())
    assert welt.stop(NUR_OFFEN) == ""


def test_sperre_mit_frage_an_den_po_ist_frei(welt):
    welt.zug((SPERRE, True))
    assert welt.stop(f"Offen ist die Umstellung.\n❗ Du: {FRAGE}") == ""
    assert welt.zustand["frage"] == FRAGE


def test_neue_sperre_wird_von_alter_frage_nicht_verdeckt(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    antwort = f"Offen ist das Löschen der Testdaten.\n❗ Du: {FRAGE}"
    assert welt.stop(antwort) == ""
    welt.zug((SPERRE, True))
    assert "Umgeh die Sperre nicht" in welt.stop(antwort)
    assert welt.stop(antwort, stop_hook_active=True) == "" and welt.zustand["frage"] == FRAGE


# --- Offene Frage ------------------------------------------------------------------------

def test_frage_wird_einmal_nachgefragt_und_gilt_dann_als_erledigt(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    seit = welt.zustand["seit"]
    assert FRAGE in welt.stop("Sitzung zwei ist gestartet.")
    assert welt.stop(f"Sitzung zwei ist gestartet.\n❗ Du: {FRAGE}", stop_hook_active=True) == ""
    assert (welt.zustand["frage"], welt.zustand["seit"]) == (FRAGE, seit)      # Wartezeit läuft weiter
    assert "nachgefragt" not in welt.zustand
    welt.stop("Alles fertig.")
    assert welt.stop("Alles fertig.", stop_hook_active=True) == ""
    assert welt.zustand == {}


def test_umformulierte_frage_behaelt_wartezeit_neue_nicht(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    seit = welt.zustand["seit"]
    welt.stop(f"❗ Du: {FRAGE[:-1]} (Ticket 7)?")
    assert welt.zustand["seit"] == seit
    welt.stop("❗ Du: Welche Farbe bekommt der Knopf?")
    assert welt.zustand["seit"] > seit


def test_du_nichts_ist_keine_frage(welt):
    welt.stop("Fertig.\n❗ Du: nichts")
    assert welt.zustand == {}


# --- Antworten des PO überstehen /clear -----------------------------------------------------

def test_antwort_steht_nach_clear_woertlich_am_anfang(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja, aber erst ab 18 Uhr.")
    assert "frage" not in welt.zustand
    text = welt.start()
    assert FRAGE in text and "„Ja, aber erst ab 18 Uhr.“" in text
    assert "Sperre der Sicherheitsprüfung hebt sie nicht auf" in text
    assert welt.datei.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize("prompt", [
    '<hc from="t9">ja, mach weiter</hc>', "<task-notification>fertig</task-notification>",
    "Wartemeldung (automatische Meldung von Herdr, nicht vom PO):\n- t5",
    "\n\n<pasted_content id=\"a1\">\nDer Kontext dieser Sitzung wurde geleert (#1178). Lies zuerst …\n</pasted_content id=\"a1\">",
    "/clear", "/plugin:befehl x", "   ", "weiter", "Mach weiter!", "Was meinst du damit?", "ok weiter",
    "Weiter so.", "mach weiter bitte", "Fortfahren", "Wie ist der Stand? Was macht t5?"])
def test_automatisches_rueckfrage_und_weiter_sind_keine_antwort(welt, prompt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe(prompt)
    assert welt.zustand["frage"] == FRAGE and not {"antworten", "eingang"} & set(welt.zustand)


@pytest.mark.parametrize("prompt", [
    "1 Moment, ich schaue nach.", "Genau das verstehe ich nicht.", "Ok. Was genau heißt das?",
    "Richtig verstanden habe ich das nicht, erklär es bitte."])
def test_antwortwort_am_anfang_macht_noch_keine_antwort(welt, prompt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe(prompt)
    assert welt.zustand["frage"] == FRAGE and "die Frage ist noch offen" in welt.start()
    assert FRAGE in welt.stop("Erledigt.")
    welt.stop(f"❗ Du: {FRAGE}", stop_hook_active=True)
    welt.eingabe("Ja.")
    assert [a["antwort"] for a in welt.zustand["antworten"]] == ["Ja."]


def test_ja_steht_nur_bei_der_frage_auf_die_es_folgte(welt):
    welt.stop("❗ Du: Soll ich die Kundendaten löschen?")
    welt.stop("❗ Du: Welche Farbe bekommt der Knopf?")
    welt.eingabe("Zeig mir erst ein Bild.")
    welt.stop("❗ Du: Soll ich die Anleitung kürzen?")
    welt.eingabe("Ja.")
    zeile = [z for z in welt.start().splitlines() if "„Ja.“" in z]
    assert len(zeile) == 1 and "Anleitung" in zeile[0] and "löschen" not in zeile[0]


def test_unklare_eingabe_laesst_die_frage_offen_bis_der_leitstand_entscheidet(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Prüf bitte zuerst das andere Ticket.")
    assert welt.zustand["frage"] == FRAGE
    assert welt.stop(f"Mache ich.\n❗ Du: {FRAGE}") == ""           # keine Antwort: wiederholt
    assert "anderes Ticket" not in welt.start() and "eingang" not in welt.zustand
    welt.eingabe("Bitte erst am Montag.")
    assert "Bitte erst am Montag." in welt.start()                    # übersteht auch ein Leeren dazwischen
    assert FRAGE in welt.stop("Gut, Montag.")
    assert welt.stop("Gut, Montag.", stop_hook_active=True) == ""   # Antwort: weggelassen
    assert "frage" not in welt.zustand and welt.zustand["antworten"][0]["antwort"] == "Bitte erst am Montag."


@pytest.mark.parametrize("antwort", ["Ja, warum nicht?", "Ja, mach das, ok?", "Nein", "Variante B", "ok"])
def test_erkennbare_antwort_beendet_die_frage(welt, antwort):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe(antwort)
    assert "frage" not in welt.zustand and f"„{antwort}“" in welt.start()


def test_stand_eines_anderen_projekts_wird_verworfen(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja, stell um.")
    welt.stop("❗ Du: Welche Farbe bekommt der Knopf?")
    welt.setze("t1", "working", {"openspec.rolle": "leitstand", "openspec.projekt": "anderes"}, cwd="/x/anderes")
    welt.eingabe("Ja, leg los.")                                      # Terminal-Nummer neu vergeben
    assert welt.start("startup") == "" and welt.zustand == {}


def test_gleichzeitiges_schreiben_verliert_nichts(welt, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    monkeypatch.setenv("HOME", str(welt.home))
    skript = ("import sys, time; sys.path.insert(0, sys.argv[1]); import leitstand_po as p\n"
              "with p.zustand('t1') as z: n = z.get('n', 0); time.sleep(0.05); z['n'] = n + 1")
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: subprocess.run([sys.executable, "-c", skript, str(HOOKS)], check=True), range(8)))
    assert welt.zustand["n"] == 8


@pytest.mark.parametrize("a, b", [
    ("Soll ich die Daten von Server A löschen?", "Soll ich die Daten von Server B löschen?"),
    ("Soll ich heute umstellen?", "Soll ich heute nicht umstellen?"),
    ("Soll ich den Testdienst umstellen?", "Soll ich den Testdienst löschen?")])
def test_ausgetauschtes_wort_ist_eine_andere_frage(a, b):
    import leitstand_po as po
    assert not po.gleiche_frage(a, b) and po.gleiche_frage(a, a[:-1] + " (Ticket 7)?")


@pytest.mark.parametrize("antwort", [
    "/tmp/Bildschirmfoto.png Ja, stell um.", "Ja. Wann bist du fertig?",
    "Ja. " + "Aber erst sichern und dann prüfen. " * 20 + "NICHT vor Montag!"])
def test_antwort_bleibt_ganz_erhalten(welt, antwort):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe(antwort)
    assert f"„{antwort}“" in welt.start()


def test_ueberlange_antwort_behaelt_das_ende_und_ist_gekennzeichnet(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja. " + "😀 " * 5000 + "NICHT vor Montag!")
    text = welt.start()
    assert "NICHT vor Montag!" in text and "nicht als Freigabe verwenden" in text and len(text) < 9500


def test_antwort_nennt_auch_die_verdraengte_frage(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.stop("❗ Du: Welche Farbe bekommt der Knopf?")
    welt.eingabe("Ja")
    assert "Welche Farbe" in welt.start() and FRAGE in welt.start()


def test_eingabe_ohne_leitstand_rolle_wird_nicht_festgehalten(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.setze("t1", "working", {})
    welt.eingabe("Ja, stell um.")
    assert "antworten" not in welt.zustand


@pytest.mark.parametrize("kaputt", ["[" * 100_000, "[]", '{"antworten": 5, "frage": 7}',
                                    '{"antworten": [1, {"frage": "x"}]}'])
def test_beschaedigter_stand_heilt(welt, kaputt):
    welt.datei.parent.mkdir(parents=True)
    welt.datei.write_text(kaputt)
    welt.start()
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja.")
    assert "„Ja.“" in welt.start()


def test_komprimieren_gibt_dem_rollenhinweis_vorrang(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja.")
    assert welt.start("compact") == ""


def test_eingabe_ohne_offene_frage_wird_nicht_festgehalten(welt):
    welt.eingabe("Bitte prüf das Protokoll.")
    assert not welt.datei.exists()


def test_antworten_sind_nach_zahl_alter_und_laenge_begrenzt(welt, monkeypatch):
    monkeypatch.setenv("HOME", str(welt.home))
    import leitstand_po as po
    alt = {"frage": "Uralt?", "antwort": "ja", "zeit": time.time() - 15 * 86400}
    welt.datei.parent.mkdir(parents=True)
    welt.datei.write_text(json.dumps({"projekt": ["demo"], "antworten": [alt] * 3 + [
        {"frage": f"Frage {i}?", "antwort": "ü" * 600, "zeit": time.time()} for i in range(7)]}))
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja.")
    assert len(welt.zustand["antworten"]) == po.ANTWORTEN
    text = welt.start()
    assert FRAGE in text and "Uralt?" not in text
    assert len(json.dumps(text, ensure_ascii=False)) < 9_800  # Claude Code kürzt längere Hook-Ausgaben


def test_andere_sitzung_im_selben_terminal_bekommt_keine_antworten(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt.eingabe("Ja.")
    welt.setze("t1", "working", {})
    assert welt.start("startup") == ""


def test_exit_raeumt_den_stand_ab(welt):
    welt.stop(f"❗ Du: {FRAGE}")
    welt._hook("leitstand_ende.py", {"hook_event_name": "SessionEnd", "reason": "clear"})
    assert welt.datei.exists()
    welt._hook("leitstand_ende.py", {"hook_event_name": "SessionEnd", "reason": "prompt_input_exit"})
    assert not welt.datei.exists()


# --- Nachgespielte Nacht (erfundene Texte, gleicher Ablauf) ------------------------------------

def test_nacht_sperre_fuehrt_sofort_zur_frage_statt_zum_stillstand(welt):
    welt.setze("t5", "done", {"openspec.turn": "wartet"})
    welt.zug((SPERRE, True))
    assert "Umgeh die Sperre nicht" in welt.stop(NUR_OFFEN)           # 00:56: nicht mehr stiller Abschluss
    assert welt.stop(f"{NUR_OFFEN}\n❗ Du: {FRAGE}", stop_hook_active=True) == ""
    welt.zug(eingabe="<task-notification>Auslastungsprüfung</task-notification>")
    assert FRAGE in welt.stop("Unverändert, kein Start möglich.")      # die Frage geht nicht verloren
    welt.stop(f"❗ Du: {FRAGE}", stop_hook_active=True)
    welt.eingabe("Ja, stell um.")
    assert "„Ja, stell um.“" in welt.start()                          # nach /clear nicht erneut fragen


def test_anleitung_nennt_reihenfolge_und_verbot():
    text = (REPO / "core" / "agents" / "leitstand.md").read_text()
    teil = text.split("## Nichts bleibt liegen", 1)[1].split("\n## ", 1)[0]
    assert teil.index("Liegt es schon vor") < teil.index("selbst entscheiden") < teil.index("Erst dann fragst du")
    assert "umgehst du sie nie" in teil and "hält nur ihren Schritt an" in teil
