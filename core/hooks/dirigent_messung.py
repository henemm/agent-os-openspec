#!/usr/bin/env python3
"""Auslastung der Rechner selbst messen (#1066), ohne Werkzeug ausserhalb des Plugins.

Ein Messskript (sh) fuer beide Systeme: Ist `/proc/meminfo` lesbar, misst es Linux
(Speicher, `/proc/loadavg`, Kernzahl), sonst macOS (`sysctl`: Druckstufe, `hw.ncpu`,
`vm.loadavg`). Der eigene Rechner laeuft per `sh -c`, ein anderer mit `ssh` und Plaetzen per
`ssh <Alias>` (nur lesend); andere Rechner werden nicht gemessen. Ergebnis
{Rechner: {erreichbar, druck, load, kerne}} fuer `dirigent_rechner.sperren`; gelingt keine
einzige Messung: None. `OPENSPEC_KAPAZITAET=0` ohne eingesetzten Lauf: keine Messung.
"""

import os
import subprocess

MESS_TIMEOUT_S = 30
SSH_OPTIONEN = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
SERVER_ALIAS = "rennwienix"
DRUCK_MAC = {1: "normal", 2: "erhöht", 4: "kritisch"}

SKRIPT = """if [ -r /proc/meminfo ]; then
  echo system=linux
  grep -E '^(MemTotal|MemAvailable|MemFree):' /proc/meminfo
  echo "loadavg=$(cat /proc/loadavg)"
  echo "kerne=$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc)"
else
  echo system=macos
  echo "stufe=$(sysctl -n kern.memorystatus_vm_pressure_level)"
  echo "kerne=$(sysctl -n hw.ncpu)"
  echo "loadavg=$(LC_ALL=C sysctl -n vm.loadavg)"
fi
"""


def _zahl(text, art=float):
    try:
        return art(str(text).strip())
    except (TypeError, ValueError):
        return None


def _druck_linux(werte: dict) -> "str | None":
    """Verfuegbarer Speicher < 5 % kritisch, < 15 % erhoeht (Schwellen wie bisher)."""
    gesamt = _zahl(werte.get("MemTotal", "").split(" ")[0], int)
    frei = _zahl((werte.get("MemAvailable") or werte.get("MemFree") or "").split(" ")[0], int)
    if not gesamt or frei is None:
        return None
    anteil = frei / gesamt
    return "kritisch" if anteil < 0.05 else "erhöht" if anteil < 0.15 else "normal"


def _druck_mac(stufe) -> "str | None":
    if stufe is None:
        return None
    return DRUCK_MAC.get(stufe, "kritisch" if stufe > 4 else "erhöht")


def auswerten(text) -> "dict | None":
    """Ausgabe des Messskripts -> {druck, load, kerne}; Unlesbares -> None."""
    werte = {}
    for zeile in str(text or "").splitlines():
        trenner = "=" if "=" in zeile else ":"
        schluessel, gefunden, wert = zeile.partition(trenner)
        if gefunden:
            werte[schluessel.strip()] = wert.strip()
    system = werte.get("system")
    if system == "linux":
        druck = _druck_linux(werte)
    elif system == "macos":
        druck = _druck_mac(_zahl(werte.get("stufe"), int))
    else:
        return None
    # #1336: deutsches Dezimalkomma ("3,59") wie Punkt lesen
    load = _zahl((werte.get("loadavg", "").strip("{} ").replace(",", ".").split() or [None])[0])
    kerne = _zahl(werte.get("kerne"), int)
    if druck is None or load is None or not kerne or kerne < 1:
        return None
    return {"druck": druck, "load": load, "kerne": kerne}


def _weg(name: str, werte, eigen: str) -> "list | None":
    """Aufruf fuer einen Rechner: eigener direkt, anderer mit `ssh` per ssh, sonst None."""
    if not isinstance(werte, dict):
        return None
    plaetze = werte.get("plaetze") or 0
    if not isinstance(plaetze, int) or isinstance(plaetze, bool) or plaetze <= 0:
        return None
    if name == eigen:
        return ["sh", "-c", SKRIPT]
    alias = werte.get("ssh") or (SERVER_ALIAS if name == "Server" else None)  # #1336: Server von einem Mac aus
    if not isinstance(alias, str) or not alias.strip():
        return None
    return ["ssh", *SSH_OPTIONEN, "--", alias, SKRIPT]


def _lauf(argv: list) -> str:
    res = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         timeout=MESS_TIMEOUT_S, close_fds=True, check=True)
    return res.stdout


def messen(cfg: dict, lauf=None) -> "dict | None":
    """Rechner aus `cfg` messen; `lauf(argv) -> str` (Standard: echter Prozess). Wirft nie."""
    if lauf is None and os.environ.get("OPENSPEC_KAPAZITAET") == "0":
        return None
    import dirigent_rechner
    lauf = lauf or _lauf
    eigen = dirigent_rechner.eigener(cfg)
    out = {}
    for name, werte in (cfg.items() if isinstance(cfg, dict) else ()):
        argv = _weg(name, werte, eigen)
        if argv is None:
            continue
        try:
            messung = auswerten(lauf(argv))
        except Exception:
            messung = None
        leer = {"druck": None, "load": None, "kerne": None}
        out[name] = {"erreichbar": messung is not None, **(messung or leer)}
    return out if any(w["erreichbar"] for w in out.values()) else None
