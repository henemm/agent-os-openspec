#!/usr/bin/env python3
"""Unklare Faelle des Dirigent-Dienstes an eine Fragesitzung (#897).

Der Dienst entscheidet weiter allein per `dirigent.plan()`. Was die Regeln nicht loesen
(`fehler`, `melden_haenger`, unbekannte Art), wird zur Stoerung `<Auftrag>|<Art>|<Issue
oder Text>`; je neuer Stoerung startet genau eine Claude-Sitzung (Sonnet, bevorzugt der
erste Rechner mit Plaetzen laut Rechnerdatei, sonst eigener Rechner). Ablage
`stoerungen.json` im Datenordner des Dienstes; ein Eintrag faellt weg, sobald die Stoerung
im Lauf ihres Auftrags nicht mehr vorkommt.
Ausserdem `wartet.json`: Sitzungen, die auf den PO warten (fuer die Seitenleiste).
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

KLARE_ARTEN = ("starten", "schliessen", "melden_wartet", "melden_steht", "melden_rechner",
               "senden", "anstossen", "melden_geplant", "wecken",  # #902
               "melden_pausiert",  # #1012
               "melden_ohne_kennung")  # #1061
AUSSETZEN = object()  # #1012: alle moeglichen Rechner am Nutzungslimit
FRAGE_IDLE_S = 30 * 60  # #917: Fragesitzung so lange idle/done -> schliessen
ANLAEUFE = 3  # #970: Fragesitzungen je Stoerung
# wie footer_gate.DU_LINE_RE, dazu ein Aufzaehlungspunkt der Terminalanzeige davor
FRAGE_RE = re.compile(r"^\s*(?:[^\w\s]\s+)?(?:\u2757|\u203c)\ufe0f?\s*Du\s*:")
PO_ARTEN = ("abnahme_po", "epic_po")
PO_FRAGE = ("Frage an dich: Der Dirigent hat diesen Fall dreimal von einer Klaerungssitzung "
            "pruefen lassen, jedes Mal ohne Ergebnis. Ist der Fall erledigt? Dann schliess "
            "bitte dieses Issue. Soll der Dirigent es noch einmal versuchen? Dann schreib hier "
            "einen Kommentar, der mit \u201enochmal\u201c beginnt.")
# #1144: Stoerungen ohne Aufgabennummer fragen am Anker-Issue (Epic bzw. erstes offenes Glied)
ANKER_ARTEN = ("stillstand", "fehler")
ANKER_FRAGE = ("Frage an dich: Das Vorhaben steht still. Der Dirigent hat diese Stoerung dreimal "
               "von einer Klaerungssitzung pruefen lassen, jedes Mal ohne Ergebnis. Soll er es "
               "noch einmal versuchen? Dann schreib hier einen Kommentar, der mit \u201enochmal"
               "\u201c beginnt. Bitte dieses Issue deswegen nicht schliessen: es ist nur der "
               "Anker fuer diese Frage.")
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
    # #981
    "start_gescheitert": ("Der Start wurde zweimal nicht angenommen (Sitzung ruhte ohne "
                          "Token, Bildschirmauszug im Beleg). Ursache beheben (z. B. Plugin "
                          "auf dem Zielrechner), dann die Startsperre aufheben, wie unter "
                          "`aufheben` im Beleg angegeben: der Befehl wirkt nur auf dem "
                          "Rechner des Dienstes; oder den PO fragen."),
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
    # #1143
    "registrierung_unsicher": ("Aktive Registrierung seit 30 Minuten ohne sichtbare "
                               "Sitzung, die Freigabe ist nicht sicher (Grund im Beleg). "
                               "Pruefe, ob die Sitzung noch arbeitet; wenn nicht, gib die "
                               "Registrierung am Issue frei oder frage den PO."),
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


def auftrag_text(auftrag: dict, aktion: dict, repos: dict, anlauf: int = 1) -> str:
    """Einzeiliger Auftrag der Fragesitzung: Issue, Beleg, erwartete Entscheidung;
    #970: Rueckweg in die Arbeit (PO-Faelle) und Anlauf-Nummer (Folgeauftraege)."""
    beleg = json.dumps(aktion, ensure_ascii=False, sort_keys=True)
    protokoll = " ; ".join(_letzte_zeilen(auftrag)) or "keine"
    entscheidung = ENTSCHEIDUNG.get(aktion.get("art"),
                                    "Wie soll der Dirigent mit dieser Aktion umgehen?")
    text = (f"Frage des Dirigenten zu {_issue_text(auftrag, aktion, repos)} "
            f"(Auftrag {auftrag.get('schluessel')}). Unklarer Fall, Beleg: Aktion {beleg}. "
            f"Letzte Protokollzeilen: {protokoll}. Erwartete Entscheidung: {entscheidung} "
            f"Pruefe den Fall und entscheide oder frage den PO. Den PO fragst du nur per "
            f"AskUserQuestion, nie als Freitext; auch die Bitte um ein Freigabe-Wort "
            f"(approved, override) stellst du als Auswahlfrage.")
    if aktion.get("art") in PO_ARTEN:
        text += (" Technische Reste gibst du selbst zurueck in die Arbeit mit: dirigent.py "
                 f"abnahme neu {_issue_text(auftrag, aktion, repos)} (gilt auch fuer Epics).")
    if anlauf > 1:
        text += (f" Anlauf {anlauf} von {ANLAEUFE}: der vorige Anlauf endete ohne Ergebnis "
                 "(weder geloest noch der PO gefragt).")
    if anlauf >= ANLAEUFE:
        text += (" Letzter Anlauf: loese den Fall jetzt technisch selbst oder frage jetzt den "
                 "PO per AskUserQuestion.")
    return " ".join(text.split())


