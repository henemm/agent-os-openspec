"""#1099: Wichtige Ereignisse wecken die Leitstand-Sitzung genau einmal.

Spec: docs/specs/fast/feat-1099-leitstand-wecken.md (AC-1 bis AC-10).

`core/hooks/dirigent_wecken.py` wird im Prozess aufgerufen (`lauf(jetzt)`), der Ordner des
Dienstes liegt per `OPENSPEC_DIRIGENT_DIR` im tmp. `hc` (Herdr-App) und `herdr` (altes herdr)
sind Attrappen im tmp, die jeden Aufruf vermerken; PATH enthaelt kein echtes `hc`.
Nur erfundene Repos, Nummern, Titel und Terminals.
"""

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

REPO = "repo-alpha"
K1 = "kette:repo-alpha#91>repo-alpha#92"
K2 = "kette:repo-alpha#71>repo-alpha#72"
T0 = 1_800_000_000.0
LEER = "────────\n❯ \n────────\n"
VOLL = "────────\n❯ halber Satz\n────────\n"
# `hc read` liefert Text ohne Farben: Ausgabe, Eingabefeld zwischen zwei Linien, Fusszeile
_LINIE = "─" * 80
APP_LEER = f"● Erledigt.\n\n{_LINIE}\n❯ \n{_LINIE}\n  ? for shortcuts\n"
APP_ENTWURF = f"● Erledigt.\n\n{_LINIE}\n❯ halber Satz vom PO\n{_LINIE}\n  ? for shortcuts\n"

FAKE_HC = r'''#!__PY__
import json, os, sys, time
d = __DIR__
args = sys.argv[1:]
if args[:1] == ["get"]:
    st = json.load(open(os.path.join(d, "hc_status.json")))
    if args[1] not in st:
        sys.stderr.write("not_found\n"); sys.exit(1)
    print(json.dumps({"state": "live", "status": {"state": st[args[1]]},
                      "foreground": {"argv": ["claude"]}}))
    sys.exit(0)
if args[:1] == ["read"]:
    p = os.path.join(d, "hc_screen_" + args[-1] + ".txt")
    if not os.path.exists(p):
        sys.stderr.write("not_found\n"); sys.exit(1)
    print(open(p).read(), end="")
    sys.exit(0)
if args[:1] == ["send"]:
    m = os.path.join(d, "dirigent", "geweckt.json")
    merker = open(m).read() if os.path.exists(m) else None
    with open(os.path.join(d, "hc_send.jsonl"), "a") as f:
        f.write(json.dumps({"argv": args, "merker": merker}) + "\n")
    if os.path.exists(os.path.join(d, "hc_sleep")):
        time.sleep(3)
    code = os.path.join(d, "hc_exit")
    sys.exit(int(open(code).read()) if os.path.exists(code) else 0)
sys.exit(2)
'''

FAKE_HERDR = r'''#!__PY__
import json, os, sys
d = __DIR__
args = sys.argv[1:]
if args[:2] == ["agent", "list"]:
    print(json.dumps({"result": {"agents": json.load(open(os.path.join(d, "agents.json")))}}))
    sys.exit(0)
if args[:2] == ["pane", "read"]:
    p = os.path.join(d, "screen_" + args[2] + ".txt")
    print(open(p).read() if os.path.exists(p) else "", end="")
    sys.exit(0)
if args[:2] == ["agent", "prompt"]:
    with open(os.path.join(d, "herdr_prompt.jsonl"), "a") as f:
        f.write(json.dumps(args[2:]) + "\n")
    sys.exit(0)
sys.exit(2)
'''


def zeile(n, zustand, seit=T0, titel=None, kennung=None):
    return {"kennung": kennung or f"A{n}", "repo": REPO, "n": n,
            "titel": titel or f"Testaufgabe {n}", "zustand": zustand,
            "phase": "phase6_implement", "modell": None, "rechner": "Testrechner",
            "pane": None, "seit": seit, "wartet_auf": [], "grund": ""}


