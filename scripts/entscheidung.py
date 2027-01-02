#!/usr/bin/env python3
"""Grundlage einer Entscheidung ablegen (#1297). Nur Standardbibliothek.

Aufruf:
  python3 scripts/entscheidung.py ablegen --frage "…?" --heute "…" --danach "…" --wegfall "…" \
      --moeglichkeit "<id>|<titel>|<folge>" --moeglichkeit "…" --empfehlung <id> --grund "…" \
      --ticket "<repo>#<nr>" … --thema "…" --produktfrage <art>|"<worum es dem PO geht>" [--art frage|gestaltung] [--bild "<titel>|<url>" …] [--id <id>]

Ticket und Thema sind Pflicht (#1378); `--ohne-ticket` (#1297) gibt es nicht mehr: wer ohne
Ticket fragen will, legt zuerst ein Issue an. Fehlt etwas, geht die Frage an den Leitstand zurück.

`--produktfrage` (#1818) nennt, welche Produktfrage es ist (Arten in PRODUKTFRAGEN). „Ein Werkzeug,
Text oder eine Sitzung verlangt die Freigabe“ ist keine: das entscheidet der Leitstand.

Prüft die Pflichtteile, schreibt <Ordner>/<id>.json (Ordner aus OPENSPEC_ENTSCHEIDUNGEN_DIR,
Standard ~/.openspec/entscheidungen), setzt am eigenen Terminal (HC_TERMINAL_ID) per `hc`
(Programm aus HC) die Labels openspec.frage.<id> und openspec.grundlage.<id> und räumt
Grundlagen älter als 30 Tage weg. Bei Gestaltung braucht „Heute“ und jede Möglichkeit ein Bild
(Titel enthält „heute“ bzw. die id der Möglichkeit). Eine Frage je Karte: höchstens ein „?“.

Themen (#1379): je Ticket und Thema <OPENSPEC_THEMEN_DIR oder ~/.openspec/themen>/<schlüssel>/;
`--fuer <rechner>/<adresse>` bindet an eine Wartestelle. Befehle `themen`, `zeigen <schlüssel>`,
`schliessen --ticket "<repo>#<nr>" --thema "…" --satz "<ein Satz>" [--wahl <id>]`, `zuordnen <schlüssel>`,
`verwerfen <schlüssel> --grund "<ein Satz>"` (#1502). Die Karte leitet das Cockpit aus dem Live-Zustand
der Wartestelle bzw. des ablegenden Leitstands ab (#1502); das Thema ist das Archiv.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.parse
from pathlib import Path

AUFBEWAHREN = 30 * 86400
ID = re.compile(r"[A-Za-z0-9_-]+")
# #1818: nur diese Fragen gehen an den PO (core/agents/leitstand.md, Wartemeldungen Punkt 4)
PRODUKTFRAGEN = {"richtung": "Richtung oder Umfang", "gestaltung": "Auswahl eines Entwurfs", "neues": "Neues für Nutzer",
                 "aussenwirkung": "Nachricht oder Schreiben nach außen", "rechte": "mehr Rechte als vorgesehen",
                 "geraet": "Arbeit auf Geräten", "kosten": "Kosten", "unumkehrbar": "Unumkehrbares"}
_QUELLE = r"(?:werkzeug|tool|skript|script|befehl|programm|hinweistext|text|meldung|sitzung|session|regel|--echt)\w*"
_FREIGABE = r"(?:freigabe|freigeben|zustimmung|bestätigung|hennings ja|ja (?:des po|von henning)|\bok\b)"
_FORDERT = r"(?:verlang|forder|brauch|benötig|sagt|nennt|steht|will|möchte|wartet|nur mit)"
VERLANGT = re.compile(rf"\b{_QUELLE}\b[^.;]*{_FORDERT}[^.;]*{_FREIGABE}|{_QUELLE}\b[^.;]*\b(?:verlangt|fordert) (?:es|das|sie|ihn)\b"
                      rf"|{_FREIGABE}[^.;]*{_FORDERT}[^.;]*\b{_QUELLE}|nur mit --echt", re.IGNORECASE)
WEB = re.compile(r"https?://\S+", re.IGNORECASE)
SCHLUESSEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
MARKE = re.compile(r"\s*\[Thema ([A-Za-z0-9][A-Za-z0-9._-]*)\]\s*")  # Eingabe aus dem Cockpit (#1394)
FUER = re.compile(r"(?:[A-Za-z0-9][A-Za-z0-9._-]*/)?[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
FREMD = re.compile(r"\s*(?:<(?:hc from=|cross-session-message|agent-message|task-notification|system-reminder"
                   r"|ci-monitor-event|bash-(?:input|stdout|stderr)|local-command-)|\[SYSTEM NOTIFICATION"
                   r"|\[Subagent hand-back|Wartemeldung|[\w:.-]+ hook feedback:)", re.IGNORECASE)  # Eingaben anderer Sitzungen und automatische Meldungen
HUELLE = re.compile(r"^\s*<pasted_content[^>]*>\s*|\s*</pasted_content[^>]*>\s*$")  # Terminal-Einfügung
# Pfade dürfen Leerzeichen und ein Klammerpaar enthalten; jedes Leerzeichen gehört genau einem Teil (#1401: linear)
# Trenner nur ASCII; Unicode-Leerzeichen (macOS-Bildschirmfotos: U+202F) gehören zum Pfad
_TEIL = r'(?:[^ \t\n()<>"]|\([^()\n]*\))'
BILD = re.compile(rf'!\[[^\]]*\]\([ \t\n]*<?({_TEIL}(?:[ \t]*{_TEIL})*)>?(?:[ \t\n]+"[^"\n]*")?[ \t\n]*\)')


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


def produktfrage(wert) -> tuple[dict, list[str]]:
    """'<art>|<worum es dem PO geht>' (#1818) → ({art, text}, was fehlt)."""
    art, _, text = (wert or "").partition("|")
    art, text = art.strip().lower(), " ".join(text.split())
    p = {"art": art, "text": text}
    if art not in PRODUKTFRAGEN or not text:
        arten = ", ".join(f"{k} ({v})" for k, v in PRODUKTFRAGEN.items())
        return p, [f"Produktfrage (--produktfrage \"<art>|<worum es dem PO geht>\"; Arten: {arten}). Passt keine, entscheidest du selbst"]
    if VERLANGT.search(text):
        return p, ["Produktfrage: Dass ein Werkzeug, ein Text oder eine Sitzung die Freigabe verlangt, ist kein Grund, den PO zu fragen. "
                   "Behebung oder Teil eines freigegebenen Tickets ohne Außenwirkung, Kosten, Unumkehrbares entscheidest du selbst und "
                   "lässt den Text berichtigen; sonst nenne den Grund in der Sache. Eine Sperre der Sicherheitsprüfung umgehst du nie"]
    return p, []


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
    frage_art, mangel = produktfrage(a.produktfrage)
    fehlt += mangel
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
         "tickets": tickets, "thema": (a.thema or "").strip(), "produktfrage": frage_art, "bilder": bilder}
    return g, fehlt


