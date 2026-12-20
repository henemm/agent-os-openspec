#!/usr/bin/env python3
"""Bild-Links in der Herdr-App (#1311): Mod „openspec-bild“ einrichten oder entfernen.

`einrichten` prüft den Mod mit `herdr-app check` (Kopie in einem Wegwerf-Ordner), kopiert ihn nach
`<HERDR_APP_HOME>/mods/openspec-bild` und trägt ihn in `link_handlers` jedes persönlichen Layouts
(`layouts/*.json`) ein. `entfernen` nimmt beides zurück. Ein fremder Ordner gleichen Namens (ohne
Marker `.openspec-mod`) bleibt unberührt. HERDR_APP_HOME wählt einen anderen Ort.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
MOD = "openspec-bild"
QUELLE, DATEIEN = WURZEL / "core/herdr-app" / MOD, ("mod.json", "bild.js", "link.js", "main.js")
MARKER = ".openspec-mod"


def app_home():
    return Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()


def schreibe(pfad, inhalt):
    """Erst daneben, dann in einem Zug ersetzen."""
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=pfad.parent, prefix=".") as tmp:
        (Path(tmp) / "neu").write_bytes(inhalt)
        os.replace(Path(tmp) / "neu", pfad)


def layouts(home):
    """Persönliche Layouts als (Pfad, Objekt); unlesbare und Nicht-Objekte bleiben unberührt."""
    for pfad in sorted((home / "layouts").glob("*.json")):
        if ".base." in pfad.name:
            continue
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print(f"Hinweis: layouts/{pfad.name} ist nicht lesbar und bleibt unverändert.")
            continue
        if isinstance(daten, dict):
            yield pfad, daten


def speichere_layout(pfad, daten):
    schreibe(pfad, (json.dumps(daten, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def mod_pruefen():
    app = shutil.which("herdr-app")
    if app is None:
        return
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        lauf = subprocess.run([app, "check", str(shutil.copytree(QUELLE, Path(tmp) / MOD))],
                              capture_output=True, text=True, timeout=60)
    if lauf.returncode != 0:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {(lauf.stdout + lauf.stderr).strip()}")


def einrichten():
    home = app_home()
    ziel = home / "mods" / MOD
    if ziel.exists() and not (ziel / MARKER).exists():
        sys.exit(f"Fehler: mods/{MOD} gibt es schon und stammt nicht von hier, nichts geändert.")
    mod_pruefen()
    schreibe(ziel / MARKER, b"")  # Marker zuerst
    for name in DATEIEN:
        schreibe(ziel / name, (QUELLE / name).read_bytes())
    eingetragen = 0
    for pfad, daten in layouts(home):
        liste = daten.get("link_handlers")
        liste = list(liste) if isinstance(liste, list) else []
        if MOD not in liste:
            daten["link_handlers"] = [*liste, MOD]
            speichere_layout(pfad, daten)
        eingetragen += 1
    print("Bild-Links eingerichtet: Ctrl/Cmd-Klick auf ein Bild aus einem GitHub-Issue öffnet es groß.")
    if not eingetragen:
        print("Hinweis: kein persönliches Layout gefunden. Erst ein Layout kopieren (layout.clone), dann erneut einrichten.")


def entfernen():
    home = app_home()
    ziel = home / "mods" / MOD
    if not (ziel / MARKER).exists():
        return print("Bild-Links sind nicht von hier eingerichtet, nichts zu entfernen.")
    for pfad, daten in layouts(home):
        liste = daten.get("link_handlers")
        if isinstance(liste, list) and MOD in liste:
            rest = [eintrag for eintrag in liste if eintrag != MOD]
            if rest:
                daten["link_handlers"] = rest
            else:
                del daten["link_handlers"]
            speichere_layout(pfad, daten)
    shutil.rmtree(ziel)
    print("Bild-Links entfernt.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("befehl", choices=("einrichten", "entfernen"))
    try:
        globals()[parser.parse_args().befehl]()
    except OSError as fehler:
        sys.exit(f"Fehler: {fehler}")
