"""#969: Dirigent zaehlt Plaetze richtig (nur arbeitende Sitzungen und frische Starts).

Spec: docs/specs/fast/dirigent-plaetze-969.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent._ist` liefert zusaetzlich `"arbeitend"`: [{"rechner", "pane", "repo", "issue"}]
  fuer alle Agenten aller Projekte mit `agent_status == "working"` (issue = Token-Nummer,
  sonst `issue_ersatz`, sonst None), ohne die eigene Dirigenten-Pane (#891).
- `dirigent._freie_rechner`/`plan` zaehlen `ist["arbeitend"]` plus frische Starts (< 5 Min),
  die noch nicht erkennbar sind (erkennbar = Sitzung zu Repo+Issue auf dem Rechner mit
  agent_status working/blocked/done, mit `wartet` oder in Phase 8). Andere Sitzungen
  belegen keinen Platz; die Issue-Belegung (kein zweiter Start) bleibt.
- Dienst: frische Starts anderer Auftraege zaehlen fuer die Plaetze, sperren aber keine
  gleichlautende Issue-Nummer anderer Repos.
- `lage_uebersicht.collect_sessions(repo, zusatz=None, alle=None)`: `alle` wird mit allen
  Agenten aller Projekte gefuellt; eine herdr-Abfrage je Rechner und Aufruf.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import (  # noqa: E402
    JETZT, _aufrufe, _creates, _herdr, _status)
from test_dirigent_rechner_963 import (  # noqa: E402
    HERDR_ZUSATZ, MASCHINEN_NUR_IMAC, MBP, _dienst_umgebung, _start_rechner)

PLAETZE2 = {"iMac": 0, "Server": 2, MBP: 0}
T = 1000.0


def _d():
    import dirigent
    return dirigent


def _offen(n):
    return {"n": n, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []}


def _sitz(n, status, rechner="Server", repo="r", **extra):
    s = {"issue": n, "rechner": rechner, "repo": repo, "phase": "phase6_implement",
         "pane": f"p{n}", "agent_status": status, "next": "", "wartet": "",
         "zustand": "wartet_auf_dich" if status == "blocked" else "arbeitet", "seit": T,
         "steht_seit": None}
    s.update(extra)
    return s


def _arb(pane, rechner="Server", repo="fremd", issue=None):
    return {"rechner": rechner, "pane": pane, "repo": repo, "issue": issue}


def _ist(sitzungen=(), arbeitend=(), gestartet=None, plaetze=None, **extra):
    ist = {"sitzungen": list(sitzungen), "claims": [], "besetzt": [],
           "gestartet": dict(gestartet or {}), "arbeitend": list(arbeitend),
           "erreichbar": {r: True for r in (plaetze or PLAETZE2)}}
    ist.update(extra)
    return ist


def _starts(aktionen):
    return {a["issue"]: a["rechner"] for a in aktionen if a["art"] == "starten"}


# --- AC-1: wartende Sitzungen belegen keinen Platz ------------------------------------

def test_ac1_wartende_sitzungen_lassen_platz_frei():
    d = _d()
    sitzungen = [_sitz(10, "blocked"),  # wartet auf den PO
                 _sitz(11, "idle", wartet="anderes-repo#5")]  # wartet auf anderes Projekt
    aktionen = d.plan([_offen(10), _offen(11), _offen(12)], _ist(sitzungen),
                      dict(PLAETZE2), T)
    assert _starts(aktionen) == {12: "Server"}


# --- AC-2: arbeitende Sitzungen fremder Projekte belegen Plaetze ----------------------

def test_ac2_plan_fremde_arbeitende_ohne_issue_belegen():
    d = _d()
    ist = _ist(arbeitend=[_arb("pf1"), _arb("pf2")])
    assert _starts(d.plan([_offen(1)], ist, dict(PLAETZE2), T)) == {}


def test_ac2_collect_sessions_fuellt_alle_mit_einer_abfrage_je_rechner(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    log = _herdr(tmp_path, monkeypatch)
    skript = Path(str(tmp_path / "herdr"))
    skript.write_text(skript.read_text().replace("def out(obj):", AGENTEN_ZUSATZ
                                                 + "def out(obj):", 1))
    monkeypatch.setenv("FAKE_AGENTS", json.dumps({
        "Server": [_agent("pf1", "fremd-projekt"), _agent("pr1", "r", issue="7")],
        "iMac": [_agent("pf2", "fremd-projekt", status="idle")]}))
    monkeypatch.setattr(lu, "_machines", lambda: ["iMac"])
    alle: list = []
    sessions, weg = lu.collect_sessions("r", alle=alle)
    assert weg == []
    assert [s.get("pane") for s in sessions] == ["pr1"]  # Lage-Uebersicht: nur eigenes Projekt
    assert sorted(a.get("pane") for a in alle) == ["pf1", "pf2", "pr1"]
    abfragen = [a for a in _aufrufe(log) if "agent" in a and "list" in a]
    assert len(abfragen) == 2  # je Rechner genau eine


def test_ac2_dienst_startet_nicht_neben_fremden_arbeitenden(tmp_path, monkeypatch):
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP)
    _agenten(tmp_path, monkeypatch, {"Server": [_agent("pf1", "fremd-projekt"),
                                                _agent("pf2", "fremd-projekt")]})
    dd.run(jetzt=JETZT)
    assert _start_rechner(log) == ["iMac"]


# --- AC-3: Issue-Belegung bleibt, Platz ist frei ----------------------------------------

def test_ac3_wartende_oder_stehende_sitzung_kein_zweiter_start():
    d = _d()
    sitzungen = [_sitz(10, "blocked"),
                 _sitz(11, "idle", next="/50-implement", steht_seit=T - 60)]
    besetzt = [{"issue": 12, "rechner": "Server", "pane": "pb"}]
    aktionen = d.plan([_offen(10), _offen(11), _offen(12), _offen(13)],
                      _ist(sitzungen, besetzt=besetzt), dict(PLAETZE2), T)
    assert _starts(aktionen) == {13: "Server"}


# --- AC-4: frische Starts --------------------------------------------------------------

def _frisch(n, rechner="Server"):
    return {n: {"rechner": rechner, "ts": T - 60, "repo": "r"}}


def test_ac4_frischer_start_unsichtbar_belegt_einen_platz():
    d = _d()
    ist = _ist(arbeitend=[_arb("pf1")], gestartet=_frisch(5))
    assert _starts(d.plan([_offen(5), _offen(6)], ist, dict(PLAETZE2), T)) == {}
    allein = _ist(gestartet=_frisch(5))
    assert _starts(d.plan([_offen(5), _offen(6)], allein, dict(PLAETZE2), T)) == {6: "Server"}


def test_ac4_frischer_start_noch_nicht_angelaufen_belegt_platz():
    d = _d()
    ist = _ist([_sitz(5, "idle")], arbeitend=[_arb("pf1")], gestartet=_frisch(5))
    assert _starts(d.plan([_offen(5), _offen(6)], ist, dict(PLAETZE2), T)) == {}


def test_ac4_arbeitender_frischer_start_zaehlt_nicht_doppelt():
    d = _d()
    arbeitend = [_arb("p5", repo="r", issue=5), _arb("pf1"), _arb("pf2")]

    def ist():
        return _ist([_sitz(5, "working")], arbeitend=arbeitend, gestartet=_frisch(5))
    drei = {"iMac": 0, "Server": 3, MBP: 0}
    assert _starts(d.plan([_offen(5), _offen(6)], ist(), drei, T)) == {}
    vier = {"iMac": 0, "Server": 4, MBP: 0}
    assert _starts(d.plan([_offen(5), _offen(6)], ist(), vier, T)) == {6: "Server"}


# --- AC-5: Frage-/Abnahme-/Abschluss-Sitzungen -----------------------------------------

def test_ac5_dirigenten_sitzungen_belegen_platz_ohne_aktion(monkeypatch):
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_dienst as dd
    import dirigent_epic
    import dirigent_stoerung
    d = _d()
    for mod in (dirigent_stoerung, dirigent_epic, dirigent_abschluss):
        monkeypatch.setattr(mod, "offene_panes", lambda: set())
    monkeypatch.setattr(dirigent_abnahme, "offene_panes", lambda: {"Server|p10"})
    alt = _sitz(10, "working", seit=T - 10 * 3600)  # Abnahme-Sitzung, lange unveraendert
    ist = dd._ohne_fragesitzungen(_ist([alt], arbeitend=[_arb("p10", repo="r", issue=10)]))
    eins = {"iMac": 0, "Server": 1, MBP: 0}
    aktionen = d.plan([dict(_offen(10), status="closed"), _offen(11)], ist, eins, T)
    assert _starts(aktionen) == {}
    assert not [a for a in aktionen if a.get("pane") == "p10"]


# --- AC-6: zwei Auftraege in einem Lauf ----------------------------------------------

def test_ac6_zwei_auftraege_zaehlen_jede_sitzung_einmal(tmp_path, monkeypatch):
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP)
    for a in dd.auftrag_list():
        dd.auftrag_remove(a["schluessel"])
    monkeypatch.setattr(dd, "issue_status", _status({1: "open", 2: "open", 3: "open"}))
    dd.auftrag_add("repo-a", ["#1", "#2"])
    dd.auftrag_add("repo-b", ["#1", "#3"])  # gleiche Nummer, anderes Repo
    _agenten(tmp_path, monkeypatch, {
        "iMac": [_agent(f"pi{i}", "fremd-projekt") for i in range(4)],  # 4 von 5
        "Server": [_agent("ps0", "fremd-projekt")]})  # 1 von 2
    dd.run(jetzt=JETZT)
    creates = _creates(log)
    assert sorted(_start_rechner(log)) == ["Server", "iMac"]  # kein Rechner ueberbelegt
    assert [c[c.index("--label") + 1] for c in creates] == ["#1", "#1"]
    ordner_je = sorted(Path(c[c.index("--cwd") + 1]).name for c in creates)
    assert ordner_je == ["repo-a", "repo-b"]


# --- AC-7: eigene Dirigenten-Pane ------------------------------------------------------

def test_ac7_ist_arbeitend_ohne_eigene_pane(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    d = _d()
    monkeypatch.setenv("HERDR_PANE_ID", "pD")
    alle_agenten = [
        _roh("pD", "agent-os-openspec", lu.LOCAL_MACHINE),  # der Dirigent selbst
        _roh("pF", "fremd", lu.LOCAL_MACHINE),
        _roh("pR", "r", "iMac", issue="7"),
        _roh("pE", "r", "iMac", ersatz=9),
        _roh("pB", "fremd", "iMac", status="blocked"),
    ]

    def fake(repo, zusatz=None, alle=None):
        if alle is not None:
            alle.extend(dict(a) for a in alle_agenten)
        return [dict(a) for a in alle_agenten if a["repo"] == repo
                and (lu._issue_of(a) or a.get("issue_ersatz"))], []
    monkeypatch.setattr(lu, "collect_sessions", fake)
    ist = d._ist(tmp_path, {"repo": "r", "plaetze": {"Server": 2, "iMac": 5}}, [], T)
    arbeitend = sorted(ist["arbeitend"], key=lambda a: a["pane"])
    assert arbeitend == [
        {"rechner": "iMac", "pane": "pE", "repo": "r", "issue": 9},
        {"rechner": lu.LOCAL_MACHINE, "pane": "pF", "repo": "fremd", "issue": None},
        {"rechner": "iMac", "pane": "pR", "repo": "r", "issue": 7},
    ]


def test_ac7_eigene_pane_belegt_keinen_platz_im_plan():
    d = _d()
    eins = {"iMac": 0, "Server": 1, MBP: 0}
    assert _starts(d.plan([_offen(1)], _ist(plaetze=eins), eins, T)) == {1: "Server"}


# --- Hilfen fuer die herdr-Attrappe ----------------------------------------------------

AGENTEN_ZUSATZ = '''\
if rest[:2] == ["agent", "list"] and os.environ.get("FAKE_AGENTS"):
    with open(os.environ["FAKE_HERDR_LOG"]) as f:
        made = [json.loads(z) for z in f if z.strip()]
    made = [a[a.index("--label") + 1].lstrip("#") or "x" if "--label" in a else "x"
            for a in made if "create" in a and "workspace" in a]
    wo = args[1] if args[:1] == ["--machine"] else "Server"
    extra = json.loads(os.environ["FAKE_AGENTS"]).get(wo, [])
    print(json.dumps({"result": {"agents": [{"pane_id": "pnew-" + nr, "agent": "claude"}
                                            for nr in made] + extra}}))
    sys.exit(0)
'''


def _agent(pane, repo, status="working", issue=None):
    a = {"pane_id": pane, "agent": "claude", "agent_status": status,
         "cwd": f"/home/hem/{repo}", "workspace_id": f"ws-{pane}"}
    if issue:
        a["tokens"] = {"issue": issue}
    return a


def _roh(pane, repo, machine, status="working", issue=None, ersatz=None):
    return {"issue": issue, "machine": machine, "status": status, "phase": "", "repo": repo,
            "pane": pane, "next": "", "wartet": "", "workspace_id": f"ws-{pane}",
            "issue_ersatz": ersatz}


def _agenten(tmp_path, monkeypatch, je_rechner: dict) -> None:
    """Herdr-Attrappe aus `_dienst_umgebung` um weitere Agenten je Rechner ergaenzen."""
    skript = Path(str(tmp_path / "herdr"))
    text = skript.read_text()
    assert HERDR_ZUSATZ in text
    skript.write_text(text.replace("def out(obj):", AGENTEN_ZUSATZ + "def out(obj):", 1))
    monkeypatch.setenv("FAKE_AGENTS", json.dumps(je_rechner))


# --- Adversary-Befunde ----------------------------------------------------------------

MIN = 60


def _stillstand(ordner) -> bool:
    pfad = ordner / "stoerungen.json"
    return pfad.exists() and "stillstand" in pfad.read_text()


def test_f002_volle_rechner_sind_kein_stillstand(tmp_path, monkeypatch):
    # Aufgaben bereit, alle Plaetze von fremden arbeitenden Sitzungen belegt: kein Stillstand
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP)
    _agenten(tmp_path, monkeypatch, {
        "iMac": [_agent(f"pi{i}", "fremd-projekt") for i in range(5)],
        "Server": [_agent(f"ps{i}", "fremd-projekt") for i in range(2)]})
    for minuten in (0, 16, 32):
        dd.run(jetzt=JETZT + minuten * MIN)
    assert _creates(log) == []
    assert not _stillstand(ordner)


def test_f002_freie_plaetze_ohne_start_bleibt_stillstand(tmp_path, monkeypatch):
    # Aufgaben bereit, Plaetze frei, aber nichts startet und nichts arbeitet: Stillstand
    import dirigent
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP)
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])
    for minuten in (0, 16, 32):
        dd.run(jetzt=JETZT + minuten * MIN)
    assert _stillstand(ordner)


def test_f003_cli_start_vermerkt_repo(tmp_path, monkeypatch):
    import hook_utils as hu
    d = _d()
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wA")
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 881, dict(d.PLAETZE)) is True
    assert d._gestartet(tmp_path, 7, "iMac") is None
    assert hu.read_auftrag(tmp_path)["dirigent"]["gestartet_um"]["7"]["repo"] == "x"


def test_f003_fremde_sitzung_gleicher_nummer_macht_start_nicht_erkennbar(tmp_path,
                                                                        monkeypatch):
    # Altbestand ohne repo: _ist ergaenzt den Repo-Basisnamen; eine Sitzung von #5 eines
    # fremden Repos laesst den frischen Start nicht als angelaufen gelten.
    import lage_uebersicht as lu
    d = _d()
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    fremd5 = _roh("pX", "fremd", lu.LOCAL_MACHINE, status="blocked", issue="5")

    def fake(repo, zusatz=None, alle=None):
        if alle is not None:
            alle.append(dict(fremd5))
        return [], []
    monkeypatch.setattr(lu, "collect_sessions", fake)
    auftrag = {"repo": "henemm/r", "plaetze": {"Server": 1},
               "gestartet_um": {"5": {"rechner": lu.LOCAL_MACHINE, "ts": T - 60}}}
    ist = d._ist(tmp_path, auftrag, [], T)
    assert ist["gestartet"][5]["repo"] == "r"
    eins = {"iMac": 0, lu.LOCAL_MACHINE: 1, MBP: 0}
    assert _starts(d.plan([_offen(5), _offen(6)], ist, eins, T)) == {}


def test_f006_alte_fremde_starts_belegen_keinen_platz():
    d = _d()
    alt = {"repo": "anders", "n": 5, "rechner": "Server", "ts": T - 6 * MIN}
    frisch = dict(alt, n=6, ts=T - MIN)
    eins = {"iMac": 0, "Server": 1, MBP: 0}
    assert _starts(d.plan([_offen(1)], _ist(gestartet_fremd=[alt]), eins, T)) == {1: "Server"}
    assert _starts(d.plan([_offen(1)], _ist(gestartet_fremd=[frisch]), eins, T)) == {}


def test_f007_repo_nirgends_erlaubt_meldet_stillstand():
    # ohne_platz nur bei vorhandener, aber belegter oder gesperrter Kapazitaet
    d = _d()
    null = {"iMac": 0, "Server": 0, MBP: 0}
    assert d.ohne_platz([_offen(1)], _ist(), null, T) is False  # Repo nirgends erlaubt
    imac_label = [dict(_offen(1), labels=["ort:imac"])]
    assert d.ohne_platz(imac_label, _ist(), dict(PLAETZE2), T, frei=dict(PLAETZE2)) is False
    weg = _ist(erreichbar={"iMac": False, "Server": False, MBP: False})
    assert d.ohne_platz([_offen(1)], weg, dict(PLAETZE2), T) is False  # nichts erreichbar
    voll = _ist(arbeitend=[_arb("pf1"), _arb("pf2")])
    assert d.ohne_platz([_offen(1)], voll, dict(PLAETZE2), T) is True
    gesperrt = _ist(gesperrt={"Server"})
    assert d.ohne_platz([_offen(1)], gesperrt, dict(PLAETZE2), T) is True
