#!/usr/bin/env python3
"""`workflow.py neustarten <Adresse>` (#1757): ruhende Sitzung per `/restart` neu starten.

Claude Code lädt dabei die installierte Version und das Plugin; das Gespräch bleibt (`--resume`).
Das Modell wird nur bei Sitzungen neu aufgelöst, die mit einem Kurznamen (`--model opus|sonnet`)
gestartet wurden; sonst kann `/restart` das bisherige Modell festschreiben (#1760). Getippt wird nur, wenn die Sitzung ruht (done/idle) und die
Eingabezeile leer ist. Lehnt Claude Code ab, weil Remote Control verbunden ist, wird sie über
`/remote-control` getrennt; nach dem Neustart verbindet sie sich von selbst wieder
(`remoteControlAtStartup`). Adresse wie bei `melden`: `<t>` oder `<rechner>/<t>`."""

import json
import sys
import time

import herdr_kontext as hk
import leitstand_freigabe as lf
import melden

TAKT_S = 1.0
FRIST_S = 60.0
FERTIG = "Session resumed"
# Bringt der Neustart eine andere Version mit, steht statt FERTIG eine dieser Zeilen da (#1760).
ERFOLG = (FERTIG, "Successfully updated from", "Successfully downgraded from")
RC_SPERRE = "Can't restart while Remote Control is connected"
RC_GETRENNT = "Remote Control disconnected."
RC_MENUE = "Disconnect this session"


def _ziel(adr: str) -> "tuple[str, str] | None":
    """(SSH-Rechner oder "", Adresse für hc) nach dem Weg von `melden`; None ohne Weg."""
    if adr.count("/") > 1 or not all(melden._ADR.fullmatch(p) for p in adr.split("/")):
        return None
    praefix, _, t = adr.rpartition("/")
    praefix = praefix.lower()
    if not praefix or praefix in melden._eigene_namen():
        return "", t
    if name := melden._hc_name(praefix):
        return "", f"{name}/{t}"
    return next(((r, t) for r in melden._ssh_ziele(praefix)), None)


def _bild(r: str, t: str) -> str:
    return lf._lauf(r, ["read", t])


def _tippen(r: str, t: str, *tasten: str) -> None:
    lf._lauf(r, ["keys", t, *tasten])


def _befehl(r: str, t: str, text: str, schlafen, *marken: str) -> "str | None":
    """`text` tippen, Enter; erste Marke, deren Anzahl im Bild zunimmt, None nach FRIST_S."""
    vorher = {m: _bild(r, t).count(m) for m in marken}
    _tippen(r, t, *text)
    schlafen(TAKT_S)
    _tippen(r, t, "enter")
    for _ in range(int(FRIST_S / TAKT_S)):
        schlafen(TAKT_S)
        bild = _bild(r, t)
        for m in marken:
            if bild.count(m) > vorher[m]:
                return m
    return None


def _rc_trennen(r: str, t: str, schlafen) -> bool:
    """`/remote-control` öffnen, im Menü auf „Disconnect this session“ gehen, bestätigen."""
    if _befehl(r, t, "/remote-control", schlafen, RC_MENUE) is None:
        return False
    zeilen = [z.strip() for z in _bild(r, t).splitlines()]
    optionen = [i for i, z in enumerate(zeilen) if z.lstrip("❯ ").startswith(
        (RC_MENUE, "Show QR code", "Continue"))][-3:]
    gewaehlt = next((i for i in optionen if zeilen[i].startswith("❯")), None)
    ziel = next((i for i in optionen if zeilen[i].lstrip("❯ ").startswith(RC_MENUE)), None)
    if gewaehlt is None or ziel is None or gewaehlt < ziel:
        _tippen(r, t, "escape")
        return False
    vorher = _bild(r, t).count(RC_GETRENNT)
    _tippen(r, t, *(["up"] * (optionen.index(gewaehlt) - optionen.index(ziel))), "enter")
    for _ in range(int(FRIST_S / TAKT_S)):
        schlafen(TAKT_S)
        if _bild(r, t).count(RC_GETRENNT) > vorher:
            return True
    return False


def neustarten(adr: str, schlafen=None) -> "tuple[bool, str]":
    """(ok, Grund). Tippt nur bei ruhender Sitzung mit leerer Eingabezeile."""
    schlafen = schlafen or time.sleep
    ziel = _ziel(adr)
    if ziel is None:
        return False, f"{adr}: kein Weg (Adresse ungültig oder Rechner weder bei hc noch in leitstand.json)"
    r, t = ziel
    try:
        info = json.loads(lf._lauf(r, ["get", t, "--json"]))
        if not hk._ruhend(info if isinstance(info, dict) else {}):
            status = (info.get("status") or {}) if isinstance(info, dict) else {}
            return False, f"{adr} ruht nicht (Status {status.get('state', 'unbekannt')})"
        if hk.eingabe_art(_bild(r, t).encode()) != "leer":
            return False, f"{adr}: Eingabezeile nicht leer oder nicht lesbar"
        marke = _befehl(r, t, "/restart", schlafen, *ERFOLG, RC_SPERRE)
        if marke == RC_SPERRE:
            if not _rc_trennen(r, t, schlafen):
                return False, f"{adr}: Remote Control ließ sich nicht trennen"
            marke = _befehl(r, t, "/restart", schlafen, *ERFOLG)
    except (OSError, ValueError, lf.subprocess.SubprocessError) as e:
        return False, f"{adr}: {e}"
    if marke not in ERFOLG:
        return False, f"{adr}: kein „{FERTIG}“ nach /restart innerhalb {int(FRIST_S)} s"
    return True, adr


def main(args: list) -> int:
    if len(args) != 1:
        print("Usage: workflow.py neustarten <Adresse>", file=sys.stderr)
        return 1
    ok, grund = neustarten(args[0])
    print(("NEUGESTARTET=" if ok else "FEHLER=") + grund, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1
