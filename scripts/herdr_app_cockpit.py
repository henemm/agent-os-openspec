#!/usr/bin/env python3
"""Leitstand in der Herdr-App (#1229): Entscheidungsstapel und Cockpit als eigenes Layout „Leitstand“.

Schaltet die gezeigte Ansicht nie um (#1238); gewählt wird das Layout in der App (Einstellungen > Aussehen).
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from herdr_app_leiste import HOME, WURZEL, app, gezeigtes_layout, lies, neu_laden, quelle_pruefen, schreibe, umschalten  # noqa: E402
from herdr_app_projekte import basis_layout, dirigent  # noqa: E402

NAME, MOD = "leitstand", "openspec-cockpit"
CORE = WURZEL / "core/herdr-app"
DATEIEN = {name: CORE / MOD / name for name in ("entscheidungen.js", "modell.js", "gespraech.js", "issue.js", "backlog.js", "reihenfolge.js", "balken.js", "auslastung.js", "karte.js", "grundlage.js", "leiste.js", "themen.js", "thema.js", "main.js", "mod.json")}
DATEIEN |= {"projekte.js": CORE / "openspec-projekte/modell.js", "lagebild.js": CORE / "openspec-tickets/lagebild.js",
            "leitstand.js": CORE / "openspec-leitstand/leitstand.js"}
AUSLASTUNG = WURZEL / "core/hooks/dirigent_auslastung.py"  # Messung für die Tabelle (#1262)
BILDER = HOME / "openspec-bilder"  # Zwischenspeicher des Mods (#1261)
LAYOUT_DATEI, MOD_ORDNER, TASTEN_DATEI = HOME / f"layouts/{NAME}.json", HOME / "mods" / MOD, HOME / "keys.json"
MERKER, ABSCHNITT = MOD_ORDNER / "installation.json", f"layout:{NAME}"
TASTEN = {"cmd-1": f"{MOD}.cockpit", "cmd-2": f"{MOD}.klassisch", "cmd-3": f"{MOD}.backlog", "cmd-l": f"{MOD}.fragen"}
BIS_4_110 = {"cmd-1": f"{MOD}.entscheidungen", "cmd-2": f"{MOD}.cockpit", "cmd-3": f"{MOD}.klassisch", "cmd-4": f"{MOD}.backlog",
             "cmd-l": f"{MOD}.fragen"}  # vor dem Wegfall der Ansicht „Entscheidungen“ (#1380)
BIS_4_89 = {taste: befehl for taste, befehl in BIS_4_110.items() if taste != "cmd-4"}  # vor dem Backlog (#1265)
BIS_4_84 = {**BIS_4_89, "cmd-3": f"{MOD}.beide"}  # vor der klassischen Ansicht (#1261)
BIS_4_83 = {taste: befehl for taste, befehl in BIS_4_84.items() if taste != "cmd-l"}  # vor dem Eingabefeld (#1257)
EIGENE = (TASTEN, BIS_4_110, BIS_4_89, BIS_4_84, BIS_4_83)


def knoten(baum, kennung):
    if not isinstance(baum, dict):
        return None
    if baum.get("id") == kennung:
        return baum
    return next(filter(None, (knoten(kind, kennung) for kind in baum.get("children") or [])), None)


def abgeleitetes_layout():
    """Oben der Umschalter, darunter die Bühne oder klassisch Seitenleiste und Sitzung des Ausgangslayouts samt Ticket-Leiste (#1278), unten das Eingabefeld."""
    name, basis = basis_layout()
    teile = {kennung: knoten(basis, kennung) for kennung in ("sidebar", "work")}
    for kennung, teil in teile.items():
        if teil is None:
            sys.exit(f"Fehler: layouts/{name}.json enthält den Bereich „{kennung}“ nicht, nichts geändert.")
    kopf = {"id": "leitstand-kopf", "type": "block", "size": {"px": 46}, "window_drag": True,
            "content": {"mod": MOD, "props": {"teil": "kopf"}}}
    buehne = {"id": "buehne", "type": "block", "content": {"mod": MOD}}
    ticket = {"id": "leitstand-ticket", "type": "block", "size": {"px": 340}, "content": {"mod": MOD, "props": {"teil": "ticket"}}}
    arbeit = {"id": "arbeit", "type": "row", "resizable": basis.get("resizable", True), "children": [*teile.values(), ticket]}
    stapel = {"id": "leitstand", "type": "stack", "active": "buehne", "children": [buehne, arbeit]}
    leiste = {"id": "leitstand-leiste", "type": "block", "size": {"px": 96}, "content": {"mod": MOD, "props": {"teil": "leiste"}}}
    return json.dumps(dict(basis, type="column", title="Leitstand", resizable=False, children=[kopf, stapel, leiste]),
                      ensure_ascii=False, indent=2).encode("utf-8")


def tasten(setzen):
    """Abschnitt nur für dieses Layout; alle anderen Tasten bleiben. Ohne lesbare keys.json passiert nichts."""
    belegung = lies(TASTEN_DATEI)
    vorhanden = belegung.get(ABSCHNITT) if belegung else None
    if not belegung or vorhanden not in ((None, *EIGENE) if setzen else EIGENE):
        return
    belegung.pop(ABSCHNITT, None)
    if setzen:
        belegung[ABSCHNITT] = TASTEN
    schreibe(TASTEN_DATEI, (json.dumps(belegung, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def einrichten():
    quelle_pruefen()
    layout = abgeleitetes_layout()
    if not MERKER.exists() and (LAYOUT_DATEI.exists() or MOD_ORDNER.exists()):
        sys.exit(f"Fehler: layouts/{NAME}.json oder mods/{MOD} gibt es schon und stammt nicht von hier.")
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        kopie = Path(tmp) / MOD
        kopie.mkdir()
        for name, quelle in DATEIEN.items():
            shutil.copy(quelle, kopie / name)
        ok, text = app("check", str(kopie))
    if not ok:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {text.strip()}")
    schreibe(MERKER, json.dumps({"dirigent": dirigent(), "auslastung": str(AUSLASTUNG)}).encode("utf-8"))  # Merker zuerst
    for name, quelle in DATEIEN.items():
        schreibe(MOD_ORDNER / name, quelle.read_bytes())
    schreibe(LAYOUT_DATEI, layout)
    tasten(setzen=True)
    neu_laden(MOD_ORDNER / "main.js")  # zuletzt, an Ort und Stelle: die laufende App lädt den Mod neu (#1490)
    print("Leitstand eingerichtet. Die gezeigte Ansicht bleibt; gewählt wird das Layout „Leitstand“ in der App.")


def entfernen():
    if not MERKER.exists():
        return print("Der Leitstand ist nicht eingerichtet, nichts zu entfernen.")
    if gezeigtes_layout() == NAME:
        umschalten(basis_layout()[0])
    tasten(setzen=False)
    LAYOUT_DATEI.unlink(missing_ok=True)
    shutil.rmtree(MOD_ORDNER)
    shutil.rmtree(BILDER, ignore_errors=True)
    print("Leitstand entfernt.")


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
