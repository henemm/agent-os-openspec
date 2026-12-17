#!/usr/bin/env python3
"""#1071: Fenster ohne Workflow-Token schliessen; Spec dirigent_fenster_ohne_workflow.md.

#1076: ruhende Vorgaengerin nach Abnahme "nicht erreicht"; Spec dirigent_fenster_nacharbeit.md.
#1074: vom Dienst vorgemerkte Fenster mit Workflow (`zu`); Spec fix-1074-schliessen-erst-nach-ruhe.
"""

import hashlib
import json
import os
from collections import Counter
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_dienst as dd  # noqa: E402  (dd laedt dieses Modul erst zur Laufzeit)
import lage_uebersicht as lu  # noqa: E402

DATEI = "fenster.json"
RUHE_S = 600
LUECKE_S = 600  # F004: laengere Beobachtungsluecke (Diensttakt 2 min) startet die Frist neu
_LOG = {"schluessel": "fenster"}


def _ablage() -> dict:
    daten = dd._lesen(DATEI, {})
    daten = daten if isinstance(daten, dict) else {}
    fenster, projekte = daten.get("fenster"), daten.get("projekte")
    return {"fenster": {k: v for k, v in fenster.items() if isinstance(v, dict)}
            if isinstance(fenster, dict) else {},
            "projekte": [p for p in projekte if isinstance(p, str) and p]
            if isinstance(projekte, list) else []}


def zuordnung() -> dict:
    """Gemerkte Fenster: {"rechner|pane": {"repo", "n", "terminal", "ruhe", "erstmals"}}."""
    return {k: dict(v) for k, v in _ablage()["fenster"].items()}


def merken(repo, n, rechner, pane, jetzt=None) -> None:
    try:
        daten = _ablage()
        erstmals = float(time.time() if jetzt is None else jetzt)
        daten["fenster"][f"{rechner}|{pane}"] = {"repo": repo, "n": int(n), "terminal": None,
                                                 "erstmals": erstmals}
        dd._schreiben(DATEI, daten)
    except Exception:
        pass


def vormerken(repo, n, rechner, pane, jetzt=None) -> None:
    """#1074: Fenster einer geschlossenen Aufgabe zum Schliessen nach Ruhe vormerken (`zu`).
    Kein Protokoll, kein Schliessen; erneutes Vormerken laesst die Ruhefrist unberuehrt."""
    try:
        if not rechner or not pane or not int(n):
            return
        daten = _ablage()
        eintrag = daten["fenster"].setdefault(f"{rechner}|{pane}", {
            "repo": repo, "n": int(n), "terminal": None,
            "erstmals": float(time.time() if jetzt is None else jetzt)})
        if eintrag.get("zu") == int(n) and eintrag.get("repo") == (repo or eintrag.get("repo")):
            return
        eintrag.update(zu=int(n), repo=repo or eintrag.get("repo"))
        dd._schreiben(DATEI, daten)
    except Exception:
        pass


def lauf(jetzt: float, auftraege: list) -> bool:
    """Ein Schliesslauf. False, wenn ein Schliessen scheitert, sonst True; wirft nie."""
    try:
        return _lauf(float(jetzt), list(auftraege or []))
    except Exception as exc:
        dd._log(_LOG, {"art": "fenster_lauf"}, f"fehler: {type(exc).__name__}", jetzt)
        return True


