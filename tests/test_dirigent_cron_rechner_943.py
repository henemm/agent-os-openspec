"""#943 (Abnahme): Rechnerliste auch aus dem Cron, gestartete Panes werden mitgeprueft.

Spec: docs/specs/fast/dirigent-cron-rechner-panes.md (AC-1 bis AC-4).
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _umgebung  # noqa: E402
from test_dirigent_po_943 import _herdr_attrappen, _starts_mit_pane  # noqa: E402

TAG = 24 * 3600


def _zustand_datei(ordner: Path, inhalt: dict) -> None:
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "zustand.json").write_text(json.dumps(inhalt))


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_leere_einstellung_faellt_auf_repo_config_zurueck(tmp_path, monkeypatch):
    import herdr_bridge
    import lage_uebersicht
    monkeypatch.chdir(tmp_path)  # Cron: Home-Verzeichnis, keine Config in Sicht
    monkeypatch.setattr(herdr_bridge, "plan_pane_settings", lambda: {})
    assert "iMac" in lage_uebersicht._machines()


def test_ac1_gefuellte_einstellung_bleibt_unveraendert(monkeypatch):
    import herdr_bridge
    import lage_uebersicht
    monkeypatch.setattr(herdr_bridge, "plan_pane_settings", lambda: {"machines": ["Zed"]})
    assert lage_uebersicht._machines() == ["Zed"]


# --- AC-2 ---------------------------------------------------------------------

def _aktion():
    return {"issue": 888, "rechner": "iMac"}, {888: "henemm-infra"}


def test_ac2_start_merkt_pane(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _starts_mit_pane(monkeypatch)
    zustand = dd._zustand_lesen(JETZT)
    aktion, repos = _aktion()
    ok, _ = dd._starten(aktion, repos, zustand, JETZT)
    assert ok
    assert zustand["starts"]["iMac|p1"]["ts"] == JETZT
    gespeichert = json.loads((ordner / "zustand.json").read_text())
    assert "iMac|p1" in gespeichert["starts"]


def test_ac2_fehlschlag_merkt_nichts(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _starts_mit_pane(monkeypatch, scheitern=True)
    zustand = dd._zustand_lesen(JETZT)
    aktion, repos = _aktion()
    ok, _ = dd._starten(aktion, repos, zustand, JETZT)
    assert not ok
    assert not zustand.get("starts")


# --- AC-3 ---------------------------------------------------------------------

def test_ac3_panes_enthaelt_gemerkte_starts(tmp_path, monkeypatch):
    _dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _zustand_datei(ordner, {"starts": {"iMac|p7": {"ts": JETZT}}})
    import dirigent_po
    assert "iMac|p7" in dirigent_po._panes()


def test_ac3_verwaiste_start_pane_erst_im_zweiten_takt_zu(tmp_path, monkeypatch):
    _dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _zustand_datei(ordner, {"starts": {"iMac|p7": {"ts": JETZT}}})
    herdr, _z = _herdr_attrappen(monkeypatch, kein_agent=True)
    import dirigent_po
    assert dirigent_po.verwaiste(JETZT)
    assert not [h for h in herdr if h[0] == "schliessen"]
    assert dirigent_po.verwaiste(JETZT + 120)
    zu = [h for h in herdr if h[0] == "schliessen"]
    assert len(zu) == 1 and zu[0][1] == "p7"
    log = (ordner / "dirigent.log").read_text()
    assert "verwaist_schliessen" in log


def test_ac3_lebender_agent_bleibt_offen(tmp_path, monkeypatch):
    _dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _zustand_datei(ordner, {"starts": {"iMac|p7": {"ts": JETZT}}})
    herdr, _z = _herdr_attrappen(monkeypatch, kein_agent=False)
    import dirigent_po
    dirigent_po.verwaiste(JETZT)
    dirigent_po.verwaiste(JETZT + 120)
    assert not [h for h in herdr if h[0] == "schliessen"]


# --- AC-4 ---------------------------------------------------------------------

def test_ac4_alte_starts_fallen_heraus_frische_bleiben(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _zustand_datei(ordner, {"starts": {"iMac|neu": {"ts": JETZT - TAG},
                                       "iMac|alt": {"ts": JETZT - 8 * TAG}}})
    starts = dd._zustand_lesen(JETZT)["starts"]
    assert "iMac|neu" in starts and "iMac|alt" not in starts


def test_ac4_altes_zustand_ohne_starts_wird_gelesen(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    _zustand_datei(ordner, {"gestartet": {}})
    assert dd._zustand_lesen(JETZT)["starts"] == {}
