"""#1049: Dirigent liest Rechner, Plaetze und Ortsregel aus einer eigenen Datei.

Spec: docs/specs/fast/dirigent-eigene-rechnerdatei.md (AC-1 bis AC-10, ein Test je AC).

Vertraege, die diese Tests festlegen:
- Eigene Datei: `<Dirigent-Ordner>/rechner.json` (Ordner aus `OPENSPEC_DIRIGENT_DIR`), ein
  Eintrag je Rechner (`plaetze`, `ssh`, `mobil`, `ordner`, `arbeitsordner`, `zugang`,
  neu `ohne_repos`); Reihenfolge der Datei = Reihenfolge der Ortswahl.
- Ort-Label `ort:<rechner>` (klein, Leerzeichen als `-`).
- `dirigent_dienst.eigener_rechner()`: `OPENSPEC_DIRIGENT_RECHNER`, sonst Eintrag mit
  `zugang: lokal`, sonst einziger Eintrag ohne `ssh` und ohne anderen `zugang`, sonst der
  Systemname (`socket.gethostname()`, Teil vor dem ersten Punkt).
- `dirigent_rechner.repo_plaetze(repo, cfg) -> dict`: Plaetze je Rechner fuer das Repo
  (Ortsregel `ohne_repos` und `ordner` angewandt; nicht erlaubt -> 0), Schluessel in
  Datei-Reihenfolge.
- `dirigent_abnahme._rechner(repo, erreichbar)` und `dirigent_stoerung._rechner(aktionen,
  gesperrt)` (None = eigener Rechner) folgen der Datei-Reihenfolge.
- Kaputte eigene Datei: Protokollzeile in `dirigent.log` mit Pfad und Grund (Syntaxfehler:
  Grund enthaelt `JSON`; ungueltige Platzzahl: Grund nennt Rechner und `plaetze`), Exit 1.
- Uebergang: hoechstens ein Hinweis je Tag in `dirigent.log`, der den neuen Pfad nennt.
- Feste Rechnernamen (`iMac`, `MacBook`, `"Server"`) als Werte nur zwischen den Kommentaren
  `# Übergang #1050 Anfang` und `# Übergang #1050 Ende`.

Alles mit leerem Benutzerordner (HOME auf tmp_path), Test-herdr, ohne gh und ohne ssh.
Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL.
"""

import ast
import builtins
import io
import json
import platform
import re
import socket
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import (  # noqa: E402
    FAKE_HERDR, JETZT, _aufrufe, _creates, _protokoll, _umgebung)
from test_dirigent_ortsregel_888 import TABELLE  # noqa: E402
from test_dirigent_rechner_963 import HERDR_ZUSATZ, _offen  # noqa: E402

REPO = "agent-os-openspec"
SYSTEMNAME = "testkiste"
LOKAL = "LOKAL"  # Start ohne --machine


def _maschinen(*namen) -> str:
    return "".join(f"id{i}\t{n}\t{n.lower()}\tdefault\tenabled\n" for i, n in enumerate(namen))


def _schreiben(pfad: Path, inhalt) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt), encoding="utf-8")
    return pfad


def _systemname(monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: SYSTEMNAME + ".local")
    monkeypatch.setattr(platform, "node", lambda: SYSTEMNAME + ".local")
    # Kein Projekteintrag `herdr.plan_pane.machines` (load_config ist zwischengespeichert,
    # ein frueherer Test im Repo-Ordner haette sonst die Plugin-config.yaml geladen).
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "plan_pane_settings",
                        lambda: {"enabled": True, "ratio": 0.75, "machines": []})


