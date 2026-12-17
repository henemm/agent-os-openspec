#!/usr/bin/env python3
"""PO-Entscheidungen, Stillstand und verwaiste Bereiche des Dirigent-Dienstes (#943).

- PO-Faelle (`abnahme_po`, `epic_po` aus der Wartendenliste) werden Stoerungen des
  Pseudo-Auftrags `po:<repo>` und laufen ueber `dirigent_stoerung` (eine Sitzung je Fall,
  Entprellung, Schliessen nach Ruhezustand).
- Stillstand: offene Soll-Eintraege, aber keine arbeitende, wartende oder startende
  Sitzung; nach `STILLSTAND_S` ununterbrochen eine Stoerung `stillstand` des Auftrags.
- Verwaiste Bereiche: vom Dienst geoeffnete Pane ohne Claude-Agent; im naechsten Takt zu.
Ablage `po.json` im Datenordner des Dienstes. Oeffentliche Funktionen werfen nie.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "po.json"
STILLSTAND_S = 15 * 60
PO_ARTEN = ("abnahme_po", "epic_po")
STILLSTAND_TEXT = "offene Aufgaben ohne arbeitende, wartende oder startende Sitzung"
BEFUND_MAX = 300


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _kurz(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:150]}"


def _ablage() -> dict:
    daten = _dd()._lesen(ABLAGE, {})
    return daten if isinstance(daten, dict) else {}


def _fehler(schluessel: str, art: str, exc: Exception, jetzt: float) -> None:
    _dd()._log({"schluessel": schluessel}, {"art": art}, f"fehler: {_kurz(exc)}", jetzt)


# --- Stillstand ---------------------------------------------------------------

def _arbeitsordner_belegt(soll: list, ist: dict) -> bool:
    """#1046: mit `arbeitsordner` und ohne erkannte Sitzung sind alle offenen, eigenen, nicht
    zurueckgestellten Teile (mindestens einer) als in Arbeit registriert (`claims`)."""
    if not ist.get("arbeitsordner") or ist.get("sitzungen"):
        return False
    offen = [s.get("n") for s in soll if s.get("status") == "open" and not s.get("fremd")
             and "status:deferred" not in (s.get("labels") or [])]
    claims = set(ist.get("claims") or [])
    return bool(offen) and all(n in claims for n in offen)


def _steht(soll: list, ist: dict, aktionen: list, jetzt: "float | None" = None) -> bool:
    import time
    import dirigent
    jetzt = time.time() if jetzt is None else jetzt
    if all(dirigent._erledigt(s) or "status:deferred" in (s.get("labels") or [])
           for s in soll):
        return False  # #1044: Zurueckgestelltes startet nicht, ist also kein Stillstand
    if any(s.get("abnahme") in ("po", "laeuft") for s in soll):
        return False  # PO entscheidet bzw. Abnahmesitzung arbeitet
    if any(a.get("art") in ("starten", "anstossen", "melden_wartet", "wecken", "melden_geplant",
                                       "melden_pausiert")
           for a in aktionen):  # #902: geplantes Warten ist kein Stillstand
        return False
    if ist.get("gestartet"):
        return False  # frisch gestartete Sitzung
    if {s.get("n") for s in soll if s.get("status") != "closed"} & set(ist.get("gehalten") or {}):
        return False  # #1126 (F016): offene Aufgabe auf nicht erreichbarem Rechner gehalten
    if ist.get("ohne_platz"):
        return False  # #969: bereit, aber alle Rechner voll
    if any(b.get("fehlstart") for b in ist.get("besetzt") or []):
        return False  # #988: gesperrtes Issue, Stoerung start_gescheitert ist schon offen
    if _arbeitsordner_belegt(soll, ist):
        return False  # #1046: Teile laufen in einem anderen Arbeitsordner
    return not any(_lebt(s, jetzt) for s in ist.get("sitzungen") or [])


def _lebt(s: dict, jetzt: float) -> bool:
    """Sitzung zaehlt gegen Stillstand. #1077: in `phase8_complete` nur, solange sie noch auf
    die Auslieferung wartet (Hintergrundbefehl, Wartevermerk, `working` bis `OBERGRENZE_S`
    ab `seit`, oder kuenftige Frist `wartet_bis`)."""
    import dirigent
    if s.get("phase") != dirigent.PHASE8:
        return s.get("zustand") != "wartet_auf_dich"
    frist = dirigent._frist(s)
    if frist is not None and jetzt < frist:
        return True
    beschaeftigt = (s.get("hintergrund") or s.get("wartet")
                    or s.get("agent_status") == "working")
    seit = jetzt if s.get("seit") is None else float(s["seit"])
    return bool(beschaeftigt) and jetzt - seit <= dirigent.OBERGRENZE_S


def stillstand(auftrag: dict, soll: list, ist: dict, aktionen: list,
               jetzt: float) -> "tuple[list, bool]":
    """([Stoerung `stillstand`] erst nach `STILLSTAND_S` ununterbrochen, sonst [], ok)."""
    try:
        daten = _ablage()
        uhr = daten.setdefault("stillstand", {})
        key = auftrag.get("schluessel")
        if not _steht(soll, ist, aktionen, jetzt):
            if uhr.pop(key, None) is not None:
                _dd()._schreiben(ABLAGE, daten)
            return [], True
        if key not in uhr:
            uhr[key] = jetzt
            _dd()._schreiben(ABLAGE, daten)
        if jetzt - float(uhr[key]) < STILLSTAND_S:
            return [], True
        return [{"art": "stillstand", "text": STILLSTAND_TEXT}], True
    except Exception as exc:
        _fehler(str(auftrag.get("schluessel")), "stillstand", exc, jetzt)
        return [], False


# --- PO-Faelle ------------------------------------------------------------------

def _befund(key: str) -> str:
    import dirigent_abnahme
    import dirigent_epic
    for quelle in (dirigent_abnahme.ablage, dirigent_epic.ablage):
        e = quelle().get(key) or {}
        if e.get("befund"):
            return str(e["befund"])[:BEFUND_MAX]
    return "keiner"


def _faelle(liste: list) -> dict:
    """PO-Faelle je Repo: {repo: {(art, n): aktion}}."""
    faelle: dict = {}
    for w in liste:
        art, key = w.get("grund"), str(w.get("issue") or "")
        repo, _, n = key.rpartition("#")
        if art not in PO_ARTEN or not repo or not n.isdigit():
            continue
        faelle.setdefault(repo, {})[(art, int(n))] = {"art": art, "issue": int(n),
                                                      "befund": _befund(key)}
    return faelle


def _offen_halten(liste: list, ablage: dict, bekannt: "set | None") -> None:
    """#970: PO-Fall mit Stoerungs-Eintrag, der im Lauf fehlt (Abnahme-/Epic-Schritt
    gescheitert), bleibt bestehen, solange seine Abnahme-Ablage noch `po` sagt und das
    Issue nicht geschlossen ist und (F004) zu einem Auftrag gehoert: `bekannt` = alle Teile
    der Auftraege des Laufs; None = nicht sicher bestimmbar (Ausfall), dann behalten."""
    import dirigent_abnahme
    import dirigent_epic
    quellen = {"abnahme_po": dirigent_abnahme.ablage, "epic_po": dirigent_epic.ablage}
    gemeldet = {(w.get("grund"), str(w.get("issue"))) for w in liste}
    for k in ablage:
        teile = k.split("|", 2)
        if len(teile) != 3 or not teile[0].startswith("po:") or teile[1] not in quellen:
            continue
        key = f"{teile[0][3:]}#{teile[2]}"
        if bekannt is not None and key not in bekannt:
            continue
        if (teile[1], key) not in gemeldet and not _zu(teile[0][3:], teile[2]) and \
                (quellen[teile[1]]().get(key) or {}).get("status") == "po":
            liste.append({"issue": key, "rechner": None, "grund": teile[1]})


def _zu(repo: str, n: str) -> bool:
    """Issue geschlossen (beendet den Fall); scheitert die Abfrage, gilt es als offen."""
    try:
        return _dd().issue_status(repo, int(n)).get("status") == "closed"
    except Exception:
        return False


def _nur_wartende(liste: list, ablage: dict) -> None:
    """#970: PO-Fall bleibt in `liste` nur mit offener Frage (`frage`) oder Schlussfrage
    an den PO (`erschoepft`)."""
    def wartet(w: dict) -> bool:
        repo, _, n = str(w.get("issue") or "").rpartition("#")
        e = ablage.get(f"po:{repo}|{w.get('grund')}|{n}")
        return isinstance(e, dict) and bool(e.get("frage") or e.get("erschoepft"))
    liste[:] = [w for w in liste if w.get("grund") not in PO_ARTEN or wartet(w)]


def po_lauf(liste: list, ausfall: bool, jetzt: float, teile: "dict | None" = None) -> bool:
    """PO-Faelle melden, erledigte austragen und ihre Sitzungen schliessen. Nach einem
    Soll/Ist-Ausfall wird nichts ausgetragen oder geschlossen. False bei Fehlschritt.
    #970: danach traegt `liste` nur noch PO-Faelle, die wirklich auf den PO warten."""
    import dirigent_stoerung as ds
    try:
        bekannt = None if ausfall or teile is None else \
            {t for liste_t in teile.values() for t in liste_t}
        _offen_halten(liste, ds._ablage(), bekannt)
        faelle = _faelle(liste)
        offen = {k.split("|", 1)[0][3:] for k in ds._ablage() if k.startswith("po:")}
        alles_ok = True
        for repo in sorted(set(faelle) | offen):
            auftrag = {"schluessel": f"po:{repo}", "repo": repo}
            aktionen = list(faelle.get(repo, {}).values())
            repos = {a["issue"]: repo for a in aktionen}
            if not ausfall:
                alles_ok = ds.aufraeumen(auftrag, aktionen, jetzt, repos) and alles_ok
            alles_ok = ds.behandeln(auftrag, aktionen, jetzt, repos,
                                    bereinigen=not ausfall) and alles_ok
        _nur_wartende(liste, ds._ablage())
        return alles_ok
    except Exception as exc:
        _fehler("po", "po_fall", exc, jetzt)
        return False


