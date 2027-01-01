"""#1593: `workflow.py melden` schickt Meldungen an Sitzungen auf anderen Rechnern."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))

import leitstand_freigabe as lf  # noqa: E402
import leitstand_warten as lw  # noqa: E402

@pytest.fixture
def m(monkeypatch):
    import melden
    monkeypatch.setattr(melden, "_host", lambda: "imacm4")
    monkeypatch.setattr(melden.subprocess, "run", lambda cmd, **kw: melden.subprocess.CompletedProcess(cmd, 1, "", ""))
    monkeypatch.setenv("HC_TERMINAL_ID", "t13g")
    return melden


def _fake(monkeypatch, maschinen=(), rechner=(), hosts=None, fehler=()):
    aufrufe = []

    def lauf(r, args, frist=4):
        aufrufe.append((r, list(args)))
        if r in fehler:
            raise OSError("kaputt")
        if args[:2] == ["machine", "ls"]:
            return json.dumps({"machines": list(maschinen)})
        return ""

    monkeypatch.setattr(lf, "_lauf", lauf)
    monkeypatch.setattr(lw, "rechner_liste", lambda: list(rechner))
    monkeypatch.setattr(lf, "_hostname", lambda r, frist: (hosts or {}).get(r, ""))
    return aufrufe


def _sends(aufrufe):
    return [(r, a) for r, a in aufrufe if a and a[0] == "send"]


def test_ac1_lokal_ohne_praefix(m, monkeypatch):
    a = _fake(monkeypatch)
    ok, _ = m.senden("t15h", "Hallo")
    assert ok and _sends(a) == [("", ["send", "--force", "t15h", "Hallo"])]


def test_ac2_eigener_rechner(m, monkeypatch):
    a = _fake(monkeypatch)
    ok, _ = m.senden("imacm4/t15h", "Hallo")
    assert ok and _sends(a) == [("", ["send", "--force", "t15h", "Hallo"])]


def test_ac3_hc_kennt_rechner(m, monkeypatch):
    a = _fake(monkeypatch, maschinen=[{"name": "imac", "host": "imacm4"}])
    ok, _ = m.senden("imac/t1", "Hallo")
    assert ok and _sends(a) == [("", ["send", "--force", "imac/t1", "Hallo"])]


def test_ac4_ssh_weg_mit_umschlag(m, monkeypatch):
    a = _fake(monkeypatch, rechner=["mbp", "henemm"],
              hosts={"mbp": "macbook-pro", "henemm": "rennwienix"})
    ok, _ = m.senden("macbook-pro/t183", "Fertig")
    assert ok
    assert _sends(a) == [("mbp", ["send", "--force", "t183", '<hc from="imacm4/t13g">Fertig</hc>'])]


def test_ac4_ssh_ziel_heisst_wie_praefix(m, monkeypatch):
    a = _fake(monkeypatch, rechner=["mbp"])
    ok, _ = m.senden("mbp/t183", "Fertig")
    assert ok and _sends(a)[0][0] == "mbp"


def test_ac4_ohne_terminal_kein_umschlag(m, monkeypatch):
    monkeypatch.delenv("HC_TERMINAL_ID")
    a = _fake(monkeypatch, rechner=["mbp"], hosts={"mbp": "macbook-pro"})
    ok, _ = m.senden("macbook-pro/t183", "Fertig")
    assert ok and _sends(a) == [("mbp", ["send", "--force", "t183", "Fertig"])]


def test_ac5_kein_weg(m, monkeypatch, capsys):
    _fake(monkeypatch, rechner=["mbp"], hosts={"mbp": "macbook-pro"})
    ok, grund = m.senden("nirgends/t9", "x")
    assert not ok and "nirgends/t9" in grund
    assert m.main(["nirgends/t9", "x"]) == 1


def test_ac5_senden_scheitert(m, monkeypatch):
    _fake(monkeypatch, rechner=["mbp"], hosts={"mbp": "macbook-pro"}, fehler=("mbp",))
    ok, grund = m.senden("macbook-pro/t183", "x")
    assert not ok and "macbook-pro/t183" in grund


def test_ac6_kein_doppelter_umschlag(m, monkeypatch):
    a = _fake(monkeypatch, rechner=["mbp"], hosts={"mbp": "macbook-pro"})
    text = '<hc from="x/t1">schon</hc>'
    ok, _ = m.senden("macbook-pro/t183", text)
    assert ok and _sends(a) == [("mbp", ["send", "--force", "t183", text])]


def test_main_ohne_argumente(m):
    assert m.main([]) == 1


@pytest.mark.parametrize("datei", ["core/agents/leitstand.md", "docs/befehle/80-workflow.md",
                                   "docs/bedienung.md"])
def test_ac7_doku_nennt_befehl(datei):
    assert "workflow.py melden" in (ROOT / datei).read_text(encoding="utf-8")


def test_workflow_kennt_befehl():
    assert '"melden": cmd_melden' in (ROOT / "core/hooks/workflow.py").read_text(encoding="utf-8")


def test_1666_eigener_rechner_per_hostname_s(m, monkeypatch):
    """#1666: Kurzname aus `hostname -s` gilt als eigener Rechner, auch wenn gethostname abweicht."""
    import subprocess as sp
    import melden
    aufrufe = _fake(monkeypatch)  # Kurzname weder bei hc noch in leitstand.json

    def run(cmd, **kw):
        out = "Neuer-Mac.fritz.box\n" if cmd[:2] == ["hostname", "-s"] else ""
        return sp.CompletedProcess(cmd, 0 if out else 1, out, "")

    monkeypatch.setattr(melden.subprocess, "run", run)
    ok, grund = melden.senden("neuer-mac/t7v", "hallo")
    assert ok and grund == "lokal"
    assert _sends(aufrufe) == [("", ["send", "--force", "t7v", "hallo"])]