def _welt(basis, monkeypatch, datei=None, maschinen="", soll=None, infra=None,
          tabelle=None, repo=REPO):
    """Dienst mit echtem Ist, echter Rechnerwahl und echter Ortsregel; leerer Benutzerordner.
    `datei` = eigene rechner.json (dict oder Text), `infra` = alte henemm-infra-rechner.json,
    `tabelle` = alte sitzung-starten.sh. Rueckgabe (dirigent_dienst, Datenordner, herdr-Log)."""
    import dirigent
    import dirigent_dienst
    import dirigent_rechner
    import lage_uebersicht as lu
    basis.mkdir(parents=True, exist_ok=True)
    echt = (dirigent_dienst.ist_sammeln, dirigent_dienst.eigener_rechner,
            dirigent._tabelle_text)
    dd, ordner, log = _umgebung(basis, monkeypatch, rechner="egal")
    monkeypatch.setattr(dd, "ist_sammeln", echt[0])
    monkeypatch.setattr(dd, "eigener_rechner", echt[1])
    monkeypatch.setattr(dirigent, "_tabelle_text", echt[2])
    skript = basis / "herdr"
    text = FAKE_HERDR.format(python=sys.executable)
    skript.write_text(text.replace("def out(obj):", HERDR_ZUSATZ + "def out(obj):", 1))
    skript.chmod(0o755)
    home = basis / "home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(home)
    monkeypatch.setenv("FAKE_MASCHINEN", maschinen)
    monkeypatch.setenv("FAKE_WEG", "")
    monkeypatch.setenv("OPENSPEC_KAPAZITAET", "0")
    for var in ("OPENSPEC_DIRIGENT_RECHNER", "CLAUDE_PROJECT_DIR"):
        monkeypatch.delenv(var, raising=False)
    _systemname(monkeypatch)
    (ordner / "rechner.json").unlink(missing_ok=True)  # nur die Datei dieses Tests
    repos = basis / "repos"
    monkeypatch.setattr(dd, "repo_ordner", lambda r: str(repos / r))
    monkeypatch.setattr(lu, "_github_info", lambda nummern, cwd: ({}, {}))
    liste = list(soll if soll is not None else [_offen(900), _offen(901)])
    monkeypatch.setattr(dd, "epic_soll", lambda r, epic: [dict(s) for s in liste])
    monkeypatch.setattr(dirigent_rechner, "kapazitaet_holen", lambda *a, **k: None)
    if datei is not None:
        _schreiben(ordner / "rechner.json", datei)
    if infra is not None:
        _schreiben(home / "henemm-infra" / "scripts" / "rechner.json", infra)
    if tabelle is not None:
        _schreiben(home / "henemm-infra" / "scripts" / "sitzung-starten.sh", tabelle)
    dd.auftrag_add(repo, ["#894"])
    return dd, ordner, log


def _starts(log) -> list:
    return [a[1] if a[:1] == ["--machine"] else LOKAL for a in _creates(log)]


def _maschinen_genannt(log) -> set:
    return {a[1] for a in _aufrufe(log) if a[:1] == ["--machine"]}


def _melden(ordner) -> list:
    return [z["aktion"].get("rechner") for z in _protokoll(ordner)
            if z["aktion"].get("art") == "melden_rechner"]


def _log_text(ordner) -> str:
    pfad = ordner / "dirigent.log"
    return pfad.read_text(encoding="utf-8") if pfad.exists() else ""


ZWEI = {"Werkbank": {"plaetze": 1, "zugang": "lokal"},
        "Kiste": {"plaetze": 1, "ssh": "kiste"}}


# --- AC-1: eigene Datei, kein henemm-infra -------------------------------------------

def test_ac1_run_mit_eigener_datei_ohne_infra(tmp_path, monkeypatch):
    dd, ordner, log = _welt(tmp_path, monkeypatch, datei=ZWEI, maschinen=_maschinen("Kiste"))
    assert not (tmp_path / "home" / "henemm-infra").exists()
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(_starts(log)) == sorted([LOKAL, "Kiste"])
    assert _melden(ordner) == []


# --- AC-2: weder Datei noch henemm-infra ---------------------------------------------