def vorhaben(schluessel, zeilen, titel=None):
    return {"schluessel": schluessel, "art": "kette", "titel": titel or f"Vorhaben {schluessel}",
            "bereich": None, "zeitpunkt": T0, "ausfall": False, "zeilen": zeilen}


def auftrag(schluessel, **adresse):
    nrs = [int(x.split("#")[1]) for x in schluessel.split(":")[1].split(">")]
    return dict({"schluessel": schluessel, "art": "kette", "repo": REPO,
                 "glieder": [{"repo": REPO, "n": n} for n in nrs]}, **adresse)


class Welt:
    def __init__(self, tmp: Path, mp):
        self.tmp, self.mp = tmp, mp
        self.ordner = tmp / "dirigent"
        self.ordner.mkdir()
        self.bin = tmp / "bin"
        self.bin.mkdir()
        for name, text in (("hc", FAKE_HC), ("herdr", FAKE_HERDR)):
            p = self.bin / name
            p.write_text(text.replace("__PY__", sys.executable).replace("__DIR__", repr(str(tmp))))
            p.chmod(0o755)
        mp.setenv("OPENSPEC_DIRIGENT_DIR", str(self.ordner))
        mp.setenv("PATH", f"{self.bin}:/usr/bin:/bin")
        for var in ("HERDR_WORKSPACE_ID", "HC_TERMINAL_ID", "HC_TERMINAL_SOCKET", "HERDR_ENV"):
            mp.delenv(var, raising=False)
        self.hc_status({})
        self.agents([])
        import dirigent_wecken
        self.dw = importlib.reload(dirigent_wecken)

    def auftraege(self, liste):
        (self.ordner / "auftraege.json").write_text(json.dumps(liste))

    def bild(self, liste, ereignisse=None, zeit=T0):
        (self.ordner / "lagebild.json").write_text(json.dumps(
            {"version": 1, "zeitpunkt": zeit, "rechner": [], "ereignisse": ereignisse or [],
             "vorhaben": liste}))

    def hc_status(self, st, screen=APP_LEER):
        (self.tmp / "hc_status.json").write_text(json.dumps(st))
        for ident in st:
            self.hc_screen(ident, screen)

    def hc_screen(self, ident, text):
        p = self.tmp / f"hc_screen_{ident}.txt"
        if text is None:
            p.unlink(missing_ok=True)
        else:
            p.write_text(text)

    def agents(self, liste):
        (self.tmp / "agents.json").write_text(json.dumps(liste))

    def screen(self, pane, text):
        (self.tmp / f"screen_{pane}.txt").write_text(text)

    def lauf(self, jetzt):
        self.dw.lauf(jetzt)

    def sends(self):
        p = self.tmp / "hc_send.jsonl"
        return [json.loads(z) for z in p.read_text().splitlines()] if p.exists() else []

    def prompts(self):
        p = self.tmp / "herdr_prompt.jsonl"
        return [json.loads(z) for z in p.read_text().splitlines()] if p.exists() else []

    def log(self):
        p = self.ordner / "dirigent.log"
        zeilen = [json.loads(z) for z in p.read_text().splitlines()] if p.exists() else []
        return [z for z in zeilen if str((z.get("aktion") or {}).get("art", "")).startswith(
            "wecken")]


@pytest.fixture
def welt(tmp_path, monkeypatch):
    return Welt(tmp_path, monkeypatch)


def _start(welt, zeilen, schluessel=K1, terminal="t7", status="idle"):
    """Erster Lauf (Merker entsteht), Sitzung ruht."""
    welt.auftraege([auftrag(schluessel, terminal=terminal)])
    welt.hc_status({terminal: status})
    welt.bild([vorhaben(schluessel, zeilen)])
    welt.lauf(T0)


# --- AC-1 ---------------------------------------------------------------------------

