#!/usr/bin/env python3
"""herdr-Zugang des Dirigent-Dienstes und Aufraeumen alter Leisten-Bereiche (#922, #936).

#936: Der Dienst legt keine eigenen Arbeitsbereiche mehr an. Aus #922 stehen evtl. noch
Zuordnungen Auftragsschluessel -> {ws, pane, label} in `zustand.json` unter `leisten`; diese
Bereiche schliesst `schliessen` einmal, nur mit Label `Dirigent ` (nie fremde).

Austauschbare I/O-Stelle (Modulattribut, zur Laufzeit nachgeschlagen): `herdr(argv, timeout)`.
herdr wird wie beim Fernstart ueber `HERDR_BIN_PATH` gefunden (`herdr_bridge._binary`).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PRAEFIX = "Dirigent "


class Fehler(Exception):
    """herdr fehlt, haengt oder antwortet unbrauchbar."""


def herdr(argv, timeout: float = 15.0) -> "tuple[int, str]":
    """(Exit, stdout) eines herdr-Aufrufs ohne Shell; Fehler, wenn herdr fehlt/haengt."""
    import herdr_bridge
    binary = herdr_bridge._binary()
    if binary is None:
        raise Fehler("kein herdr (HERDR_BIN_PATH)")
    res = herdr_bridge._pp_call(binary, list(argv), timeout)
    if res is None:
        raise Fehler(f"herdr {' '.join(argv[:2])}: Zeitlimit/Fehler")
    return res.returncode, res.stdout or ""


def schliessen(leisten: dict, schluessel) -> list:
    """Bereiche der Schluessel schliessen und aus `leisten` nehmen; nur eigene (Label
    `Dirigent `). Rueckgabe: [(schluessel, ws, ergebnis)]. Wirft nie."""
    out = []
    for key in list(schluessel):
        eintrag = leisten.pop(key, None)
        if not isinstance(eintrag, dict) or not eintrag.get("ws"):
            continue
        if not str(eintrag.get("label") or "").startswith(PRAEFIX):
            continue  # nicht vom Dienst angelegt: nur Zuordnung vergessen
        try:
            code, _out = herdr(["workspace", "close", eintrag["ws"]], 5)
            ergebnis = "ok" if code == 0 else f"fehler: herdr workspace close: Exit {code}"
        except Exception as exc:
            ergebnis = f"fehler: {exc}"[:200]
        out.append((key, eintrag["ws"], ergebnis))
    return out