def _lauf(jetzt: float, auftraege: list) -> bool:
    daten = _ablage()
    projekte = _projekte(daten["projekte"], auftraege)
    fenster = daten["fenster"]
    if not fenster and not auftraege and not projekte:
        return True
    sitzungen, erreicht = _sitzungen()
    for key in [k for k in fenster if k not in sitzungen]:
        if key.split("|")[0] in erreicht:
            del fenster[key]  # Fenster verschwunden
        else:
            fenster[key]["ruhe"] = None  # nicht beobachtet: Frist beginnt neu
    bereiche = Counter((k.split("|")[0], s.get("workspace_id")) for k, s in sitzungen.items()
                       if s.get("workspace_id") is not None)
    lage = {"bereiche": bereiche, "offen": _sonderfenster(), "fenster": fenster,
            "abnahme": _abnahmen()}
    ok = True
    for key, s in sitzungen.items():
        eintrag = _abgleich(fenster.get(key), s)
        if eintrag is None:
            fenster.pop(key, None)
            eintrag = _rueckfall(s, projekte)
        if eintrag is not None:
            eintrag.setdefault("erstmals", jetzt)  # #1076: nie ueberschreiben
            fenster[key] = eintrag
            try:
                ok = _pruefen(key, s, eintrag, lage, jetzt) and ok
            except Exception:  # kaputter Eintrag: nur diesen zuruecksetzen
                eintrag["ruhe"] = None
    dd._schreiben(DATEI, {"fenster": fenster, "projekte": projekte})
    return ok


def _projekte(bekannt: list, auftraege: list) -> list:
    neu = []
    for a in auftraege:
        neu.append(a.get("repo"))
        neu += [g.get("repo") for g in a.get("glieder") or [] if isinstance(g, dict)]
    return list(dict.fromkeys(p for p in list(bekannt) + neu if isinstance(p, str) and p))


def _sitzungen() -> "tuple[dict, set]":
    import dirigent_rechner  # #1049: Sitzungen tragen den Rechnernamen, lokal `eigener()`
    cfg = dirigent_rechner.laden()
    zusatz = dirigent_rechner.zusatz(dirigent_rechner.bekannte_holen(), cfg)
    alle: list = []
    _, weg = lu.collect_sessions("", zusatz=zusatz, alle=alle)
    gefragt = [dirigent_rechner.eigener(cfg), *lu._machines(), *zusatz]
    erreicht = {m for m in gefragt if m not in weg}
    sitzungen: dict = {}
    for s in alle:
        if s.get("pane") and s.get("machine"):
            sitzungen.setdefault(f"{s['machine']}|{s['pane']}", s)
    return sitzungen, erreicht


def _tokenlos(s: dict) -> bool:
    return not s.get("issue") and not s.get("phase")


def _nummer(bereich) -> int:
    m = lu._WF_ISSUE_RE.match(str(bereich or ""))
    return int(m.group(1)) if m else 0


def _rueckfall(s: dict, projekte: list) -> "dict | None":
    """Tokenlos: Nummer aus dem Bereich; mit Token (#1076, nur erfassen): aus dem Token."""
    n = _nummer(s.get("bereich")) if _tokenlos(s) else (lu._issue_of(s) or 0)
    if s.get("repo") not in projekte or n <= 0:
        return None
    eintrag = {"repo": s.get("repo"), "n": n, "terminal": None, "ruhe": None}
    if not _tokenlos(s):
        eintrag["aus_token"] = True
    return eintrag


def _abgleich(eintrag, s: dict) -> "dict | None":
    """#1076: Eintrag aus dem Token folgt dem Token; tokenlos nur bei passender Bereichsnummer.
    #1074: Vormerkung bleibt ohne Token (Name egal); nennt das Token eine andere Aufgabe,
    entfaellt sie."""
    if eintrag and eintrag.get("zu"):
        if _tokenlos(s) or lu._issue_of(s) == eintrag["zu"]:
            return eintrag
        eintrag.pop("zu")
        eintrag["ruhe"] = None
    if not eintrag or not eintrag.get("aus_token"):
        return eintrag or None
    if not _tokenlos(s):
        eintrag["n"] = lu._issue_of(s) or eintrag.get("n")  # erstmals bleibt
        return eintrag
    return eintrag if _nummer(s.get("bereich")) == eintrag.get("n") else None


