"""Liste „Braucht dich“ in der Herdr-App (#1172): Modell ueber node, Skript gegen Wegwerf-Ordner.

Festgelegte Schnittstelle von core/herdr-app/braucht-dich/modell.js (reine Funktionen, kein `import`;
main.js zeichnet nur und reicht `hc` aus "herdr" an `antworten` weiter):

  eintraege(terminals, agents, lesen, lagebild, jetzt) -> Eintrag[]   zusammengefasst und sortiert
      terminals: wie terminals() der App: {address, parent, cwd, state, status, turn, report, labels}
                 status = Wort (blocked/idle/done/working), report = {app, kind, msg} oder null
      agents:    wie agents(): {address, pane, app, status, since, pane_name, space_name, title, ...}
      lesen:     {address: {turn, text}}  Bildschirm aus `hc read <address> --json` (Feld `text`)
      lagebild:  geparste lagebild.json ({vorhaben: [{zeilen: [{repo, n, zustand, wartet_auf}]}]}) oder null
      jetzt:     Millisekunden
  lesauftraege(terminals, agents, lesen) -> [address]   wer (noch) per `hc read` gelesen werden muss;
                 einmal je (Adresse, turn), nur Claude-Sitzungen ohne Eltern mit beendetem Zug (idle/done)
  liste(e) -> {kopf, zahl, bereich, leer, eintraege, ausgeblendet}
      e = {terminals, agents, machines, lesen, lagebild, jetzt, vorher}; vorher = eintraege des letzten liste()
      kopf "Braucht dich", zahl "" (leer) bzw. "N", bereich "alle Rechner", leer "Nichts wartet auf dich" bzw. ""
      ausgeblendet: null oder {text: "N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar",
                               namen: [{address, pane, titel}]}
  neuerZustand() -> Zustand fuer Sperre und Meldungen
  gesperrt(zustand, eintrag) -> bool        waehrend eines Sendens fuer diesen Eintrag
  async antworten(zustand, eintrag, wahl, {hc, schlafen}) -> {meldung, offen, ergebnisse, gesperrt?}
      wahl = {text: "<Wort oder freier Text>"} | {auswahl: "<Antworttext>"}
      hc(args) -> Promise<{code, stdout, stderr}> wie `hc` aus "herdr"; schlafen(ms) -> Promise
      meldung "" | "Hat sich erledigt" | "Nicht angekommen"; offen = Adressen, fuer die der Eintrag bleibt;
      ergebnisse = {address: "gesendet" | "erledigt" | "fehler"}; bei laufendem Senden {gesperrt: true}

Eintrag = {id, art, frage, warum, wort, hinweis, antworten: [{n, text, empfohlen, beschreibung}],
           knoepfe: [Beschriftung], sitzungen: [{address, pane, ...Stand fuer die Pruefung}],
           projekt, ticket, rechner, dauer, seit, haelt, haeltText, ausgegraut, stoerung}
  art: Freigabe | Ausnahme | Gerätetest | Auswahl | Erlaubnis | Frage
  hinweis: "Sendet „<wort>“ an diese Sitzung"; knoepfe aus "Freigeben", "Andere Antwort …", "Öffnen"
  stoerung: "Rechner nicht erreichbar" (sonst "")

Eingabe des PO auf dem Bildschirm: Zeile, die mit „❯ “ und Text beginnt (die leere Eingabebox zaehlt nicht).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_herdr_app_ticketspalte_1117 import STUB, stand  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "braucht-dich"
SKRIPT = ROOT / "scripts" / "herdr_app_braucht_dich.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 100 * 24 * 60 * MIN
HOME = "/Users/erika"

# --- Namen der Schnittstelle (an EINER Stelle) --------------------------------------------------
F_EINTRAEGE = "eintraege"
F_LESAUFTRAEGE = "lesauftraege"
F_LISTE = "liste"
F_ZUSTAND = "neuerZustand"
F_GESPERRT = "gesperrt"
F_ANTWORTEN = "antworten"

FREIGEBEN, ANDERE, OEFFNEN = "Freigeben", "Andere Antwort …", "Öffnen"
ERLEDIGT, NICHT_ANGEKOMMEN = "Hat sich erledigt", "Nicht angekommen"
NICHT_ERREICHBAR = "Rechner nicht erreichbar"
LEER = "Nichts wartet auf dich"


# --- Testdaten ----------------------------------------------------------------------------------

def sitzung(adresse, status="idle", zug=3, seit=5, report=None, bild=None, bild_zug=None, name=None,
            cwd=HOME + "/kassenbuch", parent=None, app="claude-code", **labels):
    """(agent, terminal, lesen-Eintrag oder None); zug = turn-Zaehler von hc, labels ohne `openspec.`."""
    agent = {"address": adresse, "pane": "p-" + adresse, "app": app, "status": status, "title": "Titel",
             "since": None if seit is None else JETZT - seit * MIN, "focused": False, "pane_name": None,
             "tab": "tab-" + adresse, "tab_name": "1", "space": "s", "space_name": name or "Raum " + adresse}
    terminal = {"address": adresse, "parent": parent, "cwd": cwd, "state": "live", "status": status,
                "turn": zug, "report": report,
                "labels": {"openspec." + k: v for k, v in labels.items()}}
    gelesen = None if bild is None else {"turn": zug if bild_zug is None else bild_zug, "text": bild}
    return agent, terminal, gelesen


def dialog(msg, kind="question"):
    return {"app": "claude-code", "kind": kind, "msg": msg}


def plugin(msg):
    """Meldung von #1176: kein Dialog, msg = Text der Fusszeile ohne Auszeichnung."""
    return {"app": "openspec", "kind": "question", "msg": msg}


BOX = "\n" + "─" * 40 + "\n❯ \n" + "─" * 40 + "\n  ? for shortcuts\n"


def bildschirm(*zeilen, davor="❯ mach weiter"):
    """Bildschirm eines beendeten Zugs: Eingabe des PO, Antwort, Fusszeile, leere Eingabebox."""
    return davor + "\n\n● Erledigt soweit.\n\n" + "\n".join("  " + z for z in zeilen) + "\n" + BOX


AUSWAHL = ("● Ich brauche eine Entscheidung.\n\n" + "─" * 40 + "\n ☐ Datenbank\n\nWelche Datenbank?\n\n"
           "❯ 1. SQLite (Recommended)\n     Lokal, ohne Server\n  2. Postgres\n     Mit Server\n"
           "  3. Type something.\n\nEnter to select · ↑/↓ to navigate · Esc to cancel\n")
