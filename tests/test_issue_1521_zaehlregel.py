"""#1521: Cockpit zählt arbeitende Sitzungen wie sitzung-starten.sh. Messskript mit nachgebautem `hc` auf dem PATH,
`auswerten` für Linux und macOS, Cockpit-Zeilen über node. Nur erfundene Daten."""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1262 import ZEILEN, jsa, r  # noqa: F401 (jsa ist eine Fixture)

HOOKS = Path(__file__).resolve().parents[1] / "core/hooks"
sys.path.insert(0, str(HOOKS))

# Der falsche hc: `ls --json` aus HC_LS, `get <Adresse>` aus HC_GET ({Adresse: {"aus": <Text>, "exit": <Code>}}).
HC = """#!{py}
import json, os, sys
a = sys.argv[1:]
if a[:2] == ["ls", "--json"]:
    if os.environ.get("HC_LS_FEHLER"):
        sys.exit(1)
    sys.stdout.write(os.environ["HC_LS"])
    sys.exit(0)
if a[:1] == ["get"]:
    d = json.loads(os.environ.get("HC_GET", "{{}}")).get(a[1], {{"exit": 1}})
    sys.stdout.write(d.get("aus", ""))
    sys.exit(d.get("exit", 0))
sys.exit(2)
"""


def t(adresse, status, state="live", agent="claude-code"):
    x = {"address": adresse, "state": state, "status": status, "cwd": "/x", "where": "a / 1"}
    if agent is not None:
        x["agent"] = agent
    return x


def get(msg):
    return {"aus": json.dumps({"address": "x", "status": {"msg": msg} if msg is not None else {}}), "exit": 0}