def _sonderfenster() -> "set | None":
    """Frage-, Abnahme-, Epic-, Abschlussfenster und das eigene; None = nicht lesbar."""
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_stoerung
    offen: set = set()
    try:
        for name in ("stoerungen.json", dirigent_abnahme.ABLAGE, dirigent_epic.ABLAGE):
            pfad = dd.ordner() / name  # vorhanden, aber unlesbar: _lesen lieferte nur {}
            if pfad.exists() and not isinstance(json.loads(pfad.read_text("utf-8")), dict):
                return None
        for quelle in (dirigent_stoerung.offene_panes, dirigent_abnahme.offene_panes,
                       dirigent_epic.offene_panes, dirigent_abschluss.offene_panes):
            offen |= set(quelle())
    except Exception:
        return None
    eigen = os.environ.get("HERDR_PANE_ID")
    if eigen:
        offen.add(f"{dd.eigener_rechner()}|{eigen}")
    return offen


def _pruefen(key: str, s: dict, eintrag: dict, lage: dict, jetzt: float) -> bool:
    if eintrag.get("terminal") and s.get("terminal") and s["terminal"] != eintrag["terminal"]:
        del lage["fenster"][key]  # Fensterkennung wiederverwendet
        return True
    eintrag["terminal"] = eintrag.get("terminal") or s.get("terminal")
    vorg = _vorgaengerin(s, eintrag, lage)
    zu = eintrag.get("zu")  # #1074: vorgemerkt wie ohne Token
    stand = _stand(key, s, eintrag, lage) if _tokenlos(s) or vorg or zu else None
    ruhe = eintrag.get("ruhe") or {}
    neu = {"seit": jetzt, "seq": stand[0], "pruef": stand[1], "gesehen": jetzt} if stand else None
    if stand is None or [ruhe.get("seq"), ruhe.get("pruef")] != list(stand) \
            or jetzt - float(ruhe.get("gesehen", jetzt - LUECKE_S - 1)) > LUECKE_S:
        eintrag["ruhe"] = neu
        return True
    ruhe["gesehen"] = jetzt
    if jetzt - float(ruhe["seit"]) < RUHE_S:
        return True
    if vorg:  # #1076: Ausnahme zu Regel 9, keine Statusabfrage
        ok = _schliessen(key, eintrag, lage["fenster"], jetzt)
        if ok:
            import dirigent_registrierung
            dirigent_registrierung.vormerken(eintrag.get("repo"), eintrag.get("n"), jetzt)
        return ok
    if zu:
        return _zu_schliessen(key, eintrag, lage, neu, jetzt)
    try:
        status = dd.issue_status(eintrag.get("repo"), int(eintrag.get("n"))).get("status")
    except Exception:
        status = None
    if status == "closed":
        return _schliessen(key, eintrag, lage["fenster"], jetzt)
    eintrag["ruhe"] = neu
    return True


def _zu_schliessen(key: str, eintrag: dict, lage: dict, neu: dict, jetzt: float) -> bool:
    """#1074: Regel 9 fuer die vorgemerkte Aufgabe. Wieder offen: Ruhe-Uhr neu;
    Abfragefehler: Ruhe bleibt, der naechste Lauf fragt erneut."""
    try:
        status = dd.issue_status(eintrag.get("repo"), int(eintrag["zu"])).get("status")
    except Exception:
        return True
    if status != "closed":
        eintrag["ruhe"] = neu
        return True
    ok = _schliessen(key, eintrag, lage["fenster"], jetzt, art="schliessen")
    if ok:  # #966: Registrierung im naechsten Lauf freigeben
        import dirigent_registrierung
        dirigent_registrierung.vormerken(eintrag.get("repo"), eintrag["zu"], jetzt)
    return ok


def _abnahmen() -> "dict | None":
    """Abnahme-Ablage; None = vorhanden, aber nicht lesbar."""
    import dirigent_abnahme
    try:
        pfad = dirigent_abnahme.ablage_pfad()
        if pfad.exists() and not isinstance(json.loads(pfad.read_text("utf-8")), dict):
            return None
        return dirigent_abnahme.ablage()
    except Exception:
        return None