def test_1680_kurzname_als_anfang_des_eigenen_namens(m, monkeypatch):
    """#1680: iMac heisst `imacm4`, die Adresse `imac/t1t`; hc kennt dort keine Rechner, leitstand.json kein `imac`."""
    aufrufe = _fake(monkeypatch, rechner=["mbp", "henemm"])
    ok, grund = m.senden("imac/t1t", "hallo")
    assert ok and grund == "lokal"
    assert _sends(aufrufe) == [("", ["send", "--force", "t1t", "hallo"])]


def test_1680_kurzer_praefix_und_fremder_rechner_bleiben_fremd(m, monkeypatch):
    _fake(monkeypatch)
    ok, _ = m.senden("im/t1t", "hallo")  # zu kurz
    assert not ok
    ok, _ = m.senden("macbook-pro/t1g7", "hallo")  # kein Namensanfang
    assert not ok


def test_1680_echter_fremder_rechner_vor_namensanfang(m, monkeypatch):
    """Ein per ssh erreichbarer Rechner `imac` geht vor der Namensanfang-Vermutung."""
    _fake(monkeypatch, rechner=["imac"])
    ok, grund = m.senden("imac/t1t", "hallo")
    assert ok and grund == "ssh imac"


def test_1702_hostname_wird_auf_hc_namen_abgebildet(m, monkeypatch):
    """#1702: hc kennt nur `name` (imac), nicht den Hostnamen (imacm4)."""
    monkeypatch.setattr(m, "_host", lambda: "macbook-pro")
    a = _fake(monkeypatch, maschinen=[{"name": "imac", "host": "imacm4"}])
    ok, grund = m.senden("imacm4/t1", "Hallo")
    assert ok and grund == "hc"
    assert _sends(a) == [("", ["send", "--force", "imac/t1", "Hallo"])]


def test_1702_name_geht_vor_host(m, monkeypatch):
    """#1702: Ist das Praefix Name eines Eintrags und Host eines anderen, gilt der Name."""
    a = _fake(monkeypatch, maschinen=[{"name": "alt", "host": "kiste"}, {"name": "kiste", "host": "neu"}])
    ok, _ = m.senden("kiste/t1", "Hallo")
    assert ok and _sends(a) == [("", ["send", "--force", "kiste/t1", "Hallo"])]
