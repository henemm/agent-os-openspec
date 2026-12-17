#!/usr/bin/env python3
"""Lagebild fuer die Leitstand-Sitzung (#1097), UserPromptSubmit-Hook.

Leitstand-Sitzung ist, wessen `HERDR_WORKSPACE_ID` in `auftraege.json` bei mindestens einem
Vorhaben als `bereich` steht (oder wer noch einen eigenen Lesestand hat, fuer die
Fertig-Meldung). Der Stand kommt nur aus `lagebild.json`; der Hook fragt weder GitHub noch
herdr und schreibt nur den Lesestand `gelesen/<session_id>.json` im Ordner des Dienstes.

Erste Nachricht: Stand und alle eigenen Zeilen (hoechstens 1500 Zeichen). Danach nur
Aenderungen an Zustand, Phase, Grund oder Warten (hoechstens 600), ohne Aenderung genau eine
Zeile (hoechstens 120). Zu Langes: nach Dringlichkeit, nur ganze Eintraege, Rest als
`+N weitere`. Endet immer mit Exit 0.
"""

import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

VOLL_MAX = 1500
AENDERUNG_MAX = 600
RUHE_MAX = 120
GELESEN = "gelesen"
DRINGLICH = {"wartet_auf_po": 0, "haengt_fest": 1, "steht": 2}


def _eingabe() -> dict:
    try:
        daten = json.loads(sys.stdin.read() or "{}")
    except (ValueError, OSError):
        return {}
    return daten if isinstance(daten, dict) else {}


def _lesestand_pfad(sitzung) -> "Path | None":
    import dirigent_dienst as dd
    name = re.sub(r"[^A-Za-z0-9_-]", "_", str(sitzung or ""))[:100]
    return dd.ordner() / GELESEN / f"{name}.json" if name else None


def _lesestand(pfad) -> "dict | None":
    if pfad is None or not pfad.exists():
        return None
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(daten, dict):
        return None
    for feld in ("zeilen", "vorhaben", "seit"):
        if not isinstance(daten.get(feld), dict):
            daten[feld] = {}
    return daten


def _lagebild():
    """(Daten, Hinweis); Daten None bei fehlender oder unlesbarer Datei."""
    import dirigent_dienst as dd
    import dirigent_lagebild as dl
    pfad, jetzt = dd.ordner() / dl.DATEI, time.time()
    if not pfad.exists():
        return None, dl.hinweis(None, jetzt)
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        daten = "unlesbar"
    z = daten.get("zeitpunkt") if isinstance(daten, dict) else None
    if not isinstance(z, (int, float)) or not math.isfinite(z) or not 0 < z < jetzt + 86400:
        return None, dl.hinweis("unlesbar", jetzt)
    return daten, dl.hinweis(daten, jetzt)


def _auftraege(bereich: str) -> "dict | None":
    """{Schluessel: Titel} der Vorhaben dieses Bereichs; None bei unlesbarer Datei."""
    import dirigent_dienst as dd
    if not (dd.ordner() / "auftraege.json").exists():
        return {}
    if not isinstance(dd._lesen("auftraege.json", None), list):
        return None
    return {a["schluessel"]: _titel(a) for a in dd.auftrag_list()
            if a.get("bereich") == bereich and isinstance(a.get("schluessel"), str)}


def _eigene(daten: dict, schluessel: set, jetzt: float) -> "tuple[dict, list]":
    """({Schluessel: Titel} eigener Vorhaben im Lagebild, eigene Zeilen ohne Doppel);
    Zeilen eines Vorhabens mit Ausfall tragen dessen Marke wie in `dirigent.py lage`."""
    import dirigent_lagebild as dl
    vorhaben, zeilen, gesehen = {}, [], set()
    liste = daten.get("vorhaben") if isinstance(daten.get("vorhaben"), list) else []
    for v in (v for v in liste if isinstance(v, dict) and isinstance(v.get("schluessel"), str)
              and v["schluessel"] in schluessel):
        vorhaben[v["schluessel"]] = str(v.get("titel") or v["schluessel"])
        marke = f" (Ausfall, Stand {dl._uhr(v.get('zeitpunkt'))})" if v.get("ausfall") else ""
        for z in v.get("zeilen") if isinstance(v.get("zeilen"), list) else []:
            if not isinstance(z, dict):
                continue
            k = _schluessel(z)
            if k not in gesehen:
                gesehen.add(k)
                zeilen.append(dict(z, _ausfall=marke))
    zeilen.sort(key=lambda z: DRINGLICH.get(str(z.get("zustand")), 3))
    return vorhaben, zeilen


def _schluessel(z: dict) -> str:
    return f"{z.get('kennung')}|{z.get('repo')}#{z.get('n')}"


