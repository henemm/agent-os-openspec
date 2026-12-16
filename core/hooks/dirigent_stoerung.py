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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

KLARE_ARTEN = ("starten", "schliessen", "melden_wartet", "melden_steht", "melden_rechner",
               "senden", "anstossen", "melden_geplant", "wecken")  # #902
FRAGE_RECHNER = "iMac"
FRAGE_IDLE_S = 30 * 60  # #917: Fragesitzung so lange idle/done -> schliessen
KOMMENTAR_MAX = 1500
_ISSUE_RE = re.compile(r"^([A-Za-z0-9_.-]+)#(\d+)$")
PROTOKOLL_ZEILEN = 5
ENTSCHEIDUNG = {
    "melden_haenger": "Sitzung anstossen, schliessen und neu starten oder den PO fragen?",
    "fehler": "Ursache beheben, Auftrag anpassen/entfernen oder den PO fragen?",
    # #916
    "epic_ohne_luecken": ("Epic-Abnahme nicht erreicht, aber kein neues Teil-Issue: fehlende "
                          "Teil-Issues anlegen, neue Runde freigeben oder den PO fragen?"),
    "epic_ohne_ergebnis": ("Epic-Abnahmesitzung ohne Ergebnis: Sitzung anstossen, Ergebnis "
                           "nachtragen oder den PO fragen?"),
    "wiederholung": ("Dieselbe Aktion wiederholt sich ohne Wirkung: Ursache beheben, Auftrag "
                     "anpassen/entfernen oder den PO fragen?"),
    # #919
    "abschluss_ohne_bericht": ("Abschluss-Sitzung ohne Bericht-Kommentar: Sitzung anstossen, "
                               "Bericht nachtragen oder den PO fragen?"),
    # #943
    "abnahme_po": ("Abnahme zweimal nicht erreicht, der PO entscheidet. Technische Ursachen "
                   "klaerst du selbst ohne den PO; was nur er entscheiden kann, legst du ihm "
                   "in Alltagssprache mit deiner Empfehlung per AskUserQuestion vor."),
    "epic_po": ("Epic-Abnahme mehrmals ohne Erfolg, der PO entscheidet. Technische Ursachen "
                "klaerst du selbst ohne den PO; was nur er entscheiden kann, legst du ihm in "
                "Alltagssprache mit deiner Empfehlung per AskUserQuestion vor."),
    "stillstand": ("Der Auftrag hat offene Aufgaben, aber seit 15 Minuten keine arbeitende "
                   "oder wartende Sitzung. Klaere und behebe die Ursache selbst; braucht es "
                   "den PO, frage ihn in Alltagssprache mit Empfehlung per AskUserQuestion."),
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


def _fragen(auftrag: dict, aktion: dict, aktionen: list, repos: dict,
            jetzt: float) -> "dict | None":
    """Eine Fragesitzung starten und protokollieren; bei Erfolg der Ablage-Eintrag
    (#917: mit `pane`, `workspace`, `rechner`, `issue`, sofern die Pane bekannt ist),
    sonst None. Wirft nie."""
    import herdr_bridge
    dd = _dd()
    n = aktion.get("issue")
    eintrag = {"art": "fragesitzung", "stoerung": stoerung_schluessel(auftrag, aktion)}
    info: dict = {}
    try:
        label = f"Frage #{n}" if n is not None else "Frage Dirigent"
        machine = _rechner(aktionen)
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(auftrag, aktion, repos), dd.repo_ordner(auftrag.get("repo")), label,
            machine, model="sonnet", info=info, track=False)
        if ok and info.get("pane"):
            info = {"pane": info["pane"], "workspace": info.get("workspace"),
                    "rechner": machine or dd.eigener_rechner(),
                    "issue": "" if n is None else _issue_text(auftrag, aktion, repos)}
        else:
            info = {}
    except Exception as exc:
        ok, grund = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    dd._log(auftrag, eintrag, "ok" if ok else f"fehler: {grund}", jetzt)
    return dict(info, seit=jetzt) if ok else None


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


