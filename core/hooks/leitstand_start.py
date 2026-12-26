#!/usr/bin/env python3
"""Leitstand startet selbst, wenn eine Sitzung wartet (Issue #1381).

`leitstand_start.py sicherstellen --projekt <repo> [--ordner <abs> --ziel <iMac|MacBook|Server>]
[--auftrag-zusatz <text>] [--entprellen]`: laeuft auf keinem Rechner (eigener und
~/.openspec/leitstand.json) ein Leitstand des Projekts, startet es genau einen ohne Fenster
(`hc run --bg --no-parent --keep`) auf dem Rechner, den `sitzung-starten.sh --ort` nennt.
Claim je Projekt auf dem Zielrechner (mkdir, 120 s), je Entscheidung eine Logzeile in
~/.claude/openspec-leitstand/selbststart.log, Ausgabe `ERGEBNIS=<...>`, Exit immer 0.
"""

import argparse
import os
import shlex
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

import leitstand_warten as lw  # noqa: E402

SSH_NAME = {"iMac": "imac", "MacBook": "mbp", "Server": "rennwienix"}
ENTPRELL_S = 60
AGENT_JSON = '"$HOME/.config/herdr-core/leitstand-agent.json"'
ORT_PFADE = ("~/Developer/henemm-infra/scripts/sitzung-starten.sh",
             "~/henemm-infra/scripts/sitzung-starten.sh")
CLAIM_PY = r"""
import os, sys, time
d = os.path.expanduser("~/.openspec/leitstand-start")
l = os.path.join(d, sys.argv[2] + ".lock")
if sys.argv[1] == "frei":
    try:
        os.rmdir(l)
    except OSError:
        pass
    sys.exit(0)
os.makedirs(d, exist_ok=True)
for _ in range(2):
    try:
        os.mkdir(l)
        sys.exit(0)
    except FileExistsError:
        pass
    try:
        if time.time() - os.stat(l).st_mtime <= 120:
            sys.exit(3)
        weg = "%s.alt-%d" % (l, os.getpid())
        os.rename(l, weg)  # atomar: nur ein Aufruf uebernimmt den verwaisten Claim
        if time.time() - os.stat(weg).st_mtime <= 120:  # inzwischen frisch: zurueck
            os.rename(weg, l)
            sys.exit(3)
        os.rmdir(weg)
    except (FileNotFoundError, OSError):
        pass
sys.exit(3)
"""


class Ende(Exception):
    def __init__(self, ergebnis: str, grund: str):
        super().__init__(grund)
        self.ergebnis, self.grund = ergebnis, grund


def eigen() -> str:
    """Eigener Rechner: OPENSPEC_LEITSTAND_EIGEN, sonst nach dem Rechnernamen."""
    wert = os.environ.get("OPENSPEC_LEITSTAND_EIGEN", "")
    if wert in SSH_NAME:
        return wert
    name = socket.gethostname().lower()
    return "MacBook" if "macbook" in name else "iMac" if "imac" in name else "Server"


def _auf(host: str, befehl: str, timeout: float = 30):
    """Shell-Befehl auf dem eigenen Rechner (host leer) oder per ssh."""
    argv = lw.SSH + [host, befehl] if host else ["sh", "-c", befehl]
    return subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=timeout, stdin=subprocess.DEVNULL)


# #1673: ohne Fenster gestartete Sitzungen erben sonst einen kurzen PATH (Hooks fänden nur Python 3.9)
PFAD_VOLL = '"/opt/homebrew/bin:/usr/local/bin:$PATH"'


def startbefehl(projekt: str, ordner: str, auftrag: str, space: str,
                hc: str = "~/.local/bin/hc") -> str:
    """Shell-Befehl fuer den Start ohne Fenster; die Agent-JSON liest er auf dem Ziel."""
    q = shlex.quote
    return (f"{hc} run --bg --no-parent --keep --label {q('herdr.space=' + space)} "
            f"--label openspec.rolle=leitstand --label {q('openspec.projekt=' + projekt)} "
            f"--cwd {q(ordner)} -- env PATH={PFAD_VOLL} claude --agents \"$(cat {AGENT_JSON})\" "
            f"--agent leitstand {q(auftrag)}")


def _passt(host: str, t: dict, ziel: str) -> bool:
    labels = t.get("labels") if isinstance(t.get("labels"), dict) else {}
    label = lw.projekt_von(labels, "")
    if label:
        return label == ziel
    adr, g = t.get("address"), {}
    if isinstance(adr, str) and lw.ADRESSE_RE.fullmatch(adr):
        try:
            g = lw._hc(host, ["get", adr, "--json"])
            g = g if isinstance(g, dict) else {}
        except (OSError, ValueError, subprocess.SubprocessError):
            g = {}
    return lw.projekt_von(g.get("labels"), g.get("cwd") or t.get("cwd")) == ziel


def erkennen(projekt: str) -> None:
    """Wirft Ende(vorhanden | nicht-erreichbar), wenn kein Start erlaubt ist."""
    ziel, aus = lw._norm(projekt), []
    eigen_ssh = SSH_NAME[eigen()]
    for host in [""] + [r for r in lw.rechner_liste() if r != eigen_ssh]:
        try:
            daten = lw._hc(host, ["ls", "--label", "openspec.rolle=leitstand", "--json"])
            terms = daten.get("terminals") if isinstance(daten, dict) else None
            if not isinstance(terms, list):
                raise OSError("hc ls: keine Terminals")
        except (OSError, ValueError, subprocess.SubprocessError):
            aus.append(host or "eigener Rechner")
            continue
        for t in terms:
            if isinstance(t, dict) and _passt(host, t, ziel):
                raise Ende("vorhanden", f"Leitstand {host or 'lokal'}/{t.get('address')}")
    if aus:
        raise Ende("nicht-erreichbar", "nicht erreichbar: " + ", ".join(aus))


