"""Ticket-Leiste in der Ansicht „Klassisch“ (#1278). Logik über node, Einrichter gegen Wegwerf-Ordner, erfundene Daten.

Festgelegte Schnittstelle (die Umsetzung folgt diesen Tests). Alle reinen Funktionen liegen in issue.js: die Datei ist schon rein,
wird vom Einrichter kopiert (DATEIEN bleibt unverändert) und hält bereits Lesen und Ort des Issues; eine neue Datei brächte nur
einen weiteren Eintrag in DATEIEN ohne Gewinn.

- ausIssue(antwort) liefert zusätzlich `kurz: { ziel, warum, aendert: [], nicht } | null` aus dem Block
  `<!-- openspec-zusammenfassung v1 -->` … `<!-- /openspec-zusammenfassung -->` (Form aus #1283). `null`, wenn der Block fehlt,
  nicht geschlossen ist oder kein Ziel enthält. Fehlende andere Teile bleiben leer ("" bzw. []); höchstens drei Punkte.
  Der Block samt „## Zusammenfassung“ ist vor worumUndZiel entfernt: worum/ziel/bilder/stand sind gleich wie ohne Block (AC-8).
- gewaehlteSitzung(fokus, zuletzt, sitzungen) -> Sitzung | null: die Sitzung mit `address === fokus`; ist keine fokussiert
  (fokus null), die zuletzt gewählte, solange es sie gibt; sonst null.
- ticketLage(i, e) -> { lage, hinweis, inhalt }: i wie aus issueVon ({ repos, nr, key } | null), e der Eintrag in
  `this.issues[i.key]` ({ art, issue, geladen } | undefined). Lagetexte wie in `kontext` (main.js), Uhrzeit über uhr() aus modell.js:
  ohne Ticket „Diese Sitzung gehört zu keinem Ticket.“, unbekannt „Issue #N gibt es in R nicht.“, getrennt „GitHub ist gerade
  nicht erreichbar.“ (mit früher geladenem Inhalt angehängt „ Stand von HH:MM.“), noch nichts geladen „Issue #N wird geladen …“,
  sonst "". `inhalt`: ob Inhalt gezeigt wird (früher geladenes Issue vorhanden). `hinweis`: „Claude hat dieses Ticket noch nicht
  zusammengefasst.“, wenn Inhalt da ist, aber `kurz` null; sonst "".
- ticketSichtbar({ gemerkt, breite, trotzdem }) -> bool: ab 1200 px gilt die gemerkte Wahl (fehlt sie: sichtbar); unter 1200 px
  weicht die Leiste, außer `trotzdem` ist gesetzt. Die gemerkte Wahl ändert die Funktion nie.
- scripts/herdr_app_cockpit.py abgeleitetes_layout(): `arbeit` hat als drittes Kind den Block `leitstand-ticket`, 340 px,
  content { mod: "openspec-cockpit", props: { teil: "ticket" } }.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_herdr_app_cockpit_1229 as basis  # noqa: E402

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
heim = basis.heim
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

DATEIEN = {"issue.js": "openspec-cockpit/issue.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js",  # modell.js nutzt beide (#1282)
           "entscheidungen.js": "openspec-cockpit/entscheidungen.js", "projekte.js": "openspec-projekte/modell.js",
           "lagebild.js": "openspec-tickets/lagebild.js", "leitstand.js": "openspec-leitstand/leitstand.js"}

ZUSAMMENFASSUNG = """<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** Kunden zahlen mit einem Klick statt drei.

**Warum:** Viele brechen beim dritten Schritt ab.

**Was sich ändert:**
- Der Bezahlknopf steht direkt im Warenkorb
- Die Adresse wird vorausgefüllt

**Nicht dabei:** Nichts Besonderes.
<!-- /openspec-zusammenfassung -->
"""
REST = """Kunden brechen beim Bezahlen ab.

## Beobachtung
Der Knopf ist zu klein.

**Fertig, wenn**
- [x] Knopf ist größer
- [ ] Abbrüche gemessen

