"""„Für dich“: Antworten auf Fragen des PO und Fragen an ihn, je Terminal abgelegt (#1779).

~/.openspec/fuer-dich/<Terminal>.json (0600, unter Dateisperre, atomar): `eintraege` mit id, art
(antwort|frage), zeit, du, text, ganz, abgehakt (Zeitpunkt oder 0). Die Datei hängt am Terminal, nicht
am Verlauf: `/clear`, `/reload-plugins` und `/restart` rühren sie nicht an. Offenes wird nie gelöscht.
Bilder, die die Sitzung mit SendUserFile zeigt, liegen als Kopie in `bilder/` und hängen als `bilder` (datei,
titel, zu) an der Frage, die darauf folgt (#1784); weggeräumt werden sie einen Tag nach dem Abhaken.
Aufruf nur aus herdr_needs_you.py (als `h` übergeben); anzeigen und abhaken macht das Cockpit.
"""

import hashlib
import json
import os
import re
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

BEHALTEN = 50  # abgehakte Einträge
BILD_ENDUNGEN = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
BILD_HOECHSTENS = 10 * 1024 * 1024  # wie BILD_HOECHSTENS im Cockpit
BILD_BLEIBT = 86400  # Sekunden nach dem Abhaken
NACHTRAEGE = 3  # so oft hängt eine Folgeantwort nach „⏳ Läuft noch“ an
_EINGEFUEGT = re.compile(r"<pasted_content\b.*?</pasted_content[^>]*>", re.S)
_FRAGE = re.compile(r"\?(?=[\s\"“”»«')\]*_!?]|$)")
_FORTSETZUNG = ("Der Kontext dieser Sitzung wurde geleert (#1178)", "Beim Leeren liefen Hintergrundbefehle:",
                "Eine Entscheidung des PO ist offen: nicht selbst entscheiden.", "Wartepunkte laut hc (jetzt)",
                "Hinweis aus Terminal ", "Übernahme aus Terminal ")
_BEFEHL = re.compile(r"/[\w:.-]+(?:\s|$)")  # nicht: hineingezogene Datei „/Users/…“
_KNOPF = re.compile(r"Antwort auf deine Frage „.*?“: ", re.S)  # Karte der App (entscheidungen.js)
_GRUNDLAGE = re.compile(r"Zu deiner Frage „.*?“ fehlt die Grundlage: ", re.S)  # von selbst gesendet (main.js)
_FUSSZEILE = re.compile(r"^\s*(?:❗|‼|⚙|✅|⏳)")
# Meldung einer anderen Sitzung ohne Umschlag (`ssh <rechner> hc send`): Terminal als Absender vorn (#1786)
_TERMINAL = r"(?:[\w.-]+/)?t\d[0-9a-z]*\b"
_MELDUNG = re.compile(rf"(?:Von\s+{_TERMINAL}[^\n:?]{{0,60}}:|{_TERMINAL}\s*:|[\w./-]*#\d+\s*\({_TERMINAL})")
_TICKET = re.compile(r"[\w./-]*#\d+\b")  # beginnt wie eine Meldung: Herkunft unklar, nichts abhaken


def pfad(term: str) -> Path:
    return Path.home() / ".openspec" / "fuer-dich" / (re.sub(r"[^A-Za-z0-9._-]", "_", term) + ".json")


@contextmanager
def ablage(term: str):
    """Stand unter Sperre lesen; danach schreiben, wenn er sich geändert hat."""
    import fcntl
    p = pfad(term)
    p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(p.parent, 0o700)
    with open(p.with_suffix(".lock"), "a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        alt = ""
        try:
            alt = p.read_text(encoding="utf-8") if p.exists() else ""
            stand = json.loads(alt or "{}")
            stand["eintraege"] = [e for e in stand.get("eintraege", []) if isinstance(e, dict)]
        except (ValueError, AttributeError, TypeError):
            os.replace(p, p.with_name(p.name + ".kaputt"))  # nichts still wegwerfen
            stand = {"eintraege": []}
        yield stand
        zu = sorted((e for e in stand["eintraege"] if e.get("abgehakt")), key=lambda e: e["abgehakt"])
        weg = {id(e) for e in zu[:-BEHALTEN]}
        stand["eintraege"] = [e for e in stand["eintraege"] if id(e) not in weg]
        neu = json.dumps(stand, ensure_ascii=False)
        if neu != alt and (alt or stand["eintraege"] or stand.get("zug") or stand.get("bilder")):
            tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                           encoding="utf-8", errors="replace") as f:
                f.write(neu)
            os.replace(tmp, p)


