"""Seitenleiste der Herdr-App nach Projekt -> Epic -> Sitzung (#1207): Modell ueber node, Skript gegen Wegwerf-Ordner.

Spec: docs/specs/fast/herdr-app-leiste-nach-projekt-1207.md (AC-1 bis AC-6; AC-7 ist Handabnahme).

Festgelegte Schnittstelle von core/herdr-app/openspec-projekte/modell.js (rein, ohne App-Zugriff; einziger
erlaubter Import ist "./lagebild.js", das beim Einrichten aus openspec-tickets daneben kopiert wird; die Tests
legen modell.js und lagebild.js genauso in einen gemeinsamen Ordner):

  export function gliedern(sitzungen, rechnerJson, lagebild, home, jetzt) -> Projekt[]
      sitzungen:   [{agent, terminal}]  agent wie agents() der App ({address, pane, status, since, title,
                   pane_name, space_name, ...}), terminal wie terminals() ({address, parent, cwd, state, labels})
                   address: "t1" = dieser Rechner, "<rechner>/t1" = fremder Rechner
      rechnerJson: Inhalt von ~/.openspec/dirigent/rechner.json als Text oder null (fehlt / nicht erreichbar);
                   Form {"<rechner>": {"ordner": {"<projekt>": "<pfad>"}, ...}}, Pfad absolut oder mit "~/"
      lagebild:    Inhalt der lagebild.json des Dirigenten als Text oder null (Form siehe lagebild.js:
                   {zeitpunkt, vorhaben: [{art: "epic", schluessel: "epic:<repo>#<n>", zeilen: [{repo, n, zustand}]}]})
      home:        Benutzerordner (fuer "~/" und Regel c), jetzt: Millisekunden
      Kaputte oder fehlende Eingaben werfen nie (AC-5).

  Projekt = {name, anzahl, eintraege}
      name:    Projektname; ohne erkennbares Projekt "Ohne Projekt"
      anzahl:  Zahl der Sitzungen des Projekts (Leitstand eingeschlossen)
      Reihenfolge der Projekte: alphabetisch nach name, "Ohne Projekt" zuletzt.
  Eintrag (eintraege), je nach art:
      {art: "sitzung", address, pane, rechner, titel, status}
          rechner = Vorsatz der Adresse vor "/", fuer diesen Rechner "hier"; titel = nicht leerer Text
      {art: "epic", nr: "<N>", text: "Epic #<N> · x/y"}   x = Zeilen mit zustand "fertig", y = alle Zeilen des Epics
      {art: "ohne-epic", text: "Ohne Epic"}

  Projekt je Sitzung, in dieser Rangfolge:
      (a) Label openspec.projekt
      (b) laengster passender Ordner (an Pfadgrenze) aus rechner.json des Rechners der Sitzung; fuer Sitzungen
          dieses Rechners (Adresse ohne Vorsatz) zaehlen die Ordner aller Eintraege
      (c) aus cwd: Teil vor "/.claude/worktrees/" (dessen letzter Ordner), sonst der erste Ordner unter
          <home>/Developer/ bzw. <home>/
      (d) sonst "Ohne Projekt"
  Epic einer Sitzung: epicVon(lagebild, {repo: <projekt>, nr: <Label openspec.ticket>}).
  Aufbau je Projekt: zuerst die Sitzung mit Label openspec.rolle=leitstand (ausserhalb der Epic-Gruppen).
      Gehoeren die uebrigen Sitzungen zu mehreren Epics: je Epic die Zeile "epic", darunter dessen Sitzungen,
      danach (nur wenn es solche gibt) "ohne-epic" mit den Sitzungen ohne Epic. Epics in der Reihenfolge ihrer
      dringendsten Sitzung (bei Gleichstand nach Nummer). Bei hoechstens einem Epic keine Zwischenzeilen.
      Innerhalb einer Gruppe: blocked > done > working > idle, dann nach Startzeit (since, aeltere zuerst,
      ohne since zuletzt).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from test_herdr_app_ticketspalte_1117 import STUB, stand  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-projekte"
LAGEBILD_JS = ROOT / "core" / "herdr-app" / "openspec-tickets" / "lagebild.js"
SKRIPT = ROOT / "scripts" / "herdr_app_projekte.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 100 * 24 * 60 * MIN
HOME = "/Users/erika"
DEV = HOME + "/Developer"
OHNE = "Ohne Projekt"


# --- Modell: Hilfen ---------------------------------------------------------------------------------

def sitzung(adresse, status="idle", seit=5, cwd=DEV + "/projekt-a", name=None, **labels):
    """{agent, terminal} wie die App sie liefert; labels ohne `openspec.`; seit = Minuten seit Start."""
    agent = {"address": adresse, "pane": "p-" + adresse, "app": "claude-code", "status": status,
             "title": "Titel " + adresse, "since": None if seit is None else JETZT - seit * MIN,
             "focused": False, "pane_name": None, "tab": "tab-" + adresse, "tab_name": "1", "space": "s",
             "space_name": name or "Raum " + adresse}
    terminal = {"address": adresse, "parent": None, "cwd": cwd, "state": "live",
                "labels": {"openspec." + k: v for k, v in labels.items()}}
    return {"agent": agent, "terminal": terminal}


def text_oder_none(wert):
    return wert if wert is None or isinstance(wert, str) else json.dumps(wert)


def gliedern(*sitzungen, rechner=None, lagebild=None):
    """Ruft gliedern() aus modell.js auf; rechner/lagebild als dict (wird JSON-Text), Text oder None."""
    assert (MOD / "modell.js").exists(), "core/herdr-app/openspec-projekte/modell.js fehlt"
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        shutil.copy(MOD / "modell.js", ordner / "modell.js")
        shutil.copy(LAGEBILD_JS, ordner / "lagebild.js")
        (ordner / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import { gliedern } from './modell.js';\n"
            "const e = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            "console.log(JSON.stringify(gliedern(e.sitzungen, e.rechner, e.lagebild, e.home, e.jetzt)));\n",
            encoding="utf-8")
        eingabe = {"sitzungen": list(sitzungen), "rechner": text_oder_none(rechner),
                   "lagebild": text_oder_none(lagebild), "home": HOME, "jetzt": JETZT}
        lauf = subprocess.run([NODE, str(ordner / "lauf.mjs")], input=json.dumps(eingabe),
                              capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ="UTC"))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def projekte(erg):
    """{Projektname: [Adressen]} in Eintragsreihenfolge."""
    return {p["name"]: [e["address"] for e in p["eintraege"] if e["art"] == "sitzung"] for p in erg}


def projekt_von(erg, adresse):
    treffer = [p["name"] for p in erg for e in p["eintraege"] if e.get("address") == adresse]
    assert len(treffer) == 1, (adresse, erg)
    return treffer[0]


def aufbau(projekt):
    """Eintraege als kurze Liste: Adresse fuer Sitzungen, sonst der Text der Zwischenzeile."""
    return [e["address"] if e["art"] == "sitzung" else e["text"] for e in projekt["eintraege"]]


def lagebild_daten():
    """Epic #10 (1 von 3 fertig) und Epic #20 (1 von 2 fertig) in projekt-a."""
    def zeile(n, zustand):
        return {"repo": "projekt-a", "n": n, "titel": f"Teil {n}", "zustand": zustand}
    return {"zeitpunkt": JETZT / 1000, "vorhaben": [
        {"art": "epic", "schluessel": "epic:projekt-a#10",
         "zeilen": [zeile(11, "fertig"), zeile(12, "arbeitet"), zeile(13, "wartet")]},
        {"art": "epic", "schluessel": "epic:projekt-a#20",
         "zeilen": [zeile(21, "fertig"), zeile(22, "steht")]}]}