def ort(projekt: str) -> "tuple[str, str]":
    """(ZIEL, ORDNER) laut sitzung-starten.sh --ort; sonst Ende(kein-ort)."""
    skript = os.environ.get("OPENSPEC_ORTSKRIPT") or next(
        (p for p in map(os.path.expanduser, ORT_PFADE) if os.access(p, os.X_OK)), "")
    befehl = shlex.join([skript, "--ort", projekt]) if skript else \
        f"{ORT_PFADE[1]} --ort {shlex.quote(projekt)}"
    r = _auf("" if skript else SSH_NAME["Server"], befehl)
    werte = dict(z.split("=", 1) for z in r.stdout.splitlines() if "=" in z)
    ziel, ordner = werte.get("ZIEL", "").strip(), werte.get("ORDNER", "").strip()
    if r.returncode != 0 or ziel not in SSH_NAME or not ordner:
        raise Ende("kein-ort", f"Ort: ZIEL={ziel or 'keins'} (Exit {r.returncode})")
    return ziel, ordner


def _claim(host: str, art: str, projekt: str) -> int:
    py = sys.executable if not host else "python3"
    return _auf(host, shlex.join([py, "-c", CLAIM_PY, art, projekt])).returncode


def starten(projekt: str, ziel: str, ordner: str, auftrag: str) -> str:
    host = "" if ziel == eigen() else SSH_NAME[ziel]
    code = _claim(host, "nimm", projekt)
    if code == 3:
        raise Ende("anderer-startet", f"Claim auf {ziel} belegt")
    if code != 0:
        raise Ende("fehler", f"Claim auf {ziel}: Exit {code}")
    try:
        erkennen(projekt)
        if _auf(host, f"test -s {AGENT_JSON}").returncode != 0:
            raise Ende("fehler", f"leitstand-agent.json fehlt auf {ziel}")
        hc = "~/.local/bin/hc"
        if not host and not (Path.home() / ".local" / "bin" / "hc").exists():
            hc = shlex.quote(lw.herdr_env.hc_binary() or "hc")
        space = "sp" + uuid.uuid4().hex
        r = _auf(host, startbefehl(projekt, ordner, auftrag, space, hc), timeout=60)
        if r.returncode != 0:
            raise Ende("fehler", f"hc run auf {ziel}: Exit {r.returncode}")
        terms = lw._hc(host, ["ls", "--label", f"herdr.space={space}", "--json"]).get("terminals")
        if not terms:
            raise Ende("fehler", f"Start auf {ziel} nicht nachweisbar ({space})")
        return f"auf {ziel} in {ordner} ({space})"
    finally:
        try:
            _claim(host, "frei", projekt)
        except (OSError, subprocess.SubprocessError):
            pass  # Freigabe gescheitert: Claim verwaist nach 120 s, Ergebnis bleibt


def entprellt(projekt: str) -> bool:
    """True, wenn fuer das Projekt vor weniger als 60 s geprueft wurde; sonst Stempel setzen."""
    stempel = Path.home() / ".openspec" / "leitstand-start" / f"{projekt}.pruefung"
    try:
        if time.time() - stempel.stat().st_mtime < ENTPRELL_S:
            return True
    except OSError:
        pass
    stempel.parent.mkdir(parents=True, exist_ok=True)
    stempel.touch()
    os.utime(stempel)
    return False


def loggen(projekt: str, ergebnis: str, grund: str) -> None:
    try:
        pfad = lw._ordner() / "selbststart.log"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        zeit = datetime.now().astimezone().isoformat(timespec="seconds")
        zeile = f"{zeit} {lw._sauber(projekt, 80)} {ergebnis} {lw._sauber(grund, 300) or '-'}\n"
        with open(pfad, "a", encoding="utf-8") as fh:
            fh.write(zeile)
    except OSError:
        pass


def sicherstellen(a) -> None:
    """Wirft immer Ende mit Ergebnis und Grund."""
    erkennen(a.projekt)
    ziel, ordner = (a.ziel, a.ordner) if a.ziel and a.ordner else ort(a.projekt)
    auftrag = (f"Leitstand für das Projekt {a.projekt}, automatisch gestartet (Selbststart "
               f"#1381), weil eine Sitzung wartet. {a.auftrag_zusatz or ''}").strip()
    raise Ende("gestartet", starten(a.projekt, ziel, ordner, auftrag))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("befehl", choices=("sicherstellen",))
    p.add_argument("--projekt", required=True)
    p.add_argument("--ordner")
    p.add_argument("--ziel", choices=tuple(SSH_NAME))
    p.add_argument("--auftrag-zusatz", default="")
    p.add_argument("--entprellen", action="store_true")
    projekt = "?"
    try:
        a = p.parse_args(argv)
        projekt = a.projekt
        if not lw.RECHNER_RE.fullmatch(projekt):
            raise Ende("fehler", "ungueltiger Projektname")
        if a.entprellen and entprellt(projekt):
            return 0
        sicherstellen(a)
    except Ende as e:
        ergebnis, grund = e.ergebnis, e.grund
    except BaseException as e:  # fail-open: auch argparse-SystemExit
        ergebnis, grund = "fehler", f"{type(e).__name__}: {e}"
    loggen(projekt, ergebnis, grund)
    print(f"ERGEBNIS={ergebnis}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
