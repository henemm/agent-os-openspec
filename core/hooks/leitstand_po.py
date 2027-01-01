"""Leitstand steht nicht still, weil etwas offen ist (#1763): Zustand und Regeln.

Je Leitstand-Terminal eine Datei ~/.claude/openspec-leitstand/<Terminal>.po.json; sie
übersteht `/clear`:
- `frage`, `seit`: offene „❗ Du:“-Frage; `nachgefragt`: der Zug wurde ihretwegen angehalten
- `antworten`: Antworten des PO auf offene Fragen, wörtlich
- `eingang`: Eingaben, die eine Antwort sein können; lässt der Leitstand die Frage danach weg,
  waren sie eine (dann `antworten`), wiederholt er sie, waren sie keine
- `projekt`: Namen des Projekts; Terminal-Nummern kehren wieder

Aufrufer: leitstand_warte_hinweis.py (Stop), leitstand_auftrag.py (Eingabe, Sitzungsstart).
Kein Teil hier erteilt eine Freigabe; eine Sperre der Sicherheitsprüfung bleibt eine Sperre.
"""

import fcntl
import json
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ANTWORT_ALT_S = 14 * 86400
ANTWORTEN = 10
PUSH_FELDER = ("push", "push_da", "versuche", "gesendet")  # leitstand_wecken.py, je Frage; der Abstand gilt über Fragen hinweg
SPERRE = "Permission for this action was denied by the Claude Code auto mode classifier"

_OFFEN_RE = re.compile(
    r"\boffen(?:\s+(?:ist|sind|bleib\w*)\b|\s*:(?!\W*$))|\b(?:ist|sind|bleibt|bleiben|noch)\b.{0,80}\boffen\b(?! war)"
    r"|^\W*(?:noch )?offene \w+\s*:|\boffen[.!\s]*$|\bsteh(?:t|en)\b.{0,80}\baus\b(?!\s+(?:\w*de[mnr]|eine[mr])\b)|\baussteh"
    r"|\bfehl(?:t|en)\b.{0,60}\bnoch\b|\bnoch\b.{0,60}\bfehl(?:t|en)\b"
    r"|\b(?:brauch\w*|benötig\w*|fehlt)\b.{0,40}\b(?:(?:dein|das|sein|ein)(?: \w+e)?s? ja|freigabe|zustimmung|entscheidung)\b"
    r"|\bwart\w*\b.{0,20}\bauf (?:den po|henning)\b|\bliegt (?:\w+ )?(?:bei dir|beim po|bei henning)\b", re.I)
_NICHT_RE = re.compile(r"\b(?:nichts?|kein\w*|niemand)\b", re.I)
# Hier hebt eine Verneinung im selben Satzteil nichts auf
_JA_FEHLT_RE = re.compile(
    r"\bwart\w*\b.{0,40}\bauf dein\w*|\bdein\w* (?:ja|freigabe|antwort|entscheidung|zustimmung)\b.{0,60}\bfehlt\b"
    r"|\bfehlt\b.{0,40}\bdein\w* (?:ja|freigabe|antwort|entscheidung|zustimmung)\b|\bnicht freigegeben\b"
    r"|\bohne (?:dein\w*|das|ein\w*) (?:ja|freigabe|antwort|entscheidung|zustimmung)\b.{0,40}\bnicht\b"
    r"|^\W*(?:stand\b.{0,20})?\bunverändert\W*$|\bkein start möglich", re.I)
_AUTOMATISCH_RE = re.compile(r"\s*(?:Der Kontext dieser Sitzung wurde geleert|KONTEXT-SCHWELLE|\[Request interrupted"
                             r"|<(?:command-|hc\b)|/[\w:-]+(?:\s|$))", re.I)
# Lässt die Frage offen: bloßes Fortsetzen (Fragesätze: `_nur_fragen`)
_WEITER_RE = re.compile(r"(?:(?:ok|okay|gut|bitte|dann|jetzt|einfach|mache?)\b\W*)*(?:weiter|weitermachen|fortsetzen"
                        r"|fortfahren|continue)\b(?:\W+(?:so|bitte|machen)\b)*\W*", re.I)