def _signatur(z: dict) -> list:
    """Was als Aenderung zaehlt: Zustand, Phase, Grund, Warten (nicht Uhrzeit, Dauer, Modell)."""
    warten = z.get("wartet_auf")
    return [str(z.get("zustand")), str(z.get("phase")), str(z.get("grund")),
            sorted(map(str, warten)) if isinstance(warten, list) else [],
            bool(z.get("_ausfall"))]


def _text(z: dict, jetzt: float) -> str:
    import dirigent_lagebild as dl
    if not isinstance(z.get("wartet_auf"), list):
        z = dict(z, wartet_auf=[])
    return dl._zeile_text(z, jetzt).strip() + str(z.get("_ausfall") or "")


def _zeit(wert) -> float:
    ok = isinstance(wert, (int, float)) and not isinstance(wert, bool) and math.isfinite(wert)
    return float(wert) if ok else float("-inf")


def _nachweise(daten: dict) -> dict:
    """{Schluessel: spaeteste Zeit} erledigter Abmeldungen: Ereignis `vorhaben_fertig` im
    Lagebild oder Zeile `abmelden`/`ok` im `dirigent.log` (nur `_abmelden` schreibt sie, der
    Dienst nur fuer erledigte Vorhaben; das Lagebild folgt erst am Laufende). Kaputtes zaehlt
    nicht."""
    import dirigent_dienst as dd
    funde = []
    ev = daten.get("ereignisse") if isinstance(daten.get("ereignisse"), list) else []
    funde += [(e.get("vorhaben"), e.get("zeitpunkt")) for e in ev if isinstance(e, dict)
              and e.get("art") == "vorhaben_fertig"]
    try:
        log = (dd.ordner() / "dirigent.log").read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        log = []
    for zeile in (z for z in log if '"abmelden"' in z):
        try:
            e = json.loads(zeile)
        except ValueError:
            continue
        if isinstance(e, dict) and isinstance(e.get("aktion"), dict) \
                and e["aktion"].get("art") == "abmelden" and e.get("ergebnis") == "ok":
            funde.append((e.get("auftrag"), e.get("zeit")))
    aus: dict = {}
    for schluessel, zeit in funde:
        if isinstance(schluessel, str):
            aus[schluessel] = max(aus.get(schluessel, float("-inf")), _zeit(zeit))
    return aus


def _abgeschlossen(daten: dict, gelesen: dict, bekannt: dict) -> "tuple[list, dict]":
    """(Fertig-Meldungen, weiter zu merkende Vorhaben {Schluessel: Seit}) fuer Vorhaben, die
    nicht mehr angemeldet sind. Nachweis zaehlt nur nach der ersten Sichtung (F008); ohne
    Nachweis bleibt ein Vorhaben gemerkt, solange das Lagebild es noch fuehrt (F006)."""
    nachweis = _nachweise(daten)
    liste = daten.get("vorhaben") if isinstance(daten.get("vorhaben"), list) else []
    im_bild = {v.get("schluessel") for v in liste
               if isinstance(v, dict) and isinstance(v.get("schluessel"), str)}
    fertig, behalten = [], {}
    for s, titel in gelesen["vorhaben"].items():
        if s in bekannt:
            continue
        seit = _zeit(gelesen["seit"].get(s))
        seit = 0.0 if seit == float("-inf") else seit
        if nachweis.get(s, float("-inf")) >= seit:
            fertig.append(f"Vorhaben fertig: {titel}")
        elif s in im_bild:
            behalten[s] = seit
    return fertig, behalten


def _passend(kopf: list, eintraege: list, grenze: int) -> list:
    """Ganze Eintraege, solange mit `+N weitere` hoechstens `grenze` Zeichen."""
    aus = list(kopf)
    for i, e in enumerate(eintraege):
        rest = len(eintraege) - i - 1
        weiter = [f"+{rest} weitere: `dirigent.py lage`"] if rest else []
        if len("\n".join(aus + [e] + weiter)) > grenze:
            return aus + [f"+{len(eintraege) - i} weitere: `dirigent.py lage`"]
        aus.append(e)
    return aus


def _kopf(daten: dict, jetzt: float) -> list:
    import dirigent_lagebild as dl
    return dl.anzeige({"zeitpunkt": daten.get("zeitpunkt")}, jetzt)


def _status(daten: dict, vorhaben: dict) -> dict:
    """#1098: {Schluessel: "neu" | "angehalten" | ""} der eigenen Vorhaben im Lagebild."""
    return {v["schluessel"]: "neu" if v.get("neu") else "angehalten" if v.get("angehalten")
            else "" for v in daten.get("vorhaben") or []
            if isinstance(v, dict) and v.get("schluessel") in vorhaben}