RECHNER = {"laptop": {"plaetze": 2, "ordner": {"projekt_b": "~/Developer/projekt-b",
                                               "projekt_b_web": "~/Developer/projekt-b/web"}},
           "server": {"plaetze": 1, "ordner": {"projekt_c": DEV + "/projekt-c-server"}}}


# --- AC-1 ----------------------------------------------------------------------------------------

@braucht_node
def test_ac1_haupt_ordner_und_worktree_auf_zwei_rechnern_ein_projekt():
    """AC-1
    Given Sitzungen auf zwei Rechnern im selben Repo (Haupt-Ordner und Worktree `…/.claude/worktrees/x`)
    When die Leiste gegliedert wird
    Then stehen beide unter genau einem Projektkopf mit dem Repo-Namen, jede mit ihrem Rechner
    """
    erg = gliedern(sitzung("t1", cwd=DEV + "/projekt-a"),
                   sitzung("laptop/t2", cwd=DEV + "/projekt-a/.claude/worktrees/x"))
    assert [p["name"] for p in erg] == ["projekt-a"]
    kopf = erg[0]
    assert kopf["anzahl"] == 2
    zeilen = {e["address"]: e for e in kopf["eintraege"]}
    assert set(zeilen) == {"t1", "laptop/t2"}
    assert zeilen["t1"]["rechner"] == "hier"
    assert zeilen["laptop/t2"]["rechner"] == "laptop"
    for e in zeilen.values():
        assert e["art"] == "sitzung"
        assert isinstance(e["titel"], str) and e["titel"]
        assert e["pane"] == "p-" + e["address"]