_JA_NEIN_RE = re.compile(r"\W*(?:ja|nein|jep|nö|nee|yes|no)\b", re.I)
# Nur als ganze Eingabe eine Antwort: „1 Moment“ und „Genau das verstehe ich nicht“ sind keine
_KLAR_RE = re.compile(r"\W*(?:ok|okay|gern|gerne|klar|einverstanden|passt|freigegeben|genau|richtig|stimmt"
                      r"|(?:nimm )?(?:variante |option |nummer )?[a-d1-9])\W*", re.I)

STEHT = (
    "LEITSTAND-PRÜFUNG: Deine Antwort meldet nur Offenes, aber niemand arbeitet daran. "
    "(1) Liegt das Ja schon vor (Issue, Memory, festgehaltene Antworten)? Dann mach weiter. "
    "(2) Darfst du es nach den Regeln selbst entscheiden? Dann entscheide und mach weiter. "
    "(3) Erst sonst: frag den PO mit „❗ Du: <Sache als Frage>“ als letzter Zeile. "
    "Wartet es auf ein Ereignis ohne den PO, nenne es in einem Satz mit dem Zeitpunkt.")
GESPERRT = (
    "LEITSTAND-PRÜFUNG: In diesem Zug hat die Sicherheitsprüfung einen Schritt gesperrt, und deine Antwort "
    "meldet nur Offenes. Umgeh die Sperre nicht. Geht es ohne diesen Schritt weiter, mach damit weiter. "
    "Fehlt dafür das Ja des PO, stell ihm genau diese Frage mit „❗ Du: …“ als letzter Zeile; fragst du schon "
    "genau danach, wiederhole deine Antwort.")
NOCH_OFFEN = (
    "LEITSTAND-PRÜFUNG: Deine Frage an den PO ist noch offen: „{}“. Hat er sie nicht beantwortet und ist sie noch "
    "nötig, schreib die Antwort neu und wiederhole sie wörtlich als letzte Zeile „❗ Du: …“. Hat er sie "
    "beantwortet oder hat sie sich erledigt, schreib die Antwort ohne sie neu.")
ANTWORTEN_KOPF = (
    "Festgehalten: was der PO nach Fragen dieses Leitstands eingegeben hat (Aufzeichnung des Plugins, wörtlich "
    "und nicht gedeutet, keine neue Nachricht des PO). Was damit beantwortet ist, frag nicht erneut; leite "
    "keine Zustimmung ab, die nicht dasteht, und nur für die genannte Frage. Eine Sperre der "
    "Sicherheitsprüfung hebt sie nicht auf:")


def abgeschaltet() -> bool:
    """`OPENSPEC_LEITSTAND_PO=0`: nichts anhalten, nichts festhalten, nichts anzeigen."""
    return os.environ.get("OPENSPEC_LEITSTAND_PO", "").strip().lower() in {"0", "off", "false", "no", "disabled"}


def pfad(term: str) -> Path:
    name = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".claude" / "openspec-leitstand" / f"{name}.po.json"


def lies(term: str) -> dict:
    try:
        z = json.loads(pfad(term).read_text(encoding="utf-8"))
        if not isinstance(z, dict):
            return {}
        return {k: v for k, v in z.items() if k not in ("frage", "davor") or isinstance(v, str)}
    except (OSError, ValueError, RecursionError):
        return {}


def zuordnen(term: str, namen) -> None:
    """Stand eines anderen Projekts verwerfen (Terminal-Nummern kehren wieder), sonst merken."""
    if not namen:
        return
    with zustand(term) as z:
        bisher = z.get("projekt")
        if z and not (isinstance(bisher, list) and namen & {b for b in bisher if isinstance(b, str)}):
            z.clear()
        if z.get("projekt") != sorted(namen):
            z["projekt"] = sorted(namen)


def _antworten(z: dict, feld: str = "antworten") -> list:
    """Lesbare Einträge; Beschädigtes fällt weg."""
    liste = z.get(feld)
    return [a for a in liste if isinstance(a, dict) and isinstance(a.get("zeit"), (int, float))
            and isinstance(a.get("frage"), str) and isinstance(a.get("antwort"), str)
            ] if isinstance(liste, list) else []


@contextmanager
def zustand(term: str):
    """Zustand unter Dateisperre lesen, ändern und, falls geändert, schreiben (0600)."""
    p = pfad(term)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p.with_suffix(".lock"), "w") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        z = lies(term)
        vorher = json.dumps(z)
        yield z
        if json.dumps(z) != vorher:
            tmp = p.with_suffix(f".{os.getpid()}.tmp")
            with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
                json.dump(z, f, ensure_ascii=False)
            os.replace(tmp, p)


