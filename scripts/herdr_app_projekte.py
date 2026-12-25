#!/usr/bin/env python3
"""Leiste „Projekte“ in der Herdr-App (#1207): leitet layouts/projekte.json aus openspec.json (sonst main.json) ab und kopiert den Mod."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import herdr_app_leiste  # noqa: E402
from herdr_app_leiste import app, gezeigtes_layout, lies, neu_laden, schreibe, umschalten  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1]
NAME, MOD, TICKETS = "projekte", "openspec-projekte", "openspec-tickets"
QUELLE, DATEIEN = WURZEL / "core/herdr-app" / MOD, ("modell.js", "main.js", "mod.json")
LAGEBILD_JS = WURZEL / "core/herdr-app" / TICKETS / "lagebild.js"  # mitkopiert, nicht doppelt gepflegt
HOME = Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()
LAYOUT_DATEI, MOD_ORDNER = HOME / f"layouts/{NAME}.json", HOME / "mods" / MOD
MERKER = MOD_ORDNER / "installation.json"
LISTEN = ("spaces", "agents")
ALT = "braucht-dich"  # frühere Liste „Braucht dich“ (#1172), seit #1240 entfernt
ALT_LAYOUT, ALT_MOD = HOME / f"layouts/{ALT}.json", HOME / "mods" / ALT
ALT_MERKER = ALT_MOD / "installation.json"
BLOCK = {"id": MOD, "type": "block", "size": {"weight": 1}, "content": {"mod": MOD}}

def ist_liste(knoten):
    inhalt = knoten.get("content") if isinstance(knoten, dict) else None
    return isinstance(inhalt, dict) and inhalt.get("mod") == "sheet-side" and (inhalt.get("props") or {}).get("part") in LISTEN

def umbau(knoten, gesetzt):
    """Ersetzt die Blöcke spaces und agents durch einen Block openspec-projekte (an der Stelle des ersten)."""
    if not isinstance(knoten, dict) or not isinstance(knoten.get("children"), list):
        return knoten
    kinder = []
    for kind in knoten["children"]:
        if ist_liste(kind):
            if not gesetzt[0]:
                kinder.append(dict(BLOCK))
                gesetzt[0] = True
            continue
        kinder.append(umbau(kind, gesetzt))
    return dict(knoten, children=kinder)

def basis_layout():
    for name in ("openspec", "main"):
        pfad = HOME / f"layouts/{name}.json"
        if pfad.exists():
            basis = lies(pfad)
            if basis.get("type") != "row" or not isinstance(basis.get("children"), list):
                sys.exit(f"Fehler: layouts/{name}.json ist ungültig, nichts geändert.")
            return name, basis
    sys.exit("Fehler: weder layouts/openspec.json noch layouts/main.json gefunden, nichts geändert.")

def abgeleitetes_layout():
    name, basis = basis_layout()
    gesetzt = [False]
    neu = dict(umbau(basis, gesetzt), title="Projekte")
    if not gesetzt[0]:
        sys.exit(f"Fehler: layouts/{name}.json enthält die Listen „spaces“ und „agents“ von sheet-side nicht, nichts geändert.")
    return json.dumps(neu, ensure_ascii=False, indent=2).encode("utf-8")

def dirigent():
    """Dirigent-Ort wie bei der Ticket-Spalte; ohne sie der eigene Rechner."""
    ort = lies(HOME / "mods" / TICKETS / "installation.json").get("dirigent")
    return ort if isinstance(ort, dict) else {"rechner": None, "pfad": ".openspec/dirigent/lagebild.json"}

def vorheriges_layout(gezeigt):
    """Layout für `entfernen`; statt der früheren Liste gilt, was vor ihr gezeigt wurde, sonst das Ausgangslayout."""
    vorher = lies(MERKER).get("vorher") or (gezeigt if gezeigt != NAME else None)
    if vorher != ALT or (ALT_LAYOUT.exists() and not ALT_MERKER.exists()):
        return vorher
    davor = lies(ALT_MERKER).get("vorher")
    return davor if davor not in (None, ALT, NAME) and (HOME / f"layouts/{davor}.json").exists() else basis_layout()[0]

def alte_liste_entfernen():
    """Nur die eigene Installation (Merker), und nie das Layout, das die App gerade zeigt."""
    if not ALT_MERKER.exists():
        return
    if gezeigtes_layout() == ALT:
        return print("Hinweis: „Braucht dich“ wird noch gezeigt und bleibt. Layout „Projekte“ wählen, dann erneut einrichten.")
    ALT_LAYOUT.unlink(missing_ok=True)
    shutil.rmtree(ALT_MOD)
    print("Alte Liste „Braucht dich“ entfernt.")

def einrichten():
    herdr_app_leiste.quelle_pruefen()
    erste, layout = not MERKER.exists(), abgeleitetes_layout()
    if not MERKER.exists() and (LAYOUT_DATEI.exists() or MOD_ORDNER.exists()):
        sys.exit(f"Fehler: layouts/{NAME}.json oder mods/{MOD} gibt es schon und stammt nicht von hier.")
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        kopie = shutil.copytree(QUELLE, Path(tmp) / MOD)
        shutil.copy(LAGEBILD_JS, kopie / "lagebild.js")
        ok, text = app("check", str(kopie))
    if not ok:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {text.strip()}")
    gezeigt = gezeigtes_layout()
    vorher = vorheriges_layout(gezeigt)
    schreibe(MERKER, json.dumps({"vorher": vorher, "dirigent": dirigent()}).encode("utf-8"))  # Merker zuerst
    for name in DATEIEN:
        schreibe(MOD_ORDNER / name, (QUELLE / name).read_bytes())
    schreibe(MOD_ORDNER / "lagebild.js", LAGEBILD_JS.read_bytes())
    schreibe(LAYOUT_DATEI, layout)
    neu_laden(MOD_ORDNER / "main.js")  # zuletzt, an Ort und Stelle: die laufende App lädt den Mod neu (#1490)
    print("Leiste „Projekte“ eingerichtet.")
    if gezeigt is None:
        print("Die Herdr-App läuft nicht: nach dem Start das Layout „Projekte“ wählen.")
    elif gezeigt != NAME and (erste or gezeigt == "main"):  # Update ändert die gewählte Ansicht nie (#1238)
        umschalten(NAME)
    if herdr_app_leiste.MERKER.exists():  # Mod openspec-tickets mit auf den Stand bringen (#1238)
        herdr_app_leiste.einrichten()
    alte_liste_entfernen()

def entfernen():
    if not MERKER.exists():
        return print("Die Leiste „Projekte“ ist nicht eingerichtet, nichts zu entfernen.")
    if gezeigtes_layout() == NAME:
        umschalten(lies(MERKER).get("vorher") or "main") or umschalten("main")
    LAYOUT_DATEI.unlink(missing_ok=True)
    shutil.rmtree(MOD_ORDNER)
    print("Leiste „Projekte“ entfernt.")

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
