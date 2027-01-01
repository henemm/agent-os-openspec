#!/usr/bin/env python3
"""Leitstand-Warte-Hinweis (Stop-Hook): haelt veraltete Warte-Hinweise an (#1459).

Nennt die Antwort eines Leitstands (Label `openspec.rolle` = `leitstand`) ein
Terminal als wartend, in einer `❗ Du:`-Zeile oder im Satz „wartet auf
dich/deine Antwort/dein approved“, fragt der Hook dessen Status per `hc get`
ab. Ist der Status lesbar und weder `blocked` noch `waiting`, haelt er die
Antwort per Exit 2 an.

Ebenso haelt er einen Zug an, der nur Offenes meldet, ohne dass jemand daran arbeitet
oder der PO gefragt ist, und haelt offene Fragen an den PO fest (leitstand_po.py, #1763).

TRAGENDE ANFORDERUNG IST FAIL-OPEN: jeder Fehler, jeder unlesbare Status und
jede andere Umgebung endet mit Exit 0.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from hook_utils import setup_path
setup_path()

import herdr_env  # noqa: E402
from hook_utils import adopt_payload_cwd, block  # noqa: E402

ADRESSE_RE = re.compile(r"\b(?:[\w.-]+/)?t\d+[a-z0-9]*\b")
WARTE_RE = re.compile(r"❗\s*Du:|wartet auf (?:dich|deine Antwort|dein approved)", re.I)
WARTEND = {"blocked", "waiting"}


def _hc_get(adr: str):
    """`hc get <adr> --json` als dict oder None (Fehler, unlesbar)."""
    try:
        lokal = Path.home() / ".local" / "bin" / "hc"
        hc = str(lokal) if lokal.exists() else (herdr_env.hc_binary() or "hc")
        r = subprocess.run([hc, "get", adr, "--json"], capture_output=True, text=True,
                           errors="replace", timeout=3, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            return None
        daten = json.loads(r.stdout)
        return daten if isinstance(daten, dict) else None
    except Exception:
        return None


def _status(daten) -> "str | None":
    if not isinstance(daten, dict):
        return None
    status = daten.get("status")
    if isinstance(status, dict):
        status = status.get("state")
    return status if isinstance(status, str) and status else None


def _ist_leitstand(ich=None) -> bool:
    """`ich`: schon gelesenes `hc get` des eigenen Terminals."""
    if herdr_env.umgebung() != "hc":
        return False
    daten = ich or _hc_get(herdr_env.hc_terminal() or "")
    labels = daten.get("labels") if isinstance(daten, dict) else None
    return isinstance(labels, dict) and labels.get("openspec.rolle") == "leitstand"


def wartend_genannt(text: str) -> "list[str]":
    """Terminal-Adressen aus Zeilen mit Warte-Hinweis, in Reihenfolge, eindeutig."""
    gefunden = []
    for zeile in text.splitlines():
        if WARTE_RE.search(zeile):
            for adr in ADRESSE_RE.findall(zeile):
                if adr not in gefunden:
                    gefunden.append(adr)
    return gefunden


def nicht_mehr_wartend(text: str) -> "list[str]":
    veraltet = []
    for adr in wartend_genannt(text):
        status = _status(_hc_get(adr))
        if status is not None and status not in WARTEND:
            veraltet.append(f"{adr} ({status})")
    return veraltet


def nicht_auffindbar(text: str) -> "list[str]":
    """Noch wartende Sitzungen ohne Ticket (Label `openspec.ticket`, sonst `#N` im Namen).

    Das Cockpit am Arbeitsrechner des PO zeigt Sitzungen aller Rechner, ordnet sie aber
    nur ueber das Ticket ein; ohne Ticket und Namen kann er sie nicht finden (#1478).
    """
    lose = []
    for adr in wartend_genannt(text):
        daten = _hc_get(adr)
        labels = daten.get("labels") if isinstance(daten, dict) else None
        if _status(daten) not in WARTEND or not isinstance(labels, dict):
            continue
        name = daten.get("name") if isinstance(daten.get("name"), str) else ""
        if not labels.get("openspec.ticket") and not re.search(r"#\d+", name):
            lose.append(adr)
    return lose


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(payload, dict):
        sys.exit(0)
    adopt_payload_cwd(payload)
    text, term = payload.get("last_assistant_message"), herdr_env.hc_terminal() or ""
    if not isinstance(text, str):
        sys.exit(0)
    genannt = not payload.get("stop_hook_active") and bool(wartend_genannt(text))
    offenes = _offenes_betrifft(term, text)
    if not (genannt or offenes) or not _ist_leitstand():
        sys.exit(0)
    gruende = _hinweise(text) if genannt else []
    halt = _offenes(term, text, payload) if offenes else None
    if gruende or halt:
        block("\n".join(gruende + ([halt] if halt else [])))


def _offenes_betrifft(term: str, text: str) -> bool:
    try:
        import leitstand_po
        return bool(term) and leitstand_po.betrifft(term, text)
    except Exception:
        return False


def _offenes(term: str, text: str, payload: dict) -> "str | None":
    """#1763: offene Frage an den PO festhalten, Stillstand anhalten. Fail-open."""
    try:
        import leitstand_po
        import leitstand_warten
        import leitstand_wecken
        ich = _hc_get(term)
        leitstand_po.zuordnen(term, leitstand_warten.projektnamen(ich))
        leitstand_wecken.auswerten(term, payload)
        return leitstand_po.zugende(
            term, text, payload,
            lambda: leitstand_wecken.eben_geweckt(leitstand_po.lies(term)) or leitstand_warten.projekt_arbeitet(ich, term)
        ) or leitstand_wecken.zugende(term, text, payload)
    except Exception:
        return None


def _hinweise(text: str) -> "list[str]":
    gruende = []
    veraltet = nicht_mehr_wartend(text)
    if veraltet:
        gruende.append(
            "LEITSTAND-PRÜFUNG: Sitzung " + ", ".join(veraltet) + " wartet nicht mehr, "
            "Hinweis streichen. Schreib die Antwort ohne diesen Warte-Hinweis neu."
        )
    lose = nicht_auffindbar(text)
    if lose:
        gruende.append(
            "LEITSTAND-PRÜFUNG: Sitzung " + ", ".join(lose) + " hat kein Ticket und keinen Namen "
            "mit #Nummer; der PO findet sie im Cockpit nicht. Setz zuerst "
            "`hc label <Terminal> openspec.ticket=<N>` (sie erscheint dann unter „Braucht dich“ "
            "auf seinem Rechner) und nenn im Hinweis Ticket und Rechner, oder gib die Spec selbst "
            "frei (#1368). Schreib die Antwort neu."
        )
    return gruende


if __name__ == "__main__":
    code = 0
    try:
        main()
    except SystemExit as ende:
        code = ende.code or 0
    except Exception:
        pass
    sys.stderr.flush()
    os._exit(code)  # eine hängende Abfrage eines anderen Rechners hält das Zugende nicht auf
