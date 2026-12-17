#!/usr/bin/env python3
"""Fenster fertiger Aufgaben auch ohne Workflow-Token schliessen (#1071). Kein Hook.

Ablage `fenster.json`; Regeln: docs/specs/modules/dirigent_fenster_ohne_workflow.md
"""

import hashlib
from collections import Counter
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_dienst as dd  # noqa: E402  (dd laedt dieses Modul erst zur Laufzeit)
import lage_uebersicht as lu  # noqa: E402

DATEI = "fenster.json"
RUHE_S = 600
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
    """Gemerkte Fenster: {"rechner|pane": {"repo", "n", "terminal", "ruhe"}} (nur lesen)."""
    return {k: dict(v) for k, v in _ablage()["fenster"].items()}


def merken(repo, n, rechner, pane) -> None:
    """Gestartetes Fenster einer Aufgabe merken. Wirft nie."""
    try:
        daten = _ablage()
        daten["fenster"][f"{rechner}|{pane}"] = {"repo": repo, "n": int(n), "terminal": None,
                                                 "ruhe": None}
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
    for key in [k for k in fenster if k.split("|")[0] in erreicht and k not in sitzungen]:
        del fenster[key]  # Fenster verschwunden
    bereiche = Counter((k.split("|")[0], s.get("workspace_id")) for k, s in sitzungen.items()
                       if s.get("workspace_id") is not None)
    lage = {"bereiche": bereiche, "offen": _sonderfenster(), "fenster": fenster}
    ok = True
    for key, s in sitzungen.items():
        eintrag = fenster.get(key) or _rueckfall(s, projekte)
        if eintrag is not None:
            fenster[key] = eintrag
            ok = _pruefen(key, s, eintrag, lage, jetzt) and ok
    dd._schreiben(DATEI, {"fenster": fenster, "projekte": projekte})
    return ok


def _projekte(bekannt: list, auftraege: list) -> list:
    neu = []
    for a in auftraege:
        neu.append(a.get("repo"))
        neu += [g.get("repo") for g in a.get("glieder") or [] if isinstance(g, dict)]
    return list(dict.fromkeys(p for p in list(bekannt) + neu if isinstance(p, str) and p))


def _sitzungen() -> "tuple[dict, set]":
    """({"rechner|pane": Sitzung} je Pane einmal, erreichte Rechner)."""
    import dirigent_rechner
    zusatz = dirigent_rechner.zusatz(dirigent_rechner.bekannte_holen(), dirigent_rechner.laden())
    alle: list = []
    _, weg = lu.collect_sessions("", zusatz=zusatz, alle=alle)
    gefragt = [lu.LOCAL_MACHINE] + [m for m in dict.fromkeys(list(lu._machines()) + zusatz)
                                    if m != lu.LOCAL_MACHINE]
    erreicht = {_name(m) for m in gefragt if m not in weg}
    sitzungen: dict = {}
    for s in alle:
        if s.get("pane"):
            sitzungen.setdefault(f"{_name(s.get('machine'))}|{s.get('pane')}", s)
    return sitzungen, erreicht


def _name(machine) -> str:
    return dd.eigener_rechner() if machine in (None, lu.LOCAL_MACHINE) else str(machine)


def _tokenlos(s: dict) -> bool:
    return not s.get("issue") and not s.get("phase")


def _nummer(bereich) -> int:
    m = lu._WF_ISSUE_RE.match(str(bereich or ""))
    return int(m.group(1)) if m else 0


def _rueckfall(s: dict, projekte: list) -> "dict | None":
    """Tokenlose Sitzung im Bereich `#N` eines betreuten Projekts."""
    n = _nummer(s.get("bereich"))
    if not _tokenlos(s) or s.get("repo") not in projekte or n <= 0:
        return None
    return {"repo": s.get("repo"), "n": n, "terminal": None, "ruhe": None}