def _rechner(aktionen: list, gesperrt=()):
    """`machine` fuer den Start: erster Rechner mit Plaetzen laut Rechnerdatei (#1049), ausser
    er ist ausgefallen, antwortet nicht (F001) oder ist der eigene (dann None = eigener).
    #1012: Rechner am Nutzungslimit (`gesperrt`) weichen aus; beide gesperrt: AUSSETZEN."""
    import dirigent_rechner
    erster = next((r for r, n in dirigent_rechner.plaetze(dirigent_rechner.laden()).items()
                   if n > 0), None)
    weg = any(a.get("art") == "melden_rechner" and a.get("rechner") == erster
              for a in aktionen)
    eigen = _dd().eigener_rechner()
    if (erster is not None and not weg and eigen != erster and erster not in gesperrt
            and _antwortet(erster)):
        return erster
    return AUSSETZEN if eigen in set(gesperrt or ()) else None


def _antwortet(rechner: str) -> bool:
    """F001: herdr kennt den Rechner und er beantwortet `agent list` (sonst eigener Rechner)."""
    import dirigent_rechner
    import lage_uebersicht as lu
    binary = lu._binary()
    if binary is None or rechner not in dirigent_rechner.bekannte_holen():
        return False
    try:
        lu._herdr_agents(binary, rechner)
    except Exception:
        return False
    return True


