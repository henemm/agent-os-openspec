#!/usr/bin/env python3
"""Prüffenster für die Herdr-App (#1772): echte Klicks und Tasten auf einem virtuellen Bildschirm.

Läuft nur unter Linux (GitHub-Rechner, siehe .github/workflows/herdr-fenster.yml), nie auf einem Mac
(#1514). Schritte je Zeile, `#` leitet Kommentare ein:
  bild <name>          Bildschirm als <name>.png
  klick <x> <y> [n]    echter Mausklick (Taste n, sonst links); `klick cmd <x> <y>` mit Super
  taste <kürzel>       echter Tastendruck, z. B. super+shift+i
  tippe <text>         Text tippen
  warte <sekunden>
  tue <args>           herdr-app do <args>
  shell <befehl>       Vorbereitung in der Wegwerf-Umgebung
"""
import argparse
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

GROESSE = (1600, 1000)


def lauf(befehl, pruefen=True, **mehr):
    print("+", befehl if isinstance(befehl, str) else shlex.join(befehl), flush=True)
    r = subprocess.run(befehl, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120, **mehr)
    if r.stdout.strip():
        print(r.stdout.strip()[:4000], flush=True)
    if pruefen and r.returncode:
        raise RuntimeError(f"Schritt fehlgeschlagen ({r.returncode})")
    return r


def fenster():
    r = subprocess.run(["xdotool", "search", "--onlyvisible", "--class", "herdr"], text=True, capture_output=True)
    return r.stdout.split()


def schritt(zeile, ziel):
    wort, _, rest = zeile.partition(" ")
    rest = rest.strip()
    if wort == "bild":
        lauf(["import", "-window", "root", str(ziel / f"{Path(rest).name}.png")])
    elif wort == "klick":
        teile = rest.split()
        mit = teile[:1] == ["cmd"]
        x, y, *knopf = teile[1:] if mit else teile
        lauf(["xdotool", "mousemove", x, y])
        time.sleep(0.3)
        if mit:
            lauf(["xdotool", "keydown", "super"])
        try:
            lauf(["xdotool", "click", *(knopf or ["1"])])
        finally:
            if mit:
                lauf(["xdotool", "keyup", "super"])
        time.sleep(1)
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
        lauf(["bash", "-euc", rest])
    else:
        raise RuntimeError(f"Unbekannter Schritt: {wort}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("schritte", type=Path)
    p.add_argument("--ziel", type=Path, default=Path("herdr-fenster"))
    a = p.parse_args()
    if sys.platform != "linux" or not os.environ.get("DISPLAY"):
        sys.exit("Fehler: nur unter Linux mit virtuellem Bildschirm (xvfb-run), nie auf einem Mac (#1514).")
    a.ziel.mkdir(parents=True, exist_ok=True)
    with (a.ziel / "app.log").open("w") as log:
        app = subprocess.Popen(["herdr-app"], stdout=log, stderr=subprocess.STDOUT)
        try:
            ende = time.time() + 60
            while not fenster():
                if app.poll() is not None or time.time() > ende:
                    raise RuntimeError("Herdr-Fenster ist nicht erschienen, siehe app.log")
                time.sleep(0.5)
            time.sleep(4)
            for zeile in a.schritte.read_text(encoding="utf-8").splitlines():
                if zeile.strip() and not zeile.strip().startswith("#"):
                    schritt(zeile.strip(), a.ziel)
        except Exception as fehler:
            lauf(["import", "-window", "root", str(a.ziel / "fehler.png")], pruefen=False)
            sys.exit(f"Fehler: {fehler}")
        finally:
            app.terminate()


if __name__ == "__main__":
    main()
