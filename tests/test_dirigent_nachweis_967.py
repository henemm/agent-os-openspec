"""#967 Nachweis: `melden_haenger` traegt `agent_status` und `hintergrund`; Protokoll 5000 Zeilen.

Spec: docs/specs/fast/fix-967-haenger-nachweis.md (AC-1 bis AC-5).

Vertraege, die diese Tests festlegen:
- Jede `melden_haenger`-Aktion (aus `_sitzung_aktion`, `_anstoss_aktion`, `_frist_aktion`) traegt
  `agent_status` (herdr-Status der Sitzung, wie gelesen) und `hintergrund` (bool, fehlt -> False).
- Art, `minuten`, `befehl` bleiben wie bisher; die Schluessel von Zaehlung und Stoerung haengen
  nicht an den Zusatzfeldern.
- `dirigent_dienst.LOG_MAX_ZEILEN` = 5000 (Kappungs-Test in test_dirigent_dienst_895.py).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

JETZT = 1_000_000.0
BEFEHL = "/50-implement #5"
MIN = 60
BASIS = {"issue": 5, "rechner": "iMac", "pane": "p1"}


def _s(**extra):
    """Sitzung in Phase 6, Standard: arbeitend, Zustand unveraendert seit 61 min."""
    return dict({"issue": 5, "rechner": "iMac", "phase": "phase6_implement", "pane": "p1",
                 "zustand": "arbeitet", "seit": JETZT - 61 * MIN, "agent_status": "working",
                 "next": BEFEHL, "wartet": "", "steht_seit": None}, **extra)


def _ruht(**extra):
    return _s(**dict({"agent_status": "idle", "steht_seit": JETZT - 10 * MIN}, **extra))


def _plan(sitzung, **ist_extra):
    import dirigent
    ist = dict({"sitzungen": [sitzung], "claims": [], "erreichbar": {}}, **ist_extra)
    return dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 0}, JETZT)


# --- AC-1: _sitzung_aktion (Obergrenze / doppelte Schwelle) ---------------------

def test_ac1_arbeitend_ueber_obergrenze_traegt_status_und_hintergrund():
    aktionen = _plan(_s(seit=JETZT - 181 * MIN))
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=181,
                             agent_status="working", hintergrund=False)], aktionen


def test_ac1_ruhend_mit_hintergrund_ueber_obergrenze_traegt_hintergrund_true():
    aktionen = _plan(_ruht(hintergrund=True, seit=JETZT - 181 * MIN))
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=181,
                             agent_status="idle", hintergrund=True)], aktionen


def test_ac1_doppelte_schwelle_ohne_befehl_traegt_status_und_hintergrund():
    # Phase 6: Schwelle 30 min, doppelt 60 min; ohne `next` kein Anstoss.
    aktionen = _plan(_ruht(next=""))
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=61,
                             agent_status="idle", hintergrund=False)], aktionen


# --- AC-2: _anstoss_aktion und _frist_aktion ------------------------------------

def test_ac2_anstoss_ohne_wirkung_traegt_status_und_hintergrund():
    angestossen = {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 6 * MIN}}
    aktionen = _plan(_ruht(), angestossen=angestossen)
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=6, befehl=BEFEHL,
                             agent_status="idle", hintergrund=False)], aktionen


def _frist_sitzung(**extra):
    bis = datetime.fromtimestamp(JETZT - 30 * MIN, timezone.utc).isoformat()
    return bis, _ruht(**dict({"wartet": "wartet auf Lauf", "wartet_bis": bis,
                              "steht_seit": None}, **extra))


def test_ac2_frist_geweckt_ohne_wirkung_traegt_status_und_hintergrund():
    bis, s = _frist_sitzung()
    aktionen = _plan(s, geweckt={"iMac|p1": {"bis": bis, "ts": JETZT - 6 * MIN}})
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=6,
                             agent_status="idle", hintergrund=False)], aktionen


def test_ac2_frist_geweckt_mit_hintergrund_traegt_hintergrund_true():
    bis, s = _frist_sitzung(hintergrund=True)
    aktionen = _plan(s, geweckt={"iMac|p1": {"bis": bis, "ts": JETZT - 181 * MIN}})
    assert aktionen == [dict(BASIS, art="melden_haenger", minuten=181,
                             agent_status="idle", hintergrund=True)], aktionen


# --- AC-3: Schluessel unabhaengig von den Zusatzfeldern -------------------------

def test_ac3_stoerungsschluessel_haengt_nicht_an_zusatzfeldern():
    import dirigent_stoerung as st
    auftrag = {"schluessel": "a1", "repo": "agent-os-openspec"}
    ohne = dict(BASIS, art="melden_haenger", minuten=181)
    mit_a = dict(ohne, agent_status="working", hintergrund=False)
    mit_b = dict(ohne, agent_status="idle", hintergrund=True)
    k = st.stoerung_schluessel(auftrag, ohne)
    assert st.stoerung_schluessel(auftrag, mit_a) == k
    assert st.stoerung_schluessel(auftrag, mit_b) == k


def test_ac3_zaehlschluessel_haengt_nicht_an_zusatzfeldern():
    import dirigent_wiederholung as dw
    ohne = dict(BASIS, art="melden_haenger", minuten=181)
    for zusatz in ({"agent_status": "working", "hintergrund": False},
                   {"agent_status": "idle", "hintergrund": True}):
        for ergebnis in ("ok", "fehler: x"):
            assert dw.schluessel(dict(ohne, **zusatz), ergebnis) == dw.schluessel(ohne, ergebnis)


# --- AC-4: Kappung bei 5000 -----------------------------------------------------

def test_ac4_log_max_zeilen_5000():
    import dirigent_dienst
    assert dirigent_dienst.LOG_MAX_ZEILEN == 5000


# --- AC-5: Leser unabhaengig von aelteren Zeilen --------------------------------

def _zeile(zeit, aktion, ergebnis="ok"):
    return json.dumps({"zeit": zeit, "auftrag": "a1", "aktion": aktion, "ergebnis": ergebnis})


def test_ac5_zaehlung_gleich_mit_und_ohne_aeltere_zeilen(tmp_path, monkeypatch):
    import dirigent_wiederholung as dw
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path))
    lauf = [
        _zeile(JETZT, {"art": "starten", "repo": "r", "issue": 5}),
        _zeile(JETZT, {"art": "anstossen", "rechner": "iMac", "pane": "p1"}),
        _zeile(JETZT, {"art": "wecken", "rechner": "iMac", "pane": "p2"}, "gesperrt"),
        _zeile(JETZT, dict(BASIS, art="melden_haenger", minuten=6, agent_status="idle",
                           hintergrund=False)),
    ]
    # aeltere Zeilen mit denselben Aktionen, aber anderer Zeit, und Muell dazwischen
    aelter = [_zeile(JETZT - 60 * (i + 1), {"art": "starten", "repo": "r", "issue": 5})
              for i in range(1200)] + ["kein json", _zeile(JETZT - 1, {"art": "schliessen",
                                                                       "rechner": "iMac"})]
    ablage = {"starten|r#5": {"aktion": {}, "anzahl": 2, "beginn": JETZT - 600,
                              "zuletzt": JETZT - 300}}
    log = tmp_path / "dirigent.log"

    log.write_text("\n".join(lauf) + "\n")
    ohne = dw.zaehlen(ablage, dw._zeilen_des_laufs(JETZT), JETZT)
    log.write_text("\n".join(aelter + lauf) + "\n")
    mit = dw.zaehlen(ablage, dw._zeilen_des_laufs(JETZT), JETZT)

    assert len(log.read_text().splitlines()) > 1000
    assert mit == ohne
    assert ohne["starten|r#5"]["anzahl"] == 3