@braucht_node
def test_ac1_mit_rechner_json_beide_unter_dem_repo_namen():
    rechner = {"macbook": {"ordner": {"projekt_a": "~/Developer/projekt-a"}},
               "laptop": {"ordner": {"projekt_a": DEV + "/projekt-a"}}}
    erg = gliedern(sitzung("t1", cwd=DEV + "/projekt-a"),
                   sitzung("laptop/t2", cwd=DEV + "/projekt-a/.claude/worktrees/x"), rechner=rechner)
    assert projekte(erg).keys() == {"projekt_a"}
    assert sorted(projekte(erg)["projekt_a"]) == ["laptop/t2", "t1"]


# --- AC-2 ----------------------------------------------------------------------------------------

@braucht_node
def test_ac2_label_vor_rechner_json_vor_ordnername():
    """AC-2
    Given eine Sitzung mit Label `openspec.projekt=projekt-a` in einem fremden Ordner
    When gruppiert wird
    Then steht sie unter „projekt-a“; ein Ordner aus rechner.json (`projekt-b` -> `projekt_b`) schlaegt die
         Ableitung aus dem Ordnernamen
    """
    erg = gliedern(sitzung("t1", cwd=DEV + "/fremd", projekt="projekt-a"),
                   sitzung("laptop/t2", cwd=DEV + "/projekt-b/src"),
                   sitzung("laptop/t3", cwd=DEV + "/projekt-b", projekt="projekt-a"),
                   rechner=RECHNER)
    assert projekt_von(erg, "t1") == "projekt-a"
    assert projekt_von(erg, "laptop/t2") == "projekt_b"
    assert projekt_von(erg, "laptop/t3") == "projekt-a", "Label hat Vorrang vor rechner.json"


@braucht_node
def test_ac2_laengster_passender_ordner_und_pfadgrenze():
    erg = gliedern(sitzung("laptop/t1", cwd=DEV + "/projekt-b/web/src"),
                   sitzung("laptop/t2", cwd=DEV + "/projekt-b/.claude/worktrees/y"),
                   sitzung("laptop/t3", cwd=DEV + "/projekt-bx"),
                   rechner=RECHNER)
    assert projekt_von(erg, "laptop/t1") == "projekt_b_web"
    assert projekt_von(erg, "laptop/t2") == "projekt_b"
    assert projekt_von(erg, "laptop/t3") == "projekt-bx", "nur an Pfadgrenze passend"


@braucht_node
def test_ac2_rechner_json_nur_des_eigenen_rechners():
    erg = gliedern(sitzung("laptop/t1", cwd=DEV + "/projekt-c-server/x"),
                   sitzung("server/t2", cwd=DEV + "/projekt-c-server/x"),
                   sitzung("t3", cwd=DEV + "/projekt-b"),
                   rechner=RECHNER)
    assert projekt_von(erg, "laptop/t1") == "projekt-c-server", "Ordner eines anderen Rechners zaehlt nicht"
    assert projekt_von(erg, "server/t2") == "projekt_c"
    assert projekt_von(erg, "t3") == "projekt_b", "Sitzung dieses Rechners: Ordner aller Eintraege"


@braucht_node
@pytest.mark.parametrize("cwd, name", [
    (DEV + "/projekt-a/sub/tiefer", "projekt-a"),
    (DEV + "/projekt-a/.claude/worktrees/issue-5", "projekt-a"),
    ("/srv/projekt-d/.claude/worktrees/z", "projekt-d"),
    (HOME + "/notizen/x", "notizen"),
    (HOME, OHNE),
    ("/tmp/irgendwas", OHNE),
    ("", OHNE),
    (None, OHNE),
])
def test_regel_c_aus_dem_ordner(cwd, name):
    assert projekt_von(gliedern(sitzung("t1", cwd=cwd)), "t1") == name


@braucht_node
def test_reihenfolge_der_projekte_ohne_projekt_zuletzt():
    erg = gliedern(sitzung("t1", cwd="/tmp/x"), sitzung("t2", cwd=DEV + "/zeta"),
                   sitzung("t3", cwd=DEV + "/alpha"), sitzung("t4", cwd=DEV + "/alpha/sub"))
    assert [(p["name"], p["anzahl"]) for p in erg] == [("alpha", 2), ("zeta", 1), (OHNE, 1)]
    assert gliedern() == []


