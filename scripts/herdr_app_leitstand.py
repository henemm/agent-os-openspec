#!/usr/bin/env python3
"""Leitstand (#1208): Herdr-Vorlage und Agent-JSON aus core/agents/leitstand.md, dazu die Mod
„Neuer Leitstand“ für die Herdr-App.

Schreibt `~/.config/herdr-core/templates/leitstand.md` (nur diese Vorlage, andere bleiben) und
`~/.config/herdr-core/leitstand-agent.json` ({"leitstand": {description, prompt, tools, model}}).
Gibt es die Herdr-App (Befehl `herdr-app` oder ihr Ordner), kommt die Mod nach
`<HERDR_APP_HOME>/mods/openspec-leitstand` (vorher `herdr-app check`). Läuft auf dem Rechner der
Leitstände und auf dem mit App-Fenster. HOME und HERDR_APP_HOME wählen andere Orte.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


WURZEL = Path(__file__).resolve().parents[1]
ROLLE = WURZEL / "core/agents/leitstand.md"
MOD = "openspec-leitstand"
QUELLE, DATEIEN = WURZEL / "core/herdr-app" / MOD, ("leitstand.js", "main.js", "mod.json")
RECHNERLISTE = ".openspec/dirigent/rechner.json"  # im Benutzerordner des Dirigenten-Rechners


def orte():
    core = Path("~/.config/herdr-core").expanduser()
    app = Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()
    return core, app


def lies(pfad):
    try:
        return dict(json.loads(pfad.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return {}


def kopfzeilen(kopf):
    """Frontmatter der Agenten-Dateien (`schluessel: wert`, Listen als `  - eintrag`), ohne PyYAML."""
    fm, liste = {}, None
    for zeile in kopf.splitlines():
        if zeile.strip().startswith("- ") and liste is not None:
            fm[liste].append(zeile.strip()[2:].strip())
        elif ":" in zeile and not zeile.startswith(" "):
            schluessel, _, wert = zeile.partition(":")
            fm[schluessel.strip()] = wert.strip() or []
            liste = schluessel.strip() if not wert.strip() else None
    return fm


def agent():
    """Agent-JSON der Rolle aus core/agents/leitstand.md."""
    _, kopf, koerper = ROLLE.read_text(encoding="utf-8").split("---", 2)
    fm = kopfzeilen(kopf)
    rolle = {"description": fm["description"], "prompt": koerper.strip(), "tools": list(fm["tools"])}
    if fm.get("model"):
        rolle["model"] = fm["model"]
    return {"leitstand": rolle}


def vorlage(rollen_json):
    """Herdr-Vorlage: startet dieselbe Rolle wie die Mod."""
    befehl = shlex.join(["claude", "--agents", rollen_json, "--agent", "leitstand"])
    return ("---\nname: leitstand\n"
            "description: Leitstand eines Projekts (steuert, baut nicht; aus core/agents/leitstand.md)\n"
            f"command: {befehl}\n---\n"
            "Du bist der Leitstand für das Projekt in deinem Ordner. Setze zuerst deine Labels "
            "und verschaffe dir einen Überblick.\n")


def schreibe(pfad, inhalt):
    """Erst daneben, dann in einem Zug ersetzen."""
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=pfad.parent, prefix=".") as tmp:
        (Path(tmp) / "neu").write_bytes(inhalt)
        os.replace(Path(tmp) / "neu", pfad)


def mod_pruefen():
    app = shutil.which("herdr-app")
    if app is None:
        return
    with tempfile.TemporaryDirectory() as tmp:  # `check` legt Hilfsdateien in den geprüften Ordner
        lauf = subprocess.run([app, "check", str(shutil.copytree(QUELLE, Path(tmp) / MOD))],
                              capture_output=True, text=True, timeout=60)
    if lauf.returncode != 0:
        sys.exit(f"Fehler: herdr-app check ist fehlgeschlagen, nichts geändert. {(lauf.stdout + lauf.stderr).strip()}")


def einrichten(dirigent=None, maschinen=()):
    core, app = orte()
    rollen_json = json.dumps(agent(), ensure_ascii=False, separators=(",", ":"))
    mit_mod = shutil.which("herdr-app") is not None or app.is_dir()
    if mit_mod:
        mod_pruefen()
    schreibe(core / "leitstand-agent.json", rollen_json.encode("utf-8"))
    schreibe(core / "templates/leitstand.md", vorlage(rollen_json).encode("utf-8"))
    print(f"Vorlage „leitstand“ und Rolle eingerichtet ({core}).")
    if not mit_mod:
        return print("Keine Herdr-App gefunden: die Mod „Neuer Leitstand“ wurde nicht eingerichtet.")
    ordner = app / "mods" / MOD
    alt = lies(ordner / "installation.json")
    zuordnung = dict(alt.get("maschinen") or {})
    for paar in maschinen:
        name, _, maschine = paar.partition("=")
        zuordnung[name] = maschine
    info = {"version": lies(WURZEL / ".claude-plugin/plugin.json").get("version"),
            "rechnerliste": {"rechner": dirigent, "pfad": RECHNERLISTE} if dirigent
            else alt.get("rechnerliste") or {"rechner": None, "pfad": RECHNERLISTE},
            "maschinen": zuordnung}
    for name in DATEIEN:
        schreibe(ordner / name, (QUELLE / name).read_bytes())
    schreibe(ordner / "installation.json", json.dumps(info, ensure_ascii=False).encode("utf-8"))
    print("Mod „Neuer Leitstand“ eingerichtet: Befehlssuche, „Neuer Leitstand“.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("befehl", choices=("einrichten",))
    parser.add_argument("--dirigent", metavar="MASCHINE",
                        help="Rechner mit der rechner.json des Dirigenten (Name aus `hc machine ls`); "
                             "ohne: früherer Wert, sonst dieser Rechner")
    parser.add_argument("--maschine", metavar="RECHNER=MASCHINE", action="append", default=[],
                        help="Herdr-Maschine zu einem Rechner aus rechner.json (leer: dieser Rechner)")
    args = parser.parse_args()
    try:
        einrichten(args.dirigent, args.maschine)
    except (OSError, KeyError, ValueError) as fehler:
        sys.exit(f"Fehler: {fehler}")