def test_ac2_ohne_datei_nur_eigener_rechner(tmp_path, monkeypatch):
    # herdr kennt weitere Rechner, die plugin-config.yaml nennt den iMac: beides zaehlt nicht.
    dd, ordner, log = _welt(tmp_path, monkeypatch, maschinen=_maschinen("iMac", "Kiste"),
                            soll=[_offen(900), _offen(901), _offen(902)])
    assert dd.eigener_rechner() == SYSTEMNAME
    ist = dd.ist_sammeln({"repo": REPO}, [], JETZT)
    assert ist["plaetze"] == {SYSTEMNAME: 1}
    assert set(ist["erreichbar"]) <= {SYSTEMNAME}
    assert not ist.get("ausgeschlossen")
    assert dd.run(jetzt=JETZT) == 0
    assert _starts(log) == [LOKAL]
    assert _maschinen_genannt(log) == set()  # kein anderer Rechner abgefragt
    assert _melden(ordner) == []
    text = _log_text(ordner)
    for name in ("iMac", "MacBook", "Server", "Kiste"):
        assert name not in text


# --- AC-3: ohne_repos und Ort-Label --------------------------------------------------

def test_ac3_ortsregel_und_label(tmp_path, monkeypatch):
    datei = {"Mac Studio": {"plaetze": 1, "zugang": "lokal", "ohne_repos": [REPO]},
             "Kiste": {"plaetze": 1, "ssh": "kiste"},
             "Dritte": {"plaetze": 1, "ssh": "dritte"}}
    soll = [_offen(900), _offen(901, ["ort:mac-studio"]), _offen(902, ["ort:mac-studio"])]
    dd, ordner, log = _welt(tmp_path, monkeypatch, datei=datei, soll=soll,
                            maschinen=_maschinen("Kiste", "Dritte"))
    assert dd.run(jetzt=JETZT) == 0
    creates = _creates(log)
    labels = {c[c.index("--label") + 1]: (c[1] if c[:1] == ["--machine"] else LOKAL)
              for c in creates}
    assert labels == {"#900": "Kiste", "#901": LOKAL}  # 902 wartet, nicht auf Kiste/Dritte

    # Nur Aufgaben ohne Label: der verbotene Rechner bleibt frei, der naechste erlaubte startet.
    dd, ordner, log = _welt(tmp_path / "zwei", monkeypatch, datei=datei,
                            soll=[_offen(910)], maschinen=_maschinen("Kiste", "Dritte"))
    assert dd.run(jetzt=JETZT) == 0
    assert _starts(log) == ["Kiste"]


# --- AC-4: Reihenfolge der Datei ------------------------------------------------------

def test_ac4_reihenfolge_der_datei(tmp_path, monkeypatch):
    # Erst Werkbank, dann der eigene Rechner (Name iMac, frueher feste erste Wahl).
    datei = {"Leer": {"plaetze": 0, "ssh": "leer"},
             "Werkbank": {"plaetze": 1, "ssh": "werkbank"},
             "iMac": {"plaetze": 1, "zugang": "lokal"}}
    dd, ordner, log = _welt(tmp_path, monkeypatch, datei=datei, soll=[_offen(900)],
                            maschinen=_maschinen("Werkbank", "Leer"))
    assert dd.eigener_rechner() == "iMac"
    assert dd.run(jetzt=JETZT) == 0
    assert _starts(log) == ["Werkbank"]

    import dirigent_abnahme as da
    assert da._rechner(REPO, {}) == "Werkbank"
    assert da._rechner(REPO, {"Werkbank": False}) == "iMac"

    import dirigent_stoerung as ds
    assert ds._rechner([], ()) == "Werkbank"
    assert ds._rechner([{"art": "melden_rechner", "rechner": "Werkbank"}], ()) is None
    assert ds._rechner([], {"Werkbank"}) is None


# --- AC-5: kaputte Datei sichtbar -----------------------------------------------------