def _fragen(auftrag: dict, aktion: dict, aktionen: list, repos: dict,
            jetzt: float, anlauf: int = 1, gesperrt=()) -> "dict | None":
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
        machine = _rechner(aktionen, gesperrt)
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(auftrag, aktion, repos, anlauf), dd.repo_ordner(auftrag.get("repo")), label,
            machine, model="sonnet", info=info, track=False)
        if ok and info.get("pane"):
            anker = anker_von(auftrag, aktion)  # #1144
            info = {"pane": info["pane"], "workspace": info.get("workspace"),
                    "rechner": machine or dd.eigener_rechner(),
                    "issue": anker or ("" if n is None else _issue_text(auftrag, aktion, repos))}
            info.update({"anker": True} if anker else {})
        else:
            info = {}
    except Exception as exc:
        ok, grund = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    dd._log(auftrag, eintrag, "ok" if ok else f"fehler: {grund}", jetzt)
    return dict(info, seit=jetzt, anlauf=anlauf) if ok else None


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
              bereinigen: bool = True, roh: "list | None" = None, gesperrt=None) -> bool:
    """Neue Stoerungen melden, erledigte austragen (nur mit `bereinigen`, also nicht bei
    Soll/Ist-Ausfall); False, wenn ein Start oder die Ablage scheiterte. #968: `roh`
    (ungefilterter Plan) haelt eigene Eintraege, neue Fragen nur aus `aktionen`.
    #1012: `gesperrt` (Nutzungslimit, sonst aus `zustand.json`) bestimmt den Rechner; ist
    keiner frei, entfaellt der Start bis zum naechsten Lauf, ohne Fehler und ohne Anlauf."""
    try:
        if gesperrt is None:
            import dirigent_limit
            gesperrt = dirigent_limit.gesperrt_jetzt(jetzt)
        repos = repos or {}
        praefix = f"{auftrag.get('schluessel')}|"
        unklar = {stoerung_schluessel(auftrag, a): a for a in aktionen if ist_unklar(a)}
        bleibt = bestehend(auftrag, aktionen, roh, _ablage(), repos)
        ablage = {k: v for k, v in _ablage().items()
                  if not bereinigen or not k.startswith(praefix) or k in bleibt
                  or (isinstance(v, dict) and v.get("pane"))}  # #917: noch offen
        alles_ok = True
        for schluessel, aktion in unklar.items():
            if schluessel not in ablage and _anderswo_gefragt(auftrag, aktion, ablage, repos):
                continue
            if _rechner(aktionen, gesperrt) is AUSSETZEN or aktion.get("ruhend"):  # #1028
                continue
            anlauf, ok = _anlauf(auftrag, ablage.get(schluessel), aktion, repos, jetzt)
            alles_ok = alles_ok and ok
            if anlauf is None:
                continue
            neu = _fragen(auftrag, aktion, aktionen, repos, jetzt, anlauf, gesperrt)
            if neu is not None:
                ablage[schluessel] = neu
            else:
                alles_ok = False
        return _ablage_schreiben(auftrag, ablage, jetzt) and alles_ok
    except Exception:
        return False


# --- #970: Folgeanlaeufe und Schlussfrage an den PO -------------------------

def kommentare(repo: str, n: int) -> list:
    """Issue-Kommentare `[{"text", "zeit"}]` (austauschbare I/O-Stelle)."""
    import dirigent_abnahme
    return dirigent_abnahme.kommentare(repo, n)


def _issue(auftrag: dict, aktion: dict, repos: dict):
    if aktion.get("issue") is None:
        return None
    return _ISSUE_RE.match(_issue_text(auftrag, aktion, repos))


def anker_von(auftrag: dict, aktion: dict) -> "str | None":
    """#1144: Anker-Issue einer Stoerung ohne Nummer (`ANKER_ARTEN`): beim Epic das Epic,
    bei der Kette das erste offene Glied; nicht lesbar oder keins: None."""
    if aktion.get("issue") is not None or aktion.get("art") not in ANKER_ARTEN:
        return None
    if auftrag.get("art") == "epic" and auftrag.get("epic") is not None:
        return f"{auftrag.get('repo')}#{int(auftrag['epic'])}"
    try:
        for g in auftrag.get("glieder") or []:
            if _dd().issue_status(g["repo"], int(g["n"])).get("status") != "closed":
                return f"{g['repo']}#{int(g['n'])}"
    except Exception:
        return None
    return None


def _anker_zu(eintrag: dict) -> bool:
    """#1144: Anker-Issue geschlossen; Lesefehler: nein."""
    m = _ISSUE_RE.match(str(eintrag.get("issue") or "")) if eintrag.get("anker") else None
    try:
        return bool(m) and _dd().issue_status(
            m.group(1), int(m.group(2))).get("status") == "closed"
    except Exception:
        return False


def _ziel(auftrag: dict, eintrag: dict, aktion: dict, repos: dict):
    """Issue der Stoerung: eigene Nummer, sonst (#1144) der gemerkte Anker."""
    if aktion.get("issue") is not None or not eintrag.get("anker"):
        return _issue(auftrag, aktion, repos)
    return _ISSUE_RE.match(str(eintrag.get("issue") or ""))


def _nochmal(auftrag: dict, eintrag: dict, aktion: dict, repos: dict) -> bool:
    """Ein nach der Schlussfrage geschriebener Kommentar beginnt mit \u201enochmal\u201c."""
    m = _ziel(auftrag, eintrag, aktion, repos)
    if not m:
        return False
    try:
        liste = kommentare(m.group(1), int(m.group(2)))
    except Exception:
        return False
    seit = float(eintrag["erschoepft"])
    return any(float(k.get("zeit") or 0) > seit
               and str(k.get("text") or "").strip().lower().startswith("nochmal")
               for k in liste if isinstance(k, dict))


