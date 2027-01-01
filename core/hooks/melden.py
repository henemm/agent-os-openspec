#!/usr/bin/env python3
"""`workflow.py melden <Adresse> "<Text>"` (#1593): Meldung an eine Sitzung, auch auf einem anderen Rechner.

Adresse `<t>` oder `<rechner>/<t>`. Weg: eigener Rechner lokal, von hc gekannter Rechner per
`hc send`, sonst per SSH-Ziel aus ~/.openspec/leitstand.json mit selbst geschriebenem Umschlag."""

import json
import os
import re
import socket
import subprocess
import sys

import leitstand_freigabe as lf  # Hook-Ordner liegt im sys.path der Aufrufer
import leitstand_warten as lw

_ADR = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")


def _host() -> str:
    return socket.gethostname().split(".")[0].lower()


def _eigene_namen() -> set:
    """Alle Kurznamen dieses Rechners (#1666): gethostname, `hostname -s`, LocalHostName; klein."""
    namen = {_host()}
    for cmd in (["hostname", "-s"], ["scutil", "--get", "LocalHostName"]):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL)
            if r.returncode == 0 and r.stdout.strip():
                namen.add(r.stdout.strip().split(".")[0].lower())
        except (OSError, subprocess.SubprocessError):
            continue
    return namen


def _hc_name(praefix: str) -> str:
    """hc-Name zum Präfix (Name oder Hostname), "" wenn hc den Rechner nicht kennt. hc versteht nur Namen (#1702)."""
    try:
        daten = json.loads(lf._lauf("", ["machine", "ls", "--json"]))
        maschinen = [x for x in daten.get("machines") or [] if isinstance(x, dict) and x.get("name")]
    except (OSError, ValueError, AttributeError, lf.subprocess.SubprocessError):
        return ""
    for feld in ("name", "host"):
        for x in maschinen:
            if str(x.get(feld) or "").lower() == praefix:
                return str(x["name"])
    return ""


def _ssh_ziele(praefix: str):
    for r in lw.rechner_liste():
        try:
            if r.lower() == praefix or lf._hostname(r, 5) == praefix:
                yield r
        except (OSError, lf.subprocess.SubprocessError):
            continue


def senden(adr: str, text: str) -> "tuple[bool, str]":
    """(ok, Grund). Wählt den Weg nach Rechnerpräfix der Adresse."""
    if not text or not adr or not all(_ADR.fullmatch(p) for p in adr.split("/")) or adr.count("/") > 1:
        return False, f"Adresse {adr!r} oder Text ungültig"
    praefix, _, t = adr.rpartition("/")
    praefix = praefix.lower()
    versucht = []
    wege = []
    if not praefix or praefix in _eigene_namen():
        wege.append(("", ["send", "--force", t, text], "lokal"))
    elif name := _hc_name(praefix):
        wege.append(("", ["send", "--force", f"{name}/{t}", text], "hc"))
    else:
        term = os.environ.get("HC_TERMINAL_ID", "")
        inhalt = text if (not term or "<hc" in text or "</hc" in text) \
            else f'<hc from="{_host()}/{term}">{text}</hc>'
        wege += [(r, ["send", "--force", t, inhalt], f"ssh {r}") for r in _ssh_ziele(praefix)]
    if not wege:  # #1680: `imac` meint den eigenen Rechner `imacm4`, wenn sonst kein Weg bekannt ist
        if len(praefix) >= 3 and any(n.startswith(praefix) for n in _eigene_namen()):
            wege.append(("", ["send", "--force", t, text], "lokal"))
    for rechner, args, name in wege:
        try:
            lf._lauf(rechner, args, 10)
            return True, name
        except (OSError, lf.subprocess.SubprocessError) as e:
            versucht.append(f"{name}: {e}")
    return False, f"{adr} nicht erreichbar ({'; '.join(versucht) or 'kein Weg: Rechner weder bei hc noch in leitstand.json'})"


def main(args: list) -> int:
    if len(args) != 2:
        print('Usage: workflow.py melden <Adresse> "<Text>"', file=sys.stderr)
        return 1
    ok, grund = senden(args[0], args[1])
    print(("GEMELDET=" if ok else "FEHLER=") + grund, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1