AUSWAHL_MSG = "answer: Welche Datenbank? (SQLite (Recommended) · Postgres)"
ERLAUBNIS = (" Bash command\n\n   rm -rf build\n   Remove build folder\n\n Do you want to proceed?\n"
             " ❯ 1. Yes\n   2. Yes, and don't ask again for rm commands in /Users/erika/kassenbuch\n"
             "   3. No, and tell Claude what to do differently (esc)\n")
MEHRFACH = ("←  ☐ Datenbank  ☐ Cache  ✔ Submit  →\n\nWelche Datenbank?\n\n"
            "❯ 1. SQLite\n  2. Postgres\n  3. Type something.\n")

STUB_JS = r"""
function stubHc(welt, halten = false) {
  const log = [], ok = (stdout = "") => ({ code: 0, stdout, stderr: "" });
  let freigabe = null; const tor = new Promise(r => { freigabe = r; });
  const hc = async args => {
    log.push(args);
    const adresse = args.find(a => Object.hasOwn(welt, a)), w = welt[adresse];
    if (!w) return { code: 1, stdout: "", stderr: "unbekannt" };
    if (args[0] === "get") return ok(JSON.stringify({ address: adresse, state: w.weg ? "gone" : "live", turn: w.turn,
      status: { app: w.app ?? "claude-code", state: w.state, ...(w.kind ? { kind: w.kind } : {}), ...(w.msg ? { msg: w.msg } : {}) } }));
    if (args[0] === "read") return ok(JSON.stringify({ text: w.text ?? "" }));
    if (args[0] === "send" || args[0] === "keys") {
      if (halten && args[0] === "send") await tor;
      if (w.fehler === args[0]) return { code: 1, stdout: "", stderr: "kaputt" };
      if (args[0] === "keys" && w.klemmt && args.at(-1) !== "enter") return ok();
      Object.assign(w, { state: "working", turn: w.turn + 1, msg: "", kind: null, app: "claude-code" });
      return ok(args[0] === "send" ? JSON.stringify({ started: true }) : "");
    }
    return { code: 1, stdout: "", stderr: "unbekannter Befehl" };
  };
  return { hc, log, freigeben: () => freigabe() };
}
const schlafen = async () => {};
async function warteBis(bedingung) { for (let i = 0; i < 2000 && !bedingung(); i++) await new Promise(r => setImmediate(r)); }
"""


def js(ausdruck, **e):
    """Wertet `ausdruck` (async) hinter modell.js samt hc-Stub aus; Eingaben liegen in `e`."""
    code = ((MOD / "modell.js").read_text(encoding="utf-8") + "\n" + STUB_JS
            + "\nimport fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
              f"console.log(JSON.stringify((await (async () => {{ {ausdruck} }})()) ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=60, env=dict(os.environ, TZ="UTC"))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def daten(sitzungen, lagebild=None, jetzt=JETZT):
    return {"agents": [a for a, _, _ in sitzungen], "terminals": [t for _, t, _ in sitzungen],
            "lesen": {t["address"]: g for _, t, g in sitzungen if g is not None},
            "lagebild": lagebild, "jetzt": jetzt}


def bilde(*sitzungen, lagebild=None, jetzt=JETZT):
    return js(f"return {F_EINTRAEGE}(e.terminals, e.agents, e.lesen, e.lagebild, e.jetzt);",
              **daten(sitzungen, lagebild, jetzt))


def sicht(*sitzungen, machines=None, lagebild=None, jetzt=JETZT, vorher=()):
    e = dict(daten(sitzungen, lagebild, jetzt), vorher=list(vorher),
             machines=machines or [{"name": None, "layout": "ready"}])
    return js(f"return {F_LISTE}(e);", **e)


def von(eintraege, adresse):
    """Der Eintrag, zu dem die Sitzung gehoert."""
    treffer = [x for x in eintraege if adresse in [s["address"] for s in x["sitzungen"]]]
    assert len(treffer) == 1, (adresse, eintraege)
    return treffer[0]


def welt_von(*sitzungen, **aenderungen):
    """Stand, den der hc-Stub meldet; aenderungen[adresse] ueberschreibt Felder."""
    welt = {}
    for _, t, g in sitzungen:
        r = t["report"] or {}
        welt[t["address"]] = dict({"state": t["status"], "turn": t["turn"], "msg": r.get("msg", ""),
                                   "app": r.get("app", "claude-code"), "kind": r.get("kind"),
                                   "text": (g or {}).get("text", "")}, **aenderungen.get(t["address"], {}))
    return welt


def antworte(sitzungen, adresse, wahl, welt):
    """Bildet die Eintraege, antwortet auf den Eintrag der Sitzung `adresse` ueber den hc-Stub."""
    return js(f"""
        const s = stubHc(e.welt);
        const eintrag = {F_EINTRAEGE}(e.terminals, e.agents, e.lesen, e.lagebild, e.jetzt)
          .find(x => x.sitzungen.some(z => z.address === e.adresse));
        const z = {F_ZUSTAND}();
        const r = await {F_ANTWORTEN}(z, eintrag, e.wahl, {{ hc: s.hc, schlafen }});
        return {{ r, log: s.log, gesperrt: {F_GESPERRT}(z, eintrag) }};""",
              **daten(sitzungen), adresse=adresse, wahl=wahl, welt=welt)


def aufrufe(log, befehl):
    return [a for a in log if a[0] == befehl]


# --- Modell: Arten und Quellen --------------------------------------------------------------------

@braucht_node
def test_freigabearten_und_fragetexte():
    """AC-1
    Given Sitzungen im Schritt `approved`, `go`, `override` und „Test möglich“
    When das Modell die Einträge bildet
    Then erscheinen Art, Fragetext und Antwortwort wörtlich wie in der Tabelle (Freigabe, Ausnahme, Gerätetest)
    """
    s = [sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"), name="Bon teilen",
                 ticket="214"),
         sitzung("t2", bild=bildschirm("Fertig umgesetzt."), name="Export", turn="du", next="go"),
         sitzung("t3", bild=bildschirm("❗ Du: `override` — Prüfschritt hängt fest"), name="Gate"),
         sitzung("t4", bild=bildschirm("❗ Du: Test möglich — Bitte auf dem iPhone den Export prüfen"), name="App"),
         sitzung("mini/t9", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"), name="Fern",
                 cwd=HOME + "/wetterfrosch")]
    erg = bilde(*s)
    assert len(erg) == 5
    erwartet = {
        "t1": ("Freigabe", "Anforderungen für „Bon teilen“ freigeben?", "approved"),
        "t2": ("Freigabe", "Ergebnis für „Export“ freigeben?", "go"),
        "t3": ("Ausnahme", "Einmalig am Prüfschritt vorbei?", "override"),
        "t4": ("Gerätetest", "Bitte auf dem iPhone den Export prüfen", "jetzt ist ein Test möglich"),
        "mini/t9": ("Freigabe", "Anforderungen für „Fern“ freigeben?", "approved"),
    }
    for adresse, (art, frage, wort) in erwartet.items():
        x = von(erg, adresse)
        assert (x["art"], x["frage"], x["wort"]) == (art, frage, wort), adresse
        assert x["hinweis"] == f"Sendet „{wort}“ an diese Sitzung"
        assert x["knoepfe"] == [FREIGEBEN, ANDERE, OEFFNEN]
    t1 = von(erg, "t1")
    assert (t1["projekt"], t1["ticket"], t1["dauer"]) == ("kassenbuch", "214", "5m")
    assert von(erg, "mini/t9")["rechner"] == "mini"
    assert von(erg, "mini/t9")["projekt"] == "wetterfrosch"