def _schlussfrage(auftrag: dict, eintrag: dict, aktion: dict, repos: dict,
                  jetzt: float) -> bool:
    """Einmalig die Frage an den PO ins Issue; erst danach `erschoepft`. False bei Fehler."""
    dd = _dd()
    log = {"art": "fragesitzung_po", "stoerung": stoerung_schluessel(auftrag, aktion)}
    m, frage = _issue(auftrag, aktion, repos), PO_FRAGE
    anker = anker_von(auftrag, aktion)  # #1144: Stoerung ohne Nummer fragt am Anker
    if anker:
        m, frage = _ISSUE_RE.match(anker), ANKER_FRAGE
        eintrag.update(issue=anker, anker=True)
    if not m:  # #1144: `ohne_issue` unterdrueckt nur die wiederholte Protokollzeile
        if not eintrag.get("ohne_issue"):
            eintrag["ohne_issue"] = jetzt
            dd._log(auftrag, log, "kein Issue: keine Frage an den PO moeglich", jetzt)
        return True
    try:
        ok, why = dd.issue_kommentar(m.group(1), int(m.group(2)), frage)
    except Exception as exc:
        ok, why = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    if ok:
        eintrag["erschoepft"] = jetzt
    dd._log(auftrag, log, "ok" if ok else f"fehler: {why}", jetzt)
    return bool(ok)


def _anlauf(auftrag, eintrag, aktion, repos, jetzt) -> "tuple[int | None, bool]":
    """(Anlauf der zu startenden Sitzung oder None, ok). Neu: 1; ohne Ergebnis
    (`geschlossen`): naechster Anlauf, nach `ANLAEUFE` die Schlussfrage an den PO."""
    if eintrag is None:
        return 1, True
    if not isinstance(eintrag, dict) or eintrag.get("pane") or "geschlossen" not in eintrag:
        return None, True
    if eintrag.get("erschoepft") and _anker_zu(eintrag) and \
            anker_von(auftrag, aktion) not in (None, eintrag.get("issue")):
        eintrag.pop("erschoepft")  # #1144: Anker geschlossen und gewandert, neu verankern
    if eintrag.get("erschoepft"):
        return (1 if _nochmal(auftrag, eintrag, aktion, repos) else None), True
    n = int(eintrag.get("anlauf") or 1)  # Altbestand ohne Zaehler = erster Anlauf
    if n < ANLAEUFE:
        return n + 1, True
    return None, _schlussfrage(auftrag, eintrag, aktion, repos, jetzt)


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


NACHLADEN = ("/reload-plugins", "/reload-skills")


def _weiter(zeile: str) -> bool:
    """#970: Zeile zeigt, dass es nach der Frage weiterging (Antwort, Nachricht, Eingabe)."""
    if zeile.startswith(("\u23fa", "\u25cf", "\u203a")):  # eingerueckt: Hinweis (F001)
        return "How is Claude doing this session" not in zeile
    z = zeile.strip()
    eingabe = z[1:].strip() if z.startswith("\u276f") else ""
    return bool(eingabe) and eingabe.split()[0] not in NACHLADEN


def _offene_frage(status: str, text: str) -> "bool | None":
    """#970: True bei `blocked` oder Du-Zeile ohne Weitergehen danach, False bei
    Weitergehen oder `working`, None (unklar) ohne beides oder bei anderem Status.
    Fussbereich ab dem Eingabefeld zaehlt nicht."""
    if status == "blocked":
        return True
    if status not in ("idle", "done"):
        return False if status == "working" else None  # F002: unklar loescht nichts
    zeilen = str(text or "").splitlines()
    linien = [i for i, z in enumerate(zeilen) if z.startswith("\u2500\u2500")]
    if len(linien) >= 2:
        zeilen = zeilen[:linien[-2]]
    for z in reversed(zeilen):
        if FRAGE_RE.match(z):
            return True
        if _weiter(z):
            return False
    return None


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
    frage = _offene_frage(status, text)
    if frage:
        eintrag["frage"] = True
    elif frage is not None:  # None: Du-Zeile weggerutscht, gemerkte Frage bleibt (#970)
        eintrag.pop("frage", None)
    if status in ("working", "blocked"):
        eintrag.pop("idle_seit", None)
        return True, False
    if status not in ("idle", "done"):
        return True, False
    eintrag.setdefault("idle_seit", jetzt)
    if not besteht:
        grund = "Stoerung behoben"
    elif not eintrag.get("frage") and jetzt - float(eintrag["idle_seit"]) >= FRAGE_IDLE_S:
        grund = "30 min idle"
    else:
        return True, False
    ok = _schliessen(auftrag, schluessel, eintrag, grund, text, jetzt)
    return ok, ok


