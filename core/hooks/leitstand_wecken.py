"""Leitstand wecken, wenn sein Ziel steht oder der PO nicht antwortet (#1763).

Nutzt den Zustand aus leitstand_po.py und ergänzt:
- `ziel`: der letzte Zug nannte Offenes; `stop`: sein Ende; `geweckt`: [Zeit, Anzahl]
- `push`: Zeit einer verlangten, noch nicht ausgewerteten Benachrichtigung; `push_da`: der PO
  schrieb seither; `versuche`, `gesendet`: bisherige zur offenen Frage
- `push_zeit`: letzte Aufforderung oder Eingabe des PO; `gemeldet`: Zeiten der Benachrichtigungen
  seit seiner letzten Eingabe. Beide gelten über Fragen hinweg, auch wenn sie anders lauten

Aufrufer: leitstand_po.py (Zugende), leitstand_warten.py (Hintergrundprogramm). Nichts hier
sendet selbst etwas an den PO: das tut der Leitstand mit PushNotification.
"""

import os
import time
from datetime import datetime

import leitstand_po as po

FRAGE_S = 300         # so lange wartet eine Frage, bis der PO benachrichtigt wird
ERNEUT_S = 3 * 3600   # zweite und letzte Benachrichtigung zur selben Frage
ABSTAND_S = 1800      # Abstand nach einer unterdrückten Benachrichtigung und zweier „Ziel steht“
VERSUCHE = 6          # Aufforderungen je Frage, auch wenn alle unterdrückt wurden
TAG_HOECHSTENS = 4    # Benachrichtigungen in 24 h ohne Eingabe des PO, über alle Fragen
RUHE_S = 300         # Ruhe nach dem Zugende, ab der „Ziel steht“ gilt
FRAGE_ALT_S = 2 * 86400

PUSH = (
    "Der PO hat deine Frage seit {} Min nicht beantwortet (automatische Meldung von Herdr, nicht vom PO). "
    "Liegt sein Ja inzwischen vor oder darfst du es selbst entscheiden, mach ohne ihn weiter. Sonst ruf jetzt "
    "genau einmal PushNotification mit dieser Frage auf (Werkzeug notfalls mit ToolSearch laden, keine "
    "Zugangsdaten oder Kundendaten hinein) und wiederhole sie wörtlich als letzte Zeile „❗ Du: …“: „{}“. "
    "Die Frage hält nur ihren Schritt an: Arbeite an allem Übrigen weiter.")
PUSH_FEHLT = (
    "LEITSTAND-PRÜFUNG: Die verlangte Benachrichtigung des PO ist nicht erfolgt. Ist die Frage noch nötig, ruf "
    "jetzt genau einmal PushNotification auf und wiederhole sie als letzte Zeile „❗ Du: …“.")
ZIEL = (
    "Ziel steht: was blockiert? (automatische Meldung von Herdr, nicht vom PO) Dein letzter Zug nannte Offenes; "
    "seit {} Min arbeitet weder eine Sitzung noch ein Hintergrundlauf. (1) Liegt das Ja schon vor (Issue, Memory, "
    "festgehaltene Antworten)? Dann mach weiter. (2) Darfst du es nach den Regeln selbst entscheiden? Dann "
    "entscheide und mach weiter. (3) Erst sonst: frag den PO mit „❗ Du: <Sache als Frage>“ als letzter Zeile. "
    "Wartet es auf ein Ereignis ohne den PO, nenne es in einem Satz mit dem Zeitpunkt.")


def _zahl(z: dict, feld: str) -> float:
    wert = z.get(feld)
    return wert if isinstance(wert, (int, float)) else 0


def _geweckt(z: dict) -> tuple:
    g = z.get("geweckt")
    ok = isinstance(g, list) and len(g) == 2 and all(isinstance(x, (int, float)) for x in g)
    return (g[0], int(g[1])) if ok else (0, 0)


def eben_geweckt(z: dict) -> bool:
    """Läuft gerade der Zug, den „Ziel steht“ ausgelöst hat? Er wird nicht noch einmal angehalten."""
    zeit, anzahl = _geweckt(z)
    return bool(anzahl and _zahl(z, "stop") and zeit > z["stop"])


def _gemeldet(z: dict, jetzt: float) -> list:
    liste = z.get("gemeldet")
    return [t for t in liste if isinstance(t, (int, float)) and jetzt - t < 86400] if isinstance(liste, list) else []


def _frist() -> float:
    try:
        wert = float(os.environ.get("OPENSPEC_LEITSTAND_PUSH", FRAGE_S))
        return wert if wert > 0 else FRAGE_S
    except ValueError:
        return FRAGE_S


def push_ergebnis(protokoll, seit: float) -> "str | None":
    """Werkzeugergebnis nach `seit`: `gesendet`, `anwesend` (unterdrückt, weil der PO am Rechner
    ist) oder `gescheitert`; None: kein Aufruf."""
    aufrufe, ergebnis = set(), None
    for d in po._verlauf(protokoll):
        try:
            zeit = datetime.fromisoformat(str(d.get("timestamp")).replace("Z", "+00:00")).timestamp()
        except ValueError:
            continue
        if zeit < seit:
            continue
        aufrufe |= {b.get("id") for b in po._bloecke(d, "tool_use") if b.get("name") == "PushNotification"}
        if any(b.get("tool_use_id") in aufrufe for b in po._bloecke(d, "tool_result")):
            r = d.get("toolUseResult")
            r = r if isinstance(r, dict) else {}
            if r.get("pushSent") is True:
                return "gesendet"
            ergebnis = "anwesend" if r.get("disabledReason") == "user_present" else "gescheitert"
    return ergebnis