@braucht_node
def test_auswahl_erlaubnis_frage():
    """AC-2
    Given ein Dialog mit Antworten (eine empfohlen), eine Erlaubnis, eine Frage ohne Antworten und `turn=du`
          ohne Fußzeile
    When Einträge gebildet werden
    Then entstehen Auswahl, Erlaubnis und Frage mit den Fragetexten der Tabelle und „empfohlen“ an der
         richtigen Antwort
    """
    erg = bilde(sitzung("t1", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
                sitzung("t2", "blocked", report=dialog("approve Bash: rm -rf build", "permission"), bild=ERLAUBNIS),
                sitzung("t3", "blocked", report=dialog("answer: Soll ich die alte Tabelle löschen?"),
                        bild="● Frage offen.\n"),
                sitzung("t4", bild=bildschirm("Ich habe zwei Wege gefunden."), name="Belege prüfen", turn="du"))
    auswahl = von(erg, "t1")
    assert (auswahl["art"], auswahl["frage"]) == ("Auswahl", "Welche Datenbank?")
    assert auswahl["antworten"] == [
        {"n": 1, "text": "SQLite", "empfohlen": True, "beschreibung": "Lokal, ohne Server"},
        {"n": 2, "text": "Postgres", "empfohlen": False, "beschreibung": "Mit Server"}]
    erlaubnis = von(erg, "t2")
    assert (erlaubnis["art"], erlaubnis["frage"]) == ("Erlaubnis", "Darf die Sitzung Bash benutzen: rm -rf build?")
    assert [(a["n"], a["text"]) for a in erlaubnis["antworten"]] == [
        (1, "Yes"), (2, "Yes, and don't ask again for rm commands in /Users/erika/kassenbuch"),
        (3, "No, and tell Claude what to do differently (esc)")]
    assert not any(a["empfohlen"] for a in erlaubnis["antworten"])
    frage = von(erg, "t3")
    assert (frage["art"], frage["frage"], frage["antworten"]) == ("Frage", "Soll ich die alte Tabelle löschen?", [])
    ohne = von(erg, "t4")
    assert (ohne["art"], ohne["frage"]) == ("Frage", "Belege prüfen"), "ohne Warum und Frage: Titel der Sitzung"
    assert ohne["knoepfe"] == [ANDERE, OEFFNEN]


@braucht_node
def test_quellen_fusszeile_label_dialog():
    """AC-3
    Given Sitzungen mit Meldung des Plugins (`blocked`, `app=openspec`), auch bei widersprechendem Label, mit
          Fußzeile `❗ Du` (auch ohne Label), mit `✅` trotz Label `du`, nur Label und nur Dialog, sowie eine
          Fußzeile vor der letzten Eingabe des PO
    When Einträge gebildet werden
    Then zählt jede Quelle einmal je (Adresse, `turn`), die Meldung ergibt dieselbe Art wie die Fußzeile und
         keinen Dialog, Meldung und Fußzeile gehen dem Label vor und die veraltete Fußzeile zählt nicht
    """
    veraltet = ("❯ erst das\n\n● Frage:\n  ❗ Du: Rückfrage — alt\n\n❯ nimm blau\n\n● Mache ich, fertig.\n" + BOX)
    s = [sitzung("t1", "blocked", report=plugin("approved — Anforderungen freigeben"), name="Bon teilen",
                 bild=bildschirm("❗ Du: `approved` — Anforderungen freigeben"), turn="claude"),
         sitzung("t2", bild=bildschirm("❗ Du: `approved` — Anforderungen freigeben"), name="Bon teilen",
                 cwd=HOME + "/wetterfrosch"),
         sitzung("t3", bild=bildschirm("❗ Du: Rückfrage — Welche Farbe soll der Knopf haben?")),
         sitzung("t4", bild=bildschirm("✅ Erledigt: Bon teilen ausgeliefert"), turn="du", next="approved"),
         sitzung("t5", bild=bildschirm("Alles umgesetzt."), name="Belege", turn="du", next="approved"),
         sitzung("t6", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
         sitzung("t7", bild=veraltet),
         sitzung("t8", bild=bildschirm("❗ Du: Rückfrage — Soll der Export täglich laufen?"), turn="wartet"),
         sitzung("t9", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL, parent="t6"),
         sitzung("t10", bild=bildschirm("❗ Du: Rückfrage — Codex fragt"), app="codex")]
    erg = bilde(*s)
    adressen = sorted(z["address"] for x in erg for z in x["sitzungen"])
    assert adressen == ["t1", "t2", "t3", "t5", "t6", "t8"], "jede Quelle einmal, kein ✅, keine Teilagenten"
    meldung, fusszeile = von(erg, "t1"), von(erg, "t2")
    assert (meldung["art"], meldung["frage"]) == (fusszeile["art"], fusszeile["frage"]) == (
        "Freigabe", "Anforderungen für „Bon teilen“ freigeben?"), "Meldung wie Fusszeile, trotz Label claude"
    assert meldung["knoepfe"] == [FREIGEBEN, ANDERE, OEFFNEN], "Meldung ist kein Dialog"
    assert (von(erg, "t3")["art"], von(erg, "t3")["frage"]) == ("Frage", "Welche Farbe soll der Knopf haben?")
    assert von(erg, "t5")["art"] == "Freigabe"
    assert von(erg, "t6")["art"] == "Auswahl"
    assert von(erg, "t8")["frage"] == "Soll der Export täglich laufen?", "Fusszeile vor Label `wartet`"

    # gelesen wird einmal je (Adresse, turn), nur beendete Zuege von Claude-Sitzungen ohne Eltern
    def auftraege(sitzungen, lesen):
        return js(f"return {F_LESAUFTRAEGE}(e.terminals, e.agents, e.lesen);",
                  agents=[a for a, _, _ in sitzungen], terminals=[t for _, t, _ in sitzungen], lesen=lesen)

    roh = [sitzung("t1", zug=3), sitzung("t2", "working"), sitzung("t3", parent="t1"),
           sitzung("t4", app="codex"), sitzung("t5", "done", zug=1)]
    assert sorted(auftraege(roh, {})) == ["t1", "t5"]
    assert auftraege(roh, {"t1": {"turn": 3, "text": ""}, "t5": {"turn": 1, "text": ""}}) == []
    neu = [sitzung("t1", zug=4), sitzung("t5", "done", zug=1)]
    assert auftraege(neu, {"t1": {"turn": 3, "text": ""}, "t5": {"turn": 1, "text": ""}}) == ["t1"]


@braucht_node
def test_reihenfolge_und_haelt_auf():
    """AC-4
    Given Einträge mit unterschiedlich vielen wartenden Sitzungen und Lagebild-Zeilen mit `wartet_auf`
    When sortiert wird
    Then steht N absteigend vorn, bei Gleichstand die längste Wartezeit, „hält N auf“ erscheint erst ab 2, und
         ohne Lagebild-Datei zählen nur Sitzungen
    """
    s = [sitzung("t1", seit=5, bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"), ticket="214"),
         sitzung("t2", seit=30, bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"),
                 cwd=HOME + "/wetterfrosch"),
         sitzung("t3", "blocked", seit=2, report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
         sitzung("t4", "blocked", seit=3, report=dialog(AUSWAHL_MSG), bild=AUSWAHL)]

    def zeile(n, zustand, *wartet_auf, repo="kassenbuch"):
        return {"repo": repo, "n": n, "titel": f"Aufgabe {n}", "kennung": f"A{n}", "zustand": zustand,
                "wartet_auf": list(wartet_auf)}

    lagebild = {"version": 1, "zeitpunkt": 1, "vorhaben": [{
        "schluessel": "epic:kassenbuch#200", "art": "epic", "zeitpunkt": 1, "ausfall": False, "zeilen": [
            zeile(220, "wartet", "kassenbuch#214"), zeile(221, "haengt_fest", "kassenbuch#214", "kassenbuch#7"),
            zeile(222, "fertig", "kassenbuch#214"), zeile(9, "wartet", "wetterfrosch#214", repo="wetterfrosch")]}]}
    mit = bilde(*s, lagebild=lagebild)
    assert [sorted(z["address"] for z in x["sitzungen"]) for x in mit] == [["t1"], ["t3", "t4"], ["t2"]]
    assert [(x["haelt"], x["haeltText"]) for x in mit] == [(3, "hält 3 auf"), (2, "hält 2 auf"), (1, "")]
    ohne = bilde(*s, lagebild=None)
    assert [sorted(z["address"] for z in x["sitzungen"]) for x in ohne] == [["t3", "t4"], ["t2"], ["t1"]]
    assert [x["haeltText"] for x in ohne] == ["hält 2 auf", "", ""]
    assert von(ohne, "t3")["dauer"] == "3m", "zusammengefasst: laengste Wartezeit"


@braucht_node
def test_zusammenfassen_und_freigaben_nie():
    """AC-5
    Given zwei Sitzungen im Projekt kassenbuch mit gleicher Frage (nur Groß/Klein und Satzzeichen verschieden)
          und gleichen Antworten, eine sinngleiche anders formulierte Frage und zwei Freigaben im Projekt
          wetterfrosch
    When zusammengefasst wird
    Then ergeben die zwei gleichen Fragen einen Eintrag, die anders formulierte bleibt getrennt und die Freigaben
         bleiben zwei Einträge
    """
    wetter, erlaubnis = HOME + "/wetterfrosch", dialog("approve Bash: rm -rf build", "permission")
    erg = bilde(
        sitzung("t1", "blocked", report=dialog("answer: Welche Datenbank? (SQLite · Postgres)"), bild=AUSWAHL),
        sitzung("t2", "blocked", report=dialog("answer: welche  Datenbank. (sqlite · Postgres!)"), bild=AUSWAHL),
        sitzung("t3", "blocked", report=dialog("answer: Welches Datenbanksystem nehmen wir? (SQLite · Postgres)"),
                bild=AUSWAHL),
        sitzung("t6", "blocked", report=dialog("answer: Welche Datenbank? (SQLite · Postgres)"), bild=AUSWAHL,
                cwd=wetter),
        sitzung("t4", bild=bildschirm("Fertig."), name="Radar", cwd=wetter, turn="du", next="approved"),
        sitzung("t5", bild=bildschirm("Fertig."), name="Radar", cwd=wetter, turn="du", next="approved"),
        sitzung("t7", "blocked", report=erlaubnis, bild=ERLAUBNIS),
        sitzung("t8", "blocked", report=erlaubnis, bild=ERLAUBNIS))
    gruppen = sorted(sorted(z["address"] for z in x["sitzungen"]) for x in erg)
    assert gruppen == [["t1", "t2"], ["t3"], ["t4"], ["t5"], ["t6"], ["t7"], ["t8"]]
    zusammen = von(erg, "t1")
    assert (zusammen["art"], zusammen["haeltText"]) == ("Auswahl", "hält 2 auf")


# --- Modell: Antworten ------------------------------------------------------------------------------

@braucht_node
def test_zusammengefasst_antwort_je_sitzung():
    """AC-6
    Given ein zusammengefasster Eintrag und ein Stub für `hc`
    When geantwortet wird
    Then wird je Sitzung einzeln geprüft und gesendet, und scheitert eine, bleibt der Eintrag nur für diese
    """
    s = [sitzung("t1", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
         sitzung("t2", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL)]
    erg = antworte(s, "t1", {"auswahl": "SQLite"}, welt_von(*s, t2={"fehler": "keys"}))
    log = erg["log"]
    for adresse in ("t1", "t2"):
        idx = [i for i, a in enumerate(log) if adresse in a]
        gets = [i for i in idx if log[i][0] == "get"]
        keys = [i for i in idx if log[i][0] == "keys"]
        assert gets and keys and gets[0] < keys[0], f"{adresse}: erst eigene Pruefung, dann senden"
    assert ["keys", "t1", "1"] in log and ["keys", "t2", "1"] in log
    assert erg["r"]["ergebnisse"] == {"t1": "gesendet", "t2": "fehler"}
    assert erg["r"]["offen"] == ["t2"]
    assert erg["r"]["meldung"] == NICHT_ANGEKOMMEN
    # eigene Pruefung je Sitzung: die erledigte wird uebersprungen, die andere bekommt die Antwort
    erg = antworte(s, "t1", {"auswahl": "SQLite"}, welt_von(*s, t1={"turn": 4, "state": "working", "msg": ""}))
    assert erg["r"]["ergebnisse"] == {"t1": "erledigt", "t2": "gesendet"}
    assert [a for a in aufrufe(erg["log"], "keys") if "t1" in a] == []


@braucht_node
def test_pruefung_direkt_vor_dem_senden():
    """AC-7
    Given ein Eintrag, dessen Sitzung sich laut `hc get` in Zustand, `turn` oder `msg` geändert hat
    When geantwortet wird
    Then erscheint „Hat sich erledigt“ und `hc send` und `hc keys` werden nicht aufgerufen; bei unverändertem
         Zustand wird einmal gesendet
    """
    frei = [sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))]
    meldung = [sitzung("t1", "blocked", report=plugin("approved — Anforderungen prüfen"))]
    auswahl = [sitzung("t1", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL)]
    faelle = [(frei, {"text": "approved"}, {"state": "working"}),
              (frei, {"text": "approved"}, {"turn": 4}),
              (meldung, {"text": "approved"}, {"msg": "go — Ergebnis freigeben"}),
              (auswahl, {"auswahl": "SQLite"}, {"msg": "answer: Andere Frage? (Ja · Nein)"}),
              (auswahl, {"auswahl": "SQLite"}, {"state": "idle", "msg": "", "kind": None})]
    for s, wahl, aenderung in faelle:
        erg = antworte(s, "t1", wahl, welt_von(*s, t1=aenderung))
        assert erg["r"]["meldung"] == ERLEDIGT, aenderung
        assert aufrufe(erg["log"], "send") == [] and aufrufe(erg["log"], "keys") == [], aenderung
        assert aufrufe(erg["log"], "get"), "Pruefung per hc get"
    erg = antworte(frei, "t1", {"text": "approved"}, welt_von(*frei))
    assert erg["r"]["meldung"] == "" and len(aufrufe(erg["log"], "send")) == 1
    assert erg["log"].index(aufrufe(erg["log"], "get")[0]) < erg["log"].index(aufrufe(erg["log"], "send")[0])


@braucht_node
def test_aufrufe_beim_antworten():
    """AC-8
    Given ein Texteintrag und ein Auswahleintrag
    When geantwortet wird
    Then lautet der Aufruf `hc send --json <address> <Text>` ohne `--force`, bei `blocked` mit `app=openspec`
         mit `--force`, bei einem echten Dialog nie Text, sondern die Nummer per `hc keys` und bei noch offenem
         Dialog danach `enter`
    """
    frei = [sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))]
    erg = antworte(frei, "t1", {"text": "approved"}, welt_von(*frei))
    assert aufrufe(erg["log"], "send") == [["send", "--json", "t1", "approved"]]

    frage = [sitzung("t4", bild=bildschirm("Weiter so."), turn="du")]
    erg = antworte(frage, "t4", {"text": "Nimm blau"}, welt_von(*frage))
    assert aufrufe(erg["log"], "send") == [["send", "--json", "t4", "Nimm blau"]]

    meldung = [sitzung("t2", "blocked", report=plugin("approved — Anforderungen prüfen"))]
    erg = antworte(meldung, "t2", {"text": "approved"}, welt_von(*meldung))
    gesendet = aufrufe(erg["log"], "send")
    assert len(gesendet) == 1 and gesendet[0][:2] == ["send", "--json"] and "--force" in gesendet[0]
    assert gesendet[0][-2:] == ["t2", "approved"]

    auswahl = [sitzung("t3", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL)]
    erg = antworte(auswahl, "t3", {"auswahl": "Postgres"}, welt_von(*auswahl))
    assert aufrufe(erg["log"], "keys") == [["keys", "t3", "2"]]
    assert aufrufe(erg["log"], "send") == []
    erg = antworte(auswahl, "t3", {"auswahl": "Postgres"}, welt_von(*auswahl, t3={"klemmt": True}))
    assert aufrufe(erg["log"], "keys") == [["keys", "t3", "2"], ["keys", "t3", "enter"]]
    # bei einem echten Dialog nie Text und nie --force
    erg = antworte(auswahl, "t3", {"text": "Postgres"}, welt_von(*auswahl))
    assert aufrufe(erg["log"], "send") == []
    assert not any("--force" in a for a in erg["log"])


@braucht_node
def test_sperre_gegen_doppelklick():
    """AC-9
    Given ein laufendes Senden
    When der Nutzer ein zweites Mal klickt
    Then sind die Knöpfe gesperrt und es wird genau einmal gesendet
    """
    s = [sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))]
    erg = js(f"""
        const s = stubHc(e.welt, true);
        const [eintrag] = {F_EINTRAEGE}(e.terminals, e.agents, e.lesen, e.lagebild, e.jetzt);
        const z = {F_ZUSTAND}(), aus = {{ vorher: {F_GESPERRT}(z, eintrag) }};
        const erster = {F_ANTWORTEN}(z, eintrag, {{ text: "approved" }}, {{ hc: s.hc, schlafen }});
        aus.sofort = {F_GESPERRT}(z, eintrag);
        aus.zweiter = await {F_ANTWORTEN}(z, eintrag, {{ text: "approved" }}, {{ hc: s.hc, schlafen }});
        await warteBis(() => s.log.some(a => a[0] === "send"));
        aus.waehrend = {F_GESPERRT}(z, eintrag);
        aus.dritter = await {F_ANTWORTEN}(z, eintrag, {{ text: "approved" }}, {{ hc: s.hc, schlafen }});
        s.freigeben();
        aus.erster = await erster;
        aus.nachher = {F_GESPERRT}(z, eintrag);
        aus.sends = s.log.filter(a => a[0] === "send").length;
        return aus;""", **daten(s), welt=welt_von(*s))
    assert erg["vorher"] is False
    assert erg["sofort"] is True and erg["waehrend"] is True
    assert erg["zweiter"]["gesperrt"] is True and erg["dritter"]["gesperrt"] is True
    assert erg["sends"] == 1
    assert erg["erster"]["ergebnisse"] == {"t1": "gesendet"}
    assert erg["nachher"] is False
    main = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.search(rf"\b{F_GESPERRT}\(", main) and re.search(rf"\b{F_ANTWORTEN}\(", main)


