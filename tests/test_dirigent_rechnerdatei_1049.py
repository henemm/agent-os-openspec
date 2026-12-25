"""#1049: Dirigent liest Rechner, Plaetze und Ortsregel aus einer eigenen Datei.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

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


REPO = "agent-os-openspec"
SYSTEMNAME = "testkiste"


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
                        lambda: {"machines": []})  # #1383: ohne enabled/ratio


# --- AC-1: eigene Datei, kein henemm-infra -------------------------------------------


# --- AC-2: weder Datei noch henemm-infra ---------------------------------------------


# --- AC-3: ohne_repos und Ort-Label --------------------------------------------------


# --- AC-4: Reihenfolge der Datei ------------------------------------------------------


# --- AC-5: kaputte Datei sichtbar -----------------------------------------------------


# --- AC-6: Uebergang mit Hinweis ------------------------------------------------------


# --- AC-7: alte Dateien ohne Wirkung --------------------------------------------------


# --- AC-8: eigener Rechner -------------------------------------------------------------

def test_ac8_eigener_rechner(tmp_path, monkeypatch):
    import dirigent_rechner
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
    assert dirigent_rechner.eigener() == "Anderswo"
    monkeypatch.delenv("OPENSPEC_DIRIGENT_RECHNER")
    assert dirigent_rechner.eigener() == "Werkbank"  # lokal vor "einziger ohne ssh"

    _schreiben(pfad, {"Kiste": {"plaetze": 1, "ssh": "k"},
                      "Werkbank": {"plaetze": 1},
                      "Fern": {"plaetze": 1, "zugang": "herdr"}})
    assert dirigent_rechner.eigener() == "Werkbank"
    _schreiben(pfad, {"A": {"plaetze": 1}, "B": {"plaetze": 1}})
    assert dirigent_rechner.eigener() == SYSTEMNAME
    pfad.unlink()
    assert dirigent_rechner.eigener() == SYSTEMNAME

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

MODULE = ("dirigent_rechner.py", "lage_uebersicht.py")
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
_MBP_ORDNER["gregor_zwanzig"] ="/Users/hem/Developer/gregor-zwanzig"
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
    import dirigent_rechner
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
    assert dirigent_rechner.eigener() == "Server"
    for repo, erwartet in VORHER.items():
        assert list(dirigent_rechner.repo_plaetze(repo, cfg).items()) == erwartet, repo


# --- Befunde der Gegenpruefung (F001-F004) -------------------------------------------