def aufraeumen(auftrag: dict, aktionen: list, jetzt: float,
               repos: "dict | None" = None, roh: "list | None" = None, pausiert=None) -> bool:
    """Offene Fragesitzungen dieses Auftrags pruefen und erledigte schliessen (#917).
    False nur, wenn ein Schliessen scheiterte; sonst (auch bei Fehlern) True.
    #968: `roh` wie bei `behandeln`. #1012: am Nutzungslimit pausierte Panes (`pausiert`,
    `rechner|pane`, sonst aus `zustand.json`) bleiben unberuehrt."""
    try:
        if pausiert is None:
            import dirigent_limit
            pausiert = dirigent_limit.pausierte_panes()
        praefix = f"{auftrag.get('schluessel')}|"
        ablage, alles_ok, geaendert = _ablage(), True, False
        unklar = bestehend(auftrag, aktionen, roh, ablage, repos or {})
        for schluessel, eintrag in list(ablage.items()):
            if not (schluessel.startswith(praefix) and isinstance(eintrag, dict)
                    and eintrag.get("pane")) or (
                    f"{eintrag.get('rechner')}|{eintrag.get('pane')}" in set(pausiert or ())):
                continue
            vorher = dict(eintrag)
            ok, erledigt = _pruefen(auftrag, schluessel, eintrag, schluessel in unklar, jetzt)
            alles_ok = alles_ok and ok
            if erledigt:
                if schluessel in unklar:
                    for feld in ("pane", "workspace", "idle_seit", "frage"):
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


def anker_eintragen(auftrag: dict, wartend: dict, liste: bool = True) -> None:
    """#1144: Stoerungen mit Anker, deren Sitzung den PO fragt oder deren Schlussfrage steht,
    als wartend: in `wartend["anker"]` (fuer den Ausfall) und, mit `liste`, einmal in die
    Warteliste. Wirft nie."""
    praefix = f"{auftrag.get('schluessel')}|"
    try:
        neu = [{"issue": e["issue"], "rechner": None,
                "grund": k[len(praefix):].split("|", 1)[0]}
               for k, e in _ablage().items()
               if k.startswith(praefix) and isinstance(e, dict) and e.get("anker")
               and e.get("issue") and (e.get("frage") or e.get("erschoepft"))]
    except Exception:
        return
    wartend.setdefault("anker", []).extend(neu)
    if not liste:  # Ausfall: fuer `stand.json` und Lagebild des Auftrags
        wartend.setdefault("anker_ausfall", {})[auftrag.get("schluessel")] = [
            w["issue"] for w in neu]
    else:
        da = {w.get("issue") for w in wartend["liste"]}
        wartend["liste"] += [w for w in neu if w["issue"] not in da]


def wartet_ergaenzen(neu: list) -> None:
    """#1144: nach einem Ausfall bleibt `wartet.json`; alte Anker-Zeilen (`grund` in
    `ANKER_ARTEN`) weichen den aktuellen, die je Issue einmal dazukommen."""
    try:
        roh = _dd()._lesen("wartet.json", [])
        roh = roh if isinstance(roh, list) else []
        alt = [w for w in roh if isinstance(w, dict) and w.get("grund") not in ANKER_ARTEN]
        da = {str(w.get("issue")) for w in alt}
        for w in neu:
            if w["issue"] not in da:
                da.add(w["issue"])
                alt.append(w)
        if alt != roh:
            _dd()._schreiben("wartet.json", alt)
    except Exception:
        pass


def wartet_pfad() -> Path:
    return _dd().ordner() / "wartet.json"


def wartet_schreiben(liste: list) -> None:
    """`wartet.json` schreiben (leere Liste, wenn keine wartet). Wirft nie."""
    try:
        _dd()._schreiben("wartet.json", list(liste))
    except Exception:
        pass
