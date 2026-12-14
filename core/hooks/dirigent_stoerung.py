#!/usr/bin/env python3
"""Unklare Faelle des Dirigent-Dienstes an eine Fragesitzung (#897).

Der Dienst entscheidet weiter allein per `dirigent.plan()`. Was die Regeln nicht loesen
(`fehler`, `melden_haenger`, unbekannte Art), wird zur Stoerung `<Auftrag>|<Art>|<Issue
oder Text>`; je neuer Stoerung startet genau eine Claude-Sitzung (Sonnet, bevorzugt iMac,
sonst eigener Rechner). Ablage `stoerungen.json` im Datenordner des Dienstes; ein Eintrag
faellt weg, sobald die Stoerung im Lauf ihres Auftrags nicht mehr vorkommt.
Ausserdem `wartet.json`: Sitzungen, die auf den PO warten (fuer die Seitenleiste).
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

KLARE_ARTEN = ("starten", "schliessen", "melden_wartet", "melden_steht", "melden_rechner",
               "senden", "anstossen")
FRAGE_RECHNER = "iMac"
PROTOKOLL_ZEILEN = 5
ENTSCHEIDUNG = {
    "melden_haenger": "Sitzung anstossen, schliessen und neu starten oder den PO fragen?",
    "fehler": "Ursache beheben, Auftrag anpassen/entfernen oder den PO fragen?",
}


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def ist_unklar(aktion: dict) -> bool:
    return aktion.get("art") not in KLARE_ARTEN


def stoerung_schluessel(auftrag: dict, aktion: dict) -> str:
    ziel = aktion.get("issue") if aktion.get("issue") is not None else aktion.get("text")
    return f"{auftrag.get('schluessel')}|{aktion.get('art')}|{ziel}"


def _issue_text(auftrag: dict, aktion: dict, repos: dict) -> str:
    n = aktion.get("issue")
    if n is None:
        return f"Auftrag {auftrag.get('schluessel')}"
    try:
        return f"{repos.get(int(n)) or auftrag.get('repo')}#{int(n)}"
    except (TypeError, ValueError):
        return f"{auftrag.get('repo')}#{n}"


def _letzte_zeilen(auftrag: dict) -> list:
    """Letzte Protokollzeilen dieses Auftrags (kurz: Art und Ergebnis)."""
    try:
        text = (_dd().ordner() / "dirigent.log").read_text(encoding="utf-8")
    except OSError:
        return []
    zeilen = []
    for roh in text.splitlines():
        try:
            z = json.loads(roh)
        except ValueError:
            continue
        if z.get("auftrag") == auftrag.get("schluessel"):
            zeilen.append(f"{(z.get('aktion') or {}).get('art')}: {z.get('ergebnis')}")
    return zeilen[-PROTOKOLL_ZEILEN:]


def auftrag_text(auftrag: dict, aktion: dict, repos: dict) -> str:
    """Einzeiliger Auftrag der Fragesitzung: Issue, Beleg, erwartete Entscheidung."""
    beleg = json.dumps(aktion, ensure_ascii=False, sort_keys=True)
    protokoll = " ; ".join(_letzte_zeilen(auftrag)) or "keine"
    entscheidung = ENTSCHEIDUNG.get(aktion.get("art"),
                                    "Wie soll der Dirigent mit dieser Aktion umgehen?")
    text = (f"Frage des Dirigenten zu {_issue_text(auftrag, aktion, repos)} "
            f"(Auftrag {auftrag.get('schluessel')}). Unklarer Fall, Beleg: Aktion {beleg}. "
            f"Letzte Protokollzeilen: {protokoll}. Erwartete Entscheidung: {entscheidung} "
            f"Pruefe den Fall und entscheide oder frage den PO.")
    return " ".join(text.split())


def _rechner(aktionen: list):
    """`machine` fuer den Start: iMac, ausser er ist ausgefallen oder der eigene Rechner."""
    imac_weg = any(a.get("art") == "melden_rechner" and a.get("rechner") == FRAGE_RECHNER
                   for a in aktionen)
    if imac_weg or _dd().eigener_rechner() == FRAGE_RECHNER:
        return None
    return FRAGE_RECHNER


def _fragen(auftrag: dict, aktion: dict, aktionen: list, repos: dict, jetzt: float) -> bool:
    """Eine Fragesitzung starten und protokollieren; True bei Erfolg. Wirft nie."""
    import herdr_bridge
    dd = _dd()
    n = aktion.get("issue")
    eintrag = {"art": "fragesitzung", "stoerung": stoerung_schluessel(auftrag, aktion)}
    try:
        label = f"Frage #{n}" if n is not None else "Frage Dirigent"
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(auftrag, aktion, repos), dd.repo_ordner(auftrag.get("repo")), label,
            _rechner(aktionen), model="sonnet", track=False)
    except Exception as exc:
        ok, grund = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    dd._log(auftrag, eintrag, "ok" if ok else f"fehler: {grund}", jetzt)
    return bool(ok)


def _ablage() -> dict:
    daten = _dd()._lesen("stoerungen.json", {})
    return daten if isinstance(daten, dict) else {}


def _ablage_schreiben(auftrag: dict, ablage: dict, jetzt: float) -> bool:
    """`stoerungen.json` schreiben; Fehler ins Protokoll (sonst Frage in jedem Lauf)."""
    dd = _dd()
    try:
        dd._schreiben("stoerungen.json", ablage)
        return True
    except Exception as exc:
        dd._log(auftrag, {"art": "stoerungen"},
                f"fehler: Ablage {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False


def behandeln(auftrag: dict, aktionen: list, jetzt: float, repos: "dict | None" = None,
              bereinigen: bool = True) -> bool:
    """Neue Stoerungen melden, erledigte austragen (nur mit `bereinigen`, also nicht bei
    Soll/Ist-Ausfall); False, wenn ein Start oder die Ablage scheiterte."""
    try:
        repos = repos or {}
        praefix = f"{auftrag.get('schluessel')}|"
        unklar = {stoerung_schluessel(auftrag, a): a for a in aktionen if ist_unklar(a)}
        ablage = {k: v for k, v in _ablage().items()
                  if not bereinigen or not k.startswith(praefix) or k in unklar}
        alles_ok = True
        for schluessel, aktion in unklar.items():
            if schluessel in ablage:
                continue
            if _fragen(auftrag, aktion, aktionen, repos, jetzt):
                ablage[schluessel] = {"seit": jetzt}
            else:
                alles_ok = False
        return _ablage_schreiben(auftrag, ablage, jetzt) and alles_ok
    except Exception:
        return False


def wartend(aktionen: list, repos: dict, auftrag: dict) -> list:
    """`melden_wartet` als [{"issue": "repo#n", "rechner": ...}]."""
    return [{"issue": _issue_text(auftrag, a, repos), "rechner": a.get("rechner")}
            for a in aktionen if a.get("art") == "melden_wartet"]


def wartet_pfad() -> Path:
    return _dd().ordner() / "wartet.json"


def wartet_schreiben(liste: list) -> None:
    """`wartet.json` schreiben (leere Liste, wenn keine wartet). Wirft nie."""
    try:
        _dd()._schreiben("wartet.json", list(liste))
    except Exception:
        pass
