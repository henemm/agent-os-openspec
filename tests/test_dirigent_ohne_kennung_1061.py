"""#1061 (Schritt 1): Sitzung ohne Kennung erkennen und einmal melden.

Spec: docs/specs/modules/dirigent_sitzung_ohne_kennung.md (AC-1 bis AC-10).

Vertraege, die diese Tests festlegen:
- `lage_uebersicht.parse_agents` erkennt die Marke `· #N` am Label-Ende zuerst, `#N` am
  Label-Ende zuletzt, und liefert `angemeldet`.
- `dirigent.plan` erzeugt `melden_ohne_kennung` mit festem Text, nur wenn die Aufgabe ohne
  diese Sitzung bereit waere.
- `dirigent_dienst` schreibt die Meldung je Fenster und Aufgabe einmal und merkt sie in
  `zustand.json` unter `ohne_kennung`.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent  # noqa: E402
import dirigent_dienst  # noqa: E402
import lage_uebersicht as lu  # noqa: E402

from test_dirigent_doppelstart_938 import REPO, PLAETZE, _agent, _soll, _ws  # noqa: E402
from test_dirigent_doppelstart_938 import _herdr as _herdr_938  # noqa: E402
from test_dirigent_dienst_895 import JETZT, _protokoll  # noqa: E402
from test_dirigent_fenster_1071 import Fenster  # noqa: E402

N = 85
ART = "melden_ohne_kennung"
ECHTER_PLAN = dirigent.plan
ECHTES_IST_SAMMELN = dirigent_dienst.ist_sammeln


def _text(rechner, n=N):
    return (f"Sitzung ohne Kennung auf {rechner}: Sie gehört offenbar zu Aufgabe #{n}, ist "
            "dafür aber nicht angemeldet. Der Dirigent startet die Aufgabe deshalb nicht noch "
            f"einmal. Stimmt das, ergänze am Ende des Bereichsnamens „· #{n}“. Stimmt es "
            "nicht, schließe die Sitzung.")


def _parse(agents, labels):
    text = json.dumps({"result": {"agents": agents}})
    return lu.parse_agents(text, "iMac", labels=labels)


def _herdr(monkeypatch, fenster):
    """`fenster`: Liste (pane, label); lokaler Rechner, alle Sitzungen ohne Token."""
    agents = [_ws(_agent(f"~/{REPO}", pane=p), f"ws-{p}") for p, _l in fenster]
    labels = {f"ws-{p}": l for p, l in fenster}
    _herdr_938(monkeypatch, [])
    text = json.dumps({"result": {"agents": agents}})
    monkeypatch.setattr(lu, "_herdr_agents", lambda binary, machine: lu.parse_agents(
        text, machine or lu.LOCAL_MACHINE, labels=labels))
    monkeypatch.setattr(lu, "bildschirm", lambda *a, **k: None)


def _ist(tmp_path, monkeypatch, label, soll):
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "daten"))
    _herdr(monkeypatch, [("p1", label)])
    d = {"repo": REPO, "plaetze": dict(PLAETZE), "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, soll, JETZT)


def _plan(soll, ist):
    return dirigent.plan(soll, ist, PLAETZE, JETZT)


def _arten(aktionen, n=N):
    return [a["art"] for a in aktionen if a.get("issue") == n]


# --- AC-1 / AC-2: Nummer erkennen -------------------------------------------------------

def test_ac1_marke_am_label_ende_geht_vor():
    agent = _ws(_agent(f"~/{REPO}/.claude/worktrees/issue-12", title="#13 X"), "w1")
    (s,) = _parse([agent], {"w1": "#60 Fundament · #85"})
    assert s["issue_ersatz"] == 85
    assert s["angemeldet"] is True


def test_ac2_nummer_am_label_ende_nachrangig():
    agents = [_ws(_agent(f"~/{REPO}"), "w1"),
              _ws(_agent(f"~/{REPO}", pane="p2"), "w2"),
              _ws(_agent(f"~/{REPO}/.claude/worktrees/issue-12", pane="p3"), "w1"),
              _agent(f"~/{REPO}", title="Etwas #78", pane="p4")]
    a, b, c, d = _parse(agents, {"w1": "Fundament #85", "w2": "#60 Teil von #85"})
    assert [a["issue_ersatz"], b["issue_ersatz"], c["issue_ersatz"]] == [85, 60, 12]
    assert d["issue_ersatz"] is None
    assert not a["angemeldet"]


# --- AC-3 bis AC-5: Plan ----------------------------------------------------------------

def test_ac3_meldung_mit_wortlaut_statt_start(tmp_path, monkeypatch):
    soll = _soll(N)
    aktionen = _plan(soll, _ist(tmp_path, monkeypatch, "Fundament #85", soll))
    assert _arten(aktionen).count(ART) == 1
    assert "starten" not in _arten(aktionen)
    (a,) = [a for a in aktionen if a["art"] == ART]
    assert a == {"art": ART, "issue": N, "rechner": lu.LOCAL_MACHINE, "pane": "p1",
                 "text": _text(lu.LOCAL_MACHINE)}


def _frisch_gestartet(soll, ist):
    return soll, dict(ist, gestartet={N: {"rechner": "Server", "ts": JETZT - 60}})


def _registriert(soll, ist):
    return soll, dict(ist, claims=[N])


def _mit_token(soll, ist):
    s = {"issue": N, "repo": REPO, "rechner": "iMac", "phase": None, "pane": "pT",
         "agent_status": "working", "next": "", "wartet": "", "wartet_bis": "",
         "hintergrund": False, "zustand": "arbeitet", "seit": JETZT}
    return soll, dict(ist, sitzungen=[s])


def _geschlossen(soll, ist):
    return [dict(soll[0], status="closed")], ist


def _zurueckgestellt(soll, ist):
    return [dict(soll[0], labels=["status:deferred"])], ist


def _wartet_auf_vorgaenger(soll, ist):
    return [dict(soll[0], vorgaenger=[84])] + _soll(84), ist


def _fehlstart(soll, ist):
    sperre = {"issue": N, "rechner": None, "pane": None, "fehlstart": True}
    return soll, dict(ist, besetzt=list(ist["besetzt"]) + [sperre])


@pytest.mark.parametrize("fall", [_frisch_gestartet, _registriert, _mit_token, _geschlossen,
                                  _zurueckgestellt, _wartet_auf_vorgaenger, _fehlstart])
def test_ac4_keine_meldung_wenn_nicht_sonst_bereit(tmp_path, monkeypatch, fall):
    soll = _soll(N)
    ist = _ist(tmp_path, monkeypatch, "Fundament #85", soll)
    assert ART in _arten(_plan(soll, ist)), "Gegenprobe: ohne den Fall wird gemeldet"
    assert ART not in _arten(_plan(*fall(soll, ist)))


def test_ac5_angemeldete_sitzung_wird_nicht_gemeldet(tmp_path, monkeypatch):
    soll = _soll(N)
    arten = _arten(_plan(soll, _ist(tmp_path, monkeypatch, "Fundament · #85", soll)))
    assert "starten" not in arten
    assert ART not in arten


# --- AC-6 / AC-7: Dienstlauf ------------------------------------------------------------

class _Dienst:
    def __init__(self, tmp_path, monkeypatch):
        import herdr_bridge
        from test_dirigent_stand_936 import _welt
        self.status = {N: "open", N + 1: "open"}
        self.dd, self.ordner, *_ = _welt(tmp_path, monkeypatch, status=self.status)
        monkeypatch.setattr(dirigent, "plan", ECHTER_PLAN)
        monkeypatch.setattr(self.dd, "ist_sammeln", ECHTES_IST_SAMMELN)
        monkeypatch.setattr(self.dd, "repo_ordner", lambda repo: str(tmp_path))
        self.starts = []
        monkeypatch.setattr(herdr_bridge, "start_session_remote",
                            lambda *a, **k: self.starts.append(a) or (True, "ok"))
        self.mp = monkeypatch
        self.dd.auftrag_add(REPO, [f"#{N}", f"#{N + 1}"])

    def lauf(self, sekunden, *fenster):
        _herdr(self.mp, list(fenster))
        assert self.dd.run(jetzt=JETZT + sekunden) == 0

    def meldungen(self):
        return [(z["aktion"]["pane"], z["aktion"]["issue"]) for z in _protokoll(self.ordner)
                if z["aktion"].get("art") == ART]


def _abnahme_erreicht(n, jetzt):
    """Abnahme von `n` ueber die Ablage auf `erreicht` (wie nach bestandener Pruefung)."""
    import dirigent_abnahme
    daten = dirigent_abnahme.ablage()
    daten[f"{REPO}#{n}"] = {"status": "erreicht", "versuche": 0, "seit": jetzt}
    assert dirigent_abnahme._speichern(daten, jetzt)


def test_ac6_einmal_je_fenster_und_aufgabe(tmp_path, monkeypatch):
    d = _Dienst(tmp_path, monkeypatch)
    d.lauf(0, ("p1", "Fundament #85"))
    d.lauf(60, ("p1", "Fundament #85"))
    assert d.meldungen() == [("p1", N)]
    zustand = json.loads((d.ordner / "zustand.json").read_text())
    (key, eintrag), = zustand["ohne_kennung"].items()
    assert key == f"{lu.LOCAL_MACHINE}|p1" and eintrag["issue"] == N
    d.lauf(120, ("p1", "Fundament #85"), ("p2", "Zweites #85"))
    assert d.meldungen() == [("p1", N), ("p2", N)]
    d.status[N] = "closed"
    _abnahme_erreicht(N, JETZT + 150)  # #86 folgt #85 in der Kette: Vorgaenger erledigt
    d.lauf(180, ("p1", "Fundament #86"))
    assert d.meldungen() == [("p1", N), ("p2", N), ("p1", N + 1)]


def test_ac7_keine_fragesitzung(tmp_path, monkeypatch):
    import dirigent_stoerung
    d = _Dienst(tmp_path, monkeypatch)
    d.lauf(0, ("p1", "Fundament #85"))
    assert d.meldungen() == [("p1", N)]
    assert dirigent_stoerung._ablage() == {}
    assert d.starts == []
    assert not dirigent_stoerung.ist_unklar({"art": ART})


# --- AC-8 bis AC-10: unveraendertes Verhalten und Anleitung -----------------------------

@pytest.mark.parametrize("label", ["Fundament #41", "Fundament · #41"])
def test_ac8_nummer_am_ende_schliesst_kein_fenster(tmp_path, monkeypatch, label):
    f = Fenster(tmp_path, monkeypatch)
    auftrag = f.w.dd.auftrag_add(f.w.repo_pfad.name, ["#970", "#971"])
    f.labels({"ws-p41": "notizen"})
    f.lauf(-700, [auftrag])  # Projekt wird dauerhaft gemerkt
    f.labels({"ws-p41": label})
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_ac9_uebersicht_unveraendert(monkeypatch):
    _herdr(monkeypatch, [("p1", "Fundament #85")])
    sessions, _ = lu.collect_sessions(REPO)
    assert sessions, "Vorbedingung: die Sitzung wird gelesen"
    assert "85" not in lu.render_uebersicht(None, sessions, ())


def test_ac10_anleitung_erklaert_die_meldung():
    text = (REPO_ROOT / "docs" / "dirigent.md").read_text(encoding="utf-8")
    assert "Sitzung ohne Kennung" in text
    ab = text[text.index("Sitzung ohne Kennung"):][:1200]
    assert "· #" in ab and "schließ" in ab.lower()
