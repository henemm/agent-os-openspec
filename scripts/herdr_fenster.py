#!/usr/bin/env python3
"""Prüffenster für die Herdr-App (#1772): echte Klicks und Tasten auf einem virtuellen Bildschirm.

Von jedem Rechner:  python3 scripts/herdr_fenster.py starten <schritte.txt> [--ziel ordner]
  startet einen Lauf auf einem GitHub-Rechner mit dem gepushten Stand des aktuellen Branches, wartet
  und holt Bilder und Protokoll. Exit 0 = alle Prüfungen bestanden. Das Repo ist öffentlich: nur
  erfundene Daten, keine Zugangsdaten.
Dort (nur Linux, nie auf einem Mac, #1514):  python3 scripts/herdr_fenster.py spielen <schritte.txt>

Schritte je Zeile, `#` leitet Kommentare ein:
  bild <name>                 Bildschirm als <name>.png (1600x1000, Fenster ab 161,117)
  klick [super|ctrl] <x> <y>  echter Mausklick, wahlweise mit gehaltener Taste
  taste <kürzel>              echter Tastendruck, z. B. super+shift+i
  tippe <text>                Text tippen
  warte <sekunden>
  tue <args>                  herdr-app do <args>
  shell <befehl>              Vorbereitung in der Wegwerf-Umgebung
  pruefe <befehl>             muss binnen 15 s gelingen, sonst ist der Lauf rot
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ABLAUF = "herdr-fenster.yml"
PRUEFFRIST = 15


def lauf(befehl, pruefen=True):
    print("+", befehl if isinstance(befehl, str) else shlex.join(befehl), flush=True)
    r = subprocess.run(befehl, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    if r.stdout.strip():
        print(r.stdout.strip()[:4000], flush=True)
    if pruefen and r.returncode:
        raise RuntimeError(f"Schritt fehlgeschlagen ({r.returncode})")
    return r


def fenster():
    r = subprocess.run(["xdotool", "search", "--onlyvisible", "--class", "herdr"], text=True, capture_output=True)
    return r.stdout.split()


def pruefe(befehl):
    ende = time.time() + PRUEFFRIST
    while True:
        if lauf(["bash", "-uo", "pipefail", "-c", befehl], pruefen=False).returncode == 0:
            print("PRÜFUNG OK:", befehl, flush=True)
            return
        if time.time() >= ende:
            raise RuntimeError(f"PRÜFUNG ROT: {befehl}")
        time.sleep(1)


def klick(rest):
    *halten, x, y = rest.split()
    lauf(["xdotool", "mousemove", x, y])
    time.sleep(0.3)
    try:
        for taste in halten:
            lauf(["xdotool", "keydown", taste])
        lauf(["xdotool", "click", "1"])
    finally:
        for taste in halten:
            lauf(["xdotool", "keyup", taste])
    time.sleep(1)


def schritt(zeile, ziel):
    wort, _, rest = zeile.partition(" ")
    rest = rest.strip()
    if wort == "bild":
        lauf(["import", "-window", "root", str(ziel / f"{Path(rest).name}.png")])
    elif wort == "klick":
        klick(rest)
    elif wort == "taste":
        lauf(["xdotool", "key", rest])
        time.sleep(1)
    elif wort == "tippe":
        lauf(["xdotool", "type", "--delay", "40", rest])
        time.sleep(0.5)
    elif wort == "warte":
        time.sleep(float(rest))
    elif wort == "tue":
        lauf(["herdr-app", "do", *shlex.split(rest)])
        time.sleep(1)
    elif wort == "shell":
        lauf(["bash", "-euo", "pipefail", "-c", rest])
    elif wort == "pruefe":
        pruefe(rest)
    else:
        raise RuntimeError(f"Unbekannter Schritt: {wort}")


def spielen(schritte, ziel):
    if sys.platform != "linux" or not os.environ.get("DISPLAY"):
        sys.exit("Fehler: nur unter Linux mit virtuellem Bildschirm (xvfb-run), nie auf einem Mac (#1514).")
    ziel.mkdir(parents=True, exist_ok=True)
    with (ziel / "app.log").open("w") as log:
        app = subprocess.Popen(["herdr-app"], stdout=log, stderr=subprocess.STDOUT)
        try:
            ende = time.time() + 60
            while not fenster():
                if app.poll() is not None or time.time() > ende:
                    raise RuntimeError("Herdr-Fenster ist nicht erschienen, siehe app.log")
                time.sleep(0.5)
            time.sleep(4)
            for zeile in schritte.read_text(encoding="utf-8").splitlines():
                if zeile.strip() and not zeile.strip().startswith("#"):
                    schritt(zeile.strip(), ziel)
        except Exception as fehler:
            lauf(["import", "-window", "root", str(ziel / "fehler.png")], pruefen=False)
            sys.exit(f"Fehler: {fehler}")
        finally:
            app.terminate()


def hole(*befehl):
    r = subprocess.run(befehl, text=True, capture_output=True)
    if r.returncode:
        sys.exit(f"Fehler: {shlex.join(befehl)}: {r.stderr.strip()}")
    return r.stdout.strip()


def starten(schritte, ziel):
    wurzel = Path(hole("git", "rev-parse", "--show-toplevel")).resolve()
    datei = schritte.resolve().relative_to(wurzel).as_posix()
    zweig = hole("git", "branch", "--show-current")
    if hole("git", "status", "--porcelain"):
        sys.exit("Fehler: nicht gesicherte Änderungen, geprüft würde ein anderer Stand. Erst committen und pushen.")
    fern = hole("git", "ls-remote", "origin", f"refs/heads/{zweig}").split()
    if fern[:1] != [hole("git", "rev-parse", "HEAD")]:
        sys.exit(f"Fehler: {zweig} ist nicht gepusht, geprüft würde ein anderer Stand.")
    antwort = hole("gh", "api", f"repos/{{owner}}/{{repo}}/actions/workflows/{ABLAUF}/dispatches",
                   "-f", f"ref={zweig}", "-f", f"inputs[schritte]={datei}", "-F", "return_run_details=true")
    nummer = str(json.loads(antwort)["workflow_run_id"])
    print(f"Lauf {nummer} gestartet.", flush=True)
    rot = subprocess.run(["gh", "run", "watch", nummer, "--exit-status"], capture_output=True).returncode
    ziel = ziel / nummer
    hole("gh", "run", "download", nummer, "-n", "herdr-fenster", "-D", str(ziel))
    protokoll = ziel / "ablauf.log"
    text = protokoll.read_text(encoding="utf-8") if protokoll.exists() else ""
    print("\n".join(z for z in text.splitlines() if z.startswith(("PRÜFUNG OK", "Fehler:"))))
    print("Bilder:", *sorted(str(b) for b in ziel.glob("*.png")), sep="\n  ")
    if rot:
        sys.exit("ROT")
    print("GRÜN")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("befehl", choices=("starten", "spielen"))
    p.add_argument("schritte", type=Path)
    p.add_argument("--ziel", type=Path, default=Path("herdr-fenster"))
    a = p.parse_args()
    {"starten": starten, "spielen": spielen}[a.befehl](a.schritte, a.ziel)


if __name__ == "__main__":
    main()
