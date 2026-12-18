#!/usr/bin/env python3
"""Statusmeldung des neuen Dirigenten (#1151): Gruende, warum er den PO braucht, als OSC 7501
an die Herdr-App ("Needs you"), und Eingabezeilen aus seinem Terminal. Rein bis auf Ein-/Ausgabe;
die Gruende liegen in `zustand["gruende"]` (siehe dirigent_herdr.runde)."""
import base64
import os
import sys

FRIST_S = 15 * 60  # Ruhe eigener Sitzungen, nichts startbar, unlesbar
HAENGT_S = 3 * 3600  # `working` ohne Statuswechsel
FRAGE_MAX = 300


def osc(state: str, msg: str) -> str:
    """OSC 7501; `blocked` immer als Frage (steht unter "Needs you")."""
    kind = ":kind=question" if state == "blocked" else ""
    b64 = base64.b64encode(msg.encode("utf-8")).decode("ascii")
    return f"\x1b]7501;state={state}{kind}:app=openspec:msg={b64}\x1b\\"


def _strom():
    """Ausgabestrom nur, wenn er ein Terminal ist."""
    try:
        return sys.stdout if sys.stdout.isatty() else None
    except (AttributeError, ValueError, OSError):
        return None


class Melder:
    """Sendet eine Meldung nur, wenn sie sich geaendert hat."""

    def __init__(self):
        self.letzte = None

    def melden(self, state: str, msg: str) -> bool:
        if (state, msg) == self.letzte:
            return False
        self.letzte = (state, msg)
        strom = _strom()
        if strom is not None:
            strom.write(osc(state, msg))
            strom.flush()
        return True


def status(gruende: list, repo: str, epic: int) -> "tuple[str, str]":
    if not gruende:
        return "working", f"{repo}#{epic}: läuft"
    return "blocked", f"{repo}#{epic}: " + "; ".join(gruende)


def eingabe_fd() -> "int | None":
    """Eingabe zaehlt nur vom Terminal (nicht aus Pipe oder Test)."""
    try:
        return sys.stdin.fileno() if sys.stdin.isatty() else None
    except (AttributeError, ValueError, OSError):
        return None


def zeile_lesen(fd: int) -> bool:
    """Liest, was getippt wurde (direkt oder per `hc send`); False am Ende der Eingabe."""
    try:
        return bool(os.read(fd, 65536))
    except OSError:
        return False


def zeile_abwarten() -> bool:
    """Blockiert bis zu einer Zeile; ohne Terminal-Eingabe sofort False."""
    fd = eingabe_fd()
    return False if fd is None else zeile_lesen(fd)


def quittieren(zustand: dict, jetzt: float) -> None:
    """Eine getippte Zeile: aufgegebene Aufgaben duerfen neu starten, Fristen beginnen neu."""
    starts = zustand.setdefault("starts", {})
    for n in zustand.get("aufgegeben") or ():
        starts.pop(n, None)
    zustand["aufgegeben"] = set()
    zustand["quittiert"] = jetzt


def abgelaufen(zustand: dict, schluessel: str, gilt: bool, jetzt: float) -> bool:
    """True, wenn `gilt` seit FRIST_S ununterbrochen (und seit der letzten Zeile) zutrifft."""
    seit = zustand.setdefault("seit", {})
    if not gilt:
        seit.pop(schluessel, None)
        return False
    beginn = max(seit.setdefault(schluessel, jetzt), zustand.get("quittiert", 0))
    return jetzt - beginn >= FRIST_S


def _frage(n, adr, st: dict) -> str:
    text = str(st.get("msg") or "").removeprefix("answer:").strip()
    if len(text) > FRAGE_MAX:
        text = text[:FRAGE_MAX - 1] + "…"
    art = "fragt" if st.get("state") == "blocked" else "meldet einen Fehler"
    return f"#{n} {art} im Terminal {adr}" + (f": {text}" if text else "")


def gruende(zustand: dict, jetzt: float, sitzungen: list, aufgegeben: list, leer: bool) -> list:
    """Gruende fuer `blocked`. `sitzungen`: [(n, info, eigen, offen)] zu Aufgaben des Epics.
    Fragen aller, Ruhe und Haenger nur eigener Sitzungen."""
    out, ruhe_alt, ruhe = [], zustand.get("ruhe", {}), {}
    quittiert = zustand.get("quittiert", 0)
    for n, info, eigen, offen in sitzungen:
        adr = info.get("address")
        st = info.get("status") if isinstance(info.get("status"), dict) else {}
        ms = info.get("status_ms")
        if st.get("state") in ("blocked", "error"):
            out.append(_frage(n, adr, st))
        elif eigen and offen and st.get("state") in ("idle", "done"):
            ruhe[adr] = ruhe_alt.get(adr, jetzt)  # done -> idle setzt nicht zurueck
            if jetzt - max(ruhe[adr], quittiert) >= FRIST_S:
                out.append(f"#{n} ruht seit 15 Minuten im Terminal {adr}, Aufgabe noch offen")
        elif (eigen and st.get("state") == "working" and isinstance(ms, (int, float))
              and jetzt - max(ms / 1000, quittiert) >= HAENGT_S):
            out.append(f"#{n} arbeitet seit über 3 Stunden ohne Statuswechsel im Terminal "
                       f"{adr}: hängt vermutlich")
    zustand["ruhe"] = ruhe
    out += [f"#{n} startet nach mehreren Versuchen nicht; eine Zeile hier versucht es neu"
            for n in aufgegeben]
    if abgelaufen(zustand, "leer", leer and not aufgegeben, jetzt):
        out.append("im Epic ist seit 15 Minuten keine Aufgabe startbar "
                   "(Vorgänger, offener PR, zurückgestellt oder fremd belegt)")
    return out