# --- AC-3 ----------------------------------------------------------------------------------------

@braucht_node
def test_ac3_leitstand_zuerst_auch_vor_wartenden():
    """AC-3
    Given eine Sitzung mit Label `openspec.rolle=leitstand` und weitere Sitzungen desselben Projekts, auch wartende
    When gezeichnet wird
    Then ist die Leitstand-Sitzung der erste Eintrag des Projekts
    """
    erg = gliedern(sitzung("t1", "blocked", seit=50), sitzung("t2", "done", seit=40),
                   sitzung("laptop/t9", "idle", seit=1, rolle="leitstand"), sitzung("t3", "working", seit=30))
    assert len(erg) == 1
    assert erg[0]["eintraege"][0]["address"] == "laptop/t9"
    assert aufbau(erg[0]) == ["laptop/t9", "t1", "t2", "t3"]


@braucht_node
def test_reihenfolge_blocked_done_working_idle_dann_startzeit():
    erg = gliedern(sitzung("t1", "idle", seit=5), sitzung("t2", "working", seit=3), sitzung("t3", "done", seit=9),
                   sitzung("t4", "blocked", seit=1), sitzung("t5", "blocked", seit=7), sitzung("t6", "idle", seit=None),
                   sitzung("t7", "idle", seit=20))
    assert aufbau(erg[0]) == ["t5", "t4", "t3", "t2", "t7", "t1", "t6"]


# --- AC-4 ----------------------------------------------------------------------------------------

@braucht_node
def test_ac4_zwei_epics_mit_zwischenzeilen_und_ohne_epic():
    """AC-4
    Given ein Projekt mit Sitzungen aus zwei Epics laut Lagebild und eine ohne Epic
    When gezeichnet wird
    Then erscheinen „Epic #A · x/y“, „Epic #B · x/y“ mit ihren Sitzungen und danach „Ohne Epic“
    """
    erg = gliedern(sitzung("t1", "blocked", seit=9, ticket="12"),
                   sitzung("t2", "working", seit=8, ticket="22"),
                   sitzung("t3", "idle", seit=7, ticket="99"),
                   sitzung("laptop/t4", "idle", seit=6, ticket="13"),
                   sitzung("t5", "idle", seit=2, ticket="21"),
                   lagebild=lagebild_daten())
    assert len(erg) == 1
    assert aufbau(erg[0]) == ["Epic #10 · 1/3", "t1", "laptop/t4", "Epic #20 · 1/2", "t2", "t5",
                              "Ohne Epic", "t3"]
    epics = [e for e in erg[0]["eintraege"] if e["art"] == "epic"]
    assert [e["nr"] for e in epics] == ["10", "20"]
    assert erg[0]["anzahl"] == 5


@braucht_node
def test_ac4_nur_ein_epic_keine_zwischenzeilen():
    erg = gliedern(sitzung("t1", "idle", seit=9, ticket="12"), sitzung("t2", "blocked", seit=1, ticket="99"),
                   sitzung("t3", "working", seit=3, ticket="13"), lagebild=lagebild_daten())
    assert aufbau(erg[0]) == ["t2", "t3", "t1"]
    assert {e["art"] for e in erg[0]["eintraege"]} == {"sitzung"}


@braucht_node
def test_ac4_leitstand_vor_den_epic_zeilen_und_kein_leeres_ohne_epic():
    erg = gliedern(sitzung("t1", seit=9, ticket="12"), sitzung("t2", seit=8, ticket="22"),
                   sitzung("t9", seit=1, rolle="leitstand"), lagebild=lagebild_daten())
    assert aufbau(erg[0]) == ["t9", "Epic #10 · 1/3", "t1", "Epic #20 · 1/2", "t2"]


@braucht_node
def test_ac4_epic_nur_im_eigenen_repo():
    """Ein Ticket gleicher Nummer in einem anderen Projekt gehoert nicht zum Epic."""
    erg = gliedern(sitzung("t1", ticket="12", cwd=DEV + "/projekt-x"),
                   sitzung("t2", ticket="22", cwd=DEV + "/projekt-x"), lagebild=lagebild_daten())
    assert {e["art"] for p in erg for e in p["eintraege"]} == {"sitzung"}


# --- AC-5 ----------------------------------------------------------------------------------------