def _sonderfenster() -> "set | None":
    """Frage-, Abnahme-, Epic-, Abschlussfenster und das eigene; None = nicht lesbar."""
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_stoerung
    offen: set = set()
    try:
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
    """Ruhe-Uhr fuehren, nach Ablauf Status abfragen und schliessen."""
    if not _tokenlos(s):
        eintrag["ruhe"] = None  # Sache von plan()
        return True
    if eintrag.get("terminal") and s.get("terminal") and s["terminal"] != eintrag["terminal"]:
        del lage["fenster"][key]  # Fensterkennung wiederverwendet
        return True
    eintrag["terminal"] = eintrag.get("terminal") or s.get("terminal")
    stand = _stand(key, s, eintrag, lage)
    ruhe = eintrag.get("ruhe") or {}
    neu = {"seit": jetzt, "seq": stand[0], "pruef": stand[1]} if stand else None
    if stand is None or [ruhe.get("seq"), ruhe.get("pruef")] != list(stand):
        eintrag["ruhe"] = neu
        return True
    if jetzt - float(ruhe.get("seit") or jetzt) < RUHE_S:
        return True
    try:
        status = dd.issue_status(eintrag.get("repo"), int(eintrag.get("n"))).get("status")
    except Exception:
        status = None
    if status == "closed":
        return _schliessen(key, eintrag, lage["fenster"], jetzt)
    eintrag["ruhe"] = neu
    return True


def _stand(key: str, s: dict, eintrag: dict, lage: dict) -> "tuple | None":
    """(seq, Pruefsumme der Eingabezeile), wenn Regeln 2 bis 7 gelten; sonst None."""
    n = _nummer(s.get("bereich"))
    if s.get("repo") != eintrag.get("repo") or (n and n != eintrag.get("n")):
        return None
    if None in (s.get("terminal"), s.get("seq"), s.get("workspace_id")) \
            or lage["bereiche"].get((key.split("|")[0], s.get("workspace_id"))) != 1:
        return None  # fehlende Werte oder nicht allein im Bereich
    if lage["offen"] is None or key in lage["offen"]:
        return None
    if s.get("status") not in ("idle", "done") or s.get("wartet") or s.get("wartet_bis") \
            or s.get("state") == "du":
        return None
    eingabe = _ruhiger_bildschirm(key)
    pruef = None if eingabe is None else hashlib.sha256(eingabe.encode()).hexdigest()[:16]
    return None if pruef is None else (s.get("seq"), pruef)


def _ruhiger_bildschirm(key: str) -> "str | None":
    """Eingabezeile bei lesbarem, ruhigem Bildschirm ohne Rueckfrage; sonst None."""
    rechner, pane = key.split("|", 1)
    text = lu.bildschirm(pane, None if rechner == dd.eigener_rechner() else rechner)
    if text is None or lu.hintergrund_aus_text(text) or _rueckfrage(text):
        return None
    return lu.eingabe_aus_text(text)


def _rueckfrage(text: str) -> bool:
    """Letzte Antwort ueber der Eingabebox: Zeile `❗ Du:` oder letzte Textzeile mit `?`."""
    zeilen = [z.strip() for z in str(text).splitlines() if z.strip()]
    trenner = [i for i, z in enumerate(zeilen) if lu._TRENNER_RE.match(z)]
    oben = zeilen[:trenner[-2]] if len(trenner) >= 2 else zeilen
    start = max([i for i, z in enumerate(oben) if z.startswith("⏺")] or [0])
    antwort = [z for z in oben[start:] if not z.startswith("✻")]
    return any("❗ Du:" in z for z in antwort) or (bool(antwort) and antwort[-1].endswith("?"))


def _schliessen(key: str, eintrag: dict, fenster: dict, jetzt: float) -> bool:
    import herdr_bridge
    rechner, pane = key.split("|", 1)
    machine = None if rechner == dd.eigener_rechner() else rechner
    try:
        ok, grund = herdr_bridge.close_pane_workspace(pane, machine)
    except Exception as exc:
        ok, grund = False, type(exc).__name__
    aktion = {"art": "fenster", "issue": eintrag.get("n"), "repo": eintrag.get("repo"),
              "rechner": rechner, "pane": pane}
    dd._log(_LOG, aktion, "ok" if ok else f"fehler: {grund}", jetzt)
    if ok:
        fenster.pop(key, None)
    return ok
