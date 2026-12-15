#!/usr/bin/env python3
"""Seitenleiste je Dirigent-Auftrag in einem eigenen herdr-Bereich (#922).

Der Dienst laeuft unter Cron ohne `HERDR_WORKSPACE_ID`/`HERDR_PANE_ID`; je Auftrag legt er
deshalb einen eigenen Arbeitsbereich an (`workspace create --label "Dirigent ..."`) und merkt
sich die Zuordnung Auftragsschluessel -> {ws, pane, label} in `zustand.json` unter `leisten`.
Geschlossen werden nur Bereiche aus dieser Zuordnung mit Label `Dirigent ` (nie fremde).

Austauschbare I/O-Stelle (Modulattribut, zur Laufzeit nachgeschlagen): `herdr(argv, timeout)`.
herdr wird wie beim Fernstart ueber `HERDR_BIN_PATH` gefunden (`herdr_bridge._binary`).
"""

import json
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


def _ergebnis(argv) -> dict:
    was = " ".join(argv[:2])
    code, out = herdr(argv)
    if code != 0:
        raise Fehler(f"herdr {was}: Exit {code}")
    try:
        result = json.loads(out)["result"]
    except (ValueError, KeyError, TypeError):
        result = None
    if not isinstance(result, dict):
        raise Fehler(f"herdr {was}: keine JSON-Antwort")
    return result


def label(auftrag: dict) -> str:
    """`Dirigent <Kurzform des Auftragsschluessels>`."""
    if auftrag.get("art") == "epic":
        return f"{PRAEFIX}Epic {auftrag['repo']} #{auftrag['epic']}"
    glieder = auftrag.get("glieder") or []
    erstes = f"{glieder[0]['repo']} #{glieder[0]['n']}" if glieder else "?"
    return f"{PRAEFIX}Kette {erstes}" + (f" +{len(glieder) - 1}" if len(glieder) > 1 else "")


def argumente(auftrag: dict) -> list:
    """Skript-Argumente: `--neu --epic '<Repo> #N'` bzw. `--neu '<Repo> #N' ...`. #919: mit
    offener Abschluss-Sitzung zusaetzlich der Filter `'<Repo> #N:Abschluss'` (Eintrag
    „Abschluss #N")."""
    if auftrag.get("art") == "epic":
        epic = f"{auftrag['repo']} #{int(auftrag['epic'])}"
        return ["--neu", "--epic", epic] + ([f"{epic}:Abschluss"]
                                             if auftrag.get("abschluss") else [])
    return ["--neu"] + [f"{g['repo']} #{int(g['n'])}" for g in auftrag.get("glieder") or []]


def _vorhanden() -> "set | None":
    """IDs der Arbeitsbereiche; None, wenn herdr keine Liste liefert (Zuordnung bleibt)."""
    liste = _ergebnis(["workspace", "list"]).get("workspaces")
    if not isinstance(liste, list):
        return None
    return {w.get("workspace_id") for w in liste if isinstance(w, dict)}


def bereich(auftrag: dict, leisten: dict, cwd: str) -> "tuple[dict, bool]":
    """(Eintrag {ws, pane, label}, neu angelegt); vorhandener Bereich wird wiederverwendet.
    Wirft bei herdr-Fehlern; `leisten` wird bei Neuanlage ergaenzt."""
    alt = leisten.get(auftrag["schluessel"])
    if isinstance(alt, dict) and alt.get("ws") and alt.get("pane"):
        ids = _vorhanden()
        if ids is None or alt["ws"] in ids:
            return alt, False
    text = label(auftrag)
    result = _ergebnis(["workspace", "create", "--cwd", str(cwd), "--label", text,
                        "--no-focus"])
    ws = (result.get("workspace") or {}).get("workspace_id")
    pane = (result.get("root_pane") or {}).get("pane_id")
    if not ws or not pane:
        if ws:
            herdr(["workspace", "close", ws], 5)
        raise Fehler("herdr workspace create ohne workspace_id/pane_id")
    eintrag = {"ws": ws, "pane": pane, "label": text}
    leisten[auftrag["schluessel"]] = eintrag
    return eintrag, True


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
