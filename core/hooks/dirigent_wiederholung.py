#!/usr/bin/env python3
"""Wiederholung ohne Wirkung (#916), Regel ohne Modell.

Am Ende jedes Laufs zaehlt `lauf` die eigenen Protokollzeilen dieses Laufs je gleicher Aktion
(Art und Ziel: Issue, Rechner oder Pane), hoechstens einmal je Lauf. Gezaehlt werden
`starten`, `schliessen`, `anstossen`, `wecken` und jede Aktion mit Ergebnis `fehler`;
nicht gezaehlt wird regulaer Wiederkehrendes oder schon eigene Stoerungen. #983: auch nicht
`melden_rechner` (der PO bekommt die Ausfall-Nachricht, eine Fragesitzung repariert nichts). Schwelle: `starten`
ab 3, sonst ab 10; eine Zaehlung verfaellt nach 60 Minuten ohne die Aktion. Ab der Schwelle
entsteht die Stoerung `wiederholung` (eine Fragesitzung ueber `dirigent_stoerung`), mit dem
Verfall gilt sie als behoben. Die Aktion selbst wird nicht unterdrueckt; Ausnahme #938:
`starten` ist nach dem zweiten Start gesperrt (`start_gesperrt`, Protokoll `gesperrt`).
#960: Ein gesperrter Versuch aendert `anzahl`, `beginn` und `zuletzt` nicht (die Sperre
verfaellt 60 Minuten nach dem letzten echten Start), setzt nur `gesperrt` am Eintrag; die
Stoerung `wiederholung` entsteht ab der Schwelle oder bei `gesperrt`. #1028: `gesperrt` ist der
Zeitpunkt des letzten gesperrten Versuchs; die Stoerung daraus gilt nur, solange er juenger als
`RUHE_S` ist, und ist ohne Versuch im aktuellen Lauf `ruhend` (keine neue Fragesitzung). Der
Altwert `gesperrt: true` zaehlt erst wieder ab dem naechsten gesperrten Versuch. Schluessel fuer
Starts: `starten|<repo>#<n>` (das Repo traegt `dirigent_dienst._ausfuehren` in die Aktion ein).

Ablage `wiederholungen.json`: Schluessel -> {aktion, anzahl, beginn, zuletzt[, gesperrt]}.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "wiederholungen.json"
VERFALL_S = 60 * 60
RUHE_S = 10 * 60  # #1028: fuenf Takte ohne gesperrten Versuch = behoben
SCHWELLE = 10
SCHWELLE_STARTEN = 3
STOERUNG = "wiederholung"
GEZAEHLT = ("starten", "schliessen", "anstossen", "wecken")  # #902
NIE = ("melden_wartet", "melden_steht", "melden_haenger", "fehler", "melden_geplant",
       "melden_rechner", "verteilen")  # #983; #1095 F018: Lagebild-Kopie


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def schluessel(aktion: dict, ergebnis: str) -> "str | None":
    """Rein: Schluessel der Aktion fuer die Zaehlung, None = wird nicht gezaehlt.
    Veraenderliche Angaben (Minuten, Fehlertext, Befehl) gehoeren nicht dazu."""
    art = str((aktion or {}).get("art") or "")
    if not art or art in NIE or art.startswith("fragesitzung"):
        return None
    if art == "starten":
        return f"starten|{aktion.get('repo')}#{aktion.get('issue')}"
    if art in GEZAEHLT:
        ziel = aktion.get("pane") or f"#{aktion.get('issue')}"
        return f"{art}|{aktion.get('rechner')}|{ziel}"
    if str(ergebnis or "").startswith("fehler"):
        return (f"{art}|fehler|{aktion.get('issue')}|{aktion.get('rechner')}|"
                f"{aktion.get('pane')}")
    return None


def _zeilen_des_laufs(jetzt: float) -> dict:
    """Schluessel -> (Aktion, gesperrt) aus den Protokollzeilen mit `zeit == jetzt`;
    gesperrt nur, wenn zum Schluessel kein echter Versuch (ok/fehler) im Lauf steht."""
    try:
        text = (_dd().ordner() / "dirigent.log").read_text(encoding="utf-8")
    except OSError:
        return {}
    gesehen: dict = {}
    for roh in text.splitlines():
        try:
            z = json.loads(roh)
        except ValueError:
            continue
        if not isinstance(z, dict) or z.get("zeit") != jetzt:
            continue
        aktion = z.get("aktion") if isinstance(z.get("aktion"), dict) else {}
        key = schluessel(aktion, str(z.get("ergebnis") or ""))
        if key is not None:
            gesperrt = z.get("ergebnis") == "gesperrt"
            alt = gesehen.get(key)
            if alt is None or (alt[1] and not gesperrt):
                gesehen[key] = (aktion, gesperrt)
    return gesehen


def zaehlen(ablage: dict, gesehen: dict, jetzt: float) -> dict:
    """Rein: neue Ablage aus alter Ablage und den Aktionen dieses Laufs. `gesehen`:
    Schluessel -> Aktion oder (Aktion, gesperrt); gesperrt zaehlt nicht (#960)."""
    neu = {}
    for key, e in ablage.items():
        if isinstance(e, dict) and key not in gesehen \
                and jetzt - float(e.get("zuletzt") or 0) < VERFALL_S:
            neu[key] = e
    for key, wert in gesehen.items():
        aktion, gesperrt = wert if isinstance(wert, tuple) else (wert, False)
        alt = ablage.get(key) if isinstance(ablage.get(key), dict) else None
        lebt = alt is not None and jetzt - float(alt.get("zuletzt") or 0) < VERFALL_S
        if gesperrt:
            if lebt:
                neu[key] = dict(alt, gesperrt=jetzt)  # #1028: Zeitpunkt
            continue
        if lebt:
            neu[key] = dict(alt, anzahl=int(alt.get("anzahl") or 0) + 1, zuletzt=jetzt)
        else:
            neu[key] = {"aktion": aktion, "anzahl": 1, "beginn": jetzt, "zuletzt": jetzt}
    return neu


def _schwelle(key: str) -> int:
    return SCHWELLE_STARTEN if key.startswith("starten|") else SCHWELLE


def _gesperrt_seit(e: dict) -> "float | None":
    """#1028: Zeitpunkt des letzten gesperrten Versuchs; None ohne oder bei Altwert `true`."""
    wert = e.get("gesperrt")
    return float(wert) if isinstance(wert, (int, float)) and not isinstance(wert, bool) else None


def stoerungen(ablage: dict, jetzt: "float | None" = None) -> list:
    """Rein: Stoerungs-Aktionen `wiederholung` fuer alle Zaehlungen ab der Schwelle oder
    mit gesperrtem Versuch (#960), dieser juenger als `RUHE_S` (#1028). Ohne gesperrten
    Versuch in diesem Lauf (`jetzt`) traegt die Aktion `ruhend`."""
    out = []
    for key, e in sorted(ablage.items()):
        seit = _gesperrt_seit(e)
        zahl = int(e.get("anzahl") or 0) >= _schwelle(key)
        frisch = seit is not None and (jetzt is None or jetzt - seit < RUHE_S)
        if not (zahl or frisch):
            continue
        aktion = {"art": STOERUNG, "text": key, "aktion": e.get("aktion"),
                  "anzahl": e.get("anzahl"), "beginn": e.get("beginn")}
        if not zahl and jetzt is not None and seit != jetzt:
            aktion["ruhend"] = True
        out.append(aktion)
    return out


def start_gesperrt(aktion: dict, jetzt: float) -> bool:
    """#938: nach dem ersten Start hoechstens ein weiterer innerhalb der Zaehlfrist; ab dann
    wird `starten` fuer dieses Issue nicht ausgefuehrt (bis die Zaehlung verfaellt)."""
    key = schluessel(aktion, "")
    ablage = _dd()._lesen(ABLAGE, {})
    e = ablage.get(key) if isinstance(ablage, dict) and key else None
    return (isinstance(e, dict) and jetzt - float(e.get("zuletzt") or 0) < VERFALL_S
            and int(e.get("anzahl") or 0) >= SCHWELLE_STARTEN - 1)


def lauf(jetzt: float, repo: "str | None") -> bool:
    """Zaehlen, Ablage schreiben, Stoerungen an `dirigent_stoerung`. False, wenn das
    Schreiben oder eine Fragesitzung scheiterte."""
    import dirigent_stoerung
    dd = _dd()
    alt = dd._lesen(ABLAGE, {})
    ablage = zaehlen(alt if isinstance(alt, dict) else {}, _zeilen_des_laufs(jetzt), jetzt)
    dd._schreiben(ABLAGE, ablage)
    aktionen = stoerungen(ablage, jetzt)
    auftrag = {"schluessel": STOERUNG, "repo": repo}
    ok = dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, {})
    return dirigent_stoerung.behandeln(auftrag, aktionen, jetzt, {}) and ok
