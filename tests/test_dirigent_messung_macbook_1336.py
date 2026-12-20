"""#1336: Auslastungstabelle auf dem MacBook Pro (Dezimalkomma, eigener Rechner). Namen erfunden."""
import socket
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / "core/hooks"
sys.path.insert(0, str(HOOKS))

# Rechnerliste aus Sicht des Servers: nur dort steht `ssh: null`
CFG = {"Server": {"plaetze": 2, "ssh": None}, "iMac": {"plaetze": 5, "ssh": "imac"},
       "MacBook Pro": {"plaetze": 6, "ssh": "mbp"}}
MAC = "system=macos\nstufe=1\nkerne=12\nloadavg={ %s }\n"


def _host(monkeypatch, name):
    monkeypatch.delenv("OPENSPEC_DIRIGENT_RECHNER", raising=False)
    monkeypatch.setattr(socket, "gethostname", lambda: name)


def test_dezimalkomma_in_loadavg_wird_gelesen():
    import dirigent_messung as m
    assert m.auswerten(MAC % "3,59 12,04 23,04")["load"] == 3.59
    assert m.auswerten(MAC % "3.42 11.72 22.80")["load"] == 3.42


def test_skript_misst_mit_c_locale():
    import dirigent_messung as m
    assert "LC_ALL=C sysctl -n vm.loadavg" in m.SKRIPT


def test_eigener_rechner_macbook_trotz_serverliste(monkeypatch):
    import dirigent_rechner as r
    _host(monkeypatch, "MacBook-Pro.local")
    assert r.eigener(CFG) == "MacBook Pro"


def test_server_bleibt_server(monkeypatch):
    import dirigent_rechner as r
    _host(monkeypatch, "ubuntu-8gb-fsn1")
    assert r.eigener(CFG) == "Server"


def test_vom_macbook_wird_der_server_per_ssh_gefragt(monkeypatch):
    import dirigent_messung as m
    _host(monkeypatch, "MacBook-Pro.local")
    aufrufe = {}

    def lauf(argv):
        aufrufe[argv[-2] if argv[0] == "ssh" else "lokal"] = argv
        return MAC % "1,0 1,0 1,0"
    out = m.messen(CFG, lauf)
    assert set(aufrufe) == {"lokal", "imac", "rennwienix"}  # sich selbst nie per ssh
    assert all(w["erreichbar"] for w in out.values())
