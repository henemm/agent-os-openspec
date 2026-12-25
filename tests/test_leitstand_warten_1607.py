"""#1607: Sitzung im Ordner mit anderem Namen als das Repo wird per Label aus hc get erkannt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
import leitstand_warten as lw  # noqa: E402


def _fake(monkeypatch, labels):
    aufrufe = []

    def hc(rechner, args):
        aufrufe.append(args[0])
        if args[0] == "ls":
            return {"terminals": [{"address": "t66", "agent": True, "labels": None,
                                   "cwd": "/home/hem/erfundener-ordner", "status": "working", "where": "x"}]}
        return {"labels": labels, "status": "working"}
    monkeypatch.setattr(lw, "_hc", hc)
    lw._ROLLEN.clear()
    lw._PROJEKTE.clear()
    return aufrufe


def test_label_aus_hc_get_ordnet_sitzung_zu(monkeypatch):
    aufrufe = _fake(monkeypatch, {"openspec.projekt": "meinprojekt"})
    assert "t66" in lw.lesen("server", "meinprojekt", "tx")
    lw.lesen("server", "meinprojekt", "tx")
    assert aufrufe.count("get") <= 2  # Label je Adresse zwischengespeichert


def test_fremdes_label_und_ohne_label_bleiben_draussen(monkeypatch):
    _fake(monkeypatch, {"openspec.projekt": "anderes"})
    assert lw.lesen("server", "meinprojekt", "tx") == {}
    _fake(monkeypatch, {})
    assert lw.lesen("server", "meinprojekt", "tx") == {}