def aufraeumen(ziel: Path, muster=("*.json",)) -> None:
    grenze = time.time() - AUFBEWAHREN
    for datei in (d for m in muster for d in ziel.glob(m) if d.is_file()):
        try:
            if datei.stat().st_mtime < grenze:
                datei.unlink()
        except OSError:
            pass


# --- Themenablage (#1379) ----------------------------------------------------------------

def themen_ordner() -> Path:
    return Path(os.environ.get("OPENSPEC_THEMEN_DIR") or Path.home() / ".openspec/themen").resolve()


def alte_themen_weg(ziel: Path) -> None:
    """#1396: entschiedene und erledigte Themen nach 30 Tagen weg; offene bleiben unbegrenzt."""
    grenze = time.time() - AUFBEWAHREN
    for pfad in (d for d in ziel.iterdir() if d.is_dir()):
        t = thema_lesen(pfad)
        try:
            if t and t.get("zustand") != "offen" and (pfad / "thema.json").stat().st_mtime < grenze:
                shutil.rmtree(pfad, ignore_errors=True)
        except OSError:
            pass


def schluessel_von(ticket: dict, thema: str) -> str:
    """Repo, Nummer, Kurzform des Themas und Prüfwert über den genauen Text; nur [A-Za-z0-9._-]."""
    kurz = unicodedata.normalize("NFKD", thema).encode("ascii", "ignore").decode().lower()
    kurz = re.sub(r"[^a-z0-9]+", "-", kurz).strip("-")[:40].strip("-")
    pruef = hashlib.sha1(thema.encode("utf-8")).hexdigest()[:6]
    repo = re.sub(r"(?i)^henemm/", "", ticket["repo"])  # #1401: `beispiel` und `henemm/beispiel` sind ein Ticket
    return re.sub(r"[^A-Za-z0-9._-]", "-", f"{repo}-{ticket['nr']}-{kurz}-{pruef}")