## Nicht hier
Neue Zahlarten.
"""
GELADEN = 1_797_685_500_000  # 2026-12-19T13:05:00Z, in Berlin 14:05


@pytest.fixture
def js(tmp_path):
    for name, quelle in DATEIEN.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as i from './issue.js';\nconst d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"const erg = (() => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def antwort(body, nr=120, titel="Bezahlen vereinfachen", kommentare=("Entwurf B gewählt.",)):
    return json.dumps({"data": {"repository": {"issue": {
        "number": nr, "title": titel, "url": f"https://github.com/henemm/shop/issues/{nr}", "state": "OPEN", "body": body,
        "parent": {"number": 20, "title": "Epic: Kasse", "subIssuesSummary": {"total": 4, "completed": 1}},
        "comments": {"nodes": [{"createdAt": f"2026-12-1{n}T10:00:00Z", "body": b} for n, b in enumerate(kommentare)]}}}}})


def lies(js, body, **k):
    return js("return i.ausIssue(d.a);", a=antwort(body, **k))


def ort(nr="120"):
    return {"repos": ["henemm/shop"], "nr": nr, "key": f"henemm/shop#{nr}"}


@braucht_node
def test_zusammenfassung_gelesen(js):  # AC-1
    x = lies(js, ZUSAMMENFASSUNG + "\n" + REST)
    assert x["kurz"] == {"ziel": "Kunden zahlen mit einem Klick statt drei.", "warum": "Viele brechen beim dritten Schritt ab.",
                         "aendert": ["Der Bezahlknopf steht direkt im Warenkorb", "Die Adresse wird vorausgefüllt"],
                         "nicht": "Nichts Besonderes."}
    assert (x["nr"], x["titel"], x["url"]) == ("120", "Bezahlen vereinfachen", "https://github.com/henemm/shop/issues/120")
    assert x["epic"] == {"nr": "20", "titel": "Kasse", "fertig": 1, "gesamt": 4}
    assert x["stand"]["text"].startswith("Entwurf B gewählt.")
    assert js("return i.ticketLage(d.o, { art: 'da', issue: d.x, um: 1, geladen: 1 });", o=ort(), x=x) == {
        "lage": "", "hinweis": "", "inhalt": True}


@braucht_node
def test_gewaehlte_sitzung(js):  # AC-2
    s = [basis.sitzung("t1", ticket="120"), basis.sitzung("t2", ticket="121")]
    erg = js("return [i.gewaehlteSitzung('t1', null, d.s), i.gewaehlteSitzung('t2', 't1', d.s), i.gewaehlteSitzung(null, 't2', d.s),"
             " i.gewaehlteSitzung(null, 't9', d.s), i.gewaehlteSitzung(null, null, d.s), i.gewaehlteSitzung(null, 't1', [])]"
             ".map(x => x?.address ?? null);", s=s)
    assert erg == ["t1", "t2", "t2", None, None, None]
    # Nach dem Wechsel zu t2 liegt für dessen Ticket noch nichts vor: nie der Inhalt von #120, sondern „wird geladen“.
    a = lies(js, ZUSAMMENFASSUNG)
    issues = {ort("120")["key"]: {"art": "da", "issue": a, "um": 1, "geladen": 1}}
    assert js("return i.ticketLage(d.o, d.issues[d.o.key]);", o=ort("121"), issues=issues) == {
        "lage": "Issue #121 wird geladen …", "hinweis": "", "inhalt": False}


@braucht_node
def test_zusammenfassung_fehlt_oder_unvollstaendig(js):  # AC-3
    ohne_ziel = ZUSAMMENFASSUNG.replace("**Ziel:** Kunden zahlen mit einem Klick statt drei.\n", "")
    offen = ZUSAMMENFASSUNG.replace("<!-- /openspec-zusammenfassung -->\n", "")
    for body in (REST, ohne_ziel + REST, offen + REST, ""):
        assert lies(js, body)["kurz"] is None, body
    nur_ziel = "<!-- openspec-zusammenfassung v1 -->\n## Zusammenfassung\n\n**Ziel:** Nur das Ziel.\n<!-- /openspec-zusammenfassung -->\n"
    assert lies(js, nur_ziel + REST)["kurz"] == {"ziel": "Nur das Ziel.", "warum": "", "aendert": [], "nicht": ""}
    viele = ZUSAMMENFASSUNG.replace("- Die Adresse wird vorausgefüllt\n", "- Zwei\n- Drei\n- Vier\n- Fünf\n")
    assert lies(js, viele)["kurz"]["aendert"] == ["Der Bezahlknopf steht direkt im Warenkorb", "Zwei", "Drei"]
    x = lies(js, REST)
    assert js("return i.ticketLage(d.o, { art: 'da', issue: d.x, um: 1, geladen: 1 });", o=ort(), x=x) == {
        "lage": "", "hinweis": "Claude hat dieses Ticket noch nicht zusammengefasst.", "inhalt": True}


@braucht_node
def test_lagetexte(js):  # AC-4
    x = lies(js, ZUSAMMENFASSUNG)
    erg = js("return [i.ticketLage(null, undefined), i.ticketLage(d.o, { art: 'unbekannt', issue: null, um: 1, geladen: 1 }),"
             " i.ticketLage(d.o, { art: 'getrennt', um: 1 }), i.ticketLage(d.o, { art: 'getrennt', issue: d.x, um: 2, geladen: d.g }),"
             " i.ticketLage(d.o, undefined)];", o=ort(), x=x, g=GELADEN)
    assert erg == [
        {"lage": "Diese Sitzung gehört zu keinem Ticket.", "hinweis": "", "inhalt": False},
        {"lage": "Issue #120 gibt es in henemm/shop nicht.", "hinweis": "", "inhalt": False},
        {"lage": "GitHub ist gerade nicht erreichbar.", "hinweis": "", "inhalt": False},
        {"lage": "GitHub ist gerade nicht erreichbar. Stand von 14:05.", "hinweis": "", "inhalt": True},
        {"lage": "Issue #120 wird geladen …", "hinweis": "", "inhalt": False}]


@braucht_node
def test_sichtbarkeit(js):  # AC-5
    erg = js("return [{ gemerkt: true, breite: 1600 }, { gemerkt: false, breite: 1600 }, { breite: 1600 },"
             " { gemerkt: false, breite: 1600, trotzdem: false }].map(x => i.ticketSichtbar(x));")
    assert erg == [True, False, True, False]


@braucht_node
def test_sichtbarkeit_schmal(js):  # AC-6
    erg = js("const w = { gemerkt: true, breite: 1100 }, f = [w, { ...w, trotzdem: true }, { gemerkt: false, breite: 1100, trotzdem: true },"
             " { gemerkt: true, breite: 1199 }, { gemerkt: true, breite: 1200 }, { gemerkt: true, breite: 1600, trotzdem: true },"
             " { gemerkt: false, breite: 1600, trotzdem: true }];"
             " const vorher = JSON.stringify(w), r = f.map(x => i.ticketSichtbar(x)); return [r, JSON.stringify(w) === vorher];")
    assert erg == [[False, True, True, False, True, True, False], True]


def test_layout_mit_ticketleiste(heim):  # AC-7
    pfad, layout = heim.ordner / "keys.json", heim.ordner / "layouts/leitstand.json"
    assert heim("einrichten").returncode == 0
    alt = json.loads(layout.read_text())  # Vorversion: „arbeit“ ohne Ticket-Leiste, eigene Taste des PO
    alt["children"][1]["children"][1]["children"] = [k for k in alt["children"][1]["children"][1]["children"] if k["id"] != "leitstand-ticket"]
    layout.write_text(json.dumps(alt))
    belegung = json.loads(pfad.read_text())
    belegung["global"]["cmd-9"] = "app.help"
    pfad.write_text(json.dumps(belegung))
    r = heim("einrichten")
    assert r.returncode == 0, r.stderr
    _kopf, stapel, _leiste = json.loads(layout.read_text())["children"]
    arbeit = stapel["children"][1]
    assert [k["id"] for k in arbeit["children"]] == ["sidebar", "work", "leitstand-ticket"]
    ticket = arbeit["children"][2]
    assert (ticket["type"], ticket["size"], ticket["content"]) == (
        "block", {"px": 340}, {"mod": "openspec-cockpit", "props": {"teil": "ticket"}})
    assert "layout.switch" not in heim.protokoll.read_text()
    assert json.loads(pfad.read_text())["global"] == {"cmd-1": "tab.select:1", "cmd-9": "app.help"}
    assert heim("entfernen").returncode == 0
    assert json.loads(pfad.read_text()) == {"global": {"cmd-1": "tab.select:1", "cmd-9": "app.help"}}
    assert not layout.exists() and not (heim.ordner / "mods/openspec-cockpit").exists()


@braucht_node
def test_entscheidungen_unveraendert(js):  # AC-8
    for vorn, hinten in ((ZUSAMMENFASSUNG, REST), ("", REST + "\n" + ZUSAMMENFASSUNG), (ZUSAMMENFASSUNG, "")):
        mit, ohne = lies(js, vorn + hinten), lies(js, hinten)
        assert {k: v for k, v in mit.items() if k != "kurz"} == {k: v for k, v in ohne.items() if k != "kurz"}
        assert "Zusammenfassung" not in mit["worum"] and "openspec-zusammenfassung" not in mit["worum"]
        assert "Kunden zahlen" not in mit["worum"] + mit["ziel"]


@braucht_node
def test_projekt_als_hauptueberschrift(js):  # AC-1 (Nachbesserung: Projektname oben in der Leiste)
    erg = js("return [i.ticketProjekt({ projekt: 'Loose Ends' }), i.ticketProjekt({ projekt: 'Ohne Projekt' }), i.ticketProjekt(null), i.ticketProjekt({})];")
    assert erg == ["Loose Ends", "", "", ""]
