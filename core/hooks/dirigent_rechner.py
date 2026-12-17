#!/usr/bin/env python3
"""Rechner des Dirigenten (#963, #1049): Plaetze, bekannte Rechner, Ordner, Ortsregel, Sperre.

Quelle ist die eigene Datei `<Dirigent-Ordner>/rechner.json` ({Rechner: {"plaetze", "ssh",
"mobil", "ordner", "arbeitsordner", "zugang", "ohne_repos"}}); ihre Reihenfolge ist die der
Ortswahl. Enthaelt sie keinen Eintrag mit `plaetze`, gilt im Uebergang (#1050) die alte Datei
aus `henemm-infra`; fehlt auch die, nur der eigene Rechner mit 1 Platz. Eine kaputte eigene
Datei meldet `fehler()`; der Dienst laeuft dann nicht. Bekannt sind die eingeschalteten
Eintraege von `herdr machine list` plus der eigene Rechner. Unbekannte sowie mobile,
ausgeschaltete Rechner bekommen keine Plaetze und gelten nicht als Ausfall.
`lage.py --kapazitaet` liefert die Auslastung; kritischer Speicherdruck oder Load >= Kerne
sperrt neue Starts auf dem Rechner. `laden`, `maschinen_text` und `kapazitaet_holen` werfen nie.
"""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

KANDIDATEN = ("henemm-infra/scripts", "Developer/henemm-infra/scripts")
KAPAZITAET_TIMEOUT_S = 90
MASCHINEN_TIMEOUT_S = 10


def _kandidaten(name: str) -> list:
    return [Path.home() / basis / name for basis in KANDIDATEN]


def _platz_ok(p) -> bool:
    return isinstance(p, int) and not isinstance(p, bool) and p >= 0


def datei() -> Path:
    """#1049: eigene Rechnerdatei im Dirigent-Ordner."""
    import dirigent_dienst
    return dirigent_dienst.ordner() / "rechner.json"


def _grund(daten) -> "str | None":
    import re
    import herdr_bridge
    if not isinstance(daten, dict):
        return "kein JSON-Objekt"
    for name, werte in daten.items():
        if not re.fullmatch(herdr_bridge.MACHINE_NAME_RE, name):  # F003: wie beim Start
            return f"{name}: ungueltiger Rechnername (nur A-Z, a-z, 0-9, Leerzeichen, . _ -)"
        if not isinstance(werte, dict):
            return f"{name}: Eintrag ist kein Objekt"
        if not _platz_ok(werte.get("plaetze", 0)):
            return f"{name}: plaetze ungueltig ({werte.get('plaetze')!r})"
        if not isinstance(werte.get("ohne_repos", []), list):
            return f"{name}: ohne_repos ist keine Liste"
    return None


def _datei_lesen(pfad) -> "tuple[dict | None, str | None]":
    """(Inhalt, Fehler mit Pfad) einer Rechnerdatei; (None, None), wenn sie fehlt."""
    pfad = Path(pfad)
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, None
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"{pfad}: nicht lesbar ({exc})"
    except ValueError as exc:
        return None, f"{pfad}: kein gueltiges JSON ({exc})"
    grund = _grund(daten)
    return (None, f"{pfad}: {grund}") if grund else (daten, None)


def _eigene() -> "tuple[dict | None, str | None]":
    return _datei_lesen(datei())


def fehler() -> "str | None":
    """Grund (mit Pfad), warum die eigene oder im Uebergang die alte Datei unbrauchbar ist;
    None = in Ordnung oder fehlt (F004: kaputte alte Datei wie kaputte eigene)."""
    grund = _eigene()[1]
    return grund if grund or not uebergang() else _alt()[1]


def uebergang() -> bool:
    """Eigene Datei fehlt oder hat keinen Eintrag mit `plaetze` (#1050: alte Quellen gelten)."""
    daten, grund = _eigene()
    return grund is None and not any("plaetze" in w for w in (daten or {}).values())


def systemname() -> str:
    return os.environ.get("OPENSPEC_DIRIGENT_RECHNER") or socket.gethostname().split(".")[0]