def neu(stand: dict, art: str, text: str, du: str = "", ganz: str = "", **mehr) -> dict:
    e = {"id": uuid.uuid4().hex[:12], "art": art, "zeit": int(time.time()), "du": du, "text": text,
         "ganz": ganz if ganz != text else "", "abgehakt": 0, **mehr}
    stand["eintraege"].append(e)
    return e


def _bild_ablegen(quelle: Path) -> str:
    """Kopie im Bildspeicher, benannt nach dem Inhalt; leer, wenn es kein passendes Bild ist."""
    endung = quelle.suffix.lower()
    try:
        if endung not in BILD_ENDUNGEN or not quelle.is_file() or not 0 < quelle.stat().st_size <= BILD_HOECHSTENS:
            return ""
        inhalt = quelle.read_bytes()
        ordner = pfad("x").parent / "bilder"
        ordner.mkdir(mode=0o700, parents=True, exist_ok=True)
        ziel = ordner / (hashlib.sha256(inhalt).hexdigest()[:24] + endung)
        if ziel.exists():
            os.utime(ziel)  # zählt beim Aufräumen wieder als neu
        else:
            tmp = ziel.with_name(f"{ziel.name}.{os.getpid()}.tmp")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
                f.write(inhalt)
            os.replace(tmp, ziel)
        return ziel.name
    except OSError:
        return ""


def _bilder_merken(term: str, payload: dict) -> None:
    """SendUserFile: Bilder kopieren und für die nächste Frage vormerken."""
    ein = payload.get("tool_input")
    ein = ein if isinstance(ein, dict) else {}
    dateien = ein.get("files") if isinstance(ein.get("files"), list) else []
    wege = [Path(payload.get("cwd") or os.getcwd(), d) for d in dateien if isinstance(d, str) and d]
    bilder = [(w, name) for w in wege for name in [_bild_ablegen(w)] if name]
    if not bilder:
        return
    satz = ein["caption"].strip() if isinstance(ein.get("caption"), str) else ""
    einzeln = len(bilder) == 1 and satz
    with ablage(term) as stand:
        stand["bilder"] = [*stand.get("bilder", []), *(
            {"datei": name, "titel": satz if einzeln else re.sub(r"[-_]+", " ", w.stem).strip() or w.name,
             "zu": "" if einzeln else satz} for w, name in bilder)]


def _bilder_anhaengen(stand: dict, e: dict) -> None:
    alle = {}
    for b in [*e.get("bilder", []), *stand.pop("bilder", [])]:
        alle.setdefault(b.get("datei"), {k: v for k, v in b.items() if k != "alt"})
    if alle:
        e["bilder"] = list(alle.values())


def _genannte() -> set:
    """Bilder, die noch gebraucht werden: vorgemerkt, an Offenem oder an kürzlich Abgehaktem."""
    namen, grenze = set(), time.time() - BILD_BLEIBT
    for p in pfad("x").parent.glob("*.json"):
        stand = json.loads(p.read_text(encoding="utf-8"))
        traeger = [stand, *(e for e in stand.get("eintraege", []) if not e.get("abgehakt") or e["abgehakt"] > grenze)]
        namen |= {b.get("datei") for t in traeger for b in t.get("bilder", [])}
    for p in pfad("x").parent.glob("*.kaputt"):  # beiseitegelegt: alles, was sich darin noch lesen lässt
        namen |= set(re.findall(r"\b[0-9a-f]{24}\.\w+", p.read_text(encoding="utf-8", errors="replace")))
    return namen


def aufraeumen() -> None:
    """Nicht mehr gebrauchte Bilder löschen. Zwei Blicke, weil ein Eintrag gerade umziehen kann (erst Ziel,
    dann Quelle geschrieben); eine unlesbare Ablage bricht ab, dann bleibt alles."""
    grenze = time.time() - BILD_BLEIBT
    alte = [p for p in (pfad("x").parent / "bilder").glob("*") if p.stat().st_mtime < grenze]
    if not alte:
        return
    behalten = _genannte() | _genannte()
    for p in alte:
        if p.name not in behalten and p.stat().st_mtime < grenze:
            p.unlink()


def uebernehmen(prev: str, me: str, name: str = "") -> None:
    """Offenes der beendeten Vorgängerin in die Ablage der Nachfolgerin verschieben (#1781). Das Ziel
    wird zuerst geschrieben: ein Abbruch dazwischen verliert nichts, die Kennung verhindert Doppeltes."""
    if pfad(prev) == pfad(me) or not pfad(prev).exists():
        return
    with ablage(prev) as alt:
        offen = [e for e in alt["eintraege"] if not e.get("abgehakt")]
        if not offen:
            return
        with ablage(me) as stand:
            da = {e.get("id") for e in stand["eintraege"]}
            stand["eintraege"] += [{**e, "vorig": True} for e in offen if e.get("id") not in da]
            if name and not stand.get("name"):
                stand["name"] = name
        alt["eintraege"] = [e for e in alt["eintraege"] if e.get("abgehakt")]