KAPUTT = [None, "", "{", "[]", "null", "42", json.dumps({"laptop": "x"}), json.dumps({"laptop": {"ordner": "x"}}),
          json.dumps({"laptop": {"ordner": {"projekt_b": 5, "leer": None}}}), json.dumps({"laptop": None})]


@braucht_node
@pytest.mark.parametrize("rechner", KAPUTT)
def test_ac5_rechner_json_fehlt_oder_kaputt(rechner):
    """AC-5
    Given rechner.json fehlt oder ist kaputt
    When gezeichnet wird
    Then gruppiert die Leiste allein nach Ordner, ohne Fehler; ohne erkennbares Projekt „Ohne Projekt“
    """
    erg = gliedern(sitzung("laptop/t1", cwd=DEV + "/projekt-b/web"), sitzung("t2", cwd="/tmp/x"), rechner=rechner)
    assert projekte(erg) == {"projekt-b": ["laptop/t1"], OHNE: ["t2"]}


KAPUTTES_LAGEBILD = [None, "", "{", "[]", json.dumps({"vorhaben": "x"}),
                     json.dumps({"zeitpunkt": 1, "vorhaben": [None, 3, {"art": "epic", "zeilen": "x"}]}),
                     json.dumps({"zeitpunkt": 1, "vorhaben": [{"art": "epic", "schluessel": None,
                                                              "zeilen": [None, "x", {"repo": "projekt-a"}]}]})]


@braucht_node
@pytest.mark.parametrize("lagebild", KAPUTTES_LAGEBILD)
def test_ac5_lagebild_fehlt_oder_kaputt(lagebild):
    """AC-5: ohne brauchbares Lagebild keine Epic-Zeilen, kein Fehlertext in den Eintraegen."""
    erg = gliedern(sitzung("t1", "blocked", ticket="12"), sitzung("t2", "idle", ticket="22"),
                   sitzung("t3", "working", ticket="99"), lagebild=lagebild)
    assert len(erg) == 1
    assert aufbau(erg[0]) == ["t1", "t3", "t2"]
    assert {e["art"] for e in erg[0]["eintraege"]} == {"sitzung"}


@braucht_node
def test_ac5_beides_kaputt_und_fehlende_felder():
    leer = {"agent": {"address": "t1"}, "terminal": {"address": "t1"}}
    erg = gliedern(leer, sitzung("t2", cwd=DEV + "/projekt-a/.claude/worktrees/x"), rechner="{", lagebild="{")
    assert projekte(erg) == {"projekt-a": ["t2"], OHNE: ["t1"]}


# --- #1232: nicht erkannte Sitzungen ---------------------------------------------------------------