def test_ac5_kaputte_datei_sichtbar(tmp_path, monkeypatch):
    alt = {"Werkbank": {"plaetze": 3, "zugang": "lokal"}, "Kiste": {"plaetze": 2, "ssh": "k"}}
    faelle = [("{kaputt", ["JSON"]),
              ({"Werkbank": {"plaetze": -1, "zugang": "lokal"}}, ["Werkbank", "plaetze"]),
              ({"Werkbank": {"plaetze": "zwei", "zugang": "lokal"}}, ["Werkbank", "plaetze"])]
    for i, (datei, grund) in enumerate(faelle):
        dd, ordner, log = _welt(tmp_path / f"fall{i}", monkeypatch, datei=datei, infra=alt,
                                maschinen=_maschinen("Kiste"))
        assert dd.run(jetzt=JETZT) == 1, datei
        aktiv = [a for a in _aufrufe(log)
                 if ("workspace" in a and ("create" in a or "close" in a))
                 or ("pane" in a and ("run" in a or "send-keys" in a or "send" in a))]
        assert aktiv == [], datei
        pfad = str(ordner / "rechner.json")
        zeilen = [z for z in _log_text(ordner).splitlines() if pfad in z]
        assert zeilen, f"keine Protokollzeile mit {pfad}"
        assert any(all(w in z for w in grund) for z in zeilen), (datei, zeilen)


# --- AC-6: Uebergang mit Hinweis ------------------------------------------------------

INFRA = {"iMac": {"plaetze": 5, "ssh": "imac", "mobil": False},
         "Server": {"plaetze": 2, "ssh": None, "mobil": False},
         "MacBook Pro": {"plaetze": 4, "ssh": "mbp", "mobil": True,
                         "ordner": {"gregor_zwanzig": "/Users/hem/Developer/gregor_zwanzig"}},
         "MacBook Air": {"plaetze": 0, "ssh": "mba", "mobil": True}}
INFRA_PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}


def test_ac6_uebergang_mit_hinweis(tmp_path, monkeypatch):
    nur_ordner = {"Server": {"arbeitsordner": {REPO: ["bau-ordner"]}}}
    for name, datei in (("ohne", None), ("nur_arbeitsordner", nur_ordner)):
        dd, ordner, log = _welt(tmp_path / name, monkeypatch, datei=datei, infra=INFRA,
                                tabelle=TABELLE, repo="henemm-infra",
                                maschinen=_maschinen("iMac", "MacBook Pro"))
        assert dd.eigener_rechner() == "Server", name
        ist = dd.ist_sammeln({"repo": "henemm-infra"}, [], JETZT)
        assert ist["plaetze"] == INFRA_PLAETZE, name
        assert dd.run(jetzt=JETZT) == 0, name
        assert _starts(log) == [LOKAL], name  # Ortsregel: henemm-infra nur auf dem Server
        dd.run(jetzt=JETZT + 600)  # weitere Laeufe am selben Tag
        dd.run(jetzt=JETZT + 1200)
        neu = str(ordner / "rechner.json")
        hinweise = [z for z in _log_text(ordner).splitlines() if neu in z]
        assert len(hinweise) == 1, (name, hinweise)
        if datei is not None:
            import dirigent_rechner
            assert dirigent_rechner.arbeitsordner_zuordnung() == {
                "Server": {"bau-ordner": REPO}}


# --- AC-7: alte Dateien ohne Wirkung --------------------------------------------------

def test_ac7_alte_dateien_ohne_wirkung(tmp_path, monkeypatch):
    infra = {"Werkbank": {"plaetze": 0, "ssh": None}, "Kiste": {"plaetze": 0, "ssh": "k"},
             "iMac": {"plaetze": 5, "ssh": "imac"}}
    tabelle = TABELLE.replace(")", f'  "aos|AOS (nur Server)||/home/hem/{REPO}"\n)')
    dd, ordner, log = _welt(tmp_path, monkeypatch, datei=ZWEI, infra=infra, tabelle=tabelle,
                            maschinen=_maschinen("Kiste", "iMac"))
    gelesen: list = []
    echt = io.open

    def spion(datei, *a, **k):
        gelesen.append(str(datei))
        return echt(datei, *a, **k)
    monkeypatch.setattr(io, "open", spion)
    monkeypatch.setattr(builtins, "open", spion)
    code = dd.run(jetzt=JETZT)
    monkeypatch.setattr(io, "open", echt)
    monkeypatch.setattr(builtins, "open", echt)
    assert code == 0
    assert sorted(_starts(log)) == sorted([LOKAL, "Kiste"])
    assert "iMac" not in _maschinen_genannt(log)
    assert [p for p in gelesen if "henemm-infra" in p] == []


