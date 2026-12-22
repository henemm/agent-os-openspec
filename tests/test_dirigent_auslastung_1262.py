"""#1262: Auslastung der Rechner fürs Cockpit. Reine Funktion und Skript; Namen erfunden."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "core/hooks"
sys.path.insert(0, str(HOOKS))

CFG = {"Alpha": {"plaetze": 8, "ssh": "alpha"}, "Beta": {"plaetze": 4, "ssh": "beta"},
       "Gamma": {"plaetze": 3, "ssh": "gamma"}, "Ohne": {"plaetze": 0}}
MESS = {"Alpha": {"erreichbar": True, "druck": "normal", "load": 2.0, "kerne": 8},
        "Beta": {"erreichbar": True, "druck": "kritisch", "load": 1.0, "kerne": 4},
        "Gamma": {"erreichbar": False, "druck": None, "load": None, "kerne": None}}


def test_ac1_felder_und_sperre():  # AC-1
    import dirigent_auslastung as a
    out = a.auslastung(CFG, MESS)
    assert set(out) == {"Alpha", "Beta", "Gamma"}  # Rechner ohne Plätze fehlt
    assert out["Alpha"] == {"plaetze": 8, "prozent": 25, "load": 2.0, "kerne": 8, "druck": "normal",
                            "erreichbar": True, "sperre": False}
    assert out["Beta"]["sperre"] is True and out["Beta"]["prozent"] == 25  # Druck kritisch
    assert out["Gamma"]["erreichbar"] is False and out["Gamma"]["prozent"] is None and not out["Gamma"]["sperre"]


def test_ac1_load_ab_kernzahl_sperrt():
    import dirigent_auslastung as a
    m = {"Alpha": {"erreichbar": True, "druck": "normal", "load": 8.0, "kerne": 8}}
    assert a.auslastung({"Alpha": {"plaetze": 2}}, m)["Alpha"]["sperre"] is True


def test_kaputte_eingaben_werfen_nie():
    import dirigent_auslastung as a
    assert a.auslastung(None, None) == {}
    assert a.auslastung({"A": {"plaetze": 1}}, "x")["A"]["erreichbar"] is False
    assert a.auslastung({"A": {"plaetze": 1}}, {"A": {"erreichbar": True, "load": "x", "kerne": 0}})["A"]["prozent"] is None


def test_ac2_skript_nutzt_dieselbe_sperrregel(monkeypatch):  # AC-2
    import dirigent_auslastung as a
    import dirigent_messung
    import dirigent_rechner
    monkeypatch.setattr(dirigent_rechner, "laden", lambda pfad=None: CFG)
    monkeypatch.setattr(dirigent_messung, "messen", lambda cfg, lauf=None: MESS)
    monkeypatch.setattr(a, "zusatz", lambda cfg: ({}, {}))  # #1483: kein echtes `hc machine ls` (fügt sonst den Hostrechner hinzu)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Alpha")
    erg = a.main()
    assert erg["eigener"] == "Alpha"
    assert {r for r, w in erg["rechner"].items() if w["sperre"]} == dirigent_rechner.sperren(MESS)


def test_skript_aufruf_gibt_json_aus_und_wirft_nie(tmp_path):
    env = dict(os.environ, OPENSPEC_KAPAZITAET="0", HOME=str(tmp_path))
    r = subprocess.run([sys.executable, str(HOOKS / "dirigent_auslastung.py")], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and isinstance(json.loads(r.stdout), dict)


def test_main_bei_fehler_leer(monkeypatch):
    import dirigent_auslastung as a
    import dirigent_rechner
    monkeypatch.setattr(dirigent_rechner, "laden", lambda pfad=None: 1 / 0)
    assert a.main() == {}


def test_nan_inf_negativ_nur_dieser_rechner_ohne_zahlen():  # F001: Tabelle darf nicht verschwinden
    import dirigent_auslastung as a
    cfg = {"Alpha": {"plaetze": 4}, "Nan": {"plaetze": 2}, "Inf": {"plaetze": 2}, "Neg": {"plaetze": 2}}
    m = {"Alpha": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 4},
         "Nan": {"erreichbar": True, "druck": "normal", "load": float("nan"), "kerne": 4},
         "Inf": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": float("inf")},
         "Neg": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": -4}}
    out = a.auslastung(cfg, m)
    assert out["Alpha"]["prozent"] == 25 and out["Alpha"]["load"] == 1.0
    for name in ("Nan", "Inf", "Neg"):
        assert (out[name]["prozent"], out[name]["load"], out[name]["kerne"]) == (None, None, None), name
    json.loads(json.dumps(out, allow_nan=False))  # gültiges JSON, kein NaN
