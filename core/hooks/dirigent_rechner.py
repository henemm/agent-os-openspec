#!/usr/bin/env python3
"""Rechner des Dirigenten (#963): Plaetze, bekannte Rechner, Ordner, Auslastungssperre.

Gemeinsame Quelle ist `henemm-infra/scripts/rechner.json` ({Rechner: {"plaetze", "ssh",
"mobil", "ordner": {repo: pfad}}}); fehlt sie oder ist sie unlesbar, gilt `STANDARD`.
Bekannt sind die eingeschalteten Eintraege von `herdr machine list` plus der Server selbst.
Unbekannte sowie mobile, ausgeschaltete Rechner bekommen keine Plaetze und gelten nicht als
Ausfall. `lage.py --kapazitaet` liefert die Auslastung; kritischer Speicherdruck oder
Load >= Kerne sperrt neue Starts auf dem Rechner. Reine Funktionen ausser `laden`,
`maschinen_text` und `kapazitaet_holen`; diese werfen nie.
"""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

EIGEN = "Server"
STANDARD = {
    "iMac": {"plaetze": 5, "ssh": "imac", "mobil": False},
    "Server": {"plaetze": 2, "ssh": None, "mobil": False},
    "MacBook Pro": {"plaetze": 4, "ssh": "mbp", "mobil": True},
    "MacBook Air": {"plaetze": 0, "ssh": "mba", "mobil": True},
}
KANDIDATEN = ("henemm-infra/scripts", "Developer/henemm-infra/scripts")
KAPAZITAET_TIMEOUT_S = 90
MASCHINEN_TIMEOUT_S = 10


def _kandidaten(name: str) -> list:
    return [Path.home() / basis / name for basis in KANDIDATEN]


def _lesen(pfad: Path) -> "dict | None":
    try:
        daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(daten, dict) or not daten:
        return None
    for werte in daten.values():
        p = werte.get("plaetze", 0) if isinstance(werte, dict) else None
        if not isinstance(p, int) or isinstance(p, bool) or p < 0:
            return None
    return daten


def laden(pfad=None) -> dict:
    """rechner.json lesen (`pfad` oder erster lesbarer Kandidat); sonst Kopie von STANDARD."""
    for kandidat in ([pfad] if pfad is not None else _kandidaten("rechner.json")):
        daten = _lesen(kandidat)
        if daten is not None:
            return daten
    return copy.deepcopy(STANDARD)


def plaetze(cfg: dict) -> dict:
    """{Rechner: Platzzahl} aus der Rechner-Konfiguration."""
    return {r: int((c or {}).get("plaetze") or 0) for r, c in cfg.items()}


def bekannte(text) -> "set | None":
    """Namen der eingeschalteten Eintraege aus `herdr machine list` plus Server; None -> None.
    Nicht leere Ausgabe ohne eine einzige lesbare Zeile (anderes Format) -> None."""
    if text is None:
        return None
    namen, zeilen, lesbar = {EIGEN}, [z for z in str(text).splitlines() if z.strip()], 0
    for zeile in zeilen:
        teile = [t.strip() for t in zeile.split("\t")]
        if len(teile) >= 5 and teile[1]:
            lesbar += 1
            if teile[4] == "enabled":
                namen.add(teile[1])
    return None if zeilen and not lesbar else namen


def maschinen_text() -> "str | None":
    """Ausgabe von `herdr machine list` (Binary aus HERDR_BIN_PATH); None bei Fehler."""
    try:
        import herdr_bridge
        binary = herdr_bridge._binary()
        if binary is None:
            return None
        res = subprocess.run([binary, "machine", "list"], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=MASCHINEN_TIMEOUT_S,
                             close_fds=True)
    except Exception:
        return None
    return res.stdout if res.returncode == 0 else None


def bekannte_holen() -> set:
    """Bekannte Rechner laut herdr; scheitert die Abfrage, die aus `config.yaml` plus Server."""
    bekannt = bekannte(maschinen_text())
    if bekannt is not None:
        return bekannt
    try:
        import lage_uebersicht as lu
        return set(lu._machines()) | {EIGEN}
    except Exception:
        return {EIGEN}


def zusatz(bekannt, cfg: dict) -> list:
    """Bekannte Rechner mit Plaetzen ausser dem Server (deren Sitzungen zaehlen mit)."""
    p = plaetze(cfg)
    return sorted(r for r in (bekannt or ()) if r != EIGEN and p.get(r, 0) > 0)


