#!/usr/bin/env python3
"""Rechner-Ausfall an den PO (#983), Regel ohne Modell.

Jeder Auftrag liefert die Erreichbarkeit aus `dirigent_dienst.ist_sammeln` (mobile,
ausgeschaltete und unbekannte Rechner sind dort entfernt, #963); sieht ein Auftrag einen Rechner,
gilt er als erreichbar. Am Laufende wertet `lauf` einmal mit `dirigent.ausfall_pruefen` aus (zwei
Laeufe in Folge, einmal je Ausfall); Zustand `ausfall.json` im Datenordner des Dienstes.
Kaputte Abfrage (eigener Rechner unerreichbar oder kein Ist): nichts senden, Zustand bleibt.
Versand: `<send.sh> infra broadcast high "<Betreff>" "<Text>"`, Pfad `OPENSPEC_DIRIGENT_MELDEN`,
sonst `~/claude-mq/send.sh`. Scheitert er, gilt der Ausfall nicht als gemeldet (Exit 1).
"""

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "ausfall.json"
SENDEN_STANDARD = "~/claude-mq/send.sh"
SENDEN_TIMEOUT_S = 30
AUFTRAG = {"schluessel": "ausfall"}


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def sammeln(wartend: dict, erreichbar) -> None:
    """Erreichbarkeit eines Auftrags in `wartend["rechner"]` einbringen (sieht einer, gilt er)."""
    s = wartend.setdefault("rechner", {"ist": False, "erreichbar": {}})
    s["ist"] = True
    for r, ok in (erreichbar or {}).items():
        s["erreichbar"][r] = bool(s["erreichbar"].get(r)) or bool(ok)


def nachricht(namen: list) -> "tuple[str, str]":
    liste = ", ".join(sorted(namen))
    return (f"Rechner ausgefallen: {liste}",
            f"Seit zwei Prüfungen nicht erreichbar: {liste}. "
            "Der Dirigent startet dort keine neuen Aufgaben.")


def senden(betreff: str, text: str) -> "tuple[bool, str]":
    pfad = os.path.expanduser(os.environ.get("OPENSPEC_DIRIGENT_MELDEN") or SENDEN_STANDARD)
    try:
        res = subprocess.run([pfad, "infra", "broadcast", "high", betreff, text],
                             stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             errors="replace", timeout=SENDEN_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:150]}"
    if res.returncode != 0:
        zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
        return False, f"Exit {res.returncode}: {zeile[:150]}"
    return True, "ok"


def _zustand_lesen() -> dict:
    """`ausfall.json`; ungueltige Eintraege fallen weg (kein dauerhafter Fehler)."""
    roh = _dd()._lesen(ABLAGE, {})
    return {r: e for r, e in (roh if isinstance(roh, dict) else {}).items()
            if isinstance(e, dict) and type(e.get("runden")) is int
            and isinstance(e.get("gemeldet"), bool)}


def _auswerten(erreichbar: dict, jetzt: float) -> bool:
    import dirigent
    dd = _dd()
    alt = _zustand_lesen()
    zustand = {r: e for r, e in alt.items() if r in erreichbar}  # ungesehene bleiben stehen
    neu = dirigent.ausfall_pruefen(zustand, sorted(r for r, ok in erreichbar.items() if not ok))
    zustand = dict({r: e for r, e in alt.items() if r not in erreichbar}, **zustand)
    ok = True
    if neu:
        ok, grund = senden(*nachricht(neu))
        if not ok:  # nicht gemeldet: der naechste Lauf versucht es erneut
            for r in neu:
                zustand[r]["gemeldet"] = False
        dd._log(AUFTRAG, {"art": "melden_ausfall", "rechner": sorted(neu)},
                "ok" if ok else f"fehler: {grund}", jetzt)
    dd._schreiben(ABLAGE, zustand)
    return ok


def lauf(sammel: "dict | None", jetzt: float) -> bool:
    """Einmal je Lauf nach allen Auftraegen. Wirft nie; False bei gescheitertem Versand."""
    dd = _dd()
    try:
        erreichbar = dict((sammel or {}).get("erreichbar") or {})
        if not (sammel or {}).get("ist") or erreichbar.get(dd.eigener_rechner()) is False:
            dd._log(AUFTRAG, {"art": "ausfall"},
                    "Abfrage unvollständig (kein Ist oder eigener Rechner unerreichbar), "
                    "keine Auswertung", jetzt)
            return True
        return _auswerten(erreichbar, jetzt)
    except Exception as exc:
        dd._log(AUFTRAG, {"art": "ausfall"},
                f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False
