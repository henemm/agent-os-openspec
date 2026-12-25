#!/usr/bin/env python3
"""Ticket-Spalte in der Herdr-App (#1117): leitet layouts/openspec.json aus main.json ab und kopiert den Mod."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
LAYOUT, MOD = "openspec", "openspec-tickets"
QUELLE, DATEIEN = WURZEL / "core/herdr-app" / MOD, ("modell.js", "produkte.js", "github.js", "main.js", "mod.json")
HOME = Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()
LAYOUT_DATEI, MOD_ORDNER = HOME / f"layouts/{LAYOUT}.json", HOME / "mods" / MOD
MERKER = MOD_ORDNER / "installation.json"
RECHNERLISTE = ".openspec/dirigent/rechner.json"  # im Benutzerordner des Rechners (#1118, #1618)

def lies(pfad):
    """JSON-Objekt aus einer Datei; fehlt es oder ist es ungültig: {}."""
    try:
        return dict(json.loads(pfad.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return {}

def app(*args):
    """(Erfolg, Ausgabe) eines App-Befehls; `do` meldet Fehler als {"error": …}."""
    try:
        lauf = subprocess.run([shutil.which("herdr-app") or "herdr-app", *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as fehler:
        return False, str(fehler)
    return lauf.returncode == 0 and '"error":' not in lauf.stdout, lauf.stdout + lauf.stderr

def gezeigtes_layout():
    """Name des gezeigten Layouts; None, wenn die App nicht läuft."""
    try:
        return json.loads(app("status")[1])["layout"]
    except (ValueError, KeyError, TypeError):
        return None

def umschalten(name):
    ok, text = app("do", "layout.switch", json.dumps({"name": name}))
    if not ok:
        print(f"Hinweis: Umschalten auf das Layout „{name}“ ging nicht. {text.strip()}")
    return ok

def schreibe(pfad, inhalt):
    """Erst daneben, dann in einem Zug ersetzen."""
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=pfad.parent, prefix=".") as tmp:
        (Path(tmp) / "neu").write_bytes(inhalt)
        os.replace(Path(tmp) / "neu", pfad)

def neu_laden(pfad):
    """Datei an Ort und Stelle mit ihrem Inhalt neu schreiben (gleiche inode): erst dann lädt die laufende App den Mod neu (#1490)."""
    pfad.write_bytes(pfad.read_bytes())

def abgeleitetes_layout():
    main = lies(HOME / "layouts/main.json")
    if main.get("type") != "row" or not isinstance(main.get("children"), list):
        sys.exit("Fehler: layouts/main.json fehlt, ist ungültig oder beginnt nicht mit einer Zeile.")
    if f'"id": "{MOD}"' in json.dumps(main):
        sys.exit(f"Fehler: layouts/main.json enthält schon einen Block „{MOD}“.")
    optionen = main.get("options") or {}
    if not isinstance(optionen, dict) or not all(isinstance(o, dict) for o in optionen.values()):
        sys.exit("Fehler: „options“ in layouts/main.json ist kein Objekt aus Objekten, nichts geändert.")
    layouts = lies(HOME / "settings.json").get("layouts")
    gewaehlt = layouts.get("main") if isinstance(layouts, dict) else None
    gewaehlt = gewaehlt if isinstance(gewaehlt, dict) else {}
    for name, option in optionen.items():
        wert = gewaehlt.get(name)
        wahlen = option.get("choices")
        erlaubt = [w.get("value") for w in wahlen if isinstance(w, dict)] if isinstance(wahlen, list) else []
        if isinstance(wert, bool) if option.get("kind") == "switch" else wert in erlaubt:
            option["default"] = wert
    block = {"id": MOD, "type": "block", "size": {"px": 268}, "min": 200, "max": 420, "content": {"mod": MOD}}
    neu = dict(main, title="OpenSpec", children=main["children"] + [block])
    return json.dumps(neu, ensure_ascii=False, indent=2).encode("utf-8")

def schreibe_alle(inhalte):
    """Alles oder nichts: bei einem Fehler gilt wieder der alte Stand."""
    alt = {pfad: pfad.read_bytes() if pfad.exists() else None for pfad in inhalte}
    try:
        for pfad, inhalt in inhalte.items():
            schreibe(pfad, inhalt)
    except BaseException:
        for pfad, inhalt in alt.items():
            pfad.unlink(missing_ok=True) if inhalt is None else schreibe(pfad, inhalt)
        if MOD_ORDNER.exists() and not any(MOD_ORDNER.iterdir()):
            MOD_ORDNER.rmdir()
        raise

def quelle_pruefen():
    """Aus einer Temp-Kopie nur mit HERDR_APP_HOME: sonst stünden später gelöschte Pfade in der echten Konfiguration (#1599)."""
    if os.environ.get("HERDR_APP_HOME"):
        return
    wurzeln = {os.path.realpath(w) for w in (tempfile.gettempdir(), "/tmp", "/var/folders")}
    ort = os.path.realpath(WURZEL)
    if any(ort == w or ort.startswith(w + os.sep) for w in wurzeln):
        sys.exit(f"Fehler: {ort} liegt unter dem Temp-Verzeichnis; einrichten nur aus dem installierten Plugin "
                 "oder mit HERDR_APP_HOME. Nichts geändert.")

def einrichten(dirigent=None):
    quelle_pruefen()
    if shutil.which("herdr-app") is None:
        sys.exit("Fehler: Der Befehl herdr-app fehlt. Ist die Herdr-App installiert?")
    if not MERKER.exists() and (LAYOUT_DATEI.exists() or MOD_ORDNER.exists()):
        sys.exit(f"Fehler: layouts/{LAYOUT}.json oder mods/{MOD} gibt es schon und stammt nicht von hier.")
    erste, info, layout = not MERKER.exists(), lies(MERKER), abgeleitetes_layout()
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        ok, text = app("check", str(shutil.copytree(QUELLE, Path(tmp) / MOD)))
    if not ok:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {text.strip()}")
    summe, gezeigt = info.get("layout_sha256"), gezeigtes_layout()
    eigenes = LAYOUT_DATEI.exists() and hashlib.sha256(LAYOUT_DATEI.read_bytes()).hexdigest() != summe
    version = lies(WURZEL / ".claude-plugin/plugin.json").get("version")
    merker = {"version": version, "layout_sha256": summe if eigenes else hashlib.sha256(layout).hexdigest(),
              "vorher": info.get("vorher") or (gezeigt if gezeigt != LAYOUT else None),
              # Rechnerliste (#1118, #1618): Option, sonst früherer Wert, sonst der eigene Rechner
              "dirigent": {"rechner": dirigent, "pfad": RECHNERLISTE} if dirigent
              else info.get("dirigent") or {"rechner": None, "pfad": RECHNERLISTE}}
    # Merker zuerst: bricht der Lauf ab, erkennt der nächste die Dateien als eigene.
    schreibe_alle({MERKER: json.dumps(merker).encode("utf-8"),
                   **{MOD_ORDNER / name: (QUELLE / name).read_bytes() for name in DATEIEN},
                   **({} if eigenes else {LAYOUT_DATEI: layout})})
    print(f"Ticket-Spalte eingerichtet (Version {version}).")
    if eigenes:
        print("Das Layout „OpenSpec“ wurde von Hand geändert und bleibt, wie es ist.")
    if gezeigt is None:
        print("Die Herdr-App läuft nicht: nach dem Start das Layout „OpenSpec“ wählen.")
    elif gezeigt != LAYOUT and (erste or gezeigt == "main"):  # Update ändert die gewählte Ansicht nie (#1238)
        umschalten(LAYOUT)

def entfernen():
    if not MERKER.exists():
        return print("Die Ticket-Spalte ist nicht eingerichtet, nichts zu entfernen.")
    if gezeigtes_layout() == LAYOUT:
        umschalten(lies(MERKER).get("vorher") or "main") or umschalten("main")
    LAYOUT_DATEI.unlink(missing_ok=True)
    loesche_mod()
    print("Ticket-Spalte entfernt.")

def loesche_mod():
    """Ein Symlink verliert nur den Link; sonst erst der Inhalt, der Merker zuletzt (#1127)."""
    if MOD_ORDNER.is_symlink():
        return MOD_ORDNER.unlink()
    for eintrag in sorted(MOD_ORDNER.iterdir(), key=lambda e: e.name == MERKER.name):
        if eintrag.is_dir() and not eintrag.is_symlink():
            shutil.rmtree(eintrag)
        else:
            eintrag.unlink()
    MOD_ORDNER.rmdir()

def status():
    print(f"eingerichtet: {'ja' if MERKER.exists() else 'nein'}")
    print(f"Version: {lies(MERKER).get('version') or 'keine'}")
    print(f"gezeigtes Layout: {gezeigtes_layout() or 'keines, die Herdr-App läuft nicht'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("befehl", choices=("einrichten", "entfernen", "status"))
    parser.add_argument("--dirigent", metavar="MASCHINE",
                        help="einrichten: Rechner des Dirigenten (Name aus `hc machine ls`) für die Rechnerliste")
    args = parser.parse_args()
    try:
        einrichten(args.dirigent) if args.befehl == "einrichten" else globals()[args.befehl]()
    except OSError as fehler:
        sys.exit(f"Fehler: {fehler}")