def ergaenzt(agents, terminals, panes):
    """Ruft ergaenzt() aus modell.js auf und gliedert das Ergebnis wie die Leiste."""
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        shutil.copy(MOD / "modell.js", ordner / "modell.js")
        shutil.copy(LAGEBILD_JS, ordner / "lagebild.js")
        (ordner / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import { ergaenzt, gliedern } from './modell.js';\n"
            "const e = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            "console.log(JSON.stringify(gliedern(ergaenzt(e.a, e.t, e.p), null, null, e.home, 0)));\n", encoding="utf-8")
        lauf = subprocess.run([NODE, str(ordner / "lauf.mjs")], capture_output=True, text=True, timeout=30,
                              input=json.dumps({"a": agents, "t": terminals, "p": panes, "home": HOME}))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


HUELLE = ["sh", "-c", 'shell=${SHELL:-/bin/sh} … exec "$shell" -lic …', "sh", "claude", "--agent", "x:leitstand"]


def unerkannt(adresse, raum, argv=None, state="live", where="Leitung Projekt / 1", **labels):
    """Terminal, dessen Programm keinen Status meldet (hc ls: agent=sh)."""
    marken = {"openspec." + k: v for k, v in labels.items()}
    if raum:
        marken.update({"herdr.space": raum, "where": where})
    return {"address": adresse, "parent": None, "cwd": DEV + "/projekt-a", "state": state, "status": None,
            "argv": argv or HUELLE, "labels": marken}


@braucht_node
def test_1232_unerkannte_sitzung_erscheint_mit_neutralem_status():
    s = sitzung("laptop/t1", "idle")
    erg = ergaenzt([s["agent"]], [s["terminal"], unerkannt("laptop/t2", "sp2")],
                   [{"pane": "laptop/p2", "terminal": "laptop/t2", "name": None, "title": "sh"}])
    assert projekte(erg) == {"projekt-a": ["laptop/t1", "laptop/t2"]}
    assert erg[0]["eintraege"][1] == {"art": "sitzung", "address": "laptop/t2", "pane": "laptop/p2",
                                      "rechner": "laptop", "titel": "Leitung Projekt", "status": ""}


@braucht_node
def test_1232_unerkannter_leitstand_steht_zuerst_und_erkannte_nicht_doppelt():
    s = sitzung("t1", "blocked")
    s["terminal"]["labels"]["herdr.space"] = "sp1"
    erg = ergaenzt([s["agent"]], [s["terminal"], unerkannt("t2", "sp2", rolle="leitstand")], [])
    assert projekte(erg) == {"projekt-a": ["t2", "t1"]}


@braucht_node
def test_1232_nur_sitzungen_keine_nebenher_offenen_shells():
    """Shell neben einer erkannten Sitzung, beendete Terminals und solche ohne Bereich bleiben draussen."""
    s = sitzung("t1")
    s["terminal"]["labels"]["herdr.space"] = "sp1"
    erg = ergaenzt([s["agent"]], [
        s["terminal"], unerkannt("t2", "sp1", argv=["/bin/zsh"]), unerkannt("t3", "sp1"),
        unerkannt("t4", "sp4", state="finished"), unerkannt("t5", None), unerkannt("t6", "sp6", argv=["/bin/zsh"])], [])
    assert sorted(projekte(erg)["projekt-a"]) == ["t1", "t3", "t6"]
    assert ergaenzt(None, [None, {}, {"address": "t9", "state": "live", "labels": None}], None) == []


# --- AC-6: Mod -----------------------------------------------------------------------------------

def test_ac6_mod_quelltext_und_check(tmp_path):
    """AC-6 (Mod)
    Given der Mod openspec-projekte
    When er geprueft wird
    Then ist modell.js rein (nur Import von ./lagebild.js), main.js holt Sitzungen nur per pane.focus bzw.
         terminal.peek nach vorn, schreibt nichts, Farben nur aus theme(), Kopfzeile „Projekte“ mit 24 px Platz;
         `herdr-app check` ist gruen (uebersprungen ohne herdr-app)
    """
    for datei in ("mod.json", "modell.js", "main.js"):
        assert (MOD / datei).exists(), f"core/herdr-app/openspec-projekte/{datei} fehlt"
    modell = (MOD / "modell.js").read_text(encoding="utf-8")
    main = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.findall(r"^\s*import\b.*?from\s+[\"']([^\"']+)", modell, re.M) in ([], ["./lagebild.js"])
    assert '"herdr"' not in modell and "'herdr'" not in modell, "modell.js ohne App-Zugriff"
    quelle = main + modell
    assert not re.search(r"\b(setAgentOrder|exec|writeTextFile|fetch|setLabel|nextCommand)\b", quelle)
    assert not re.search(r"\bsetShared\b", modell), "setShared nur in main.js (Auswahl fuer #1210)"
    assert set(re.findall(r'\brun\("([^"]+)"', quelle)) <= {"pane.focus", "terminal.peek", "mod.open"}  # mod.open: +-Knopf (#1208)
    assert "pane.focus" in main
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    assert "Projekte" in main
    assert re.search(r"\b24\b", main), "fester Platz (24 px) rechts in der Kopfzeile fuer #1208"
    assert isinstance(json.loads((MOD / "mod.json").read_text(encoding="utf-8")), dict)
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-projekte")
    shutil.copy(LAGEBILD_JS, kopie / "lagebild.js")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- AC-6: Skript --------------------------------------------------------------------------------

def teil(part, ident):
    return {"id": ident, "type": "block", "content": {"mod": "sheet-side", "props": {"part": part}}}


MAIN = {"id": "root", "type": "row", "titlebar": "none", "title": "Main",
        "children": [{"id": "sidebar", "type": "column", "size": {"px": 240}, "children": [
            teil("header", "sidebar-head"),
            {"id": "sidebar-lists", "type": "column", "children": [
                dict(teil("spaces", "spaces"), size={"weight": 1}),
                dict(teil("agents", "agents"), size={"weight": 2})]},
            teil("footer", "sidebar-foot")]},
            {"id": "work", "type": "column", "children": []}]}
TICKETS = {"id": "openspec-tickets", "type": "block", "size": {"px": 268}, "min": 200, "max": 420,
           "content": {"mod": "openspec-tickets"}}
OPENSPEC = dict(MAIN, title="OpenSpec", children=MAIN["children"] + [TICKETS])
DIRIGENT = {"rechner": "server", "pfad": ".openspec/dirigent/lagebild.json"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Wegwerf-Ordner mit main.json, openspec.json, eingerichteter Ticket-Spalte und Stub herdr-app."""
    home = tmp_path / "app"
    for ordner in ("layouts", "mods/sheet-side", "mods/openspec-tickets"):
        (home / ordner).mkdir(parents=True)
    (home / "layouts/main.json").write_text(json.dumps(MAIN))
    (home / "layouts/openspec.json").write_text(json.dumps(OPENSPEC))
    (home / "mods/sheet-side/main.js").write_text("// sheet-side")
    (home / "mods/openspec-tickets/installation.json").write_text(
        json.dumps({"vorher": "main", "dirigent": DIRIGENT}))
    (home / "mods/openspec-tickets/main.js").write_text("// Ticket-Spalte")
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
    assert SKRIPT.exists(), "scripts/herdr_app_projekte.py fehlt"
    return subprocess.run([sys.executable, str(SKRIPT), befehl], capture_output=True, text=True, timeout=60)


def bloecke(knoten):
    """(id, mod, part) aller Knoten mit Inhalt in Baumreihenfolge."""
    if not isinstance(knoten, dict):
        return []
    inhalt = knoten.get("content") or {}
    eigen = [(knoten.get("id"), inhalt.get("mod"), (inhalt.get("props") or {}).get("part"))] if inhalt else []
    return eigen + [b for k in knoten.get("children") or [] for b in bloecke(k)]


ERWARTET = [("sidebar-head", "sheet-side", "header"), ("openspec-projekte", "openspec-projekte", None),
            ("sidebar-foot", "sheet-side", "footer")]


def test_ac6_einrichten_leitet_layout_aus_openspec_ab(app):
    """AC-6
    Given ein Wegwerf-Ordner (HERDR_APP_HOME) mit main.json, openspec.json und einem Stub herdr-app
    When `herdr_app_projekte.py einrichten` laeuft
    Then ist check gruen, layouts/projekte.json (Titel „Projekte“) ersetzt die Bloecke spaces und agents durch
         einen Block openspec-projekte, Kopf- und Fusszeile von sheet-side bleiben, der Mod samt lagebild.js
         liegt bereit, der Merker vermerkt vorher gezeigtes Layout und Dirigent-Ort, das Layout wird gezeigt
    """
    vorher = stand(app)
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "check" in (app / "aufrufe.log").read_text()
    nachher = stand(app)
    for name, inhalt in vorher.items():
        if name != "gezeigt.txt" and not name.startswith("mods/openspec-tickets/"):  # #1238: Ticket-Spalte wird mit erneuert
            assert nachher[name] == inhalt, f"{name} darf sich nicht aendern"
    layout = json.loads(nachher["layouts/projekte.json"])
    assert layout["title"] == "Projekte"
    assert bloecke(layout) == ERWARTET + [("openspec-tickets", "openspec-tickets", None)]
    assert layout["children"][1:] == OPENSPEC["children"][1:], "ausserhalb der Leiste bleibt alles"
    for datei in ("main.js", "modell.js", "mod.json"):
        assert nachher[f"mods/openspec-projekte/{datei}"] == (MOD / datei).read_bytes()
    assert nachher["mods/openspec-projekte/lagebild.js"] == LAGEBILD_JS.read_bytes()
    merker = json.loads(nachher["mods/openspec-projekte/installation.json"])
    assert merker["vorher"] == "openspec"
    assert merker["dirigent"]["rechner"] == "server"
    assert (app / "gezeigt.txt").read_text() == "projekte"
    status = skript("status").stdout
    assert "eingerichtet: ja" in status


def test_ac6_ohne_openspec_json_aus_main_json(app):
    (app / "layouts/openspec.json").unlink()
    (app / "mods/openspec-tickets/installation.json").unlink()
    (app / "gezeigt.txt").write_text("main")
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    layout = json.loads((app / "layouts/projekte.json").read_text())
    assert layout["title"] == "Projekte"
    assert bloecke(layout) == ERWARTET
    assert json.loads((app / "layouts/main.json").read_text()) == MAIN
    merker = json.loads((app / "mods/openspec-projekte/installation.json").read_text())
    assert merker["vorher"] == "main"
    assert merker["dirigent"]["rechner"] is None, "ohne Ticket-Spalte: Dirigent auf diesem Rechner"


@pytest.mark.parametrize("fall", ["check_fehler", "fremdes_layout", "fremder_mod", "ohne_listen", "kaputt",
                                  "kein_layout"])
def test_ac6_abbruch_ohne_aenderung(app, monkeypatch, fall):
    if fall == "check_fehler":
        monkeypatch.setenv("STUB_CHECK", "fehler")
    elif fall == "fremdes_layout":
        (app / "layouts/projekte.json").write_text("{}")
    elif fall == "fremder_mod":
        (app / "mods/openspec-projekte").mkdir()
        (app / "mods/openspec-projekte/main.js").write_text("// eigenes")
    elif fall == "ohne_listen":
        (app / "layouts/openspec.json").write_text(json.dumps(dict(OPENSPEC, children=[TICKETS])))
    elif fall == "kaputt":
        (app / "layouts/openspec.json").write_text("{")
    else:
        (app / "layouts/openspec.json").unlink()
        (app / "layouts/main.json").unlink()
    vorher = stand(app)
    lauf = skript("einrichten")
    assert lauf.returncode == 1, lauf.stdout + lauf.stderr
    assert lauf.stderr.strip() and "Traceback" not in lauf.stderr
    assert stand(app) == vorher
    if fall == "check_fehler":
        assert not (app / "mods/openspec-projekte").exists()


def test_ac6_entfernen_stellt_vorher_gezeigtes_layout_wieder_her(app):
    """AC-6: `entfernen` (auch zweimal) stellt den Ausgangszustand und das vorher gezeigte Layout wieder her."""
    def ohne_tickets(z):  # #1238: die Ticket-Spalte wird beim Einrichten erneuert und bleibt
        return {k: v for k, v in z.items() if not k.startswith("mods/openspec-tickets/")}
    vorher = stand(app)
    assert skript("einrichten").returncode == 0
    assert (app / "gezeigt.txt").read_text() == "projekte"
    for _ in range(2):
        lauf = skript("entfernen")
        assert lauf.returncode == 0, lauf.stdout + lauf.stderr
        assert ohne_tickets(stand(app)) == ohne_tickets(vorher)
    assert (app / "gezeigt.txt").read_text() == "openspec"
    assert not (app / "mods/openspec-projekte").exists() and not (app / "layouts/projekte.json").exists()
    assert "eingerichtet: nein" in skript("status").stdout
    # ohne Merker: fremde Datei bleibt
    (app / "layouts/projekte.json").write_text("{}")
    vorher = stand(app)
    assert skript("entfernen").returncode == 0
    assert stand(app) == vorher


def test_ac6_erneutes_einrichten_behaelt_vorher(app):
    assert skript("einrichten").returncode == 0
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    merker = json.loads((app / "mods/openspec-projekte/installation.json").read_text())
    assert merker["vorher"] == "openspec", "das vor dem ersten Einrichten gezeigte Layout bleibt gemerkt"
    assert skript("entfernen").returncode == 0
    assert (app / "gezeigt.txt").read_text() == "openspec"


# --- #1238: Update schaltet die gewaehlte Ansicht nie um ------------------------------------------

LEISTE = SKRIPT.with_name("herdr_app_leiste.py")


def leiste(befehl):
    return subprocess.run([sys.executable, str(LEISTE), befehl], capture_output=True, text=True, timeout=60)


def test_1238_ticketspalte_update_laesst_gezeigte_ansicht(app):
    (app / "gezeigt.txt").write_text("projekte")
    lauf = leiste("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert (app / "gezeigt.txt").read_text() == "projekte"


def test_1238_ticketspalte_erste_einrichtung_und_main_schalten_um(app):
    (app / "gezeigt.txt").write_text("projekte")
    (app / "mods/openspec-tickets/installation.json").unlink()
    (app / "mods/openspec-tickets/main.js").unlink()
    (app / "mods/openspec-tickets").rmdir()
    (app / "layouts/openspec.json").unlink()
    assert leiste("einrichten").returncode == 0
    assert (app / "gezeigt.txt").read_text() == "openspec", "erste Einrichtung schaltet um"
    (app / "gezeigt.txt").write_text("main")
    assert leiste("einrichten").returncode == 0
    assert (app / "gezeigt.txt").read_text() == "openspec", "main wird umgeschaltet"


def test_1238_projekte_update_erneuert_ticketspalte_ohne_umschalten(app):
    assert skript("einrichten").returncode == 0
    (app / "gezeigt.txt").write_text("braucht-dich")
    (app / "mods/openspec-tickets/main.js").write_text("// alt")
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert (app / "gezeigt.txt").read_text() == "braucht-dich"
    assert (app / "mods/openspec-tickets/main.js").read_text() != "// alt"