def laden(pfad=None) -> dict:
    """Rechner in Ortswahl-Reihenfolge: `pfad`, sonst eigene Datei, im Uebergang die alte,
    sonst nur der eigene Rechner mit 1 Platz. Kaputte Datei -> {} (keine Plaetze)."""
    if pfad is not None:
        return _datei_lesen(pfad)[0] or {}
    daten, grund = _eigene()
    if grund:
        return {}
    if not uebergang():
        return dict(daten)
    alt, grund = _alt()
    return {} if grund else alt or {systemname(): {"plaetze": 1}}


# Übergang #1050 Anfang: alte Datei aus henemm-infra, Reihenfolge der alten Ortswahl
ALTE_ORTSWAHL = ("iMac", "Server", "MacBook Pro")


def _alt() -> "tuple[dict | None, str | None]":
    """(Inhalt, Fehler) der ersten vorhandenen alten Datei; (None, None) ohne alte Datei."""
    for kandidat in _kandidaten("rechner.json"):
        daten, grund = _datei_lesen(kandidat)
        if grund or daten == {}:
            return None, grund or f"{kandidat}: keine Rechner"
        if daten is not None:
            reihe = [r for r in ALTE_ORTSWAHL if r in daten]
            return {r: daten[r] for r in reihe + [r for r in daten if r not in reihe]}, None
    return None, None
# Übergang #1050 Ende


def eigener(cfg: "dict | None" = None) -> str:
    """Eigener Rechner: Umgebungsvariable, Eintrag mit `zugang: lokal`, einziger Eintrag ohne
    `ssh` und ohne anderen `zugang`, sonst der Systemname."""
    if os.environ.get("OPENSPEC_DIRIGENT_RECHNER"):
        return os.environ["OPENSPEC_DIRIGENT_RECHNER"]
    eintraege = [(r, w) for r, w in (laden() if cfg is None else cfg).items()
                 if isinstance(w, dict)]
    lokal = [r for r, w in eintraege if w.get("zugang") == "lokal"]
    ohne = [r for r, w in eintraege if not w.get("ssh") and not w.get("zugang")]
    return lokal[0] if lokal else ohne[0] if len(ohne) == 1 else systemname()


def ort_label(rechner: str) -> str:
    """`ort:<rechner>`, klein, Leerzeichen als `-` (#1049)."""
    return "ort:" + "-".join(str(rechner).lower().split())


def plaetze(cfg: dict) -> dict:
    """{Rechner: Platzzahl} aus der Rechner-Konfiguration."""
    return {r: int((c or {}).get("plaetze") or 0) for r, c in cfg.items()}


def repo_plaetze(repo: str, cfg: dict) -> dict:
    """Plaetze je Rechner fuer `repo` in Ortswahl-Reihenfolge: `ordner` und `ohne_repos`."""
    return {r: (0 if repo in ((cfg.get(r) or {}).get("ohne_repos") or ()) else n)
            for r, n in ordnerplaetze(repo, plaetze(cfg), cfg).items()}


def bekannte(text) -> "set | None":
    """Namen der eingeschalteten Eintraege aus `herdr machine list` plus eigener Rechner;
    None -> None.
    Nicht leere Ausgabe ohne eine einzige lesbare Zeile (anderes Format) -> None."""
    if text is None:
        return None
    namen, zeilen, lesbar = {eigener()}, [z for z in str(text).splitlines() if z.strip()], 0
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
    """Bekannte Rechner laut herdr; scheitert die Abfrage, die der Sitzungsabfrage plus eigener."""
    bekannt = bekannte(maschinen_text())
    if bekannt is not None:
        return bekannt
    try:
        import lage_uebersicht as lu
        return set(lu._machines()) | {eigener()}
    except Exception:
        return {eigener()}


def zusatz(bekannt, cfg: dict) -> list:
    """Bekannte Rechner mit Plaetzen ausser dem eigenen (deren Sitzungen zaehlen mit)."""
    p, eigen = plaetze(cfg), eigener()
    return sorted(r for r in (bekannt or ()) if r != eigen and p.get(r, 0) > 0)


def anwenden(plaetze: dict, erreichbar: dict, cfg: dict, bekannt) -> "tuple[dict, dict]":
    """Unbekannte (ausser dem eigenen) und mobile, nicht erreichbare Rechner: Plaetze 0 und aus
    `erreichbar` entfernt (kein Ausfall). Feste Rechner bleiben mit False stehen."""
    p2, e2, eigen = dict(plaetze), dict(erreichbar), eigener()
    for r in list(p2) + list(e2):
        unbekannt = bekannt is not None and r != eigen and r not in bekannt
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