def startauftrag(text: str) -> bool:
    """Kam die Eingabe als Auftrag beim Start mit (`claude "<Auftrag>"`), nicht vom PO? Der Auftrag steht
    bei allen Startwegen zuletzt; ein einzelnes Wort dort kann auch ein Schalterwert sein (`--model opus`)."""
    try:
        import herdr_resume
        if len(text.split()) < 2:
            return False
        gefunden = herdr_resume.find_claude(herdr_resume.process_table(), os.getppid())
        return bool(gefunden) and text.strip() == herdr_resume.process_argv(gefunden[0])[1:][-1].strip()
    except Exception:
        return False


def _fragt(text: str, h) -> bool:
    """Fragezeichen außerhalb von Code, Zitat und Adresse?"""
    from klartext_gate import ohne_code
    zeilen = [z for z in h._textzeilen(text) if not z.lstrip().startswith(">")]
    return bool(_FRAGE.search(ohne_code("\n".join(zeilen))))


def frage_an_po(antwort: str, h) -> str:
    """Text hinter „❗ Du:“, sonst der letzte Absatz, wenn er fragt; sonst leer."""
    du = h.du_zeile(antwort)
    if du is not None:
        return "" if h._NICHTS_RE.match(du.strip()) else du.strip()
    zeilen = "\n".join(z for z in h._textzeilen(antwort) if not _FUSSZEILE.match(z))
    letzter = re.split(r"\n\s*\n", zeilen.strip())[-1].strip()
    return letzter if _fragt(letzter, h) else ""


def _eingabe(stand: dict, payload: dict, h) -> None:
    bilder = [b for b in stand.pop("bilder", []) if not b.get("alt")]  # der vorige Zug blieb ohne Frage
    if bilder and not h.abgebrochen(payload.get("transcript_path")):  # nach Esc kam kein Stop
        stand["bilder"] = bilder
    prompt, e = payload["prompt"], h._entscheidung()
    ganz = _EINGEFUEGT.fullmatch(prompt.strip()) and prompt.count("</pasted_content") == 1
    text = (e.HUELLE.sub("", prompt) if ganz else prompt).strip()  # die App hüllt Eingaben ganz ein
    if (not text or text.startswith(_FORTSETZUNG) or _BEFEHL.match(text) or _GRUNDLAGE.match(text)
            or e.FREMD.match(prompt) or e.FREMD.match(text) or _MELDUNG.match(text)):
        return
    marke = e.MARKE.match(text)
    eigen = _EINGEFUEGT.sub(" ", text)
    fragt = not marke and bool(re.match(r"#Q\d*\b", text) or _fragt(_KNOPF.sub("", eigen, count=1), h))
    offen = any(f.get("art") == "frage" and not f.get("abgehakt") for f in stand["eintraege"])
    if (not fragt and _TICKET.match(text)) or ((fragt or offen) and startauftrag(text)):
        return  # der Startauftrag fragt nicht für den PO und hakt Übernommenes nicht ab (#1781)
    zug, esc = stand.get("zug"), h.abgebrochen(payload.get("transcript_path"))
    if zug and (zug.get("id") or (esc and not zug.get("esc"))):  # beantwortet oder mit Esc abgebrochen
        zug = stand["zug"] = None
    if fragt:  # `esc`: der Abbruch lag schon davor, Nachgeschobenes verwirft diesen Zug nicht
        stand["zug"] = {"fragen": [*(zug or {}).get("fragen", []), eigen.strip()], "id": "", "folgen": 0, "esc": esc}
    else:
        for f in stand["eintraege"]:
            if f.get("art") == "frage" and not f.get("abgehakt"):
                f["abgehakt"] = int(time.time())


def _laeuft_noch(text: str, h) -> bool:
    enden = [z for z in h._textzeilen(text) if _FUSSZEILE.match(z)]
    return bool(enden) and "⏳" in enden[-1]


