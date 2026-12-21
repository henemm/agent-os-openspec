#!/usr/bin/env python3
"""Grundlage einer Entscheidung ablegen (#1297). Nur Standardbibliothek.

Aufruf:
  python3 scripts/entscheidung.py ablegen --frage "…?" --heute "…" --danach "…" --wegfall "…" \
      --moeglichkeit "<id>|<titel>|<folge>" --moeglichkeit "…" --empfehlung <id> --grund "…" \
      --ticket "<repo>#<nr>" … --thema "…" [--art frage|gestaltung] [--bild "<titel>|<url>" …] [--id <id>]

Ticket und Thema sind Pflicht (#1378); `--ohne-ticket` (#1297) gibt es nicht mehr: wer ohne
Ticket fragen will, legt zuerst ein Issue an. Fehlt etwas, geht die Frage an den Leitstand zurück.

Prüft die Pflichtteile, schreibt <Ordner>/<id>.json (Ordner aus OPENSPEC_ENTSCHEIDUNGEN_DIR,
Standard ~/.openspec/entscheidungen), setzt am eigenen Terminal (HC_TERMINAL_ID) per `hc`
(Programm aus HC) die Labels openspec.frage.<id> und openspec.grundlage.<id> und räumt
Grundlagen älter als 30 Tage weg. Bei Gestaltung braucht „Heute“ und jede Möglichkeit ein Bild
(Titel enthält „heute“ bzw. die id der Möglichkeit). Eine Frage je Karte: höchstens ein „?“.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path

AUFBEWAHREN = 30 * 86400
ID = re.compile(r"[A-Za-z0-9_-]+")
WEB = re.compile(r"https?://\S+", re.IGNORECASE)


def ordner() -> Path:
    return Path(os.environ.get("OPENSPEC_ENTSCHEIDUNGEN_DIR") or Path.home() / ".openspec/entscheidungen")


def zerlege(werte, teile):
    """'a|b|c' in Teile; unvollständige Angaben fallen weg."""
    erg = []
    for w in werte or []:
        stuecke = [s.strip() for s in w.split("|", teile - 1)]
        if len(stuecke) == teile and all(stuecke):
            erg.append(stuecke)
    return erg


def grundlage(a) -> tuple[dict, list[str]]:
    fehlt = []
    for wert, name in ((a.frage, "Frage (--frage)"), (a.heute, "Heute (--heute)"), (a.danach, "Danach (--danach)"),
                       (a.wegfall, "Was wegfällt (--wegfall)")):
        if not (wert or "").strip():
            fehlt.append(name)
    if sum((a.frage or "").count(z) for z in "?？﹖") > 1:
        fehlt.append("Nur eine Frage je Karte: die Frage hat mehr als ein Fragezeichen, nie zwei Entscheidungen in einer")
    ms = [{"id": i, "titel": t, "folge": f} for i, t, f in zerlege(a.moeglichkeit, 3)]
    doppelt = sorted({m["id"] for m in ms if [n["id"] for n in ms].count(m["id"]) > 1})
    if doppelt:
        fehlt.append(f"Möglichkeiten mit derselben id: {', '.join(doppelt)}")
    if len(ms) < 2:
        fehlt.append("Möglichkeiten: mindestens zwei (--moeglichkeit \"<id>|<titel>|<folge>\")")
    if not any(m["id"] == a.empfehlung for m in ms):
        fehlt.append("Empfehlung (--empfehlung <id einer Möglichkeit>)")
    if not (a.grund or "").strip():
        fehlt.append("Grund der Empfehlung (--grund)")
    tickets = []
    for t in a.ticket or []:
        repo, _, nr = t.partition("#")
        if re.fullmatch(r"[\w.-]+(/[\w.-]+)?", repo.strip()) and nr.strip().isdigit():
            tickets.append({"repo": repo.strip(), "nr": int(nr)})
        else:
            fehlt.append(f"Ticket ungültig: {t} (Form \"<repo>#<nr>\")")
    if a.ohne_ticket:
        fehlt.append("--ohne-ticket gibt es nicht mehr (#1378): lege zuerst ein Issue an und nenne es mit --ticket")
    elif not tickets:
        fehlt.append("Ticket (--ticket \"<repo>#<nr>\"; ohne Ticket zuerst ein Issue anlegen)")
    if not (a.thema or "").strip():
        fehlt.append("Thema (--thema \"<worum es geht>\", ein Thema je Frage)")
    bilder = [{"titel": t, "url": u} for t, u in zerlege(a.bild, 2)]
    for b in bilder:
        if not WEB.fullmatch(b["url"]):
            fehlt.append(f"Bild {b['titel']}: nur http- oder https-Adressen")
    if a.art == "gestaltung":
        if not any("heute" in b["titel"].lower() for b in bilder):
            fehlt.append("Bild für Heute (--bild \"Heute …|<url>\")")
        for m in ms:
            wort = re.compile(rf"(?<!\w){re.escape(m['id'])}(?!\w)", re.IGNORECASE)
            if not any(wort.search(b["titel"]) for b in bilder):
                fehlt.append(f"Bild für die Möglichkeit {m['id']} (--bild \"… {m['id']}|<url>\")")
    if a.id is not None and not ID.fullmatch(a.id):
        fehlt.append("id: nur Buchstaben, Ziffern, _ und - (--id)")
    g = {"version": 1, "id": a.id or f"{int(time.time())}-{secrets.token_hex(3)}", "art": a.art, "frage": (a.frage or "").strip(),
         "heute": (a.heute or "").strip(), "danach": (a.danach or "").strip(), "wegfall": (a.wegfall or "").strip(),
         "moeglichkeiten": ms, "empfehlung": {"id": a.empfehlung, "grund": (a.grund or "").strip()},
         "tickets": tickets, "thema": (a.thema or "").strip(), "bilder": bilder}
    return g, fehlt


def aufraeumen(ziel: Path) -> None:
    grenze = time.time() - AUFBEWAHREN
    for datei in ziel.glob("*.json"):
        try:
            if datei.stat().st_mtime < grenze:
                datei.unlink()
        except OSError:
            pass


def ablegen(a) -> int:
    g, fehlt = grundlage(a)
    terminal = os.environ.get("HC_TERMINAL_ID", "")
    if not terminal:
        fehlt.append("eigenes Terminal (HC_TERMINAL_ID)")
    if fehlt:
        print("FEHLER=Grundlage unvollständig: die Frage geht an den Leitstand zurück, nicht an den PO. Zu ergänzen:",
              file=sys.stderr)
        for teil in fehlt:
            print(f"- {teil}", file=sys.stderr)
        return 1
    ziel = ordner()
    ziel.mkdir(parents=True, exist_ok=True)
    aufraeumen(ziel)
    datei = (ziel / f"{g['id']}.json").resolve()
    try:
        with open(datei, "x", encoding="utf-8") as f:  # nie eine vorhandene Grundlage überschreiben
            f.write(json.dumps(g, ensure_ascii=False, indent=2) + "\n")
    except FileExistsError:
        print(f"FEHLER=Grundlage {g['id']} gibt es schon, nimm eine andere id", file=sys.stderr)
        return 1
    hc, gesetzt = os.environ.get("HC") or "hc", []
    for schluessel, wert in ((f"openspec.frage.{g['id']}", g["frage"]), (f"openspec.grundlage.{g['id']}", str(datei))):
        try:
            r = subprocess.run([hc, "label", terminal, f"{schluessel}={wert}"], capture_output=True, text=True, timeout=20)
            fehler = None if r.returncode == 0 else f"Exit {r.returncode}: {(r.stdout + r.stderr).strip()}"
        except (OSError, subprocess.TimeoutExpired) as e:
            fehler = str(e)
        if fehler:  # nichts Halbes stehen lassen
            for k in [*gesetzt, schluessel]:
                try:
                    subprocess.run([hc, "label", terminal, f"{k}="], capture_output=True, text=True, timeout=20)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            datei.unlink(missing_ok=True)
            print(f"FEHLER=Label {schluessel} nicht gesetzt ({fehler})", file=sys.stderr)
            return 1
        gesetzt.append(schluessel)
    print(f"GRUNDLAGE={datei}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Grundlage einer Entscheidung ablegen (#1297)")
    sub = p.add_subparsers(dest="befehl", required=True)
    a = sub.add_parser("ablegen")
    for name in ("frage", "heute", "danach", "wegfall", "empfehlung", "grund", "thema", "id"):
        a.add_argument(f"--{name}")
    for name in ("moeglichkeit", "ticket", "bild"):
        a.add_argument(f"--{name}", action="append")
    a.add_argument("--ohne-ticket", action="store_true", help=argparse.SUPPRESS)  # #1378: abgewiesen mit Hinweis
    a.add_argument("--art", choices=("frage", "gestaltung"), default="frage")
    return ablegen(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
