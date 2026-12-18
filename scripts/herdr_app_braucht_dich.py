#!/usr/bin/env python3
"""Liste „Braucht dich“ in der Herdr-App (#1172): leitet layouts/braucht-dich.json aus openspec.json ab und kopiert den Mod."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from herdr_app_leiste import app, gezeigtes_layout, lies, schreibe, umschalten  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1]
NAME, TICKETS = "braucht-dich", "openspec-tickets"
QUELLE, DATEIEN = WURZEL / "core/herdr-app" / NAME, ("modell.js", "main.js", "mod.json")
HOME = Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()
LAYOUT_DATEI, MOD_ORDNER = HOME / f"layouts/{NAME}.json", HOME / "mods" / NAME
MERKER = MOD_ORDNER / "installation.json"

def abgeleitetes_layout():
    """Der Block der Ticket-Spalte wird zur Spalte (320 px) aus dieser Liste und den Ticket-Karten, je halbe Höhe."""
    basis = lies(HOME / "layouts/openspec.json")
    kinder = basis.get("children") if isinstance(basis.get("children"), list) else []
    if not any(isinstance(k, dict) and k.get("id") == TICKETS for k in kinder):
        sys.exit("Fehler: layouts/openspec.json oder der Block openspec-tickets fehlt. Zuerst die Ticket-Spalte einrichten.")
    halb = {"size": {"weight": 1}}
    spalte = {"id": "braucht-dich-spalte", "type": "column", "size": {"px": 320}, "children": [
        {"id": NAME, "type": "block", **halb, "content": {"mod": NAME}},
        {"id": TICKETS, "type": "block", **halb, "content": {"mod": TICKETS}}]}
    neu = dict(basis, title="Braucht dich", children=[spalte if isinstance(k, dict) and k.get("id") == TICKETS else k for k in kinder])
    return json.dumps(neu, ensure_ascii=False, indent=2).encode("utf-8")

def einrichten():
    layout = abgeleitetes_layout()
    if not MERKER.exists() and (LAYOUT_DATEI.exists() or MOD_ORDNER.exists()):
        sys.exit(f"Fehler: layouts/{NAME}.json oder mods/{NAME} gibt es schon und stammt nicht von hier.")
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        ok, text = app("check", str(shutil.copytree(QUELLE, Path(tmp) / NAME)))
    if not ok:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {text.strip()}")
    gezeigt = gezeigtes_layout()
    vorher = lies(MERKER).get("vorher") or (gezeigt if gezeigt != NAME else None)
    schreibe(MERKER, json.dumps({"vorher": vorher}).encode("utf-8"))  # Merker zuerst: die Dateien gelten als eigene
    for name in DATEIEN:
        schreibe(MOD_ORDNER / name, (QUELLE / name).read_bytes())
    schreibe(LAYOUT_DATEI, layout)
    print("Liste „Braucht dich“ eingerichtet.")
    if gezeigt is None:
        print("Die Herdr-App läuft nicht: nach dem Start das Layout „Braucht dich“ wählen.")
    elif gezeigt != NAME:
        umschalten(NAME)

def entfernen():
    if not MERKER.exists():
        return print("Die Liste „Braucht dich“ ist nicht eingerichtet, nichts zu entfernen.")
    if gezeigtes_layout() == NAME:
        umschalten(lies(MERKER).get("vorher") or "openspec") or umschalten("main")
    LAYOUT_DATEI.unlink(missing_ok=True)
    shutil.rmtree(MOD_ORDNER)
    print("Liste „Braucht dich“ entfernt.")

def status():
    print(f"eingerichtet: {'ja' if MERKER.exists() else 'nein'}")
    print(f"gezeigtes Layout: {gezeigtes_layout() or 'keines, die Herdr-App läuft nicht'}")

if __name__ == "__main__":
    befehl = argparse.ArgumentParser(description=__doc__)
    befehl.add_argument("befehl", choices=("einrichten", "entfernen", "status"))
    try:
        globals()[befehl.parse_args().befehl]()
    except OSError as fehler:
        sys.exit(f"Fehler: {fehler}")