def _antwort(stand: dict, text: str, nochmal: bool, ersetzen: bool, h) -> None:
    """Antwort zur vorgemerkten Frage anlegen, anhängen oder (nach Zurückweisung) ersetzen."""
    zug = stand.get("zug")
    if not zug:
        return
    e = next((x for x in stand["eintraege"] if x.get("id") == zug["id"]), None)
    if e is None:
        zug["id"] = neu(stand, "antwort", text, "\n".join(zug["fragen"]))["id"]
    elif nochmal or zug.get("laeuft"):
        if nochmal and ersetzen:
            e["text"] = zug.get("vorher", "") + text
        else:
            zug["vorher"] = e["text"] + "\n\n"
            e["text"] = zug["vorher"] + text
            zug["folgen"] += not nochmal
        e.update(zeit=int(time.time()), abgehakt=0)
    else:
        stand["zug"] = None
        return
    zug["laeuft"] = _laeuft_noch(text, h) and zug["folgen"] < NACHTRAEGE


def _stop(stand: dict, payload: dict, h) -> None:
    text = payload.get("last_assistant_message")
    if not isinstance(text, str) or not text.strip():
        return
    text = text.strip()
    nochmal, letzter = bool(payload.get("stop_hook_active")), stand.get("letzter") or {}
    _antwort(stand, text, nochmal, bool(letzter.get("ersetzen")), h)
    frage = frage_an_po(text, h)
    if nochmal and letzter.get("ersetzen"):  # neue Fassung derselben Antwort
        weg = [e for e in stand["eintraege"] if not e.get("abgehakt") and e.get("id") == letzter.get("frage")]
        stand["eintraege"] = [e for e in stand["eintraege"] if e not in weg]
        zurueck = [b for e in weg for b in e.get("bilder", [])]
        if zurueck:
            stand["bilder"] = zurueck + stand.get("bilder", [])
    e = next((e for e in stand["eintraege"] if frage and e.get("art") == "frage"
              and not e.get("abgehakt") and e.get("text") == frage), None)
    if e:
        e["zeit"] = int(time.time())
    elif frage:
        e = neu(stand, "frage", frage, ganz=text)
    if e:
        _bilder_anhaengen(stand, e)
    elif not _laeuft_noch(text, h):
        for b in stand.get("bilder", []):
            b["alt"] = True  # verfällt mit der nächsten Eingabe, nicht schon bei einer Nachbesserung
    from klartext_gate import pruefe
    stand["letzter"] = {"frage": e["id"] if e else "", "ersetzen": bool(pruefe(payload))}


def _auswahl(stand: dict, payload: dict, fertig: bool) -> None:
    """AskUserQuestion: vor der Anzeige anlegen, nach der Antwort abhaken."""
    kennung = str(payload.get("tool_use_id") or "")
    if fertig:
        for e in stand["eintraege"]:
            if kennung and e.get("auswahl") == kennung and not e.get("abgehakt"):
                e["abgehakt"] = int(time.time())
        return
    fragen, ganz = [], []
    for q in (payload.get("tool_input") or {}).get("questions") or []:
        fragen.append(str(q.get("question") or "").strip())
        ganz.append("\n".join([fragen[-1], ""] + [
            "- " + ": ".join(t for t in (o.get("label"), o.get("description")) if t)
            for o in q.get("options") or []]))
    if any(fragen):
        _bilder_anhaengen(stand, neu(stand, "frage", "\n".join(fragen), ganz="\n\n".join(ganz), auswahl=kennung))


@contextmanager
def _benannt(term: str, h, binary: str):
    """Ablage; zu einem neuen Eintrag den Namen der Sitzung merken, für die Liste nach ihrem Ende (#1780)."""
    with ablage(term) as stand:
        vorher = {e.get("id") for e in stand["eintraege"]}
        yield stand
        if any(e.get("id") not in vorher for e in stand["eintraege"]):
            stand["name"] = h.terminal_name(binary, term) or stand.get("name", "")


def zug(event: str, payload: dict, term: str, h, binary: str = "") -> None:
    """Ein Ereignis der Sitzung in die Ablage übernehmen; SessionEnd räumt nur Bilder weg."""
    if event in ("PreToolUse", "PostToolUse"):
        if payload.get("tool_name") == "AskUserQuestion":
            with _benannt(term, h, binary) as stand:
                _auswahl(stand, payload, event == "PostToolUse")
        elif payload.get("tool_name") == "SendUserFile" and event == "PostToolUse":
            _bilder_merken(term, payload)
    elif event == "SessionEnd":
        aufraeumen()
    elif event == "UserPromptSubmit" and isinstance(payload.get("prompt"), str):
        with ablage(term) as stand:
            _eingabe(stand, payload, h)
    elif event == "Stop":
        with _benannt(term, h, binary) as stand:
            _stop(stand, payload, h)