@braucht_node
def test_misserfolg_nicht_angekommen():
    """AC-10
    Given ein Stub, dessen `hc send` fehlschlägt
    When geantwortet wird
    Then erscheint „Nicht angekommen“ und der Eintrag bleibt
    """
    s = [sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))]
    erg = antworte(s, "t1", {"text": "approved"}, welt_von(*s, t1={"fehler": "send"}))
    assert erg["r"]["meldung"] == NICHT_ANGEKOMMEN
    assert erg["r"]["offen"] == ["t1"] and erg["r"]["ergebnisse"] == {"t1": "fehler"}
    assert erg["gesperrt"] is False, "nach dem Misserfolg wieder bedienbar"
    vorher = bilde(*s)
    assert [x["frage"] for x in sicht(*s, vorher=vorher)["eintraege"]] == [vorher[0]["frage"]]


@braucht_node
def test_mehrfachfragen_nur_oeffnen():
    """AC-11
    Given ein Dialog mit Reiterleiste `←  ☐ …  →` sowie ein offener Auswahl- und Erlaubnis-Dialog
    When die Knöpfe gebildet werden
    Then gibt es bei Mehrfachfragen nur „Öffnen“ und bei Auswahl und Erlaubnis kein „Andere Antwort …“,
         sondern „Öffnen“
    """
    erg = bilde(sitzung("t1", "blocked", report=dialog("answer: Welche Datenbank? (SQLite · Postgres)"),
                        bild=MEHRFACH),
                sitzung("t2", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
                sitzung("t3", "blocked", report=dialog("approve Bash: rm -rf build", "permission"), bild=ERLAUBNIS),
                sitzung("t4", "blocked", report=dialog("answer: Wie weiter?"), bild="● Offen.\n"))
    mehrfach = von(erg, "t1")
    assert mehrfach["knoepfe"] == [OEFFNEN] and mehrfach["antworten"] == []
    for adresse in ("t2", "t3", "t4"):
        x = von(erg, adresse)
        assert ANDERE not in x["knoepfe"] and OEFFNEN in x["knoepfe"], adresse
        assert FREIGEBEN not in x["knoepfe"], adresse
    assert von(erg, "t4")["knoepfe"] == [OEFFNEN], "Dialog ohne lesbare Antworten"
    assert len(von(erg, "t2")["antworten"]) == 2 and len(von(erg, "t3")["antworten"]) == 3


# --- Mod ------------------------------------------------------------------------------------------

def test_kein_befehl_zum_antworten(tmp_path):
    """AC-12
    Given der Quelltext des Mods und seine mod.json
    When er geprüft wird
    Then enthält er kein `nextCommand`, keinen Befehl und keinen geteilten Wert, der eine Antwort auslöst, und
         `herdr-app check` ist grün (Test übersprungen ohne herdr-app)
    """
    modell = (MOD / "modell.js").read_text(encoding="utf-8")
    quelle = (MOD / "main.js").read_text(encoding="utf-8") + modell
    assert not re.search(r"\b(nextCommand|setShared|shared|registerCommand|commands|setAgentOrder|exec|"
                         r"writeTextFile|fetch)\b", quelle)
    assert set(re.findall(r'\brun\("([^"]+)"', quelle)) <= {"pane.focus"}
    assert not re.search(r"^\s*import ", modell, re.M), "modell.js bleibt rein"
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    mod = json.loads((MOD / "mod.json").read_text(encoding="utf-8"))
    assert isinstance(mod, dict) and not {"commands", "keys", "command"} & set(mod)
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "braucht-dich")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- Modell: Liste ----------------------------------------------------------------------------------