def auswerten(term: str, payload: dict) -> None:
    """Zuerst am Zugende, bevor eine neue Frage den Stand ändert: Ergebnis der verlangten
    Benachrichtigung bei der Frage eintragen, zu der sie gehört, und den Abstand von „Ziel steht“
    neu beginnen, wenn etwas anderes den Zug auslöste. Gescheitertes zählt wie gesendet: eine
    Wiederholung nach 30 Min scheiterte genauso."""
    if not po.pfad(term).is_file():
        return
    with po.zustand(term) as z:
        ergebnis = push_ergebnis(payload.get("transcript_path"), z["push"]) if _zahl(z, "push") else None
        if ergebnis:
            z.pop("push")
        if ergebnis in ("gesendet", "gescheitert"):
            z["gemeldet"] = _gemeldet(z, time.time()) + [time.time()]
            z["gesendet"] = _zahl(z, "gesendet") + 1
        # Die Fortsetzung nach einem Halt gehört zum selben Zug
        if not payload.get("stop_hook_active") and not eben_geweckt(z):
            z.pop("geweckt", None)


def zugende(term: str, text: str, payload: dict) -> "str | None":
    """Zustand nach einem nicht angehaltenen Zug festhalten; Text, wenn die verlangte
    Benachrichtigung fehlt (einmal, dann gilt sie als erledigt)."""
    offenes, jetzt = bool(po.frage_von(text)) or po.meldet_offenes(text), time.time()
    if not offenes and not po.pfad(term).is_file():
        return None
    aktiv = bool(payload.get("stop_hook_active"))
    with po.zustand(term) as z:
        fehlt = bool(_zahl(z, "push") and z.get("frage")) and not (aktiv or z.get("push_da"))
        if aktiv or z.get("push_da"):
            z.pop("push", None)
            z.pop("push_da", None)
        # Hintergrundlauf und Weckzeit wecken von selbst; der Abstand zählt danach weiter
        steht = offenes and not (payload.get("background_tasks") or payload.get("session_crons"))
        if steht:
            z["ziel"], z["stop"] = True, jetzt
        else:
            for k in ("ziel",) if offenes else ("ziel", "stop", "geweckt"):
                z.pop(k, None)
        if steht and aktiv and not _geweckt(z)[1]:
            z["geweckt"] = [jetzt, 1]  # gerade erst angehalten: nicht nach 5 Min dasselbe noch einmal
    return PUSH_FEHLT if fehlt else None


def push_faellig(z: dict, jetzt: float) -> bool:
    """Nach der Frist einmal je Frage, nach ERNEUT_S höchstens ein zweites Mal; war der PO am
    Rechner, zählt es nicht und wird mit Abstand wiederholt, insgesamt höchstens VERSUCHE Mal.
    Hat der PO etwas geschrieben, das der Leitstand noch nicht eingeordnet hat (`eingang`), nie."""
    if not z.get("frage") or z.get("eingang") or not _frist() <= jetzt - _zahl(z, "seit") < FRAGE_ALT_S:
        return False
    gesendet = _zahl(z, "gesendet")
    return (gesendet < 2 and len(_gemeldet(z, jetzt)) < TAG_HOECHSTENS and _zahl(z, "versuche") < VERSUCHE
            and jetzt - _zahl(z, "push_zeit") >= (ERNEUT_S if gesendet else ABSTAND_S))


def ziel_faellig(z: dict, jetzt: float) -> bool:
    """Letzter Zug nannte Offenes, keine Frage wartet, Ruhe seit RUHE_S; Wiederholung mit
    wachsendem Abstand (30 Min, 1 h, 2 h, dann alle 4 h)."""
    if z.get("ziel") is not True or z.get("frage") or jetzt - (_zahl(z, "stop") or jetzt) < RUHE_S:
        return False
    zeit, anzahl = _geweckt(z)
    return not anzahl or jetzt - zeit >= ABSTAND_S * 2 ** min(anzahl - 1, 3)


def wecken(term: str, ruht, arbeitet) -> "str | None":
    """Wecktext oder None. `ruht()`: das eigene Terminal ist fertig (dann läuft auch kein
    Hintergrundlauf); `arbeitet()`: eine Sitzung des Projekts baut. Beides nur bei Bedarf."""
    if po.abgeschaltet():
        return None
    z, jetzt = po.lies(term), time.time()
    push = push_faellig(z, jetzt)
    if not push and not (ziel_faellig(z, jetzt) and ruht() and not arbeitet()):
        return None
    with po.zustand(term) as z:  # frisch lesen: Eingabe oder Zugende kann dazwischengekommen sein
        if push_faellig(z, jetzt):
            z.pop("push_da", None)
            z.update(push=jetzt, push_zeit=jetzt, versuche=_zahl(z, "versuche") + 1)
            return PUSH.format(int((jetzt - _zahl(z, "seit")) // 60), z["frage"])
        if not push and ziel_faellig(z, jetzt):
            z["geweckt"] = [jetzt, _geweckt(z)[1] + 1]
            return ZIEL.format(int((jetzt - z["stop"]) // 60))
    return None