def thema_lesen(pfad: Path) -> dict | None:
    try:
        t = json.loads((pfad / "thema.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return t if isinstance(t, dict) and isinstance(t.get("verlauf"), list) else None


def privat_schreiben(datei: Path, text: str) -> None:
    with os.fdopen(os.open(datei, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                   encoding="utf-8", errors="replace") as f:  # einzelne Surrogate
        f.write(text)


def thema_schreiben(pfad: Path, t: dict) -> None:
    """Atomar, Ordner 0700 und Datei 0600 (nur der eigene Benutzer)."""
    pfad.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    pfad.mkdir(mode=0o700, exist_ok=True)
    os.chmod(pfad, 0o700)
    tmp = pfad / f".thema.{os.getpid()}.tmp"
    privat_schreiben(tmp, json.dumps(t, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, pfad / "thema.json")


@contextlib.contextmanager
def gesperrt(pfad: Path):
    """Sperre über die Themenablage; liefert den darunter frisch gelesenen Stand (None: keiner)."""
    pfad.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(pfad.parent / ".lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield thema_lesen(pfad)


def offene_themen():
    ziel = themen_ordner()
    for pfad in sorted(ziel.iterdir()) if ziel.is_dir() else []:
        t = thema_lesen(pfad) if pfad.is_dir() else None
        if t and t.get("zustand") == "offen":
            yield pfad, t


def spur(terminal: str, art: str = "zug") -> Path:
    """Je Terminal: Themen des laufenden Zugs (`zug`) bzw. die Eingabe des PO für `zuordnen` (`eingabe`)."""
    return themen_ordner() / (f".{art}-" + re.sub(r"[^A-Za-z0-9._-]", "_", terminal))


def zug_lesen(terminal: str) -> dict:
    """{"ende": Stop gesehen, "themen": {schluessel: Nummer des Antwort-Eintrags oder None}}."""
    try:
        z = json.loads(spur(terminal).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return z if isinstance(z, dict) else {}


def merken(terminal: str, schluessel: str) -> None:
    z = zug_lesen(terminal)
    z.setdefault("themen", {}).setdefault(schluessel, None)
    privat_schreiben(spur(terminal), json.dumps(z))


def labels_weg(terminal: str, gid) -> None:
    if not terminal or not isinstance(gid, str) or not gid:
        return
    hc = os.environ.get("HC") or "hc"
    for k in (f"openspec.frage.{gid}", f"openspec.grundlage.{gid}"):
        try:
            subprocess.run([hc, "label", terminal, f"{k}="], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            pass


def bilder_kopieren(pfad: Path, text: str, nr) -> list:
    """Lokale Bilder (bis 10 MB) nach bilder/ kopieren, Pfade relativ zum Themenordner;
    http- und https-Adressen bleiben Adressen."""
    erg = []
    for i, ziel in enumerate(BILD.findall(text)):
        if WEB.fullmatch(ziel):
            erg.append(ziel)
            continue
        try:
            roh = ziel[7:] if ziel.lower().startswith("file://") else ziel
            quelle = Path(roh).expanduser()
            if not quelle.is_file():  # #1401: `%20` statt Leerzeichen; wörtlicher Name geht vor
                quelle = Path(urllib.parse.unquote(roh)).expanduser()
            if (not quelle.is_absolute() or quelle.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp")
                    or not quelle.is_file() or quelle.stat().st_size > 10 * 1024 * 1024):
                continue
            (pfad / "bilder").mkdir(mode=0o700, exist_ok=True)
            name = f"bilder/{nr}-{i}-{re.sub(r'[^A-Za-z0-9._-]', '_', quelle.name)}"
            shutil.copyfile(quelle, pfad / name)
            erg.append(name)
        except (OSError, ValueError, RuntimeError):
            continue
    return erg


def eintragen(schluessel: str, von: str, text: str, bilder: bool = False, an: int | None = None) -> int | None:
    """Eintrag an ein offenes Thema anhängen (`an`: Text an diesen Eintrag) und seine Nummer
    liefern; unbekannt oder entschieden: nichts."""
    if not SCHLUESSEL.fullmatch(schluessel or ""):
        return None
    pfad = themen_ordner() / schluessel
    with gesperrt(pfad) as t:
        if not t or t.get("zustand") != "offen":
            return None
        nr = len(t["verlauf"]) if an is None else an
        alt = t["verlauf"][nr] if an is not None else {}
        if alt and alt["text"].endswith(text):
            return nr  # nicht doppeln
        e = {"von": von, "text": f"{alt['text']}\n\n{text}" if alt else text, "zeit": int(time.time())}
        neu = bilder_kopieren(pfad, text, f"{nr}-{len(alt.get('text', ''))}") if bilder else []
        kopien = alt.get("bilder", []) + neu
        if kopien:
            e["bilder"] = kopien
        t["verlauf"][nr:nr + 1] = [e]
        thema_schreiben(pfad, t)
    return nr


def wartestelle(fuer) -> dict | None:
    """#1502: Wartestelle der fragenden Sitzung laut `hc get <fuer> --json` (lebt und wartet);
    sonst Warnung auf STDERR und None."""
    if not fuer:
        return None
    d, grund = None, "hc get gescheitert"
    try:
        r = subprocess.run([os.environ.get("HC") or "hc", "get", fuer, "--json"], capture_output=True, text=True,
                           timeout=20, stdin=subprocess.DEVNULL)
        d = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    if isinstance(d, dict):
        status = (d.get("status") if isinstance(d.get("status"), dict) else {}).get("state")
        turn = d.get("turn")
        if d.get("state") == "gone":
            grund = "beendet"
        elif status not in ("idle", "done", "blocked"):
            grund = "arbeitet" if status == "working" else "Status unbekannt"
        elif not isinstance(turn, int) or isinstance(turn, bool):
            grund = "Zug unbekannt"
        else:
            return {"adresse": fuer, "turn": turn}
    print(f"WARNUNG=Sitzung {fuer} wartet nicht ({grund}): keine Karte; erneut ablegen, sobald sie wartet",
          file=sys.stderr)
    return None


def thema_ablegen(g: dict, fuer, terminal: str, stelle: dict | None = None) -> None:
    """Thema zur Grundlage anlegen oder ihren Vorschlag ersetzen (Verlauf und Satz bleiben);
    #1502: neuer Vorschlag `offen`, Wartestelle und ablegender Leitstand."""
    pfad = Path(g["thema_pfad"])
    titel = next(m["titel"] for m in g["moeglichkeiten"] if m["id"] == g["empfehlung"]["id"])
    text = f"{g['frage']} Empfehlung: {titel} ({g['empfehlung']['grund']})"
    tk = g["tickets"][0]
    with gesperrt(pfad) as alt:
        verlauf, alt = (alt["verlauf"], alt) if alt else ([], {})
        if alt:
            text, fuer = f"Vorschlag geändert: {text}", fuer or alt.get("fuer")
        neu = {k: v for k, v in alt.items() if k not in ("gewaehlt", "verworfen", "po_eingetragen", "wartestelle")}
        neu.update({
            "ticket": f"{tk['repo']}#{tk['nr']}", "thema": g["thema"], "zustand": "offen",
            "moeglichkeiten": g["moeglichkeiten"], "empfehlung": g["empfehlung"], "grundlage": g["id"],
            "fuer": fuer, "abgelegt": time.time(), "projekt": None, "leitstand": terminal, "vorschlag": "offen",
            "verlauf": [*verlauf, {"von": "Leitstand", "text": text, "zeit": int(time.time())}]})
        if stelle:
            neu["wartestelle"] = stelle
        thema_schreiben(pfad, neu)
    if alt.get("grundlage") not in (None, g["id"]):
        labels_weg(terminal, alt["grundlage"])
    merken(terminal, pfad.name)


KARENZ_GESCHLOSSEN = 600  # #1592: so lange (Sekunden) muss ein Ticket geschlossen sein, bevor das Thema erledigt wird


def ticket_geschlossen(ticket) -> bool:
    """#1489: nur ein in GitHub gelesener Zustand CLOSED zählt; Fehler und alles andere: offen.
    #1592: erst nach KARENZ_GESCHLOSSEN seit `closedAt` (kurz geschlossene, sofort wieder geöffnete
    Tickets); fehlt `closedAt`, gilt der Zustand allein."""
    repo, _, nr = str(ticket or "").rpartition("#")
    repo = repo.strip()
    if not re.fullmatch(r"[\w.-]+(/[\w.-]+)?", repo) or not nr.strip().isdigit():
        return False
    try:
        r = subprocess.run([os.environ.get("GH") or "gh", "issue", "view", nr.strip(), "--repo",
                            repo if "/" in repo else f"henemm/{repo}", "--json", "state,closedAt"],
                           capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            return False
        d = json.loads(r.stdout)
        if d.get("state") != "CLOSED":
            return False
        if d.get("closedAt"):
            seit = time.time() - datetime.datetime.fromisoformat(str(d["closedAt"]).replace("Z", "+00:00")).timestamp()
            return seit >= KARENZ_GESCHLOSSEN
        return True
    except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
        return False


def ticket_projekt(ticket) -> str:
    """#1502: Projektname zum Ticket wie im Leitstand: letzter Teil des Repos, klein, `-` = `_`."""
    return str(ticket or "").rpartition("#")[0].strip().rpartition("/")[2].lower().replace("-", "_")


def tickets_pruefen(terminal: str, projekt=None) -> list:
    """#1489: offene Themen mit geschlossenem Ticket werden erledigt (Labels der Grundlage weg);
    je Ticket eine Abfrage. #1502: `projekt` (Namen) beschränkt auf Themen dieser Projekte.
    Liefert die Schlüssel der erledigten Themen."""
    zu, erledigt = {}, []
    for pfad, t in list(offene_themen()):
        tk = t.get("ticket")
        if projekt is not None and ticket_projekt(tk) not in projekt:
            continue
        if tk not in zu:
            zu[tk] = ticket_geschlossen(tk)
        if not zu[tk]:
            continue
        with gesperrt(pfad) as neu:
            if not neu or neu.get("zustand") != "offen":
                continue
            neu.update(zustand="erledigt", erledigt={"wo": "Ticket geschlossen", "zeit": time.strftime("%Y-%m-%d %H:%M")})
            thema_schreiben(pfad, neu)
        labels_weg(terminal, neu.get("grundlage"))
        erledigt.append(pfad.name)
    return erledigt


def fehler(text: str) -> int:
    print(f"FEHLER={text}", file=sys.stderr)
    return 1


def themen(_a) -> int:
    for pfad, t in offene_themen():
        print(f"{pfad.name}  {t.get('ticket')}  {t.get('thema')}  {len(t['verlauf'])} Einträge")
    return 0


def pruefen(_a) -> int:
    for schluessel in tickets_pruefen(os.environ.get("HC_TERMINAL_ID", "")):
        print(f"ERLEDIGT={schluessel}")
    return 0


def geprueft(a) -> int:
    """#1489, seit #1502 ohne Wirkung: bleibt, damit ältere Leitstand-Aufträge nicht brechen."""
    print(f"GEPRUEFT={a.schluessel}")
    return 0


KEINE = "Der PO hat keine der Möglichkeiten gewählt"
WAEHLE = "Ich wähle:"


def _verworfen(t: dict, grund: str) -> None:
    t.update(vorschlag="verworfen", verworfen={"grund": grund, "zeit": int(time.time())})


def verwerfen(a) -> int:
    """#1502: Vorschlag eines offenen Themas verwerfen (Grund Pflicht, ein Satz); Thema bleibt offen."""
    grund = a.grund or ""
    if not grund.strip() or "\n" in grund or "\r" in grund:
        return fehler("Grund fehlt oder hat einen Zeilenumbruch (--grund \"<ein Satz>\")")
    if not SCHLUESSEL.fullmatch(a.schluessel or ""):
        return fehler(f"kein offenes Thema {a.schluessel}")
    pfad = themen_ordner() / a.schluessel
    with gesperrt(pfad) as t:
        if not t or t.get("zustand") != "offen":
            return fehler(f"kein offenes Thema {a.schluessel}")
        _verworfen(t, grund.strip())
        t["verlauf"].append({"von": "Leitstand", "text": f"Vorschlag verworfen: {grund.strip()}",
                             "zeit": int(time.time())})
        thema_schreiben(pfad, t)
    labels_weg(os.environ.get("HC_TERMINAL_ID", ""), t.get("grundlage"))
    print(f"VERWORFEN={a.schluessel}")
    return 0


def marke_auswerten(schluessel: str, text: str, terminal: str) -> str | None:
    """#1502: Eingabe mit Marke: „Ich wähle: <Titel>“ (Titel exakt) wählt, „Keine davon“ verwirft;
    nur bei offenem Vorschlag, Labels der Grundlage am Terminal der Eingabe weg. Neuer Vorschlag oder None."""
    text = (text or "").strip()
    if not SCHLUESSEL.fullmatch(schluessel or ""):
        return None
    pfad = themen_ordner() / schluessel
    with gesperrt(pfad) as t:
        if not t or t.get("zustand") != "offen" or t.get("vorschlag", "offen") != "offen":
            return None
        if text.lower() == "keine davon":
            _verworfen(t, KEINE)
        elif text.startswith(WAEHLE):
            titel = text[len(WAEHLE):].strip()
            wahl = next((m.get("id") for m in t.get("moeglichkeiten") or []
                         if isinstance(m, dict) and str(m.get("titel") or "").strip() == titel), None)
            if wahl is None:
                return None
            t.update(vorschlag="gewaehlt", gewaehlt=wahl)
        else:
            return None
        thema_schreiben(pfad, t)
    labels_weg(terminal, t.get("grundlage"))
    return t["vorschlag"]


def wartestelle_eintragen(terminal: str, text: str) -> list:
    """#1502 AC-2: Eingabe des PO in der wartenden Sitzung als Eintrag „PO“ an jedes offene Thema
    mit dieser Wartestelle (Adresse ohne Rechner-Teil), je Wartestelle einmal. Liefert die Schlüssel."""
    erg = []
    for pfad, t in list(offene_themen()) if terminal else []:
        ws = t.get("wartestelle")
        if (not isinstance(ws, dict) or str(ws.get("adresse") or "").rpartition("/")[2] != terminal
                or t.get("po_eingetragen") == ws.get("turn")):
            continue
        with gesperrt(pfad) as neu:
            if (not neu or neu.get("zustand") != "offen" or neu.get("wartestelle") != ws
                    or neu.get("po_eingetragen") == ws.get("turn")):
                continue
            neu["verlauf"].append({"von": "PO", "text": text, "zeit": int(time.time())})
            neu["po_eingetragen"] = ws.get("turn")
            thema_schreiben(pfad, neu)
        erg.append(pfad.name)
    return erg


def zeigen(a) -> int:
    t = thema_lesen(themen_ordner() / a.schluessel) if SCHLUESSEL.fullmatch(a.schluessel) else None
    if not t:
        return fehler(f"Thema {a.schluessel} gibt es nicht")
    emp = t.get("empfehlung") or {}
    print(f"Thema: {t.get('thema')} ({t.get('ticket')}), {t.get('zustand')}, Grundlage {t.get('grundlage')}",
          "Möglichkeiten:", *[f"- {m.get('id')}: {m.get('titel')}: {m.get('folge')}"
                              for m in t.get("moeglichkeiten") or []],
          f"Empfehlung: {emp.get('id')}, weil {emp.get('grund')}", "Verlauf:", sep="\n")
    for e in t["verlauf"]:
        print(f"--- {e.get('von')}:", e.get("text"), *[f"    Bild: {b}" for b in e.get("bilder") or []], sep="\n")
    return 0


def zuordnen(a) -> int:
    """Den laufenden Zug (Eingabe des PO ohne Marke und Antwort) einem offenen Thema zuordnen."""
    terminal = os.environ.get("HC_TERMINAL_ID", "")
    t = thema_lesen(themen_ordner() / a.schluessel) if SCHLUESSEL.fullmatch(a.schluessel) else None
    if not terminal or not t or t.get("zustand") != "offen":
        return fehler(f"kein offenes Thema {a.schluessel} (oder HC_TERMINAL_ID fehlt)")
    eingabe = spur(terminal, "eingabe")
    z = zug_lesen(terminal)
    if eingabe.is_file() and a.schluessel not in z.get("po", []):  # je Thema einmal
        eintragen(a.schluessel, "PO", eingabe.read_text(encoding="utf-8"))
        privat_schreiben(spur(terminal), json.dumps({**z, "po": [*z.get("po", []), a.schluessel]}))
    merken(terminal, a.schluessel)
    print(f"ZUGEORDNET={a.schluessel}")
    return 0


def schliessen(a) -> int:
    """Entscheidung als Satz am Ticket kommentieren, dann das Thema `entschieden`."""
    repo, _, nr = (a.ticket or "").partition("#")
    satz = (a.satz or "").strip()
    if not satz or "\n" in (a.satz or "") or "\r" in (a.satz or ""):
        return fehler("Satz fehlt oder hat einen Zeilenumbruch (--satz \"<ein Satz>\")")
    von = {"po": "PO", "leitstand": "Leitstand"}.get((a.von or "po").strip().lower())
    if von is None:
        return fehler(f"--von ungültig: {a.von} (po oder leitstand)")
    repo = repo.strip()
    if not re.fullmatch(r"[\w.-]+(/[\w.-]+)?", repo) or not nr.strip().isdigit():
        return fehler(f"Ticket ungültig: {a.ticket} (Form \"<repo>#<nr>\")")
    pfad = themen_ordner() / schluessel_von({"repo": repo, "nr": int(nr)}, (a.thema or "").strip())
    t = thema_lesen(pfad)
    if not t or t.get("zustand") != "offen":
        return fehler(f"kein offenes Thema {pfad.name}")
    wahl = a.wahl if a.wahl is not None else t.get("gewaehlt")  # #1502
    if wahl is not None and wahl not in [m.get("id") for m in t.get("moeglichkeiten") or [] if isinstance(m, dict)]:
        return fehler(f"--wahl {wahl} ist keine Möglichkeit des Themas {pfad.name}")
    try:
        r = subprocess.run([os.environ.get("GH") or "gh", "issue", "comment", str(int(nr)), "--repo",
                            repo if "/" in repo else f"henemm/{repo}", "--body", satz],
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        grund = None if r.returncode == 0 else (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        grund = str(e)
    if grund is not None:
        return fehler(f"Kommentar am Ticket gescheitert, Thema bleibt offen ({grund})")
    with gesperrt(pfad) as t:
        t.update(zustand="entschieden", satz=satz, entschieden=time.strftime("%Y-%m-%d %H:%M"),
                 entschieden_von=von, **({"wahl": wahl} if wahl is not None else {}))
        thema_schreiben(pfad, t)
    labels_weg(os.environ.get("HC_TERMINAL_ID", ""), t.get("grundlage"))
    print(f"ENTSCHIEDEN={pfad.name}")
    return 0


def _abgleich_still(terminal: str) -> None:
    """Vor jeder neuen Frage: Ticketabgleich (#1489 AC-5, fail-open), dann Aufräumen der Themenablage."""
    try:
        tickets_pruefen(terminal)
    except Exception:
        pass
    if themen_ordner().is_dir():  # #1401: liegengebliebene Merkdateien
        aufraeumen(themen_ordner(), (".eingabe-*", ".zug-*"))
        alte_themen_weg(themen_ordner())


def ablegen(a) -> int:
    g, fehlt = grundlage(a)
    terminal = os.environ.get("HC_TERMINAL_ID", "")
    if not terminal:
        fehlt.append("eigenes Terminal (HC_TERMINAL_ID)")
    if a.fuer is not None and not FUER.fullmatch(a.fuer):
        fehlt.append("Bindung (--fuer \"<rechner>/<adresse>\" der Arbeitssitzung)")
    if fehlt:
        print("FEHLER=Grundlage unvollständig: die Frage geht an den Leitstand zurück, nicht an den PO. Zu ergänzen:",
              file=sys.stderr)
        for teil in fehlt:
            print(f"- {teil}", file=sys.stderr)
        return 1
    ziel = ordner()
    ziel.mkdir(parents=True, exist_ok=True)
    aufraeumen(ziel)
    _abgleich_still(terminal)
    g["thema_pfad"] = str(themen_ordner() / schluessel_von(g["tickets"][0], g["thema"]))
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
    try:
        thema_ablegen(g, a.fuer, terminal, wartestelle(a.fuer))
    except OSError as e:  # Frage und Labels stehen schon
        print(f"WARNUNG=Thema nicht abgelegt ({e})", file=sys.stderr)
    print(f"GRUNDLAGE={datei}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Grundlage einer Entscheidung ablegen (#1297)")
    sub = p.add_subparsers(dest="befehl", required=True)
    a = sub.add_parser("ablegen")
    for name in ("frage", "heute", "danach", "wegfall", "empfehlung", "grund", "thema", "produktfrage", "id", "fuer"):
        a.add_argument(f"--{name}")
    for name in ("moeglichkeit", "ticket", "bild"):
        a.add_argument(f"--{name}", action="append")
    a.add_argument("--ohne-ticket", action="store_true", help=argparse.SUPPRESS)  # #1378: abgewiesen mit Hinweis
    a.add_argument("--art", choices=("frage", "gestaltung"), default="frage")
    a.set_defaults(lauf=ablegen)
    sub.add_parser("themen").set_defaults(lauf=themen)
    sub.add_parser("pruefen").set_defaults(lauf=pruefen)
    z = sub.add_parser("geprueft")
    z.add_argument("schluessel")
    z.set_defaults(lauf=geprueft)
    z = sub.add_parser("verwerfen")
    z.add_argument("schluessel")
    z.add_argument("--grund")
    z.set_defaults(lauf=verwerfen)
    z = sub.add_parser("zeigen")
    z.add_argument("schluessel")
    z.set_defaults(lauf=zeigen)
    z = sub.add_parser("zuordnen")
    z.add_argument("schluessel")
    z.set_defaults(lauf=zuordnen)
    s = sub.add_parser("schliessen")
    for name in ("ticket", "thema", "satz", "von", "wahl"):
        s.add_argument(f"--{name}")
    s.set_defaults(lauf=schliessen)
    args = p.parse_args(argv)
    return args.lauf(args)


if __name__ == "__main__":
    sys.exit(main())