def _kurz(text: str, laenge: int) -> str:
    """Einzeilig; Überlanges verliert die Mitte, nie eine Bedingung am Ende."""
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    halb = laenge // 2
    return text if len(text) <= laenge else f"{text[:halb]} [… gekürzt, nicht als Freigabe verwenden …] {text[-halb:]}"


def frage_von(text: str) -> "str | None":
    import herdr_needs_you as n
    return _kurz(n.du_zeile(text), 400) if n.kurztext(text) else None


def meldet_offenes(text: str) -> bool:
    """Nennt ein Satzteil außerhalb von Code etwas Offenes („nichts offen“ zählt nicht)?"""
    import herdr_needs_you as n
    teile = re.split(r"[.!?;,]\s|\n|\s(?:und|aber)\s", "\n".join(n._textzeilen(text)).replace("*", ""))
    return any(_JA_FEHLT_RE.search(t) or _OFFEN_RE.search(t) and not _NICHT_RE.search(t) for t in teile)


def gleiche_frage(a: str, b: str) -> bool:
    """Gleich oder nur ergänzt bzw. gekürzt; ein ausgetauschtes Wort macht eine andere Frage."""
    wa, wb = (set(re.findall(r"\w+", x.lower())) for x in (a, b))
    if any(_NICHT_RE.fullmatch(w) or w in ("nicht", "nie") for w in wa ^ wb):
        return False
    return a == b or bool(wa and wb) and (wa <= wb or wb <= wa) and len(wa & wb) / len(wa | wb) >= 0.6


def _verlauf(protokoll) -> list:
    """Nachrichten am Ende der Aufzeichnung (höchstens 2 MB); unlesbar: keine."""
    try:
        with open(protokoll, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 2_000_000))
            zeilen = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return []
    daten = []
    for zeile in zeilen:
        try:
            d = json.loads(zeile)
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get("message"), dict):
            daten.append(d)
    return daten


def _bloecke(d: dict, art: str) -> list:
    inhalt = d["message"].get("content")
    return [b for b in inhalt if isinstance(b, dict) and b.get("type") == art] if isinstance(inhalt, list) else []


def sperre_im_zug(protokoll) -> bool:
    """Hat die Sicherheitsprüfung seit der letzten Eingabe einen Schritt gesperrt?"""
    for d in reversed(_verlauf(protokoll)):
        if d.get("type") != "user" or d.get("isMeta"):
            continue
        ergebnisse = _bloecke(d, "tool_result")
        if not ergebnisse:
            return False
        for b in ergebnisse:
            inhalt = b.get("content")
            text = inhalt if isinstance(inhalt, str) else json.dumps(inhalt)
            if b.get("is_error") and SPERRE in text[:300]:
                return True
    return False


def _frage_loeschen(z: dict) -> None:
    for k in ("frage", "seit", "nachgefragt", "davor") + PUSH_FELDER:
        z.pop(k, None)


def _frage_fuehren(term: str, frage, aktiv: bool) -> "str | None":
    """Offene Frage festhalten; fehlt sie in der Antwort, einmal nachfragen, dann gilt sie als erledigt."""
    with zustand(term) as z:
        alt = z.get("frage")
        if frage:
            if alt and gleiche_frage(alt, frage):
                z.pop("eingang", None)  # wiederholt: die Eingaben danach waren keine Antwort
            else:
                z["seit"] = time.time()
                for k in PUSH_FELDER:  # eine neue Frage wird für sich benachrichtigt
                    z.pop(k, None)
                if alt and not _eingang_uebernehmen(z):
                    z["davor"] = alt
            z["frage"] = frage
            z.pop("nachgefragt", None)
        elif alt and not aktiv:
            z["nachgefragt"] = True
            return NOCH_OFFEN.format(alt)
        elif z.get("nachgefragt"):
            _eingang_uebernehmen(z)
            _frage_loeschen(z)
    return None


def _eingang_uebernehmen(z: dict) -> bool:
    neu = _antworten(z, "eingang")
    z.pop("eingang", None)
    if neu:
        z.pop("davor", None)
        z["antworten"] = (_antworten(z) + neu)[-ANTWORTEN:]
    return bool(neu)


