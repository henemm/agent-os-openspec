"""#1370: Zusatzrechner nur für die Anzeige. `dirigent_auslastung.py` holt Rechner aus `hc machine ls --json`, die nicht in der
Rechnerliste des Dirigenten stehen, misst sie per `hc exec --on <Name> --timeout 20 -- sh -c '<Messskript>; echo @@@; cat
~/.openspec/dirigent/rechner.json'` und nimmt die Plätze aus deren eigenem Eintrag. `dirigent_rechner.laden()` und
`dirigent_messung.messen()` bleiben unverändert. `hc` ist hier ein untergeschobenes Skript; Namen erfunden."""
import json
import os
import stat
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "core/hooks"
sys.path.insert(0, str(HOOKS))

CFG = {"iMac": {"plaetze": 4, "zugang": "lokal"}, "Server": {"plaetze": 4, "ssh": "rennwienix"},
       "MacBook Pro": {"plaetze": 2, "ssh": "mbp"}}
MESS = {"iMac": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 8},
        "Server": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 4},
        "MacBook Pro": {"erreichbar": False, "druck": None, "load": None, "kerne": None}}
LINUX = "system=linux\nMemTotal: 1000 kB\nMemAvailable: 500 kB\nloadavg=2.00 1.50 1.00 1/100 123\nkerne=8\n"
HEISS = LINUX.replace("loadavg=2.00", "loadavg=9.00")

# Der falsche hc: schreibt jeden Aufruf in eine Datei und antwortet aus HC_ANTWORT (JSON): machines, je Rechner
# {"aus": <Ausgabe>, "exit": <Code>, "schlaf": <s>}.
HC = """#!{py}
import json, os, sys, time
a = sys.argv[1:]
with open(os.environ["HC_LOG"], "a") as f:
    f.write(json.dumps(a) + "\\n")
d = json.loads(os.environ.get("HC_ANTWORT", "{{}}"))
if a[:2] == ["machine", "ls"]:
    print(json.dumps({{"machines": d.get("machines", [])}}))
    sys.exit(0)
if a[:1] == ["exec"] and "--on" in a:
    r = d.get("rechner", {{}}).get(a[a.index("--on") + 1], {{"exit": 1}})
    time.sleep(r.get("schlaf", 0))
    sys.stdout.write(r.get("aus", ""))
    sys.exit(r.get("exit", 0))
sys.exit(2)
"""


def rechner_json(eintraege):
    return json.dumps(eintraege)


def antwort(mess, datei):
    """Ausgabe von `sh -c '<Messskript>; echo @@@; cat …/rechner.json'`; datei=None: Datei fehlt (cat schreibt nichts)."""
    return mess + "@@@\n" + ("" if datei is None else datei + "\n")


@pytest.fixture
def hc(tmp_path, monkeypatch):
    """Legt `hc` in einen eigenen PATH (ohne den echten), HOME leer; gibt Setzer und Aufrufliste zurück."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    datei = bin_ / "hc"
    datei.write_text(HC.format(py=sys.executable), encoding="utf-8")
    datei.chmod(datei.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "hc.log"
    log.write_text("", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}/usr/bin{os.pathsep}/bin")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("HC_LOG", str(log))
    monkeypatch.delenv("OPENSPEC_KAPAZITAET", raising=False)
    monkeypatch.delenv("HERDR_BIN_PATH", raising=False)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "iMac")

    def setzen(machines, rechner):
        monkeypatch.setenv("HC_ANTWORT", json.dumps({"machines": machines, "rechner": rechner}))

    def aufrufe():
        return [json.loads(z) for z in log.read_text(encoding="utf-8").splitlines() if z.strip()]
    return setzen, aufrufe


@pytest.fixture
def dirigent(monkeypatch):
    """Eigene Liste und Messung des Dirigenten untergeschoben; merkt, womit messen() gerufen wurde."""
    import dirigent_messung
    import dirigent_rechner
    gerufen = []
    monkeypatch.setattr(dirigent_rechner, "laden", lambda pfad=None: json.loads(json.dumps(CFG)))
    monkeypatch.setattr(dirigent_messung, "messen", lambda cfg, lauf=None: (gerufen.append(json.loads(json.dumps(cfg))), MESS)[1])
    return gerufen


def m(name, host=None):
    return {"name": name, "host": host or name}


def bisher():
    """Ausgabe ohne Zusatzrechner; der Schlüssel „Server“ erscheint als „rennwienix“ (#1532)."""
    import dirigent_auslastung as a
    return {"rennwienix" if n == "Server" else n: w for n, w in a.auslastung(CFG, MESS).items()}


# --- AC-7 ------------------------------------------------------------------------------------------------------------------
def test_ac7_zusatzrechner_mit_eigenen_plaetzen_und_last(hc, dirigent):
    import dirigent_auslastung as a
    setzen, aufrufe = hc
    datei = rechner_json({"Server": {"plaetze": 4, "ssh": "rennwienix"}, "wild-server": {"plaetze": 3, "zugang": "lokal"}})
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, datei)}})
    erg = a.main()
    assert erg["eigener"] == "iMac"
    assert erg["rechner"]["wild-server"] == {"plaetze": 3, "prozent": 25, "load": 2.0, "kerne": 8, "druck": "normal",
                                             "erreichbar": True, "sperre": False, "system": "linux"}  # #1599
    for name, werte in bisher().items():
        assert erg["rechner"][name] == werte, name  # bisherige Rechner unverändert
    [aufruf] = [x for x in aufrufe() if x[:1] == ["exec"]]
    assert aufruf[:6] == ["exec", "--on", "wild-server", "--timeout", "20", "--"], aufruf
    assert aufruf[6:8] == ["sh", "-c"] and "/proc/meminfo" in aufruf[8] and "@@@" in aufruf[8]
    assert "~/.openspec/dirigent/rechner.json" in aufruf[8]