def _repo_von(auftrag: dict, n) -> "str | None":
    """Repo eines Issues laut Auftrag (Kettenglied mit dieser Nummer, sonst Auftrags-Repo)."""
    for g in auftrag.get("glieder") or []:
        if str(g.get("n")) == str(n):
            return g.get("repo")
    return auftrag.get("repo")


def _anderswo_gefragt(auftrag: dict, aktion: dict, ablage: dict, repos: dict) -> bool:
    """#968: Hat ein anderer angemeldeter Auftrag zu derselben Art und demselben `repo#n`
    schon eine Fragesitzung? Dann keine zweite."""
    n = aktion.get("issue")
    if n is None:
        return False
    ziel = _issue_text(auftrag, aktion, repos)
    for anderer in _dd().auftrag_list():
        if anderer.get("schluessel") == auftrag.get("schluessel"):
            continue
        if (stoerung_schluessel(anderer, aktion) in ablage
                and f"{_repo_von(anderer, n)}#{n}" == ziel):
            return True
    return False


def bestehend(auftrag: dict, aktionen: list, roh: "list | None", ablage: dict,
              repos: dict) -> set:
    """#968: Schluessel der weiter bestehenden Stoerungen dieses Auftrags: unklar in den
    eigenen Aktionen oder im ungefilterten Plan `roh`, sofern kein anderer Auftrag zu
    derselben Art und demselben `repo#n` einen Eintrag hat."""
    out = {stoerung_schluessel(auftrag, a) for a in aktionen if ist_unklar(a)}
    for a in roh or []:
        if ist_unklar(a) and not _anderswo_gefragt(auftrag, a, ablage, repos):
            out.add(stoerung_schluessel(auftrag, a))
    return out


def behandeln(auftrag: dict, aktionen: list, jetzt: float, repos: "dict | None" = None,
              bereinigen: bool = True, roh: "list | None" = None) -> bool:
    """Neue Stoerungen melden, erledigte austragen (nur mit `bereinigen`, also nicht bei
    Soll/Ist-Ausfall); False, wenn ein Start oder die Ablage scheiterte. #968: `roh`
    (ungefilterter Plan) haelt eigene Eintraege, neue Fragen nur aus `aktionen`."""
    try:
        repos = repos or {}
        praefix = f"{auftrag.get('schluessel')}|"
        unklar = {stoerung_schluessel(auftrag, a): a for a in aktionen if ist_unklar(a)}
        bleibt = bestehend(auftrag, aktionen, roh, _ablage(), repos)
        ablage = {k: v for k, v in _ablage().items()
                  if not bereinigen or not k.startswith(praefix) or k in bleibt
                  or (isinstance(v, dict) and v.get("pane"))}  # #917: noch offen
        alles_ok = True
        for schluessel, aktion in unklar.items():
            if schluessel in ablage or _anderswo_gefragt(auftrag, aktion, ablage, repos):
                continue
            neu = _fragen(auftrag, aktion, aktionen, repos, jetzt)
            if neu is not None:
                ablage[schluessel] = neu
            else:
                alles_ok = False
        return _ablage_schreiben(auftrag, ablage, jetzt) and alles_ok
    except Exception:
        return False


# --- #917: erledigte Fragesitzungen schliessen ------------------------------

def offene_panes() -> set:
    """`rechner|pane` aller offenen Fragesitzungen (belegen keinen Umsetzungsplatz)."""
    return {f"{v.get('rechner')}|{v.get('pane')}" for v in _ablage().values()
            if isinstance(v, dict) and v.get("pane")}


def _machine(eintrag: dict):
    rechner = eintrag.get("rechner")
    return None if not rechner or rechner == _dd().eigener_rechner() else rechner