@braucht_node
def test_verschwinden():
    """AC-13
    Given einen Eintrag, bei dem Dialog, Label `du`, Zug oder Sitzung nicht mehr gelten
    When neu gezeichnet wird
    Then ist der Eintrag weg
    """
    erst = sicht(sitzung("t1", "blocked", report=dialog(AUSWAHL_MSG), bild=AUSWAHL),
                 sitzung("t2", bild=bildschirm("Weiter."), turn="du"),
                 sitzung("t3", zug=3, bild=bildschirm("❗ Du: Rückfrage — Welche Farbe?")),
                 sitzung("t4", bild=bildschirm("Weiter."), turn="du"))
    assert len(erst["eintraege"]) == 4
    dann = sicht(sitzung("t1", "working"),
                 sitzung("t2", bild=bildschirm("Weiter."), turn="claude"),
                 sitzung("t3", zug=4, bild=bildschirm("❗ Du: Rückfrage — Welche Farbe?"), bild_zug=3),
                 vorher=erst["eintraege"])
    assert dann["eintraege"] == []
    assert dann["leer"] == LEER


@braucht_node
def test_rechner_nicht_erreichbar():
    """AC-14
    Given ein Rechner mit `layout = unavailable` und Einträgen von zuvor
    When gezeichnet wird
    Then bleiben sie ausgegraut mit Alter und „Rechner nicht erreichbar“, ohne Antwortknöpfe
    """
    bereit = [{"name": None, "layout": "ready"}, {"name": "mini", "layout": "ready"}]
    weg = [{"name": None, "layout": "ready"}, {"name": "mini", "layout": "unavailable"}]
    lokal = sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))
    fern = sitzung("mini/t7", seit=5, bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"))
    erst = sicht(lokal, fern, machines=bereit)
    assert len(erst["eintraege"]) == 2
    assert all(not x["ausgegraut"] and x["stoerung"] == "" for x in erst["eintraege"])
    dann = sicht(lokal, machines=weg, jetzt=JETZT + 10 * MIN, vorher=erst["eintraege"])
    grau = von(dann["eintraege"], "mini/t7")
    assert grau["ausgegraut"] is True and grau["stoerung"] == NICHT_ERREICHBAR
    assert grau["knoepfe"] == [] and grau["antworten"] == []
    assert grau["dauer"] == "15m", "Alter laeuft weiter"
    assert not von(dann["eintraege"], "t1")["ausgegraut"]
    # noch einmal nicht erreichbar: bleibt; wieder erreichbar ohne die Sitzung: weg
    nochmal = sicht(lokal, machines=weg, jetzt=JETZT + 20 * MIN, vorher=dann["eintraege"])
    assert von(nochmal["eintraege"], "mini/t7")["ausgegraut"] is True
    zurueck = sicht(lokal, machines=bereit, jetzt=JETZT + 30 * MIN, vorher=nochmal["eintraege"])
    assert [z["address"] for x in zurueck["eintraege"] for z in x["sitzungen"]] == ["t1"]


@braucht_node
def test_ausgeblendet_zeile():
    """AC-15
    Given ruhende Sitzungen mit `turn=wartet`, `working`, `turn=claude`, `⏳`, `✅` und unbekanntem Wort
    When die Zeile gebildet wird
    Then lautet sie `N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar` mit entfallenden Nullteilen,
         das unbekannte Wort zählt als unklar
    """
    s = [sitzung("t1", turn="wartet", bild=bildschirm("Pause.")),
         sitzung("t2", "working"),
         sitzung("t3", turn="claude", bild=bildschirm("Zwischenstand.")),
         sitzung("t4", bild=bildschirm("⏳ Läuft noch: Tests laufen")),
         sitzung("t5", bild=bildschirm("✅ Erledigt: ausgeliefert")),
         sitzung("t6", turn="quatsch", bild=bildschirm("Irgendwas.")),
         sitzung("t7", bild=bildschirm("❗ Du: Rückfrage — Welche Farbe?")),
         sitzung("t8", "working", parent="t2"),
         sitzung("t9", "working", app="codex")]
    a = sicht(*s)["ausgeblendet"]
    assert a["text"] == "6 ausgeblendet: 1 pausiert, 1 fertig, 3 läuft noch, 1 unklar"
    assert sorted(n["address"] for n in a["namen"]) == ["t1", "t2", "t3", "t4", "t5", "t6"]
    assert all(n["pane"] == "p-" + n["address"] and "titel" in n for n in a["namen"])
    a = sicht(sitzung("t2", "working"), sitzung("t5", bild=bildschirm("✅ Erledigt: ausgeliefert")))["ausgeblendet"]
    assert a["text"] == "2 ausgeblendet: 1 fertig, 1 läuft noch"
    assert sicht(sitzung("t7", bild=bildschirm("❗ Du: Rückfrage — Welche Farbe?")))["ausgeblendet"] is None


@braucht_node
def test_leere_liste():
    """AC-16
    Given keine wartende Sitzung
    When gezeichnet wird
    Then zeigt der Kopf keinen Zähler und die Zeile lautet „Nichts wartet auf dich“
    """
    leer = sicht()
    assert (leer["kopf"], leer["zahl"], leer["bereich"], leer["leer"], leer["eintraege"]) == (
        "Braucht dich", "", "alle Rechner", LEER, [])
    ruhig = sicht(sitzung("t1", "working"))
    assert (ruhig["zahl"], ruhig["leer"], ruhig["eintraege"]) == ("", LEER, [])
    voll = sicht(sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen")),
                 sitzung("t2", bild=bildschirm("❗ Du: Rückfrage — Welche Farbe?")))
    assert (voll["kopf"], voll["zahl"], voll["leer"]) == ("Braucht dich", "2", "")


# --- Skript ---------------------------------------------------------------------------------------

OPENSPEC = {"id": "root", "type": "row", "titlebar": "none", "title": "OpenSpec",
            "children": [{"id": "sidebar", "type": "column", "children": []},
                         {"id": "work", "type": "column", "children": []},
                         {"id": "openspec-tickets", "type": "block", "size": {"px": 268}, "min": 200, "max": 420,
                          "content": {"mod": "openspec-tickets"}}]}


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Wegwerf-Ordner mit eingerichteter Ticket-Spalte, Asks und Stub herdr-app."""
    home = tmp_path / "app"
    for ordner in ("layouts", "mods/openspec-tickets", "mods/asks"):
        (home / ordner).mkdir(parents=True)
    (home / "layouts/main.json").write_text(json.dumps(dict(OPENSPEC, title="Main", children=OPENSPEC["children"][:2])))
    (home / "layouts/openspec.json").write_text(json.dumps(OPENSPEC))
    (home / "mods/openspec-tickets/installation.json").write_text(json.dumps({"vorher": "terminals"}))
    (home / "mods/openspec-tickets/main.js").write_text("// Ticket-Spalte")
    (home / "mods/asks/main.js").write_text("// Asks")
    (home / "gezeigt.txt").write_text("openspec")
    binordner = tmp_path / "bin"
    binordner.mkdir()
    stub = binordner / "herdr-app"
    stub.write_text(STUB.format(python=sys.executable))
    stub.chmod(0o755)
    monkeypatch.setenv("HERDR_APP_HOME", str(home))
    monkeypatch.setenv("PATH", f"{binordner}{os.pathsep}{os.environ['PATH']}")
    return home


def skript(befehl):
    return subprocess.run([sys.executable, str(SKRIPT), befehl], capture_output=True, text=True, timeout=60)


def test_einrichten_und_fremde_dateien(app, monkeypatch):
    """AC-17
    Given ein Wegwerf-Ordner (HERDR_APP_HOME) mit openspec.json und ein Stub herdr-app
    When einrichten läuft (auch mit fremden gleichnamigen Dateien, ohne openspec.json und mit fehlschlagendem
         check)
    Then entsteht `layouts/braucht-dich.json` mit Titel „Braucht dich“ und der Spalte 320 px aus beiden Blöcken
         ohne Asks, in den drei Fehlerfällen Abbruch ohne Änderung mit Exit 1
    """
    assert SKRIPT.exists(), "scripts/herdr_app_braucht_dich.py fehlt"

    def scheitert(hinweis=None):
        vorher = stand(app)
        lauf = skript("einrichten")
        assert lauf.returncode == 1, lauf.stdout + lauf.stderr
        assert lauf.stderr.strip() and "Traceback" not in lauf.stderr
        assert stand(app) == vorher
        if hinweis:
            assert hinweis in lauf.stdout + lauf.stderr
        return lauf

    # fehlschlagender check
    monkeypatch.setenv("STUB_CHECK", "fehler")
    scheitert()
    assert not (app / "mods/braucht-dich").exists()
    monkeypatch.delenv("STUB_CHECK")
    # fremde gleichnamige Dateien
    fremd = app / "layouts/braucht-dich.json"
    fremd.write_text("{}")
    scheitert()
    fremd.unlink()
    (app / "mods/braucht-dich").mkdir()
    (app / "mods/braucht-dich/main.js").write_text("// eigenes")
    scheitert()
    shutil.rmtree(app / "mods/braucht-dich")
    # ohne openspec.json bzw. ohne Block openspec-tickets
    original = (app / "layouts/openspec.json").read_text()
    (app / "layouts/openspec.json").unlink()
    scheitert("Ticket-Spalte")
    (app / "layouts/openspec.json").write_text(json.dumps(dict(OPENSPEC, children=OPENSPEC["children"][:2])))
    scheitert("Ticket-Spalte")
    (app / "layouts/openspec.json").write_text(original)

    # Erfolg
    vorher = stand(app)
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    nachher = stand(app)
    for name, inhalt in vorher.items():
        if name != "gezeigt.txt":
            assert nachher[name] == inhalt, f"{name} darf sich nicht aendern"
    layout = json.loads(nachher["layouts/braucht-dich.json"])
    assert layout["title"] == "Braucht dich"
    assert layout["children"][:-1] == OPENSPEC["children"][:-1]
    spalte = layout["children"][-1]
    assert spalte["type"] == "column" and spalte["size"] == {"px": 320}
    assert [(k["id"], k["type"], k["content"]["mod"], k["size"]) for k in spalte["children"]] == [
        ("braucht-dich", "block", "braucht-dich", {"weight": 1}),
        ("openspec-tickets", "block", "openspec-tickets", {"weight": 1})]
    assert '"asks"' not in json.dumps(layout), "Asks fehlt im Layout"
    assert (app / "mods/asks/main.js").exists(), "Asks bleibt installiert"
    for datei in ("main.js", "modell.js", "mod.json"):
        assert nachher[f"mods/braucht-dich/{datei}"] == (MOD / datei).read_bytes()
    assert json.loads(nachher["mods/braucht-dich/installation.json"])["vorher"] == "openspec"
    assert (app / "gezeigt.txt").read_text() == "braucht-dich"
    status = skript("status").stdout
    assert "eingerichtet: ja" in status and "braucht-dich" in status


def test_entfernen_stellt_ausgangszustand_her(app):
    """AC-18
    Given ein eingerichteter Zustand
    When entfernen (auch zweimal) läuft
    Then ist der Ausgangszustand wiederhergestellt und nur `layouts/braucht-dich.json` und `mods/braucht-dich`
         sind gelöscht
    """
    vorher = stand(app)
    assert skript("einrichten").returncode == 0
    assert (app / "layouts/braucht-dich.json").exists() and (app / "mods/braucht-dich").exists()
    for _ in range(2):
        lauf = skript("entfernen")
        assert lauf.returncode == 0, lauf.stdout + lauf.stderr
        assert stand(app) == vorher
    assert not (app / "mods/braucht-dich").exists() and not (app / "layouts/braucht-dich.json").exists()
    assert (app / "gezeigt.txt").read_text() == "openspec", "zurueck auf das vorher gezeigte Layout"
    assert "eingerichtet: nein" in skript("status").stdout
    # ohne installation.json: nichts loeschen
    (app / "layouts/braucht-dich.json").write_text("{}")
    vorher = stand(app)
    assert skript("entfernen").returncode == 0
    assert stand(app) == vorher


# --- Gegenpruefung (F001, F002, F004) ---------------------------------------------------------------

@braucht_node
def test_kaputtes_lagebild_wirft_nie():
    """F001 (AC-4): kaputte Lagebild-Datei zaehlt nichts, die Liste wirft nicht."""
    s = sitzung("t1", bild=bildschirm("❗ Du: `approved` — Anforderungen prüfen"), ticket="214")
    for kaputt in ({"vorhaben": "x"}, {"vorhaben": [None, 3, {"zeilen": "x"}]},
                   {"vorhaben": [{"zeilen": [None, "x", {"zustand": "wartet", "wartet_auf": "kassenbuch#214"}]}]}):
        erg = bilde(s, lagebild=kaputt)
        assert [(x["haelt"], x["haeltText"]) for x in erg] == [(1, "")], kaputt


@braucht_node
def test_ohne_projekt_oder_frage_nie_zusammen():
    """F004 (AC-5): ohne Projekt oder ohne Fragetext bleibt jede Sitzung ein eigener Eintrag."""
    frage = dialog("answer: Welche Datenbank? (SQLite · Postgres)")
    ohne_projekt = bilde(sitzung("t1", "blocked", report=frage, bild=AUSWAHL, cwd=""),
                         sitzung("t2", "blocked", report=frage, bild=AUSWAHL, cwd=""))
    assert sorted(len(x["sitzungen"]) for x in ohne_projekt) == [1, 1]
    leer = dialog("answer: ?")
    ohne_frage = bilde(sitzung("t3", "blocked", report=leer, bild="● Offen.\n"),
                       sitzung("t4", "blocked", report=leer, bild="● Offen.\n"))
    assert sorted(len(x["sitzungen"]) for x in ohne_frage) == [1, 1]


def test_einrichten_mit_fremden_kindern(app):
    """F002 (AC-17): Kinder ohne Objekt im Layout lassen einrichten nicht abstuerzen."""
    (app / "layouts/openspec.json").write_text(json.dumps(dict(OPENSPEC, children=["x"] + OPENSPEC["children"])))
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    layout = json.loads((app / "layouts/braucht-dich.json").read_text())
    assert layout["children"][0] == "x" and layout["children"][-1]["size"] == {"px": 320}