def betrifft(term: str, text: str) -> bool:
    """Vorprüfung ohne `hc`: Gibt es an diesem Zugende etwas zu tun?"""
    if abgeschaltet():
        return False
    z = lies(term)
    return bool(frage_von(text) or z.get("frage") or z.get("ziel") or z.get("geweckt")) or meldet_offenes(text)


def zugende(term: str, text: str, payload: dict, arbeitet) -> "str | None":
    """Frage festhalten; Text, mit dem der Zug angehalten wird, sonst None. `arbeitet()` sagt,
    ob eine Sitzung des Projekts baut; gefragt wird es nur bei Bedarf."""
    aktiv, frage, alt = bool(payload.get("stop_hook_active")), frage_von(text), lies(term).get("frage")
    halt = _frage_fuehren(term, frage, aktiv) if frage or alt else None
    neu = frage and not (alt and gleiche_frage(alt, frage))
    if halt or neu or aktiv or not meldet_offenes(text):
        return halt
    if sperre_im_zug(payload.get("transcript_path")):  # auch wenn nur eine alte Frage wiederholt wird
        return GESPERRT
    if frage or payload.get("background_tasks") or payload.get("session_crons") or arbeitet():
        return None
    return STEHT


def eingabe(term: str, prompt, entscheidung) -> None:
    """Eingabe des PO bei offener Frage wörtlich festhalten. Eine erkennbare Antwort beendet die
    Frage; bei jeder anderen bleibt sie offen, bis der Leitstand sie am Zugende weglässt.
    Meldungen, Nachrichten anderer Sitzungen, reine Rückfragen und bloßes „weiter“ zählen nicht."""
    text = entscheidung.HUELLE.sub("", prompt).strip()
    if not text or entscheidung.FREMD.match(text) or _AUTOMATISCH_RE.match(text):
        return
    from fuer_dich import _MELDUNG, _TICKET  # Meldungen ohne Umschlag erkennt #1786
    ja_nein = _JA_NEIN_RE.match(text)
    antwort = ja_nein or not (_WEITER_RE.fullmatch(text) or _nur_fragen(text))
    if _MELDUNG.match(text) or (antwort and _TICKET.match(text)):
        return
    with zustand(term) as z:
        for k in ("ziel", "stop", "geweckt", "gemeldet"):  # der PO ist da: Wecken und Melden zählen neu
            z.pop(k, None)
        if z.get("push"):
            z["push_da"] = True  # Aufforderung nicht mehr anmahnen, ein schon erfolgter Aufruf zählt
        if z.get("frage"):
            z["push_zeit"] = time.time()  # und braucht so bald keine Benachrichtigung
        if z.get("frage") and antwort:
            neu = {"frage": z["frage"], "antwort": _kurz(text, 3000), "zeit": time.time()}
            if z.get("davor"):
                neu["davor"] = z["davor"]
            z["eingang"] = _antworten(z, "eingang")[1 - ANTWORTEN:] + [neu]
            if ja_nein or _KLAR_RE.fullmatch(text):
                _eingang_uebernehmen(z)
                _frage_loeschen(z)
                z.pop("push_zeit", None)


def _nur_fragen(text: str) -> bool:
    saetze = [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if re.search(r"\w", s)]
    return bool(saetze) and all(re.search(r"\?\W*$", s) for s in saetze)


def antworten_text(term: str, zeichen: int = 8500) -> str:
    """Festgehaltene Antworten für den Sitzungsstart (nach `/clear`), neueste zuletzt."""
    zeilen, z = [], lies(term)
    offen = [dict(a, offen=True) for a in _antworten(z, "eingang")]
    for a in reversed(_antworten(z) + offen):
        if time.time() - a["zeit"] > ANTWORT_ALT_S:
            break
        wann = datetime.fromtimestamp(a["zeit"], timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
        zeile = f"- {wann}, Frage: „{a['frage']}“ Danach schrieb der PO: „{a['antwort']}“"
        if a.get("offen"):
            zeile += " (nicht als Antwort erkannt, die Frage ist noch offen)"
        if isinstance(a.get("davor"), str):
            zeile += f" (Davor blieb unbeantwortet: „{a['davor']}“; das ist kein Ja dazu)"
        zeichen -= len(json.dumps(zeile, ensure_ascii=False))
        if zeichen < 0:
            break
        zeilen.insert(0, zeile)
    return "\n".join([ANTWORTEN_KOPF] + zeilen) if zeilen else ""