def _vorgaengerin(s: dict, eintrag: dict, lage: dict) -> bool:
    """#1076: Fenster von vor einem "nicht erreicht" seiner Aufgabe (Regeln 1 bis 3 und 5)."""
    import dirigent
    try:
        n = int(eintrag.get("n"))
        e = (lage.get("abnahme") or {}).get(f"{eintrag.get('repo')}#{n}") or {}
        if e.get("status") != "nicht_erreicht" \
                or not float(eintrag["erstmals"]) <= float(e.get("seit")):
            return False
    except Exception:
        return False
    return _tokenlos(s) or (lu._issue_of(s) == n
                            and dirigent.phase_schluessel(s.get("phase")) == dirigent.PHASE8)


def _stand(key: str, s: dict, eintrag: dict, lage: dict) -> "tuple | None":
    """(seq, Pruefsumme der Eingabezeile), wenn Regeln 2 bis 7 gelten; sonst None."""
    n = _nummer(s.get("bereich"))
    if s.get("bereich") is None or s.get("repo") != eintrag.get("repo") \
            or (n and n != eintrag.get("n") and not eintrag.get("zu")):
        return None  # #1074: vorgemerkt nennt die Sitzung ihre Aufgabe, Name egal
    if None in (s.get("terminal"), s.get("seq"), s.get("workspace_id")) \
            or lage["bereiche"].get((key.split("|")[0], s.get("workspace_id"))) != 1:
        return None  # fehlende Werte oder nicht allein im Bereich
    if lage["offen"] is None or key in lage["offen"] or s.get("status") not in ("idle", "done") \
            or s.get("wartet") or s.get("wartet_bis") or s.get("state") == "du":
        return None  # Sonderfenster, nicht ruhend oder Wartestelle
    eingabe = _ruhiger_bildschirm(key)
    pruef = None if eingabe is None else hashlib.sha256(eingabe.encode()).hexdigest()[:16]
    return None if pruef is None else (s.get("seq"), pruef)


def _ruhiger_bildschirm(key: str) -> "str | None":
    rechner, pane = key.split("|", 1)
    text = lu.bildschirm(pane, None if rechner == dd.eigener_rechner() else rechner)
    if text is None or lu.hintergrund_aus_text(text) or _rueckfrage(text):
        return None
    return lu.eingabe_aus_text(text)


def _rueckfrage(text: str) -> bool:
    """Letzte Antwort samt Einblendungen: `❗ Du:` oder `?` am Zeilenende; im Zweifel ja."""
    zeilen = [z.rstrip() for z in str(text).splitlines() if z.strip()]
    trenner = [i for i, z in enumerate(zeilen) if lu._TRENNER_RE.match(z.strip())]
    oben = zeilen[:trenner[-2]] if len(trenner) >= 2 else zeilen
    starts = [i for i, z in enumerate(oben)
              if z.startswith(("⏺", "●")) and "How is Claude doing" not in z]
    if not starts:
        return True
    antwort = [z.strip() for z in oben[starts[-1]:] if not z.strip().startswith("✻")]
    return any("❗ Du:" in z or z.endswith("?") for z in antwort)


def _schliessen(key: str, eintrag: dict, fenster: dict, jetzt: float,
                art: str = "fenster") -> bool:
    import herdr_bridge
    rechner, pane = key.split("|", 1)
    machine = None if rechner == dd.eigener_rechner() else rechner
    try:
        ok, grund = herdr_bridge.close_pane_workspace(pane, machine)
    except Exception as exc:
        ok, grund = False, type(exc).__name__
    aktion = {"art": art, "issue": eintrag.get("zu") or eintrag.get("n"),
              "repo": eintrag.get("repo"), "rechner": rechner, "pane": pane}
    dd._log(_LOG, aktion, "ok" if ok else f"fehler: {grund}", jetzt)
    if ok:
        fenster.pop(key, None)
    return ok