# --- AC-8: eigener Rechner -------------------------------------------------------------

def test_ac8_eigener_rechner(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    import lage_uebersicht as lu
    ordner = tmp_path / "dirigent-daten"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(home)
    for var in ("OPENSPEC_DIRIGENT_RECHNER", "CLAUDE_PROJECT_DIR", "HERDR_BIN_PATH",
                "HERDR_PANE_ID"):
        monkeypatch.delenv(var, raising=False)
    _systemname(monkeypatch)
    pfad = ordner / "rechner.json"

    lokal = {"Kiste": {"plaetze": 1},
             "Werkbank": {"plaetze": 1, "ssh": "wb", "zugang": "lokal"}}
    _schreiben(pfad, lokal)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Anderswo")
    assert dd.eigener_rechner() == "Anderswo"
    monkeypatch.delenv("OPENSPEC_DIRIGENT_RECHNER")
    assert dd.eigener_rechner() == "Werkbank"  # lokal vor "einziger ohne ssh"

    _schreiben(pfad, {"Kiste": {"plaetze": 1, "ssh": "k"},
                      "Werkbank": {"plaetze": 1},
                      "Fern": {"plaetze": 1, "zugang": "herdr"}})
    assert dd.eigener_rechner() == "Werkbank"
    _schreiben(pfad, {"A": {"plaetze": 1}, "B": {"plaetze": 1}})
    assert dd.eigener_rechner() == SYSTEMNAME
    pfad.unlink()
    assert dd.eigener_rechner() == SYSTEMNAME

    # Sitzungen auf dem eigenen Rechner: Abfrage ohne --machine, Name aus der Datei.
    _schreiben(pfad, {"Werkbank": {"plaetze": 1, "ssh": "wb", "zugang": "lokal"},
                      "Kiste": {"plaetze": 1, "ssh": "kiste"}})
    aufrufe: list = []

    def lauf(argv, **kw):
        aufrufe.append(list(argv))
        if "agent" in argv and "list" in argv:
            m = argv[argv.index("--machine") + 1] if "--machine" in argv else None
            agent = {"agent_status": "working", "pane_id": f"p-{m or 'lokal'}",
                     "cwd": f"/home/x/{REPO}", "tokens": {"issue": "7" if m else "8"}}
            return subprocess.CompletedProcess(argv, 0, json.dumps(
                {"result": {"agents": [agent]}}), "")
        return subprocess.CompletedProcess(argv, 1, "", "")
    monkeypatch.setattr(lu, "subprocess", SimpleNamespace(
        run=lauf, DEVNULL=subprocess.DEVNULL, CompletedProcess=subprocess.CompletedProcess))
    monkeypatch.setattr(lu, "_binary", lambda: "herdr")
    sitzungen, weg = lu.collect_sessions(REPO)
    abgefragt = [a[a.index("--machine") + 1] if "--machine" in a else None
                 for a in aufrufe if "agent" in a and "list" in a]
    assert sorted(abgefragt, key=str) == sorted([None, "Kiste"], key=str)
    assert weg == []
    assert {str(s["issue"]): s["machine"] for s in sitzungen} == {"8": "Werkbank",
                                                                  "7": "Kiste"}


# --- AC-9: keine festen Namen im Code -------------------------------------------------

MODULE = ("dirigent_rechner.py", "dirigent.py", "dirigent_dienst.py", "dirigent_stoerung.py",
          "dirigent_abnahme.py", "lage_uebersicht.py")
_ANFANG = re.compile(r"#.*(?:Übergang|Uebergang)\s*#1050\s*Anfang", re.I)
_ENDE = re.compile(r"#.*(?:Übergang|Uebergang)\s*#1050\s*Ende", re.I)


def _docstrings(baum) -> set:
    ids = set()
    for knoten in ast.walk(baum):
        if isinstance(knoten, (ast.Module, ast.ClassDef, ast.FunctionDef,
                               ast.AsyncFunctionDef)) and knoten.body:
            erst = knoten.body[0]
            if isinstance(erst, ast.Expr) and isinstance(erst.value, ast.Constant):
                ids.add(id(erst.value))
    return ids


def _uebergang_zeilen(text: str) -> set:
    erlaubt, drin = set(), False
    for nr, zeile in enumerate(text.splitlines(), 1):
        if _ANFANG.search(zeile):
            drin = True
        if drin:
            erlaubt.add(nr)
        if _ENDE.search(zeile):
            drin = False
    return erlaubt


def test_ac9_keine_festen_namen():
    funde = []
    for name in MODULE:
        text = (HOOKS / name).read_text(encoding="utf-8")
        baum = ast.parse(text)
        doc, erlaubt = _docstrings(baum), _uebergang_zeilen(text)
        for k in ast.walk(baum):
            if not (isinstance(k, ast.Constant) and isinstance(k.value, str)) or id(k) in doc:
                continue
            wert = k.value
            fest = "iMac" in wert or "MacBook" in wert or wert == "Server"
            if fest and not set(range(k.lineno, (k.end_lineno or k.lineno) + 1)) <= erlaubt:
                funde.append(f"{name}:{k.lineno}: {wert!r}")
    assert funde == [], "\n".join(funde)


# --- AC-10: Werte des PO unveraendert -------------------------------------------------

_MBP_ORDNER = {r: f"/Users/hem/Developer/{r}"
               for r in (REPO, "helix-mvp", "loose-ends", "Restock")}
_MBP_ORDNER["gregor_zwanzig"] = "/Users/hem/Developer/gregor-zwanzig"
PO_DATEI = {
    "iMac": {"plaetze": 5, "ssh": "imac", "mobil": False,
             "ohne_repos": ["henemm-infra", "frieda-instanz"]},
    "Server": {"plaetze": 2, "ssh": None, "mobil": False, "ohne_repos": ["Meditationstimer"]},
    "MacBook Pro": {"plaetze": 4, "ssh": "mbp", "mobil": True, "ordner": _MBP_ORDNER},
    "MacBook Air": {"plaetze": 0, "ssh": "mba", "mobil": True},
}
# Nachgerechnet mit dem Code vor #1049 (git HEAD 6762ae19) aus henemm-infra/scripts/
# rechner.json und sitzung-starten.sh des PO: alle Projekte der Tabelle, alle Ordner des
# MacBook Pro und ein unbekanntes Repo; Reihenfolge = alte Ortswahl.
_ALLE = [("iMac", 5), ("Server", 2), ("MacBook Pro", 4), ("MacBook Air", 0)]
_OHNE_MBP = [("iMac", 5), ("Server", 2), ("MacBook Pro", 0), ("MacBook Air", 0)]
_NUR_SERVER = [("iMac", 0), ("Server", 2), ("MacBook Pro", 0), ("MacBook Air", 0)]
VORHER = {
    "gregor_zwanzig": _ALLE,
    "frieda-reist": _OHNE_MBP,
    "frieda-instanz": _NUR_SERVER,
    "henemm-infra": _NUR_SERVER,
    "Meditationstimer": [("iMac", 5), ("Server", 0), ("MacBook Pro", 0), ("MacBook Air", 0)],
    "event-planer": _OHNE_MBP,
    REPO: _ALLE,
    "helix-mvp": _ALLE,
    "loose-ends": _ALLE,
    "Restock": _ALLE,
    "anderes-repo": _OHNE_MBP,
}


def test_ac10_po_werte_unveraendert(tmp_path, monkeypatch):
    import dirigent_abnahme as da
    import dirigent_dienst as dd
    import dirigent_rechner
    import dirigent_stoerung as ds
    ordner = tmp_path / "dirigent-daten"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(home)
    for var in ("OPENSPEC_DIRIGENT_RECHNER", "CLAUDE_PROJECT_DIR"):
        monkeypatch.delenv(var, raising=False)
    _systemname(monkeypatch)
    _schreiben(ordner / "rechner.json", PO_DATEI)
    cfg = dirigent_rechner.laden()
    assert dd.eigener_rechner() == "Server"
    for repo, erwartet in VORHER.items():
        assert list(dirigent_rechner.repo_plaetze(repo, cfg).items()) == erwartet, repo
        reihe, erreichbar = [], {}
        for _ in range(len(PO_DATEI) + 1):
            r = da._rechner(repo, erreichbar)
            if r is None:
                break
            reihe.append(r)
            erreichbar[r] = False
        assert reihe == [n for n, p in erwartet if p > 0], repo
    monkeypatch.setattr(ds, "_antwortet", lambda r: True)  # Erreichbarkeit: test_f001
    assert ds._rechner([], ()) == "iMac"
    assert ds._rechner([{"art": "melden_rechner", "rechner": "iMac"}], ()) is None


# --- Befunde der Gegenpruefung (F001-F004) -------------------------------------------

LAPTOP_ZUERST = {"Laptop": {"plaetze": 1, "ssh": "laptop", "mobil": True},
                 "Basis": {"plaetze": 1, "zugang": "lokal"}}


def test_f001_fragesitzung_ueberspringt_unerreichbaren_ersten_rechner(tmp_path, monkeypatch):
    # AC-4: erster Rechner aus, unbekannt oder nicht erreichbar -> eigener Rechner (None)
    import dirigent_stoerung as ds
    _welt(tmp_path, monkeypatch, datei=LAPTOP_ZUERST, maschinen=_maschinen("Laptop"))
    assert ds._rechner([], ()) == "Laptop"  # eingeschaltet und erreichbar
    monkeypatch.setenv("FAKE_WEG", "Laptop")
    assert ds._rechner([], ()) is None  # aus / antwortet nicht
    monkeypatch.setenv("FAKE_WEG", "")
    monkeypatch.setenv("FAKE_MASCHINEN", "")
    assert ds._rechner([], ()) is None  # herdr kennt ihn nicht


def test_f001_dienst_fragesitzung_auf_eigenem_rechner(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    dd, ordner, log = _welt(tmp_path, monkeypatch, datei=LAPTOP_ZUERST,
                            maschinen=_maschinen("Laptop"))
    monkeypatch.setenv("FAKE_WEG", "Laptop")
    auftrag = {"schluessel": "test", "repo": REPO}
    assert ds._fragen(auftrag, {"art": "fehler", "text": "x"}, [], {}, JETZT) is not None
    fragen = [c for c in _creates(log) if "Frage Dirigent" in c]
    assert fragen and fragen[0][:1] != ["--machine"]


def test_f002_plan_bricht_bei_kaputter_datei_ab(tmp_path, monkeypatch):
    import os
    import dirigent
    pfad = Path(os.environ["OPENSPEC_DIRIGENT_DIR"]) / "rechner.json"
    pfad.write_text("{kaputt", encoding="utf-8")
    aktionen = dirigent._runde(tmp_path)
    assert [a["art"] for a in aktionen] == ["fehler"]
    assert str(pfad) in aktionen[0]["text"]


def test_f003_ungueltiger_rechnername_ist_fehler(tmp_path, monkeypatch):
    import dirigent_rechner
    dd, ordner, log = _welt(tmp_path, monkeypatch,
                            datei={"Büro": {"plaetze": 1, "zugang": "lokal"}})
    grund = dirigent_rechner.fehler()
    assert grund and "Büro" in grund and str(ordner / "rechner.json") in grund
    assert dd.run(jetzt=JETZT) == 1
    assert _creates(log) == []


def test_f004_kaputte_alte_datei_im_uebergang_sichtbar(tmp_path, monkeypatch):
    dd, ordner, log = _welt(tmp_path, monkeypatch, infra="{kaputt", tabelle=TABELLE,
                            repo="henemm-infra")
    alt = str(tmp_path / "home" / "henemm-infra" / "scripts" / "rechner.json")
    assert dd.run(jetzt=JETZT) == 1
    assert _creates(log) == []
    assert any(alt in z for z in _log_text(ordner).splitlines())