@pytest.fixture
def messen(tmp_path, monkeypatch):
    """Führt das Messskript mit falschem hc (oder ohne hc) aus; gibt dessen Ausgabe zurück."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    py = Path(sys.executable)

    def lauf(terminals=None, antworten=None, mit_hc=True, ls_fehler=False):
        h = bin_ / "hc"
        if mit_hc:
            h.write_text(HC.format(py=py), encoding="utf-8")
            h.chmod(h.stat().st_mode | stat.S_IEXEC)
        elif h.exists():
            h.unlink()
        env = {"HOME": str(home), "PATH": f"{bin_}{os.pathsep}/usr/bin{os.pathsep}/bin", "HC_LS": json.dumps({"terminals": terminals or []}),
               "HC_GET": json.dumps(antworten or {})}
        if ls_fehler:
            env["HC_LS_FEHLER"] = "1"
        import dirigent_messung
        return subprocess.run(["sh", "-c", dirigent_messung.SKRIPT], capture_output=True, text=True, env=env, timeout=30).stdout
    return lauf


def zeile_sitzungen(out):
    return [z for z in out.splitlines() if z.startswith("sitzungen=")]


TERMINALS = [t("t1", "working"), t("t2", "working"), t("t3", "working"), t("t4", "working"), t("t5", "working"),
             t("t6", "idle", agent="claude"), t("t7", "working", agent=None),
             t("t8", "working", state="finished"), t("t9", "working", agent="shell"), t("m/t1", "working"), t("t10", "")]


class TestMessskript:
    def test_zaehlregel(self, messen):  # AC-2
        ant = {"t1": get("1 shell still running"), "t2": get("1 local agent still running  "), "t3": get(None),
               "t4": get("rechnet"), "t5": get("x"), "t7": get("")}
        out = messen(TERMINALS, ant)
        # gezählt: t1..t7 (7); ruhend wegen still running: t1, t2; arbeitend: t3, t4, t5, t7
        assert zeile_sitzungen(out) == ["sitzungen=4 7 0"]
        assert "system=" in out and "kerne=" in out

    def test_wartet_zaehlt_getrennt(self, messen):
        assert zeile_sitzungen(messen([t("a", "blocked"), t("b", "blocked"), t("c", "idle")])) == ["sitzungen=0 3 2"]

    def test_get_scheitert_oder_ohne_msg_zaehlt_arbeitend(self, messen):  # AC-3
        ant = {"t1": {"exit": 1}, "t2": {"aus": "kein json", "exit": 0}, "t3": get(None)}
        assert zeile_sitzungen(messen([t("t1", "working"), t("t2", "working"), t("t3", "working")], ant)) == ["sitzungen=3 3 0"]

    def test_still_running_nur_am_ende(self, messen):
        ant = {"t1": get("still running soon"), "t2": get("2 shells still running")}
        assert zeile_sitzungen(messen([t("t1", "working"), t("t2", "working")], ant)) == ["sitzungen=1 2 0"]

    def test_ohne_hc_fehlt_die_zeile(self, messen):  # AC-4
        out = messen(mit_hc=False)
        assert zeile_sitzungen(out) == [] and "system=" in out and "loadavg=" in out and "kerne=" in out

    def test_ls_scheitert_fehlt_die_zeile(self, messen):  # AC-4
        out = messen(TERMINALS, ls_fehler=True)
        assert zeile_sitzungen(out) == [] and "kerne=" in out


LINUX = "system=linux\nMemTotal: 1000 kB\nMemAvailable: 500 kB\nloadavg=2.00 1.50 1.00 1/100 123\nkerne=8\n"
MAC = "system=macos\nstufe=1\nkerne=10\nloadavg={ 1.5 1.2 1.0 }\n"


class TestAuswerten:
    @pytest.mark.parametrize("basis", [LINUX, MAC])
    def test_liest_zaehlung(self, basis):
        import dirigent_messung as m
        w = m.auswerten(basis + "sitzungen=4 6 1\n")
        assert (w["arbeitend"], w["gesamt"], w["wartet"]) == (4, 6, 1) and w["druck"] == "normal"

    @pytest.mark.parametrize("basis", [LINUX, MAC])
    @pytest.mark.parametrize("zeile", ["", "sitzungen=\n", "sitzungen=a b c\n", "sitzungen=1 2\n", "sitzungen=5 4 0\n"])
    def test_unlesbar_laesst_messung_gueltig(self, basis, zeile):
        import dirigent_messung as m
        w = m.auswerten(basis + zeile)
        assert w and set(w) == {"druck", "load", "kerne", "system"}  # system seit #1599


class TestDurchreichen:
    def test_auslastung_reicht_zaehlung_durch(self):
        import dirigent_auslastung as a
        cfg = {"A": {"plaetze": 6, "zugang": "lokal"}, "B": {"plaetze": 2, "ssh": "b"}}
        mess = {"A": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 4, "arbeitend": 4, "gesamt": 6, "wartet": 1},
                "B": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 4}}
        o = a.auslastung(cfg, mess)
        assert (o["A"]["arbeitend"], o["A"]["gesamt"], o["A"]["wartet"]) == (4, 6, 1)
        assert "arbeitend" not in o["B"]


def gemessen(plaetze, arbeitend, gesamt, wartet=0, **kw):
    return {**r(plaetze, **kw), "arbeitend": arbeitend, "gesamt": gesamt, "wartet": wartet}


@braucht_node
class TestCockpit:
    @pytest.mark.parametrize("name", ["iMac", "MacBook Pro", "Server"])
    def test_vier_von_sechs(self, jsa, name):  # AC-1
        m = {"eigener": "iMac", "rechner": {name: gemessen(6, 4, 6)}}
        [z] = jsa(ZEILEN, m=m, s=[])
        assert (z["belegt"], z["plaetze"], z["arbeiten"], z["ruht"], z["zustand"]) == (4, 6, 4, 2, "frei")
        [k] = jsa("return [a.marke(a.zeilen(d.m, d.s, jetzt, {})[0], 1000)];", m=m, s=[])
        assert k["text"] == f"{name} 4/6 frei"

    def test_voll_mit_ruhenden(self, jsa):  # AC-5
        m = {"eigener": "iMac", "rechner": {"MacBook Pro": gemessen(6, 6, 8)}}
        [z] = jsa(ZEILEN, m=m, s=[])
        assert (z["zustand"], z["ruht"], z["hinweis"]) == ("voll", 2, "2 ruhen zusätzlich")

    def test_ruhende_allein_machen_nicht_voll(self, jsa):
        m = {"eigener": "iMac", "rechner": {"Server": gemessen(2, 0, 5)}}
        [z] = jsa(ZEILEN, m=m, s=[])
        assert (z["zustand"], z["ruht"]) == ("frei", 5)

    def test_ausgelastet_unabhaengig_von_zaehlung(self, jsa):  # AC-6
        m = {"eigener": "iMac", "rechner": {"Server": gemessen(6, 1, 1, load=5, kerne=4, sperre=True),
                                            "iMac": gemessen(6, 1, 1, druck="kritisch", sperre=True)}}
        z = {x["name"]: x for x in jsa(ZEILEN, m=m, s=[])}
        assert (z["Server"]["zustand"], z["Server"]["hinweis"]) == ("ausgelastet", "Prozessor über Grenze")
        assert (z["iMac"]["zustand"], z["iMac"]["hinweis"]) == ("ausgelastet", "Speicher kritisch")

    def test_fenster_rueckfall_still_running_ruht(self, jsa):  # AC-4
        def sit(adr, status, msg=None):
            x = sitzung(adr, status=status, report={"app": "claude-code", "msg": msg} if msg else None)
            return {**x, "rechner": "Alpha"}
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(3)}}
        s = [sit("t1", "working"), sit("t2", "working", "1 shell still running"), sit("t3", "working", "1 local agent still running"),
             sit("t4", "blocked"), sit("t5", "idle")]
        [z] = jsa(ZEILEN, m=m, s=s)
        assert (z["arbeiten"], z["wartet"], z["ruht"], z["belegt"], z["zustand"]) == (1, 1, 3, 1, "frei")

    def test_fenster_rueckfall_voll_nur_durch_arbeitende(self, jsa):
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(2)}}
        s = [{**sitzung(f"t{i}", status="working"), "rechner": "Alpha"} for i in (1, 2)] + [{**sitzung("t3", status="idle"), "rechner": "Alpha"}]
        [z] = jsa(ZEILEN, m=m, s=s)
        assert (z["zustand"], z["hinweis"]) == ("voll", "1 ruhen zusätzlich")
