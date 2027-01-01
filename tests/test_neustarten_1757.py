"""#1757: `workflow.py neustarten <rechner>/<t>` startet ruhende Sitzungen per /restart neu."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))

import leitstand_freigabe as lf  # noqa: E402
import leitstand_warten as lw  # noqa: E402

LINIE = "─" * 60
MENUE = ["Disconnect this session", "Show QR code   Scan with your phone", "Continue"]


class Terminal:
    """Nachbau einer Claude-Code-Sitzung, so wie `hc get/read/keys` sie zeigen."""

    def __init__(self, state="done", eingabe="", rc=True):
        self.state, self.puffer, self.rc = state, eingabe, rc
        self.verlauf = ["❯ Merke dir KIWI-42", "⏺ gemerkt."]
        self.menue = None  # Index der Auswahl, wenn das Remote-Control-Menü offen ist
        self.tasten = []
        self.fertig = "  ⎿  Session resumed"

    def bild(self):
        if self.menue is not None:
            zeilen = [("  ❯ " if i == self.menue else "    ") + t for i, t in enumerate(MENUE)]
            return "\n".join(self.verlauf + [LINIE, "  Remote Control"] + zeilen
                             + ["  ↑/↓ to navigate · enter to select"])
        return "\n".join(self.verlauf + [LINIE, f"❯ {self.puffer}", LINIE, "  Sonnet 5.5"])

    def taste(self, k):
        self.tasten.append(k)
        if self.menue is not None:
            if k == "up":
                self.menue = max(0, self.menue - 1)
            elif k == "enter":
                if self.menue == 0:
                    self.rc = False
                    self.verlauf.append("  ⎿  Remote Control disconnected.")
                self.menue = None
            return
        if k != "enter":
            self.puffer += k
            return
        befehl, self.puffer = self.puffer, ""
        self.verlauf.append(f"❯ {befehl}")
        if befehl == "/restart":
            self.verlauf.append("  ⎿  Can't restart while Remote Control is connected."
                                if self.rc else self.fertig)
        elif befehl == "/remote-control":
            self.menue = 2


@pytest.fixture
def n(monkeypatch):
    import melden
    import neustarten
    monkeypatch.setattr(melden, "_eigene_namen", lambda: {"imacm4"})
    monkeypatch.setattr(lw, "rechner_liste", lambda: [])
    return neustarten


def _fake(monkeypatch, term, maschinen=()):
    aufrufe = []

    def lauf(r, args, frist=4):
        aufrufe.append((r, list(args)))
        if args[:2] == ["machine", "ls"]:
            return json.dumps({"machines": list(maschinen)})
        if args[0] == "get":
            return json.dumps({"status": {"app": "claude-code", "state": term.state}})
        if args[0] == "read":
            return term.bild()
        if args[0] == "keys":
            for k in args[2:]:
                term.taste(k)
            return ""
        raise AssertionError(args)

    monkeypatch.setattr(lf, "_lauf", lauf)
    return aufrufe


def _getippt(aufrufe):
    return "".join(k if len(k) == 1 else f"<{k}>" for _r, a in aufrufe if a[0] == "keys" for k in a[2:])


def test_ruhend_ohne_fernsteuerung_tippt_restart(n, monkeypatch):
    t = Terminal(rc=False)
    a = _fake(monkeypatch, t)
    ok, grund = n.neustarten("t1j1", schlafen=lambda s: None)
    assert ok, grund
    assert _getippt(a) == "/restart<enter>"
    assert "Session resumed" in t.verlauf[-1]


def test_fernsteuerung_wird_erst_getrennt(n, monkeypatch):
    t = Terminal(rc=True)
    a = _fake(monkeypatch, t)
    ok, grund = n.neustarten("imacm4/t1j1", schlafen=lambda s: None)
    assert ok, grund
    assert _getippt(a) == "/restart<enter>/remote-control<enter><up><up><enter>/restart<enter>"
    assert all(r == "" and (x[1] == "t1j1") for r, x in a if x[0] in ("keys", "read", "get"))


@pytest.mark.parametrize("state", ["working", "blocked", "finished"])
def test_arbeitend_lehnt_ab(n, monkeypatch, state):
    t = Terminal(state=state)
    a = _fake(monkeypatch, t)
    ok, grund = n.neustarten("t1j1", schlafen=lambda s: None)
    assert not ok and state in grund
    assert not _getippt(a)


def test_text_in_eingabe_lehnt_ab(n, monkeypatch):
    t = Terminal(eingabe="halb getippt")
    a = _fake(monkeypatch, t)
    ok, grund = n.neustarten("t1j1", schlafen=lambda s: None)
    assert not ok and "Eingabe" in grund
    assert not _getippt(a)


def test_fremder_rechner_ueber_hc(n, monkeypatch):
    t = Terminal(rc=False)
    a = _fake(monkeypatch, t, maschinen=[{"name": "macbook-pro", "host": "mbp"}])
    ok, grund = n.neustarten("macbook-pro/t1g7", schlafen=lambda s: None)
    assert ok, grund
    assert all(x[1] == "macbook-pro/t1g7" for _r, x in a if x[0] in ("keys", "read", "get"))


def test_unbekannter_rechner_lehnt_ab(n, monkeypatch):
    a = _fake(monkeypatch, Terminal())
    ok, grund = n.neustarten("nirgendwo/t1", schlafen=lambda s: None)
    assert not ok and "nirgendwo" in grund and not _getippt(a)


def test_ohne_neustart_meldung_fehler(n, monkeypatch):
    t = Terminal(rc=False)
    t.taste = lambda k: t.tasten.append(k) if k != "enter" else setattr(t, "puffer", "")
    _fake(monkeypatch, t)
    ok, grund = n.neustarten("t1j1", schlafen=lambda s: None)
    assert not ok and "Session resumed" in grund


def test_main_ausgabe(n, monkeypatch, capsys):
    _fake(monkeypatch, Terminal(rc=False))
    monkeypatch.setattr(n.time, "sleep", lambda s: None)
    assert n.main(["t1j1"]) == 0
    assert capsys.readouterr().out.startswith("NEUGESTARTET=t1j1")
    assert n.main([]) == 1


def test_workflow_kennt_befehl():
    import workflow
    assert "neustarten" in workflow.COMMANDS


@pytest.mark.parametrize("meldung", [
    "  ⎿  Successfully updated from 2.1.354 to version 2.1.358",
    "  ⎿  Successfully downgraded from 2.1.358 to version 2.1.354",
])
@pytest.mark.parametrize("rc", [False, True])
def test_versionswechsel_zaehlt_als_erfolg(n, monkeypatch, meldung, rc):
    """#1760: bringt der Neustart eine andere Version mit, fehlt „Session resumed“."""
    t = Terminal(rc=rc)
    t.fertig = meldung
    _fake(monkeypatch, t)
    ok, grund = n.neustarten("t1j1", schlafen=lambda s: None)
    assert ok, grund
    assert t.verlauf[-1] == meldung


def test_modul_nennt_modell_einschraenkung(n):
    assert "Kurznamen" in n.__doc__


def test_1702_hostname_wird_auf_hc_namen_abgebildet(n, monkeypatch):
    a = _fake(monkeypatch, Terminal(rc=False), maschinen=[{"name": "mbp", "host": "macbook-pro"}])
    ok, grund = n.neustarten("macbook-pro/t1g7", schlafen=lambda s: None)
    assert ok, grund
    assert all(x[1] == "mbp/t1g7" for _r, x in a if x[0] in ("keys", "read", "get"))