def test_ac1_wartet_auf_po_weckt_genau_einmal(welt):
    _start(welt, [zeile(91, "arbeitet"), zeile(92, "wartet")])
    assert welt.sends() == []
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60), zeile(92, "wartet")])])
    for i in range(1, 6):
        welt.lauf(T0 + 60 * i)
    sends = welt.sends()
    assert len(sends) == 1
    argv = sends[0]["argv"]
    assert argv[:4] == ["send", "--if", "idle", "t7"] and "--force" not in argv
    text = argv[-1]
    assert text.startswith("Dirigent:") and "#91" in text and "Testaufgabe 91" in text
    assert "PO" in text


@pytest.mark.parametrize("zustand", ["haengt_fest", "fertig"])
def test_ac1_stoerung_und_fertig_wecken_sitzung_done(welt, zustand):
    _start(welt, [zeile(91, "arbeitet")], status="done")
    welt.bild([vorhaben(K1, [zeile(91, zustand, T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    sends = welt.sends()
    assert len(sends) == 1
    assert sends[0]["argv"][:2] == ["send", "t7"] and "--if" not in sends[0]["argv"]
    assert "#91" in sends[0]["argv"][-1]


def test_ac1_stoerung_kehrt_binnen_30_min_wieder_ist_dieselbe(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.bild([vorhaben(K1, [zeile(91, "haengt_fest", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", T0 + 120)])])
    welt.lauf(T0 + 120)
    welt.bild([vorhaben(K1, [zeile(91, "haengt_fest", T0 + 600)])])
    welt.lauf(T0 + 600)
    assert len(welt.sends()) == 1
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", T0 + 700)])])
    welt.lauf(T0 + 700)
    welt.bild([vorhaben(K1, [zeile(91, "haengt_fest", T0 + 700 + 3600)])])
    welt.lauf(T0 + 700 + 3600)
    assert len(welt.sends()) == 2


# --- AC-2 ---------------------------------------------------------------------------

def test_ac2_eine_nachricht_hoechstens_600_zeichen(welt):
    lang = "Sehr langer erfundener Titel einer Testaufgabe mit vielen Worten {}"
    _start(welt, [zeile(n, "arbeitet", titel=lang.format(n)) for n in range(101, 113)])
    welt.bild([vorhaben(K1, [zeile(n, "wartet_auf_po", T0 + 60, titel=lang.format(n))
                             for n in range(101, 113)])])
    welt.lauf(T0 + 60)
    sends = welt.sends()
    assert len(sends) == 1
    text = sends[0]["argv"][-1]
    assert len(text) <= 600 and text.startswith("Dirigent:")
    assert "#101" in text and "weitere" in text


def test_ac2_titel_ohne_steuerzeichen(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60,
                                   titel="Zeile eins\nZeile\x1b[31m zwei\t")])])
    welt.lauf(T0 + 60)
    text = welt.sends()[0]["argv"][-1]
    assert "\n" not in text and "\x1b" not in text and "\t" not in text
    assert "Zeile eins" in text


# --- AC-3 ---------------------------------------------------------------------------

def test_ac3_zwischenstaende_wecken_nicht(welt):
    _start(welt, [zeile(91, "als_naechstes"), zeile(92, "wartet")])
    folge = [("arbeitet", "wartet"), ("steht", "wartet"), ("ausgeliefert", "arbeitet"),
             ("ausgeliefert", "steht")]
    for i, (a, b) in enumerate(folge, start=1):
        welt.bild([vorhaben(K1, [zeile(91, a, T0 + 60 * i), zeile(92, b, T0 + 60 * i)])])
        welt.lauf(T0 + 60 * i)
    assert welt.sends() == []


def test_ac3_fremde_vorhaben_wecken_diese_sitzung_nicht(welt):
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K2, terminal="t9")])
    welt.hc_status({"t7": "idle", "t9": "idle"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]), vorhaben(K2, [zeile(71, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]),
               vorhaben(K2, [zeile(71, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    sends = welt.sends()
    assert len(sends) == 1 and "t9" in sends[0]["argv"] and "t7" not in sends[0]["argv"]


def test_ac3_vorhaben_ohne_anmeldung_weckt_niemanden(welt):
    welt.auftraege([auftrag(K1)])
    welt.hc_status({"t7": "idle"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    assert welt.sends() == [] and welt.prompts() == []


# --- AC-4 ---------------------------------------------------------------------------

@pytest.mark.parametrize("status", ["working", "blocked", None])
def test_ac4_arbeitet_wartet_fehlt_dann_nachholen(welt, status):
    _start(welt, [zeile(91, "arbeitet")])
    welt.hc_status({"t7": status} if status else {})
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    assert welt.sends() == []
    welt.hc_status({"t7": "idle"})
    welt.lauf(T0 + 180)
    welt.lauf(T0 + 240)
    assert len(welt.sends()) == 1


def test_ac4_erledigtes_entfaellt(welt):
    _start(welt, [zeile(91, "arbeitet"), zeile(92, "arbeitet")], status="working")
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60),
                             zeile(92, "haengt_fest", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", T0 + 120), zeile(92, "arbeitet", T0 + 120)])])
    welt.lauf(T0 + 120)
    welt.hc_status({"t7": "idle"})
    welt.lauf(T0 + 180)
    assert welt.sends() == []


def test_ac4_fertig_bleibt_hoechstens_24_stunden(welt):
    _start(welt, [zeile(91, "arbeitet")], status="working")
    welt.bild([vorhaben(K1, [zeile(91, "fertig", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.hc_status({"t7": "idle"})
    welt.lauf(T0 + 60 + 25 * 3600)
    assert welt.sends() == []


def _herdr(welt, mp, agents, screens):
    mp.setenv("HERDR_BIN_PATH", str(welt.bin / "herdr"))
    welt.agents(agents)
    for pane, text in screens.items():
        welt.screen(pane, text)
    welt.auftraege([auftrag(K1, bereich="w-leit")])
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])


def _agent(pane, status="idle", ws="w-leit", sitzung=None):
    return {"agent": "claude", "agent_status": status, "pane_id": pane, "workspace_id": ws,
            "agent_session": {"value": sitzung or f"sess-{pane}"}}


def test_ac4_altes_herdr_text_in_eingabezeile_dann_leer(welt, monkeypatch):
    _herdr(welt, monkeypatch, [_agent("p1"), _agent("p9", ws="w-fremd")], {"p1": VOLL})
    welt.lauf(T0 + 60)
    assert welt.prompts() == []
    welt.screen("p1", LEER)
    welt.lauf(T0 + 120)
    welt.lauf(T0 + 180)
    prompts = welt.prompts()
    assert len(prompts) == 1 and prompts[0][0] == "p1" and "#91" in prompts[0][1]


def test_ac4_altes_herdr_mehrere_sitzungen(welt, monkeypatch):
    _herdr(welt, monkeypatch, [_agent("p1"), _agent("p2")], {"p1": LEER, "p2": LEER})
    welt.lauf(T0 + 60)
    assert welt.prompts() == []  # keine hat einen Lesestand: nicht eindeutig
    gelesen = welt.ordner / "gelesen"
    gelesen.mkdir()
    for sitzung, zeit in (("sess-p1", T0 - 50), ("sess-p2", T0 - 10)):
        (gelesen / f"{sitzung}.json").write_text(json.dumps(
            {"zeit": zeit, "zeilen": {}, "vorhaben": {K1: "x"}, "seit": {}}))
    welt.lauf(T0 + 120)
    prompts = welt.prompts()
    assert len(prompts) == 1 and prompts[0][0] == "p2"


def test_ac4_altes_herdr_sitzung_arbeitet(welt, monkeypatch):
    _herdr(welt, monkeypatch, [_agent("p1", status="working")], {"p1": LEER})
    welt.lauf(T0 + 60)
    assert welt.prompts() == []


# --- AC-5 ---------------------------------------------------------------------------

def test_ac5_vom_hook_gezeigt_weckt_nicht(welt):
    import time
    t = time.time()
    welt.auftraege([auftrag(K1, terminal="t7")])
    welt.hc_status({"t7": "working"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", t - 300)])], zeit=t - 60)
    welt.lauf(t - 60)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", t - 30)])], zeit=t - 30)
    welt.lauf(t - 30)
    assert "Testaufgabe 91" in _hook("t7", "sess-x")
    welt.hc_status({"t7": "idle"})
    welt.lauf(t)
    assert welt.sends() == []


# --- AC-6 ---------------------------------------------------------------------------

def test_ac6_erster_lauf_alles_bekannt(welt):
    _start(welt, [zeile(91, "wartet_auf_po"), zeile(92, "haengt_fest"), zeile(93, "fertig")])
    welt.lauf(T0 + 60)
    assert welt.sends() == []


def test_ac6_neu_angemeldetes_vorhaben_bekannt(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K2, terminal="t7")])
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]),
               vorhaben(K2, [zeile(71, "wartet_auf_po"), zeile(72, "fertig")])])
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    assert welt.sends() == []


# --- AC-7 ---------------------------------------------------------------------------

def test_ac7_merker_vor_dem_senden_und_ablehnung_genau_einmal_nachgeholt(welt):
    _start(welt, [zeile(91, "arbeitet")])
    (welt.tmp / "hc_exit").write_text("1")
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    merker = json.loads(welt.sends()[0]["merker"])
    assert merker["offen"] == {}  # schon vor dem Senden als gesendet vermerkt
    (welt.tmp / "hc_exit").unlink()
    welt.lauf(T0 + 120)
    welt.lauf(T0 + 180)
    assert len(welt.sends()) == 2


def test_ac7_unklares_ende_nicht_wiederholt(welt, monkeypatch):
    _start(welt, [zeile(91, "arbeitet")])
    monkeypatch.setattr(welt.dw, "SENDEN_TIMEOUT_S", 0.5)
    (welt.tmp / "hc_sleep").write_text("1")
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    (welt.tmp / "hc_sleep").unlink()
    welt.lauf(T0 + 120)
    assert len(welt.sends()) == 1
    assert any("unklar" in z["ergebnis"] for z in welt.log())


# --- AC-8 ---------------------------------------------------------------------------

def test_ac8_anmeldung_speichert_terminal_oder_bereich(welt, monkeypatch):
    import dirigent_dienst as dd
    monkeypatch.setenv("HC_TERMINAL_ID", "t7")
    eintrag = dd.auftrag_add(REPO, ["#91", "#92"])
    assert eintrag.get("terminal") == "t7" and "bereich" not in eintrag
    monkeypatch.delenv("HC_TERMINAL_ID")
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "w-leit")
    eintrag = dd.auftrag_add(REPO, ["#91", "#92"])
    assert eintrag.get("bereich") == "w-leit" and "terminal" not in eintrag
    monkeypatch.delenv("HERDR_WORKSPACE_ID")
    monkeypatch.setenv("HC_TERMINAL_ID", "t8")
    eintrag = dd.auftrag_add(REPO, ["#91", "#92"])
    assert eintrag.get("terminal") == "t8" and "bereich" not in eintrag
    assert dd.auftrag_list()[0].get("terminal") == "t8"


def test_ac8_hook_erkennt_leitstand_am_terminal(welt):
    welt.auftraege([auftrag(K1, terminal="t7")])
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po")])], zeit=__import__("time").time())
    env = {k: v for k, v in os.environ.items()
           if k not in ("HERDR_WORKSPACE_ID", "HERDR_ENV", "HC_TERMINAL_ID")}
    env["HC_TERMINAL_ID"] = "t7"
    res = subprocess.run([sys.executable, str(HOOKS_DIR / "dirigent_sitzung.py")],
                         input=json.dumps({"session_id": "sess-app"}), env=env,
                         capture_output=True, text=True, timeout=30)
    assert res.returncode == 0 and "Testaufgabe 91" in res.stdout
    env["HC_TERMINAL_ID"] = "t9"
    res = subprocess.run([sys.executable, str(HOOKS_DIR / "dirigent_sitzung.py")],
                         input=json.dumps({"session_id": "sess-andere"}), env=env,
                         capture_output=True, text=True, timeout=30)
    assert res.stdout.strip() == ""


# --- AC-9 ---------------------------------------------------------------------------

@pytest.mark.parametrize("nachweis", ["ereignis", "log"])
def test_ac9_vorhaben_fertig_nach_abmeldung(welt, nachweis):
    _start(welt, [zeile(91, "arbeitet"), zeile(92, "arbeitet")])
    welt.auftraege([])
    ereignisse = []
    if nachweis == "ereignis":
        ereignisse = [{"zeitpunkt": T0 + 60, "art": "vorhaben_fertig", "kennung": None,
                       "aufgabe": None, "vorhaben": K1, "von": None, "zu": "fertig"}]
    else:
        (welt.ordner / "dirigent.log").write_text(json.dumps(
            {"zeit": T0 + 60, "auftrag": K1, "aktion": {"art": "abmelden"},
             "ergebnis": "ok"}) + "\n")
    welt.bild([], ereignisse=ereignisse)
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    sends = welt.sends()
    assert len(sends) == 1 and "t7" in sends[0]["argv"]
    assert "fertig" in sends[0]["argv"][-1] and f"Vorhaben {K1}" in sends[0]["argv"][-1]


def test_ac9_abgemeldet_ohne_nachweis_weckt_nicht(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.auftraege([])
    welt.bild([])
    welt.lauf(T0 + 60)
    assert welt.sends() == []


# --- AC-10 --------------------------------------------------------------------------

def test_ac10_hc_fehlt_kein_abbruch_und_protokoll(welt, monkeypatch):
    _start(welt, [zeile(91, "arbeitet")])
    (welt.bin / "hc").unlink()
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    log = welt.log()
    assert log and "hc fehlt" in log[-1]["ergebnis"]


def test_ac10_ablehnung_wird_protokolliert(welt):
    _start(welt, [zeile(91, "arbeitet")])
    (welt.tmp / "hc_exit").write_text("3")
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    assert any(z["ergebnis"].startswith("abgelehnt") for z in welt.log())


@pytest.mark.parametrize("inhalt", ["{kaputt", "[]", '{"bekannt": 3}'])
def test_ac10_merker_unlesbar_keine_altereignisse(welt, inhalt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    (welt.ordner / "geweckt.json").write_text(inhalt)
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    assert welt.sends() == []
    assert any("unlesbar" in z["ergebnis"] for z in welt.log())


def test_ac10_dienst_ruft_wecken_nach_lagebild_und_bricht_nicht_ab(welt, monkeypatch):
    import dirigent_dienst as dd
    import dirigent_fenster
    import dirigent_registrierung
    reihe = []
    monkeypatch.setattr(dd, "_rechner_pruefen", lambda jetzt: True)
    monkeypatch.setattr(dd, "_leisten_schliessen", lambda z, j: None)
    monkeypatch.setattr(dd, "_limit_lauf", lambda *a, **k: True)
    monkeypatch.setattr(dirigent_registrierung, "lauf", lambda z, j: True)
    monkeypatch.setattr(dirigent_fenster, "lauf", lambda j, a: True)
    monkeypatch.setattr(dd, "_lagebild_schreiben", lambda *a: reihe.append("lagebild"))

    def kaputt(jetzt):
        reihe.append("wecken")
        raise RuntimeError("Testfehler")
    monkeypatch.setattr(welt.dw, "_lauf", kaputt)
    assert dd.run(T0) == 0
    assert reihe == ["lagebild", "wecken"]
    assert any("fehler" in z["ergebnis"] for z in welt.log())


# --- Runde 2 (Gegenpruefung) --------------------------------------------------------

def _hook(terminal, sitzung):
    """Echter #1097-Hook als Prozess in der Herdr-App (Terminal `terminal`)."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("HERDR_WORKSPACE_ID", "HERDR_ENV", "HC_TERMINAL_ID")}
    env["HC_TERMINAL_ID"] = terminal
    res = subprocess.run([sys.executable, str(HOOKS_DIR / "dirigent_sitzung.py")],
                         input=json.dumps({"session_id": sitzung}), env=env,
                         capture_output=True, text=True, timeout=30)
    assert res.returncode == 0
    return res.stdout


def test_f001_hc_entwurf_in_eingabezeile_nicht_senden(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.hc_screen("t7", APP_ENTWURF)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    assert welt.sends() == []
    assert "Eingabezeile" in welt.log()[-1]["ergebnis"]
    welt.hc_screen("t7", APP_LEER)
    welt.lauf(T0 + 120)
    welt.lauf(T0 + 180)
    assert len(welt.sends()) == 1


def test_f001_hc_bildschirm_unlesbar_nicht_senden(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.hc_screen("t7", None)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    assert welt.sends() == []


def test_f002_vorhaben_fertig_vom_hook_gezeigt_weckt_nicht(welt):
    import time
    t = time.time()
    welt.auftraege([auftrag(K1, terminal="t7")])
    welt.hc_status({"t7": "working"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", t - 300)])], zeit=t - 60)
    welt.lauf(t - 60)
    _hook("t7", "sess-app")
    nachweis = time.time()
    welt.auftraege([])
    (welt.ordner / "dirigent.log").write_text(json.dumps(
        {"zeit": nachweis, "auftrag": K1, "aktion": {"art": "abmelden"},
         "ergebnis": "ok"}) + "\n")
    welt.bild([], zeit=nachweis)
    welt.lauf(nachweis)
    assert "Vorhaben fertig" in _hook("t7", "sess-app")
    welt.hc_status({"t7": "idle"})
    welt.lauf(nachweis + 60)
    assert welt.sends() == []


def test_f003_offenes_ereignis_folgt_der_neuen_anmeldung(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.hc_status({})
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.auftraege([auftrag(K1, terminal="t8")])
    welt.hc_status({"t8": "idle"})
    for i in range(2, 6):
        welt.lauf(T0 + 60 * i)
    sends = welt.sends()
    assert len(sends) == 1 and "t8" in sends[0]["argv"]


K3 = "kette:repo-alpha#91>repo-alpha#93"
K4 = "kette:repo-alpha#94>repo-alpha#91"


def test_f004_aufgabe_in_zwei_vorhaben_weckt_beide_adressen(welt):
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K3, terminal="t9")])
    welt.hc_status({"t7": "idle", "t9": "idle"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]), vorhaben(K3, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)]),
               vorhaben(K3, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    welt.lauf(T0 + 120)
    ziele = sorted(s["argv"][-2] for s in welt.sends())
    assert ziele == ["t7", "t9"]


@pytest.mark.parametrize("erstes", ["ohne_adresse", "frisch"])
def test_f004_erstes_vorhaben_verdeckt_andere_nicht(welt, erstes):
    welt.auftraege([auftrag(K3, terminal="t9")])
    welt.hc_status({"t9": "idle"})
    welt.bild([vorhaben(K3, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.auftraege([auftrag(K4, **({} if erstes == "ohne_adresse" else {"terminal": "t7"})),
                    auftrag(K3, terminal="t9")])
    welt.bild([vorhaben(K4, [zeile(91, "wartet_auf_po", T0 + 60)]),
               vorhaben(K3, [zeile(91, "wartet_auf_po", T0 + 60)])])
    welt.lauf(T0 + 60)
    ziele = [s["argv"][-2] for s in welt.sends()]
    assert ziele == ["t9"]


def test_f004_gleiche_aufgabe_nie_doppelt(welt):
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K3, terminal="t7")])
    welt.hc_status({"t7": "idle"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]), vorhaben(K3, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)]),
               vorhaben(K3, [zeile(91, "arbeitet")])])
    welt.lauf(T0 + 60)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)]),
               vorhaben(K3, [zeile(91, "wartet_auf_po", T0 + 120)])])
    welt.lauf(T0 + 120)
    welt.lauf(T0 + 180)
    sends = welt.sends()
    assert len(sends) == 1 and sends[0]["argv"][-1].count("#91") == 1


def test_f004_gleiche_aufgabe_gleichzeitig_einmal_in_der_nachricht(welt):
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K3, terminal="t7")])
    welt.hc_status({"t7": "idle"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]), vorhaben(K3, [zeile(91, "arbeitet")])])
    welt.lauf(T0)
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 60)]),
               vorhaben(K3, [zeile(91, "wartet_auf_po", T0 + 61)])])
    welt.lauf(T0 + 61)
    sends = welt.sends()
    assert len(sends) == 1 and sends[0]["argv"][-1].count("#91") == 1


def test_f005_erster_abruf_gescheitert_bleibt_frisch(welt):
    _start(welt, [zeile(91, "arbeitet")])
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K2, terminal="t7")])
    leer = dict(vorhaben(K2, []), ausfall=True, zeitpunkt=None)
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]), leer])
    welt.lauf(T0 + 60)
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet")]),
               vorhaben(K2, [zeile(71, "wartet_auf_po"), zeile(72, "fertig")])])
    welt.lauf(T0 + 120)
    welt.lauf(T0 + 180)
    assert welt.sends() == []


def test_f006_abgeschnittene_zeilen_gelten_nicht_als_gezeigt(welt):
    import time
    t = time.time()
    nrs = range(101, 141)
    welt.auftraege([auftrag(K1, terminal="t7")])
    welt.hc_status({"t7": "working"})
    welt.bild([vorhaben(K1, [zeile(n, "arbeitet", t - 300) for n in nrs])], zeit=t - 60)
    welt.lauf(t - 60)
    _hook("t7", "sess-app")
    welt.bild([vorhaben(K1, [zeile(n, "wartet_auf_po", t - 30) for n in nrs])], zeit=t - 30)
    welt.lauf(t - 30)
    gezeigt = _hook("t7", "sess-app")
    assert "weitere" in gezeigt
    welt.hc_status({"t7": "idle"})
    welt.lauf(t)
    sends = welt.sends()
    assert len(sends) == 1
    nicht_gezeigt = [n for n in nrs if f"#{n}" not in gezeigt and f" {n} " not in gezeigt
                     and f"Testaufgabe {n}" not in gezeigt]
    assert nicht_gezeigt and f"#{nicht_gezeigt[0]}" in sends[0]["argv"][-1]


def test_f006_lesestand_anderer_adresse_zaehlt_nicht(welt):
    import time
    t = time.time()
    welt.auftraege([auftrag(K1, terminal="t7"), auftrag(K3, terminal="t9")])
    welt.hc_status({"t7": "working", "t9": "working"})
    welt.bild([vorhaben(K1, [zeile(91, "arbeitet", t - 300)]),
               vorhaben(K3, [zeile(91, "arbeitet", t - 300)])], zeit=t - 60)
    welt.lauf(t - 60)
    _hook("t9", "sess-neun")
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", t - 30)]),
               vorhaben(K3, [zeile(91, "wartet_auf_po", t - 30)])], zeit=t - 30)
    welt.lauf(t - 30)
    assert "Testaufgabe 91" in _hook("t9", "sess-neun")
    welt.hc_status({"t7": "idle", "t9": "idle"})
    welt.lauf(t)
    assert [s["argv"][-2] for s in welt.sends()] == ["t7"]


@pytest.mark.parametrize("offen", [{"x": 3}, {"x": {"zustand": "wartet_auf_po"}}, []])
def test_f008_kaputter_merkerinhalt_wie_unlesbar(welt, offen):
    _start(welt, [zeile(91, "arbeitet")])
    m = json.loads((welt.ordner / "geweckt.json").read_text())
    m["offen"] = offen
    (welt.ordner / "geweckt.json").write_text(json.dumps(m))
    welt.lauf(T0 + 60)
    assert any("unlesbar" in z["ergebnis"] for z in welt.log())
    welt.bild([vorhaben(K1, [zeile(91, "wartet_auf_po", T0 + 120)])])
    welt.lauf(T0 + 120)
    assert len(welt.sends()) == 1