def _wechsel(status: dict, vorhaben: dict, alt: "dict | None") -> list:
    """#1098: aufgenommen, angehalten, fortgesetzt je Vorhaben einmal (auch ohne Zeilen);
    `alt` None = erste Nachricht (nur Bestehendes). Lesestand vor #1098: bekannt, nichts."""
    aus = []
    for s, jetzt_ in status.items():
        vorher = (alt or {}).get(s)
        if jetzt_ == vorher or (alt is None and not jetzt_):
            continue
        if jetzt_ == "angehalten":
            aus.append(f"Vorhaben angehalten: {vorhaben[s]}")
        elif vorher == "angehalten":
            aus.append(f"Vorhaben fortgesetzt: {vorhaben[s]}")
        elif vorher is None:
            aus.append(f"Vorhaben neu aufgenommen: {vorhaben[s]}"
                       + (" (Aufgaben folgen beim nächsten Lauf)" if jetzt_ == "neu" else ""))
    return aus


def _meldung(daten: dict, eigen: dict, gelesen, jetzt: float) -> "tuple[str, dict | None]":
    """(Ausgabe, neuer Lesestand oder None = Lesestand nicht anfassen)."""
    vorhaben, zeilen = _eigene(daten, set(eigen), jetzt)
    bekannt, status = dict(eigen, **vorhaben), _status(daten, vorhaben)
    alt = gelesen or {"seit": {}}
    stand = {"zeit": jetzt, "zeilen": {_schluessel(z): _signatur(z) for z in zeilen},
             "vorhaben": bekannt, "seit": {s: alt["seit"].get(s, jetzt) for s in bekannt},
             "status": status}
    if gelesen is None:
        return "\n".join(_passend(_kopf(daten, jetzt), _wechsel(status, vorhaben, None)
                                  + [_text(z, jetzt) for z in zeilen],
                                  VOLL_MAX)), stand if vorhaben else None
    vorher = gelesen.get("status") if isinstance(gelesen.get("status"), dict) \
        else {s: "" for s in gelesen["vorhaben"]}
    neu = _wechsel(status, vorhaben, vorher) + [
        _text(z, jetzt) for z in zeilen if gelesen["zeilen"].get(_schluessel(z)) != _signatur(z)]
    fertig, behalten = _abgeschlossen(daten, gelesen, bekannt)
    stand["vorhaben"] = dict(bekannt, **{s: gelesen["vorhaben"][s] for s in behalten})
    stand["seit"].update(behalten)
    if not bekannt and not fertig:
        return "", stand
    if neu or fertig:
        return "\n".join(_passend(_kopf(daten, jetzt), fertig + neu, AENDERUNG_MAX)), stand
    kopf = _kopf(daten, jetzt)
    zusatz = f" ({kopf[1]})" if len(kopf) > 1 else ""
    return (f"{kopf[0]}: keine Änderung an deinen {len(zeilen)} Aufgaben{zusatz}"
            [:RUHE_MAX]), stand


def _speichern(pfad, stand: "dict | None") -> None:
    if pfad is None or stand is None:
        return
    try:
        if not stand["vorhaben"]:
            pfad.unlink(missing_ok=True)
            return
        pfad.parent.mkdir(parents=True, exist_ok=True)
        tmp = pfad.with_name(f".{pfad.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(stand, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, pfad)
    except OSError:
        pass


def _titel(auftrag: dict) -> str:
    import dirigent_dienst as dd
    try:
        return dd._vorhaben(auftrag)
    except Exception:
        return str(auftrag.get("schluessel"))


def lauf(eingabe: dict) -> str:
    """Unlesbare `auftraege.json`: Vorhaben laut Lesestand, keine Fertig-Meldung, der
    Lesestand bleibt unberuehrt."""
    import dirigent_lagebild as dl
    bereich = os.environ.get("HERDR_WORKSPACE_ID")
    if not bereich:
        return ""
    eigen = _auftraege(bereich)
    pfad = _lesestand_pfad(eingabe.get("session_id"))
    gelesen = _lesestand(pfad)
    sicher = eigen is not None
    if not sicher:
        eigen = dict(gelesen["vorhaben"]) if gelesen else {}
    if not eigen and not (gelesen and gelesen["vorhaben"]):
        return ""
    daten, hinweis = _lagebild()
    if daten is None:
        return f"Lagebild: {hinweis}"
    try:
        text, stand = _meldung(daten, eigen, gelesen, time.time())
    except Exception:
        return f"Lagebild: {dl.hinweis('unlesbar', time.time())}"
    _speichern(pfad, stand if sicher else None)
    return text


def main() -> int:
    try:
        text = lauf(_eingabe())
        if text:
            print(text)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
