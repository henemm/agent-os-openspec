"""#922: Dirigent-Dienst haelt die Seitenleiste je Auftrag (auch unter Cron).

Spec: docs/specs/fast/dirigent-leiste-922.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_leiste.py`; austauschbare I/O-Stelle
  `dirigent_leiste.herdr(argv, timeout=...) -> (exit, stdout)` (zur Laufzeit nachgeschlagen,
  wirft bei fehlendem/haengendem herdr).
- Zuordnung Auftragsschluessel -> Bereich in `zustand.json` unter `leisten`:
  {schluessel: {"ws", "pane", "label"}}; Label beginnt mit `Dirigent `.
- Skript-Aufruf mit `HERDR_WORKSPACE_ID`/`HERDR_PANE_ID` des Bereichs und `--neu ...`.

Alles ueber Attrappen: kein echtes herdr, erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402

REPO = "repo-alpha"

# Attrappe des Leisten-Skripts: lehnt wie das echte ungueltige Filter ab (Exit 2).
SKRIPT = '''#!{python}
import json, os, re, sys
args = sys.argv[1:]
def nein(text):
    print(text, file=sys.stderr)
    sys.exit(2)
if not os.environ.get("HERDR_WORKSPACE_ID") or not os.environ.get("HERDR_PANE_ID"):
    nein("HERDR_WORKSPACE_ID fehlt")
if "--issues" in args:
    nein("unbekannte Option --issues")
for a in args:
    if not a.startswith("--") and not re.fullmatch(r"[A-Za-z0-9_.-]+ #[0-9]+", a):
        nein("ungueltiger Filter: " + a)
with open({log!r}, "a") as f:
    f.write(json.dumps({{"ws": os.environ["HERDR_WORKSPACE_ID"],
                        "pane": os.environ["HERDR_PANE_ID"], "args": args}}) + "\\n")
'''


class Herdr:
    """herdr-Attrappe: Arbeitsbereiche im Speicher, jeder Aufruf protokolliert."""

    def __init__(self):
        self.bereiche, self.aufrufe, self.kaputt, self.zaehler = {}, [], False, 0

    def __call__(self, argv, timeout=15.0):
        argv = list(argv)
        self.aufrufe.append(argv)
        if self.kaputt:
            raise RuntimeError("herdr nicht erreichbar")
        if argv[:2] == ["workspace", "create"]:
            self.zaehler += 1
            ws, pane = f"w{self.zaehler}", f"w{self.zaehler}-1"
            self.bereiche[ws] = argv[argv.index("--label") + 1]
            return 0, json.dumps({"result": {"workspace": {"workspace_id": ws},
                                             "root_pane": {"pane_id": pane}}})
        if argv[:2] == ["workspace", "list"]:
            return 0, json.dumps({"result": {"workspaces": [
                {"workspace_id": w, "label": lab} for w, lab in self.bereiche.items()]}})
        if argv[:2] == ["workspace", "close"]:
            if self.bereiche.pop(argv[2], None) is None:
                return 1, ""
            return 0, json.dumps({"result": {}})
        return 0, json.dumps({"result": {}})

    def creates(self):
        return [a for a in self.aufrufe if a[:2] == ["workspace", "create"]]

    def closes(self):
        return [a[2] for a in self.aufrufe if a[:2] == ["workspace", "close"]]


def _welt(tmp_path, monkeypatch, status=None):
    import dirigent
    import dirigent_leiste
    status = status or {888: "open", 889: "open"}
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=status)
    for var in ("HERDR_WORKSPACE_ID", "HERDR_PANE_ID"):
        monkeypatch.delenv(var, raising=False)
    herdr = Herdr()
    monkeypatch.setattr(dirigent_leiste, "herdr", herdr)
    aufrufe = tmp_path / "leiste.jsonl"
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    skript.write_text(SKRIPT.format(python=sys.executable, log=str(aufrufe)))
    skript.chmod(0o755)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript)
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])  # keine Start-/Schliess-Aktion
    return dd, ordner, herdr, aufrufe


def _leiste(aufrufe: Path) -> list:
    if not aufrufe.exists():
        return []
    return [json.loads(z) for z in aufrufe.read_text().splitlines() if z.strip()]


def _leisten(ordner: Path) -> dict:
    return json.loads((ordner / "zustand.json").read_text()).get("leisten") or {}


def _ergebnisse(ordner: Path) -> list:
    return [z["ergebnis"] for z in _protokoll(ordner) if z["aktion"]["art"] == "seitenleiste"]


# --- AC-1, AC-2, AC-6 -------------------------------------------------------

def test_ac1_ac2_ac6_kette_eigener_bereich_ohne_herdr_umgebung(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0  # Lauf ohne Start/Schliessen (AC-6)
    creates = herdr.creates()
    assert len(creates) == 1
    argv = creates[0]
    assert argv[argv.index("--label") + 1].startswith("Dirigent ")
    assert "--no-focus" in argv and argv[argv.index("--cwd") + 1] == f"/home/hem/{REPO}"
    leiste = _leiste(aufrufe)
    assert leiste == [{"ws": "w1", "pane": "w1-1",
                       "args": ["--neu", f"{REPO} #888", f"{REPO} #889"]}]
    assert _ergebnisse(ordner) == ["ok"]
    assert _leisten(ordner)[f"kette:{REPO}#888>{REPO}#889"]["ws"] == "w1"


def test_ac2_epic_argumente(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch)
    monkeypatch.setattr(dd, "epic_soll", lambda repo, epic: [
        {"n": 51, "status": "open", "pr_offen": False, "labels": [], "vorgaenger": []}])
    dd.auftrag_add(REPO, ["#50"])
    assert dd.run(jetzt=JETZT) == 0
    assert [z["args"] for z in _leiste(aufrufe)] == [["--neu", "--epic", f"{REPO} #50"]]
    assert _ergebnisse(ordner) == ["ok"]


def test_ac2_attrappe_lehnt_altes_format_ab(tmp_path, monkeypatch):
    import subprocess
    _dd, _ordner, _herdr, aufrufe = _welt(tmp_path, monkeypatch)
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    env = {"HERDR_WORKSPACE_ID": "w", "HERDR_PANE_ID": "p", "PATH": "/usr/bin:/bin"}
    for args in (["--issues", f"{REPO}#888"], ["--neu", f"{REPO}#888"], ["--neu", "x #1"]):
        res = subprocess.run([str(skript)] + args, env=env, capture_output=True, text=True)
        assert res.returncode == (0 if args[-1] == "x #1" else 2), args
    assert subprocess.run([str(skript), "--neu", "x #1"], env={"PATH": "/usr/bin:/bin"},
                          capture_output=True).returncode == 2


# --- AC-3 -------------------------------------------------------------------

def test_ac3_bereich_wird_wiederverwendet(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    # zweiter Lauf mit Start -> Leiste erneuern im selben Bereich
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [
        {"art": "starten", "issue": 888, "rechner": "iMac"}])
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "start_session_remote", lambda *a, **k: (True, "ok"))
    assert dd.run(jetzt=JETZT + 60) == 0
    assert dd.run(jetzt=JETZT + 120) == 0
    assert len(herdr.creates()) == 1 and list(herdr.bereiche) == ["w1"]
    assert any(a[:2] == ["workspace", "list"] for a in herdr.aufrufe)
    leiste = _leiste(aufrufe)
    assert len(leiste) == 3 and {z["ws"] for z in leiste} == {"w1"}
    assert all(z["args"][0] == "--neu" for z in leiste)


def test_ac3_zustand_lesen_erhaelt_leisten(tmp_path, monkeypatch):
    dd, ordner, _herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    eintrag = {"k": {"ws": "w9", "pane": "w9-1", "label": "Dirigent x"}}
    (ordner / "zustand.json").write_text(json.dumps({"gestartet": {}, "leisten": eintrag}))
    assert dd._zustand_lesen(JETZT)["leisten"] == eintrag


# --- AC-4 -------------------------------------------------------------------

def test_ac4_kettenwechsel_schliesst_alten_bereich(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch, status={888: "open", 889: "open",
                                                                      890: "open"})
    alt = dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    dd.auftrag_remove(alt["schluessel"])
    neu = dd.auftrag_add(REPO, ["#888", "#889", "#890"])
    assert dd.run(jetzt=JETZT + 60) == 0
    assert herdr.closes() == ["w1"]
    assert list(herdr.bereiche) == ["w2"]
    assert set(_leisten(ordner)) == {neu["schluessel"]}
    assert _leiste(aufrufe)[-1]["args"] == ["--neu", f"{REPO} #888", f"{REPO} #889",
                                            f"{REPO} #890"]


# --- AC-5 -------------------------------------------------------------------

def test_ac5_entfernter_auftrag_schliesst_nur_eigenen_bereich(tmp_path, monkeypatch):
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    herdr.bereiche["fremd1"] = "Dirigent fremd"  # nicht in zustand.json
    herdr.bereiche["fremd2"] = "Projekt"
    auftrag = dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    dd.auftrag_remove(auftrag["schluessel"])
    assert dd.run(jetzt=JETZT + 60) == 0  # kein Auftrag mehr: trotzdem aufraeumen
    assert herdr.closes() == ["w1"]
    assert set(herdr.bereiche) == {"fremd1", "fremd2"}
    assert _leisten(ordner) == {}


def test_ac5_fertiger_auftrag_schliesst_bereich(tmp_path, monkeypatch):
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    zu = set()

    def status(repo, n):  # geschlossen ohne ausstehende Abnahme (nicht geplant)
        return {"status": "closed" if int(n) in zu else "open", "pr_offen": False,
                "labels": [], "grund": "not_planned" if int(n) in zu else None}
    monkeypatch.setattr(dd, "issue_status", status)
    zu.add(888)
    assert dd.run(jetzt=JETZT + 30) == 0  # noch nicht fertig: Bereich bleibt
    assert herdr.closes() == [] and list(herdr.bereiche) == ["w1"]
    zu.add(889)  # alle Glieder fertig
    assert dd.run(jetzt=JETZT + 60) == 0
    assert herdr.closes() == ["w1"] and herdr.bereiche == {}
    assert dd.run(jetzt=JETZT + 120) == 0  # fertig bleibt zu, kein neuer Bereich
    assert len(herdr.creates()) == 1


def test_ac5_fremdes_label_wird_nie_geschlossen(tmp_path, monkeypatch):
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    herdr.bereiche["w7"] = "Projekt"
    (ordner / "zustand.json").write_text(json.dumps(
        {"gestartet": {}, "leisten": {"kette:x#1>x#2": {"ws": "w7", "pane": "w7-1",
                                                       "label": "Projekt"}}}))
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert "w7" not in herdr.closes() and "w7" in herdr.bereiche


# --- AC-6 -------------------------------------------------------------------

def test_ac6_fehlender_bereich_wird_neu_angelegt(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert dd.run(jetzt=JETZT + 60) == 0
    assert len(_leiste(aufrufe)) == 1  # Bereich da, nichts geaendert: kein Neuaufbau
    herdr.bereiche.clear()  # von Hand geschlossen
    assert dd.run(jetzt=JETZT + 120) == 0
    assert len(herdr.creates()) == 2 and list(herdr.bereiche) == ["w2"]
    leiste = _leiste(aufrufe)
    assert len(leiste) == 2 and leiste[-1]["ws"] == "w2"
    assert _leisten(ordner)[f"kette:{REPO}#888>{REPO}#889"]["ws"] == "w2"


# --- AC-7 -------------------------------------------------------------------

def test_ac7_herdr_kaputt_nur_protokoll(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe = _welt(tmp_path, monkeypatch)
    herdr.kaputt = True
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    erg = _ergebnisse(ordner)
    assert erg and all(e.startswith("fehler: ") for e in erg)
    assert _leiste(aufrufe) == []


def test_ac7_ohne_herdr_binary_nur_protokoll(tmp_path, monkeypatch):
    import dirigent_leiste
    echt = dirigent_leiste.herdr  # echte herdr-Stelle, aber ohne HERDR_BIN_PATH
    dd, ordner, _herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    monkeypatch.setattr(dirigent_leiste, "herdr", echt)
    monkeypatch.delenv("HERDR_BIN_PATH", raising=False)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    erg = _ergebnisse(ordner)
    assert erg and erg[0].startswith("fehler: ") and "herdr" in erg[0]


def test_ac7_skript_fehlt_nur_protokoll(tmp_path, monkeypatch):
    import dirigent
    import herdr_bridge
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: None)
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [
        {"art": "starten", "issue": 888, "rechner": "iMac"}])
    monkeypatch.setattr(herdr_bridge, "start_session_remote", lambda *a, **k: (True, "ok"))
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert _ergebnisse(ordner) == ["fehlt"]
    assert herdr.creates() == []