def _kommentar(eintrag: dict, grund: str, text: str) -> str:
    """Issue-Kommentar vor dem Schliessen; Ergebnis fuer das Protokoll. Wirft nie."""
    m = _ISSUE_RE.match(str(eintrag.get("issue") or ""))
    if not m:
        return "kein Issue"
    if eintrag.get("kommentiert"):
        return "schon gesendet"
    rest = str(text or "").replace("```", "'''")[-KOMMENTAR_MAX:]
    body = (f"Fragesitzung vom Dirigenten geschlossen (Grund: {grund}). Letzte Ausgabe:\n\n"
            f"```\n{rest}\n```")
    try:
        ok, why = _dd().issue_kommentar(m.group(1), int(m.group(2)), body)
    except Exception as exc:
        ok, why = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    if ok:
        eintrag["kommentiert"] = True
        return "ok"
    return f"fehler: {why}"


def _schliessen(auftrag, schluessel, eintrag, grund, text, jetzt) -> bool:
    """Kommentar, dann Arbeitsbereich schliessen; Protokollzeile. True bei Erfolg."""
    import herdr_bridge
    kommentar = _kommentar(eintrag, grund, text)
    try:
        ok, why = herdr_bridge.close_pane_workspace(eintrag.get("pane"), _machine(eintrag))
    except Exception as exc:
        ok, why = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    _dd()._log(auftrag, {"art": "fragesitzung_schliessen", "stoerung": schluessel,
                         "grund": grund, "kommentar": kommentar},
               "ok" if ok else f"fehler: {why}", jetzt)
    return bool(ok)


def _pruefen(auftrag, schluessel, eintrag, besteht, jetzt) -> "tuple[bool, bool]":
    """Eine Fragesitzung pruefen: (Schliessen ok, Pane erledigt)."""
    import herdr_bridge
    gelesen = herdr_bridge.pane_lesen(eintrag.get("pane"), _machine(eintrag))
    if gelesen is None:
        return True, False
    status, text = gelesen
    if status == "weg":
        _dd()._log(auftrag, {"art": "fragesitzung_schliessen", "stoerung": schluessel,
                             "grund": "Pane weg"}, "ok", jetzt)
        return True, True
    if status in ("working", "blocked"):
        eintrag.pop("idle_seit", None)
        return True, False
    if status not in ("idle", "done"):
        return True, False
    eintrag.setdefault("idle_seit", jetzt)
    if not besteht:
        grund = "Stoerung behoben"
    elif jetzt - float(eintrag["idle_seit"]) >= FRAGE_IDLE_S:
        grund = "30 min idle"
    else:
        return True, False
    ok = _schliessen(auftrag, schluessel, eintrag, grund, text, jetzt)
    return ok, ok


def aufraeumen(auftrag: dict, aktionen: list, jetzt: float,
               repos: "dict | None" = None, roh: "list | None" = None) -> bool:
    """Offene Fragesitzungen dieses Auftrags pruefen und erledigte schliessen (#917).
    False nur, wenn ein Schliessen scheiterte; sonst (auch bei Fehlern) True.
    #968: `roh` wie bei `behandeln`."""
    try:
        praefix = f"{auftrag.get('schluessel')}|"
        ablage, alles_ok, geaendert = _ablage(), True, False
        unklar = bestehend(auftrag, aktionen, roh, ablage, repos or {})
        for schluessel, eintrag in list(ablage.items()):
            if not (schluessel.startswith(praefix) and isinstance(eintrag, dict)
                    and eintrag.get("pane")):
                continue
            vorher = dict(eintrag)
            ok, erledigt = _pruefen(auftrag, schluessel, eintrag, schluessel in unklar, jetzt)
            alles_ok = alles_ok and ok
            if erledigt:
                if schluessel in unklar:
                    for feld in ("pane", "workspace", "idle_seit"):
                        eintrag.pop(feld, None)
                    eintrag["geschlossen"] = jetzt
                else:
                    del ablage[schluessel]
            geaendert = geaendert or erledigt or eintrag != vorher
        if geaendert:
            _ablage_schreiben(auftrag, ablage, jetzt)
        return alles_ok
    except Exception as exc:
        _dd()._log(auftrag, {"art": "fragesitzung_schliessen"},
                   f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return True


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
