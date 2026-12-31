"""Leitstand steht nicht still, weil etwas offen ist (#1763): Zustand und Regeln.

Je Leitstand-Terminal eine Datei ~/.claude/openspec-leitstand/<Terminal>.po.json; sie
übersteht `/clear`:
- `frage`, `seit`: offene „❗ Du:“-Frage; `nachgefragt`: der Zug wurde ihretwegen angehalten
- `antworten`: Antworten des PO auf offene Fragen, wörtlich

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
SPERRE = "Permission for this action was denied by the Claude Code auto mode classifier"

_OFFEN_RE = re.compile(
    r"\boffen(?:\s+(?:ist|sind|bleib\w*)\b|\s*:)|\b(?:ist|sind|bleibt|bleiben|noch)\b.{0,80}\boffen\b"
    r"|\bsteh(?:t|en)\b.{0,80}\baus\b|\baussteh|\bfehl(?:t|en)\b.{0,60}\bnoch\b|\bnoch\b.{0,60}\bfehl(?:t|en)\b"
    r"|^\W*unverändert\b|\bstand\b.{0,20}\bunverändert\b|\bkein start möglich", re.I)
_NICHTS_OFFEN_RE = re.compile(
    r"\b(?:nichts|nicht mehr|keine?r?s?)\b[^,]{0,60}\b(?:offen|aus|aussteh\w*|fehlt)\b", re.I)
_AUTOMATISCH_RE = re.compile(r"\s*(?:Der Kontext dieser Sitzung wurde geleert|KONTEXT-SCHWELLE|\[Request interrupted"
                             r"|<(?:command-|hc\b)|/)", re.I)

STEHT = (
    "LEITSTAND-PRÜFUNG: Deine Antwort meldet nur Offenes, aber niemand arbeitet daran. "
    "(1) Liegt das Ja schon vor (Issue, Memory, festgehaltene Antworten)? Dann mach weiter. "
    "(2) Darfst du es nach den Regeln selbst entscheiden? Dann entscheide und mach weiter. "
    "(3) Erst sonst: frag den PO mit „❗ Du: <Sache als Frage>“ als letzter Zeile. "
    "Wartet es auf ein Ereignis ohne den PO, nenne es in einem Satz mit dem Zeitpunkt.")
GESPERRT = (
    "LEITSTAND-PRÜFUNG: In diesem Zug hat die Sicherheitsprüfung einen Schritt gesperrt, und deine Antwort "
    "meldet nur Offenes. Umgeh die Sperre nicht. Geht es ohne diesen Schritt weiter, mach damit weiter. "
    "Fehlt dafür das Ja des PO, stell ihm genau diese Frage mit „❗ Du: …“ als letzter Zeile.")
NOCH_OFFEN = (
    "LEITSTAND-PRÜFUNG: Deine Frage an den PO ist noch unbeantwortet: „{}“. Ist sie noch nötig, schreib die "
    "Antwort neu und wiederhole sie wörtlich als letzte Zeile „❗ Du: …“. Hat sie sich erledigt, schreib die "
    "Antwort ohne sie neu.")
ANTWORTEN_KOPF = (
    "Festgehaltene Antworten des PO an diesen Leitstand (Aufzeichnung des Plugins, wörtlich und nicht "
    "gedeutet, keine neue Nachricht des PO). Frag nicht erneut, was hier beantwortet ist; jede Antwort "
    "gilt nur für ihre Frage. Eine Sperre der Sicherheitsprüfung hebt sie nicht auf:")


def pfad(term: str) -> Path:
    name = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".claude" / "openspec-leitstand" / f"{name}.po.json"


def lies(term: str) -> dict:
    try:
        z = json.loads(pfad(term).read_text(encoding="utf-8"))
        return z if isinstance(z, dict) else {}
    except (OSError, ValueError):
        return {}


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
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    return text if len(text) <= laenge else text[:laenge - 1].rstrip() + "…"


def frage_von(text: str) -> "str | None":
    import herdr_needs_you as n
    return _kurz(n.du_zeile(text), 400) if n.kurztext(text) else None


def meldet_offenes(text: str) -> bool:
    """Nennt ein Satz außerhalb von Code etwas Offenes („nichts offen“ zählt nicht)?"""
    import herdr_needs_you as n
    saetze = re.split(r"[.!?;]\s|\n", "\n".join(n._textzeilen(text)).replace("*", ""))
    return any(_OFFEN_RE.search(s) and not _NICHTS_OFFEN_RE.search(s) for s in saetze)


def gleiche_frage(a: str, b: str) -> bool:
    wa, wb = (set(re.findall(r"\w{3,}", x.lower())) for x in (a, b))
    return a == b or bool(wa | wb) and len(wa & wb) / len(wa | wb) >= 0.6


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
    for k in ("frage", "seit", "nachgefragt"):
        z.pop(k, None)


def _frage_fuehren(term: str, frage, aktiv: bool) -> "str | None":
    """Offene Frage festhalten; fehlt sie in der Antwort, einmal nachfragen, dann gilt sie als erledigt."""
    with zustand(term) as z:
        alt = z.get("frage")
        if frage:
            if not alt or not gleiche_frage(alt, frage):
                z["seit"] = time.time()
            z["frage"] = frage
            z.pop("nachgefragt", None)
        elif alt and not aktiv:
            z["nachgefragt"] = True
            return NOCH_OFFEN.format(alt)
        elif z.get("nachgefragt"):
            _frage_loeschen(z)
    return None


def betrifft(term: str, text: str) -> bool:
    """Vorprüfung ohne `hc`: Gibt es an diesem Zugende etwas zu tun?"""
    return bool(frage_von(text) or lies(term).get("frage")) or meldet_offenes(text)


def zugende(term: str, text: str, payload: dict, arbeitet) -> "str | None":
    """Frage festhalten; Text, mit dem der Zug angehalten wird, sonst None. `arbeitet()` sagt,
    ob eine Sitzung des Projekts baut; gefragt wird es nur bei Bedarf."""
    aktiv, frage = bool(payload.get("stop_hook_active")), frage_von(text)
    if frage or lies(term).get("frage"):
        halt = _frage_fuehren(term, frage, aktiv)
        if frage or halt:
            return halt
    if aktiv or not meldet_offenes(text):
        return None
    if sperre_im_zug(payload.get("transcript_path")):
        return GESPERRT
    if payload.get("background_tasks") or payload.get("session_crons") or arbeitet():
        return None
    return STEHT


def eingabe(term: str, prompt, entscheidung) -> None:
    """Echte Eingabe des PO beendet das Warten; war eine Frage offen, wird sie samt Antwort
    wörtlich festgehalten. Meldungen und Nachrichten anderer Sitzungen zählen nicht."""
    text = entscheidung.HUELLE.sub("", prompt).strip()
    if not text or entscheidung.FREMD.match(text) or _AUTOMATISCH_RE.match(text):
        return
    with zustand(term) as z:
        if z.get("frage"):
            z["antworten"] = (z.get("antworten") or [])[1 - ANTWORTEN:] + [
                {"frage": z["frage"], "antwort": _kurz(text, 600), "zeit": time.time()}]
            _frage_loeschen(z)


def antworten_text(term: str, zeichen: int = 6000) -> str:
    """Festgehaltene Antworten für den Sitzungsstart (nach `/clear`), neueste zuletzt."""
    zeilen = []
    for a in reversed(lies(term).get("antworten") or []):
        if time.time() - a["zeit"] > ANTWORT_ALT_S:
            break
        wann = datetime.fromtimestamp(a["zeit"], timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
        zeile = f"- {wann}, Frage: „{a['frage']}“ Antwort des PO: „{a['antwort']}“"
        zeichen -= len(json.dumps(zeile))
        if zeichen < 0:
            break
        zeilen.insert(0, zeile)
    return "\n".join([ANTWORTEN_KOPF] + zeilen) if zeilen else ""