def test_ac7_heisst_nach_hc_nie_server(hc, dirigent):
    import dirigent_auslastung as a
    setzen, _ = hc
    datei = rechner_json({"Server": {"plaetze": 2, "zugang": "lokal"}})  # wild-server nennt sich selbst „Server“
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, datei)}})
    erg = a.main()["rechner"]
    assert erg["wild-server"]["plaetze"] == 2
    assert erg["rennwienix"] == bisher()["rennwienix"] and "Server" not in erg  # der Server des Dirigenten bleibt


@pytest.mark.parametrize("eintraege, plaetze", [
    ({"wild-server": {"plaetze": 3, "zugang": "lokal"}, "iMac": {"plaetze": 4, "ssh": "imac"}}, 3),  # zugang lokal
    ({"iMac": {"plaetze": 4, "ssh": "imac"}, "wild": {"plaetze": 5}}, 5),  # einziger ohne ssh und zugang
    ({"Irgendwas": {"plaetze": 6, "ssh": "x"}, "Ohne": {"plaetze": 0, "ssh": "y"}}, 6),  # einziger mit Plätzen
])
def test_ac7_plaetze_aus_dem_eigenen_eintrag(hc, dirigent, eintraege, plaetze):
    import dirigent_auslastung as a
    setzen, _ = hc
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, rechner_json(eintraege))}})
    assert a.main()["rechner"]["wild-server"]["plaetze"] == plaetze


@pytest.mark.parametrize("datei", [
    None,  # keine rechner.json
    "{kaputt",  # nicht lesbar
    rechner_json({"wild-server": {"plaetze": 0, "zugang": "lokal"}}),  # ohne Plätze
    rechner_json({"A": {"plaetze": 2, "ssh": "a"}, "B": {"plaetze": 3, "ssh": "b"}}),  # kein eigener Eintrag erkennbar
])
def test_ac7_ohne_datei_oder_plaetze_entfaellt(hc, dirigent, datei):
    import dirigent_auslastung as a
    setzen, _ = hc
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, datei)}})
    erg = a.main()
    assert erg["rechner"] == bisher()


def test_ac7_bekannte_nicht_doppelt(hc, dirigent):
    import dirigent_auslastung as a
    setzen, _ = hc
    datei = rechner_json({"x": {"plaetze": 9, "zugang": "lokal"}})
    setzen([m("iMac"), m("rennwienix"), m("mbp", host="macbook"), m("wild-server")],
           {n: {"aus": antwort(LINUX, datei)} for n in ("iMac", "rennwienix", "mbp", "wild-server")})
    erg = a.main()["rechner"]
    assert set(erg) == {"iMac", "rennwienix", "MacBook Pro", "wild-server"}
    for name, werte in bisher().items():
        assert erg[name] == werte, name


# --- #1532: ein Name je Rechner --------------------------------------------------------------------------------------------
def liste(monkeypatch, cfg):
    import dirigent_rechner
    monkeypatch.setattr(dirigent_rechner, "laden", lambda pfad=None: json.loads(json.dumps(cfg)))


def test_1532_server_ohne_ssh_nicht_doppelt(hc, dirigent, monkeypatch):
    import dirigent_auslastung as a
    liste(monkeypatch, {**CFG, "Server": {"plaetze": 4}})  # wie auf dem Mac: ohne `ssh`, gemessen über SERVER_ALIAS
    setzen, aufrufe = hc
    datei = rechner_json({"x": {"plaetze": 9, "zugang": "lokal"}})
    setzen([m("rennwienix"), m("debian-ha")], {n: {"aus": antwort(LINUX, datei)} for n in ("rennwienix", "debian-ha")})
    erg = a.main()["rechner"]
    assert sorted(erg) == ["MacBook Pro", "debian-ha", "iMac", "rennwienix"]
    assert erg["rennwienix"] == bisher()["rennwienix"]  # Werte aus der Messung des Dirigenten, nicht die aus hc
    assert [x[2] for x in aufrufe() if x[:1] == ["exec"]] == ["debian-ha"]  # nicht ein zweites Mal gemessen
    assert "Server" in dirigent[0]  # der Dirigent misst weiter unter seinem Schlüssel