def anwenden(plaetze: dict, erreichbar: dict, cfg: dict, bekannt) -> "tuple[dict, dict]":
    """Unbekannte (ausser Server) und mobile, nicht erreichbare Rechner: Plaetze 0 und aus
    `erreichbar` entfernt (kein Ausfall). Feste Rechner bleiben mit False stehen."""
    p2, e2 = dict(plaetze), dict(erreichbar)
    for r in list(p2) + list(e2):
        unbekannt = bekannt is not None and r != EIGEN and r not in bekannt
        mobil_aus = bool((cfg.get(r) or {}).get("mobil")) and e2.get(r) is False
        if unbekannt or mobil_aus:
            if r in p2:
                p2[r] = 0
            e2.pop(r, None)
    return p2, e2


def ordner(repo: str, rechner: str, cfg: dict) -> "str | None":
    """Eingetragener Ordner des Repos auf dem Rechner; None ohne Eintrag."""
    eintrag = (cfg.get(rechner) or {}).get("ordner")
    if not isinstance(eintrag, dict) or not eintrag.get(repo):
        return None
    return str(eintrag[repo])


def ordner_zuordnung(cfg: dict) -> dict:
    """#1046: {Rechner: {Ordnername: Issue-Repo}} aus `arbeitsordner` ({Repo: [Ordnername]}).
    Falsche Typen werden ignoriert; ein Ordnername unter zwei Repos eines Rechners entfaellt."""
    out: dict = {}
    for rechner, werte in (cfg.items() if isinstance(cfg, dict) else ()):
        eintrag = werte.get("arbeitsordner") if isinstance(werte, dict) else None
        if not isinstance(eintrag, dict):
            continue
        zuordnung: dict = {}
        doppelt: set = set()
        for repo, namen in eintrag.items():
            if not isinstance(repo, str) or not repo or not isinstance(namen, list):
                continue
            for name in namen:
                if not isinstance(name, str) or not name:
                    continue
                if zuordnung.get(name, repo) != repo:
                    doppelt.add(name)
                zuordnung[name] = repo
        zuordnung = {n: r for n, r in zuordnung.items() if n not in doppelt}
        if zuordnung:
            out[rechner] = zuordnung
    return out


def arbeitsordner_zuordnung(cfg: "dict | None" = None) -> dict:
    """#1046 AC-7: `arbeitsordner` aus der Plugin-Datei `<dirigent-ordner>/rechner.json`;
    ist sie lesbar, gilt nur sie. Sonst aus `cfg` bzw. `laden()` (bisheriger Pfad)."""
    try:
        import dirigent_dienst
        daten = json.loads((dirigent_dienst.ordner() / "rechner.json").read_text(encoding="utf-8"))
    except Exception:
        daten = None
    if isinstance(daten, dict):
        return ordner_zuordnung(daten)
    return ordner_zuordnung(laden() if cfg is None else cfg)


def ordnerplaetze(repo: str, plaetze: dict, cfg: dict) -> dict:
    """Rechner mit `ordner`-Eintrag, in dem das Repo fehlt: Plaetze 0."""
    out = dict(plaetze)
    for r in out:
        eintrag = (cfg.get(r) or {}).get("ordner")
        if eintrag is not None and ordner(repo, r, cfg) is None:
            out[r] = 0
    return out


def sperren(kapazitaet) -> set:
    """Erreichbare Rechner mit kritischem Speicherdruck oder Load >= Kerne."""
    if not isinstance(kapazitaet, dict):
        return set()
    out = set()
    for r, w in kapazitaet.items():
        if not isinstance(w, dict) or not w.get("erreichbar"):
            continue
        load, kerne = w.get("load"), w.get("kerne")
        zahlen = all(isinstance(x, (int, float)) and not isinstance(x, bool)
                     for x in (load, kerne))
        last = zahlen and kerne > 0 and load >= kerne
        if w.get("druck") == "kritisch" or last:
            out.add(r)
    return out


def _lauf(argv: list) -> str:
    res = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         timeout=KAPAZITAET_TIMEOUT_S, close_fds=True, check=True)
    return res.stdout


def kapazitaet_holen(lauf=None) -> "dict | None":
    """`lage.py --kapazitaet` aufrufen; JSON-Objekt oder None (Fehler, Unlesbares).
    `OPENSPEC_KAPAZITAET=0` schaltet die echte Messung ab (Tests: kein ssh)."""
    if lauf is None and os.environ.get("OPENSPEC_KAPAZITAET") == "0":
        return None
    kandidaten = _kandidaten("lage.py")
    skript = next((k for k in kandidaten if k.is_file()), kandidaten[0])
    try:
        daten = json.loads((lauf or _lauf)([sys.executable, str(skript), "--kapazitaet"]))
    except Exception:
        return None
    return daten if isinstance(daten, dict) else None
