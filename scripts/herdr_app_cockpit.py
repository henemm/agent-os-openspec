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
from herdr_app_bild import layouts, speichere_layout  # noqa: E402

NAME, MOD = "leitstand", "openspec-cockpit"
CORE = WURZEL / "core/herdr-app"
DATEIEN = {name: CORE / MOD / name for name in ("entscheidungen.js", "modell.js", "gespraech.js", "issue.js", "backlog.js", "reihenfolge.js", "balken.js", "auslastung.js", "karte.js", "grundlage.js", "leiste.js", "themen.js", "thema.js", "sitzung.js", "link.js", "bildklick.js", "fuerdich.js", "main.js", "mod.json")}
DATEIEN |= {"projekte.js": CORE / "openspec-projekte/modell.js",
            "leitstand.js": CORE / "openspec-leitstand/leitstand.js"}
AUSLASTUNG = WURZEL / "core/hooks/dirigent_auslastung.py"  # Messung für die Tabelle (#1262)
SUCHE = "openspec-sitzung"  # trägt die Einträge der Befehlssuche (#1652)
SUCHE_ORDNER = HOME / "mods" / SUCHE
BILDER = HOME / "openspec-bilder"  # Zwischenspeicher des Mods (#1261)
LAYOUT_DATEI, MOD_ORDNER, TASTEN_DATEI = HOME / f"layouts/{NAME}.json", HOME / "mods" / MOD, HOME / "keys.json"
MERKER, ABSCHNITT = MOD_ORDNER / "installation.json", f"layout:{NAME}"
SPRUNG = {"cmd-ö": f"{MOD}.zurueck", "cmd-ä": f"{MOD}.vor"}  # zwischen Sitzungen (#1707), nur wo die Taste frei ist
BIS_4_128 = {"cmd-1": f"{MOD}.cockpit", "cmd-2": f"{MOD}.klassisch", "cmd-3": f"{MOD}.backlog", "cmd-l": f"{MOD}.fragen"}
TASTEN = {**BIS_4_128, **SPRUNG}
BIS_4_110 = {"cmd-1": f"{MOD}.entscheidungen", "cmd-2": f"{MOD}.cockpit", "cmd-3": f"{MOD}.klassisch", "cmd-4": f"{MOD}.backlog",
             "cmd-l": f"{MOD}.fragen"}  # vor dem Wegfall der Ansicht „Entscheidungen“ (#1380)
BIS_4_89 = {taste: befehl for taste, befehl in BIS_4_110.items() if taste != "cmd-4"}  # vor dem Backlog (#1265)
BIS_4_84 = {**BIS_4_89, "cmd-3": f"{MOD}.beide"}  # vor der klassischen Ansicht (#1261)
BIS_4_83 = {taste: befehl for taste, befehl in BIS_4_84.items() if taste != "cmd-l"}  # vor dem Eingabefeld (#1257)
EIGENE = (BIS_4_128, BIS_4_110, BIS_4_89, BIS_4_84, BIS_4_83)  # jeweils ohne SPRUNG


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
    # „Noch offen“ (#1780) unter der Sitzungsliste; der Kopf zeigt den Block, sobald etwas offen ist
    offen = {"id": "leitstand-offen", "type": "block", "size": {"px": 60}, "hidden": True, "content": {"mod": MOD, "props": {"teil": "offen"}}}
    kinder = list(teile["sidebar"].get("children") or [])
    stelle = next((n for n, kind in enumerate(kinder) if isinstance(kind, dict) and kind.get("id") == "sidebar-footer"), len(kinder))
    teile["sidebar"] = dict(teile["sidebar"], children=[*kinder[:stelle], offen, *kinder[stelle:]])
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
    """Abschnitt nur für dieses Layout; alle anderen Tasten bleiben. Ohne lesbare keys.json passiert nichts.

    Einen selbst angepassten Abschnitt ergänzen wir nur um freie Tasten aus SPRUNG und nehmen beim Entfernen nur diese heraus (#1707)."""
    belegung = lies(TASTEN_DATEI)
    vorhanden = belegung.get(ABSCHNITT)
    if not belegung or not isinstance(vorhanden, (dict, type(None))):
        return
    rest = {taste: befehl for taste, befehl in (vorhanden or {}).items() if SPRUNG.get(taste) != befehl}
    unser = vorhanden is None or rest in EIGENE
    ueberall = belegung.get("global")
    belegt = {*rest, *(ueberall if isinstance(ueberall, dict) else ())}
    neu = {**(BIS_4_128 if unser else rest), **{t: b for t, b in SPRUNG.items() if t not in belegt}} if setzen else {} if unser else rest
    if neu == (vorhanden or {}):
        return
    belegung.pop(ABSCHNITT, None)
    if neu:
        belegung[ABSCHNITT] = neu
    schreibe(TASTEN_DATEI, (json.dumps(belegung, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def mod_pruefen(mod, dateien):
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        kopie = Path(tmp) / mod
        kopie.mkdir()
        for name, quelle in dateien.items():
            shutil.copy(quelle, kopie / name)
        ok, text = app("check", str(kopie))
    if not ok:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {text.strip()}")


def link_eintragen(setzen):
    """Verweise „http://sitzung/…“: das Cockpit in `link_handlers` jedes persönlichen Layouts; fremde Einträge bleiben."""
    for pfad, daten in layouts(HOME):
        liste = daten.get("link_handlers")
        liste = list(liste) if isinstance(liste, list) else []
        if (MOD in liste) == setzen:
            continue
        neu = [*liste, MOD] if setzen else [eintrag for eintrag in liste if eintrag != MOD]
        daten.pop("link_handlers", None)
        if neu:
            daten["link_handlers"] = neu
        speichere_layout(pfad, daten)


def suche_einrichten():
    quelle = CORE / SUCHE
    schreibe(SUCHE_ORDNER / "main.js", (quelle / "main.js").read_bytes())
    if not (SUCHE_ORDNER / "mod.json").exists():  # die Liste des Cockpits bleibt
        schreibe(SUCHE_ORDNER / "mod.json", (quelle / "mod.json").read_bytes())


def einrichten():
    quelle_pruefen()
    layout = abgeleitetes_layout()
    if not MERKER.exists() and (LAYOUT_DATEI.exists() or MOD_ORDNER.exists() or SUCHE_ORDNER.exists()):
        sys.exit(f"Fehler: layouts/{NAME}.json, mods/{MOD} oder mods/{SUCHE} gibt es schon und stammt nicht von hier.")
    mod_pruefen(MOD, DATEIEN)
    mod_pruefen(SUCHE, {name: CORE / SUCHE / name for name in ("main.js", "mod.json")})
    schreibe(MERKER, json.dumps({"dirigent": dirigent(), "auslastung": str(AUSLASTUNG)}).encode("utf-8"))  # Merker zuerst
    for name, quelle in DATEIEN.items():
        schreibe(MOD_ORDNER / name, quelle.read_bytes())
    suche_einrichten()
    schreibe(LAYOUT_DATEI, layout)
    link_eintragen(setzen=True)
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
    link_eintragen(setzen=False)
    shutil.rmtree(MOD_ORDNER)
    shutil.rmtree(SUCHE_ORDNER, ignore_errors=True)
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