def test_1532_hc_name_gilt_als_bekannt(hc, dirigent, monkeypatch):
    import dirigent_auslastung as a
    liste(monkeypatch, {**CFG, "MacBook Pro": {"plaetze": 2, "ssh": "mbp", "hc": "Book-Unterwegs"}})
    setzen, _ = hc
    datei = rechner_json({"x": {"plaetze": 9, "zugang": "lokal"}})
    setzen([m("book-unterwegs")], {"book-unterwegs": {"aus": antwort(LINUX, datei)}})
    assert set(a.main()["rechner"]) == {"iMac", "rennwienix", "MacBook Pro"}


def test_1532_eigener_heisst_rennwienix(hc, dirigent, monkeypatch):
    import dirigent_auslastung as a
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Server")
    setzen, _ = hc
    setzen([], {})
    assert a.main() == {"eigener": "rennwienix", "rechner": bisher()}


# --- AC-8 ------------------------------------------------------------------------------------------------------------------
def test_ac8_dirigent_sieht_ihn_nicht(hc, dirigent):
    import dirigent_auslastung as a
    setzen, _ = hc
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, rechner_json({"w": {"plaetze": 3, "zugang": "lokal"}}))}})
    a.main()
    assert dirigent == [CFG]  # messen() bekam nur die eigene Liste


def test_ac8_laden_und_messen_unveraendert(hc, tmp_path):
    import dirigent_messung
    import dirigent_rechner
    setzen, aufrufe = hc
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(LINUX, rechner_json({"w": {"plaetze": 3, "zugang": "lokal"}}))}})
    pfad = tmp_path / "rechner.json"
    pfad.write_text(json.dumps(CFG), encoding="utf-8")
    assert set(dirigent_rechner.laden(pfad)) == set(CFG)
    gerufen = []
    erg = dirigent_messung.messen(CFG, lauf=lambda argv: (gerufen.append(argv), LINUX)[1])
    assert set(erg) == {"iMac", "Server", "MacBook Pro"} and not any("wild-server" in " ".join(x) for x in gerufen)
    assert not [x for x in aufrufe() if x[:1] == ["exec"]]


def test_ac8_ausgelastet_nur_als_anzeige(hc, dirigent):
    import dirigent_auslastung as a
    import dirigent_rechner
    setzen, _ = hc
    setzen([m("wild-server")], {"wild-server": {"aus": antwort(HEISS, rechner_json({"w": {"plaetze": 3, "zugang": "lokal"}}))}})
    erg = a.main()["rechner"]
    assert erg["wild-server"]["sperre"] is True and erg["wild-server"]["prozent"] == 112
    assert "wild-server" not in dirigent_rechner.sperren(MESS)


# --- AC-9 ------------------------------------------------------------------------------------------------------------------
def test_ac9_ohne_hc_bisherige_ausgabe(hc, dirigent, monkeypatch, tmp_path):
    import dirigent_auslastung as a
    leer = tmp_path / "leer"
    leer.mkdir()
    monkeypatch.setenv("PATH", str(leer))
    assert a.main() == {"eigener": "iMac", "rechner": bisher()}


@pytest.mark.parametrize("antw", [{"exit": 1}, {"exit": 0, "aus": "Unsinn"}, {"exit": 0, "aus": antwort("kaputt", "{}")}])
def test_ac9_zusatzrechner_antwortet_nicht(hc, dirigent, antw):
    import dirigent_auslastung as a
    setzen, _ = hc
    setzen([m("wild-server")], {"wild-server": antw})
    assert a.main() == {"eigener": "iMac", "rechner": bisher()}


def test_ac9_machine_ls_kaputt(hc, dirigent, monkeypatch, tmp_path):
    import dirigent_auslastung as a
    hc_datei = Path(os.environ["PATH"].split(os.pathsep)[0]) / "hc"
    hc_datei.write_text(f"#!{sys.executable}\nprint('kein json')\n", encoding="utf-8")
    assert a.main() == {"eigener": "iMac", "rechner": bisher()}


def test_ac9_hoechstens_20_s_je_zusatzrechner(hc, dirigent, monkeypatch):
    import dirigent_auslastung as a
    assert a.ZUSATZ_TIMEOUT_S == 20
    monkeypatch.setattr(a, "ZUSATZ_TIMEOUT_S", 1)
    setzen, _ = hc
    datei = rechner_json({"w": {"plaetze": 3, "zugang": "lokal"}})
    setzen([m("langsam"), m("wild-server")], {"langsam": {"schlaf": 30, "aus": antwort(LINUX, datei)},
                                              "wild-server": {"aus": antwort(LINUX, datei)}})
    start = time.monotonic()
    erg = a.main()
    assert time.monotonic() - start < 10
    assert "langsam" not in erg["rechner"] and erg["rechner"]["wild-server"]["plaetze"] == 3
    for name, werte in bisher().items():
        assert erg["rechner"][name] == werte, name