# --- Verwaiste Bereiche -----------------------------------------------------------

def _panes() -> set:
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_stoerung
    offen: set = set()
    for modul in (dirigent_stoerung, dirigent_abnahme, dirigent_epic, dirigent_abschluss):
        offen |= modul.offene_panes()
    zustand = _dd()._lesen("zustand.json", {})  # #943: gestartete Sitzungen mitpruefen
    starts = zustand.get("starts") if isinstance(zustand, dict) else None
    if isinstance(starts, dict):
        offen |= {k for k in starts if isinstance(k, str) and "|" in k}
    return offen


def _pruefen(key: str, alt: dict, neu: dict, jetzt: float) -> bool:
    """Einen Bereich pruefen; beim zweiten Befund in Folge schliessen. False bei Fehler."""
    import herdr_bridge
    dd = _dd()
    rechner, _, pane = key.partition("|")
    machine = None if rechner in ("", "None", dd.eigener_rechner()) else rechner
    befund = herdr_bridge.kein_agent(pane, machine)
    if befund is None:
        dd._log({"schluessel": "verwaist"}, {"art": "verwaist_pruefen", "pane": pane,
                                             "rechner": rechner}, "fehler: Lesen", jetzt)
        return False
    if not befund:
        return True
    if key not in alt:
        neu[key] = jetzt
        return True
    ok, grund = herdr_bridge.close_pane_workspace(pane, machine)
    dd._log({"schluessel": "verwaist"},
            {"art": "verwaist_schliessen", "pane": pane, "rechner": rechner,
             "grund": "kein Claude-Agent in zwei Takten"}, "ok" if ok else f"fehler: {grund}",
            jetzt)
    if not ok:
        neu[key] = alt[key]  # naechster Lauf versucht es erneut
    return bool(ok)


def verwaiste(jetzt: float) -> bool:
    """Vom Dienst geoeffnete Bereiche ohne Claude-Agent im naechsten Takt schliessen."""
    try:
        daten = _ablage()
        alt = daten.get("verwaist") if isinstance(daten.get("verwaist"), dict) else {}
        neu: dict = {}
        alles_ok = True
        for key in sorted(_panes()):
            alles_ok = _pruefen(key, alt, neu, jetzt) and alles_ok
        if neu != alt:
            daten["verwaist"] = neu
            _dd()._schreiben(ABLAGE, daten)
        return alles_ok
    except Exception as exc:
        _fehler("verwaist", "verwaist_pruefen", exc, jetzt)
        return False
