#!/usr/bin/env python3
"""Dirigentenmodus (#881): Soll (Epic-Kinder) gegen Ist (Sitzungen) abgleichen.

`plan()` ist rein (kein I/O) und liefert Aktionen; die CLI sammelt Soll/Ist und gibt
sie zeilenweise als JSON aus. `plan`/`warten`/`ausfall`/`gestartet` dienen der
Claude-Sitzung (Befehl `/dirigent`); `run` fuehrt als Dienst ohne Modell selbst aus (#895).

    dirigent.py plan                      # Aktionen der aktuellen Runde
    dirigent.py warten                    # blockiert bis sich der Plan aendert (max. 20 min)
    dirigent.py gestartet <N> <Rechner>   # Start vermerken (gilt 5 min als belegt)
    dirigent.py ausfall                   # Rechner-Ausfall (#882): `senden` nach 2 Runden, einmal
    dirigent.py run                       # Dienst (#895): je Auftrag eine Runde ausfuehren
    dirigent.py auftrag add <repo> #<Epic>          # Epic-Auftrag
    dirigent.py auftrag add <repo> #<N> [<repo>]#<M> ...  # geordnete Kette
    dirigent.py auftrag list | remove <Vorhaben>
    dirigent.py auftrag anhalten | weiter <Vorhaben>   # #1098: keine neuen Starts / wieder frei
    dirigent.py auftrag reihenfolge <Vorhaben> ...     # #1098: die genannten zuerst
    (<Vorhaben>: Schluessel oder <repo>#<N>, Epic oder die einzige Kette mit diesem Glied)
    dirigent.py abnahme neu <repo>#<N>    # #915/#916: neuer Anlauf nach PO-Entscheidung (Issue oder Epic)
    dirigent.py abschluss <repo>#<Epic>   # #919: Abschlussbericht fuer ein fertiges Epic anfordern
    dirigent.py fehlstart frei <repo>#<N> # #981: Sperre nach zwei Fehlstarts aufheben
    dirigent.py lage [--json]             # #1095: Lagebild des Dienstes zeigen (nur die Datei)
    dirigent.py probe <Repo> '#<Epic>'    # #1062: Probelauf, zeigt den naechsten Lauf, aendert nichts
"""

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_rechner  # noqa: E402

FRISCH_S = 5 * 60
ANSTOSS_S = 5 * 60  # #913: steht so lange, dann einmal anstossen; danach so lange bis Haenger
STEHEND_STATUS = ("idle", "done")
OHNE_KENNUNG_TEXT = (  # #1061: Wortlaut laut Spec
    "Sitzung ohne Kennung auf {rechner}: Sie gehört offenbar zu Aufgabe #{n}, ist dafür aber "
    "nicht angemeldet. Der Dirigent startet die Aufgabe deshalb nicht noch einmal. Stimmt "
    "das, ergänze am Ende des Bereichsnamens „· #{n}“. Stimmt es nicht, schließe die Sitzung.")
ERKENNBAR_STATUS = ("working", "blocked", "done")  # #969: frischer Start ist angelaufen
SCHWELLE_MIN = {"phase2_analyse": 20, "phase3_spec": 20, "phase5_tdd_red": 20,
                "phase6_implement": 30, "phase6b_adversary": 25, "phase7_validate": 25}
SCHWELLE_STANDARD_MIN = 10
OBERGRENZE_S = 180 * 60  # #967: arbeitend oder mit Hintergrundlauf erst dann Haenger
ENTPRELLEN_S = 60
ZEITLIMIT_S = 20 * 60
LIMIT_STILL = ("anstossen", "wecken", "melden_haenger", "melden_steht")  # #1012
_VORGAENGER_RE = re.compile(r"(?:wartet auf|blocked by)\s+((?:[\w.-]+/)?[\w.-]+)?#(\d+)",
                            re.IGNORECASE)
PHASE8 = "phase8_complete"
_PHASE_WORTE = (("adversary", "phase6b_adversary"), ("gegenpr", "phase6b_adversary"),
                ("analyse", "phase2_analyse"), ("spec", "phase3_spec"),
                ("tdd", "phase5_tdd_red"), ("implement", "phase6_implement"),
                ("valid", "phase7_validate"))
_PHASE_NUMMERN = {"2": "phase2_analyse", "3": "phase3_spec", "5": "phase5_tdd_red",
                  "6": "phase6_implement", "7": "phase7_validate"}


def phase_schluessel(text) -> "str | None":
    """herdr-Anzeige (`"6/8 IMPLEMENT"`, `"6/8 ADVERSARY"`, Schluessel) -> Schwellenschluessel."""
    roh = str(text or "").strip()
    if roh == PHASE8 or re.fullmatch(r"8/8|8(?:/8)?\s+abgeschlossen", roh.lower()):
        return PHASE8  # #891: Sitzung fertig; "8/8 SHIP" liefert noch aus
    if roh in SCHWELLE_MIN:
        return roh
    klein = roh.lower()
    for wort, schluessel in _PHASE_WORTE:
        if wort in klein:
            return schluessel
    m = re.match(r"(\d+)/\d+", roh)
    return _PHASE_NUMMERN.get(m.group(1)) if m else None


def __getattr__(name: str):
    """#1049: `PLAETZE` = Plaetze laut Rechnerdatei (keine festen Werte mehr)."""
    if name == "PLAETZE":
        return dirigent_rechner.plaetze(dirigent_rechner.laden())
    raise AttributeError(name)


def ortsregel(repo: str, plaetze: dict, cfg: dict) -> dict:
    """#1049: `ohne_repos` der Rechnerdatei; im Uebergang (#1050) die alte Tabelle."""
    out = {r: (0 if repo in ((cfg.get(r) or {}).get("ohne_repos") or ()) else n)
           for r, n in plaetze.items()}
    return ortsplaetze(repo, out, _tabelle_text()) if dirigent_rechner.uebergang() else out


# Übergang #1050 Anfang: Spalten der alten Tabelle aus sitzung-starten.sh (#888)
PROJEKTE_PFADE = ("~/henemm-infra/scripts/sitzung-starten.sh",
                  "~/Developer/henemm-infra/scripts/sitzung-starten.sh")
_PROJEKT_RE = re.compile(r'^\s*"([^"|]*)\|([^"|]*)\|([^"|]*)\|([^"|]*)"\s*$')


def _tabelle_text() -> "str | None":
    """Text von sitzung-starten.sh (PROJEKTE, #888); erste lesbare Datei, sonst None."""
    for pfad in PROJEKTE_PFADE:
        try:
            return Path(pfad).expanduser().read_text()
        except (OSError, UnicodeDecodeError):
            continue
    return None


def _erlaubt(imac: str, server: str, alle: set) -> set:
    """Erlaubte Rechner eines Tabelleneintrags."""
    if imac and server:
        return set(alle)
    return {"Server"} if server else {"iMac"}


def ortsplaetze(repo: str, plaetze: dict, tabelle_text) -> dict:
    """Plaetze auf die Rechner begrenzen, auf denen `repo` laufen darf (rein, #888).

    Zeilen `"schluessel|Name|iMac-Ordner|Server-Ordner"`; Repo = Ordner-Basisname.
    Mehrere Eintraege: Schnittmenge; Eintraege mit iMac-Ordner gehen reinen
    Server-Eintraegen vor (Meditationstimer -> nur iMac). Unbekannt/keine Tabelle -> unveraendert.
    """
    treffer = []
    for zeile in str(tabelle_text or "").splitlines():
        m = _PROJEKT_RE.match(zeile)
        if not m:
            continue
        imac, server = m.group(3).strip(), m.group(4).strip()
        if repo in {Path(o.rstrip("/")).name for o in (imac, server) if o}:
            treffer.append((imac, server))
    if not treffer:
        return dict(plaetze)
    treffer = [t for t in treffer if t[0]] or treffer
    erlaubt = set(plaetze)
    for imac, server in treffer:
        erlaubt &= _erlaubt(imac, server, set(plaetze))
    return {r: (n if r in erlaubt else 0) for r, n in plaetze.items()}
# Übergang #1050 Ende


def stehend(s: dict) -> bool:
    """#913: Agent idle/done und `next` ist ein Befehl (`/...`)."""
    return (s.get("agent_status") in STEHEND_STATUS
            and str(s.get("next") or "").startswith("/"))


def wartet_auf_po(roh: dict) -> bool:
    """#990: `blocked`, oder ruhend mit `state=du` und `next` ohne `/`-Befehl (#913)."""
    if roh.get("status") == "blocked":
        return True
    return (roh.get("status") in STEHEND_STATUS and roh.get("state") == "du"
            and not str(roh.get("next") or "").startswith("/"))


def anstoss_key(s: dict) -> str:
    return f"{s.get('rechner')}|{s.get('pane')}"


def _nachweis(s: dict) -> dict:
    """#967: Zusatzfelder fuer `melden_haenger` (Status wie gelesen, Hintergrundlauf ja/nein)."""
    return {"agent_status": s.get("agent_status"), "hintergrund": bool(s.get("hintergrund"))}


def _anstoss_aktion(s: dict, basis: dict, angestossen: dict, jetzt: float) -> "dict | None":
    """#913: `anstossen` (einmal je `next`) bzw. `melden_haenger`, wenn es nicht half.
    #967: nicht, solange ein Hintergrundlauf laeuft."""
    if not stehend(s) or s.get("wartet") or not s.get("pane") or s.get("hintergrund"):
        return None
    eintrag = angestossen.get(anstoss_key(s))
    if isinstance(eintrag, dict) and eintrag.get("next") == s.get("next"):
        seit_anstoss = jetzt - float(eintrag.get("ts") or 0)
        if seit_anstoss >= ANSTOSS_S:
            return dict(basis, art="melden_haenger", minuten=int(seit_anstoss // 60),
                        befehl=s.get("next"), **_nachweis(s))
        return None
    if s.get("steht_seit") is not None and jetzt - float(s["steht_seit"]) >= ANSTOSS_S:
        return dict(basis, art="anstossen", befehl=s.get("next"))
    return None


def _frist(s: dict) -> "float | None":
    """#902: `wartet_bis` als Zeitstempel; None ohne gueltige Frist mit Zeitzone."""
    from datetime import datetime
    try:
        bis = datetime.fromisoformat(s.get("wartet_bis"))
    except (TypeError, ValueError):
        return None
    return bis.timestamp() if bis.tzinfo is not None else None


def _frist_aktion(s: dict, basis: dict, geweckt: dict, jetzt: float,
                  frist: float) -> "dict | None":
    """#902: vor der Frist `melden_geplant`; danach einmal `wecken`, 5 min spaeter Haenger."""
    if jetzt < frist:
        return dict(basis, art="melden_geplant", bis=s.get("wartet_bis"))
    eintrag = geweckt.get(anstoss_key(s))
    if isinstance(eintrag, dict) and eintrag.get("bis") == s.get("wartet_bis"):
        seit_wecken = jetzt - float(eintrag.get("ts") or 0)
        if seit_wecken >= (OBERGRENZE_S if s.get("hintergrund") else ANSTOSS_S):  # #967
            return dict(basis, art="melden_haenger", minuten=int(seit_wecken // 60),
                        **_nachweis(s))
        return None
    return dict(basis, art="wecken", bis=s.get("wartet_bis"))


def _sitzung_aktion(s: dict, geschlossen: set, jetzt: float,
                    angestossen: "dict | None" = None,
                    geweckt: "dict | None" = None) -> "dict | None":
    """schliessen / melden_wartet / melden_geplant / wecken / anstossen / melden_steht /
    melden_haenger fuer eine Sitzung."""
    basis = {"issue": s.get("issue"), "rechner": s.get("rechner")}
    if s.get("pane"):
        basis["pane"] = s["pane"]
    if s.get("issue") in geschlossen:
        return dict(basis, art="schliessen")
    if s.get("phase") == PHASE8:  # #891: fertig, wartet nur aufs Schliessen
        return None
    if s.get("zustand") == "wartet_auf_dich":
        return dict(basis, art="melden_wartet")
    frist = _frist(s)
    if frist is not None and (jetzt < frist or (
            s.get("agent_status") in STEHEND_STATUS and s.get("pane"))):
        return _frist_aktion(s, basis, geweckt or {}, jetzt, frist)
    aktion = _anstoss_aktion(s, basis, angestossen or {}, jetzt)
    if aktion is not None:
        return aktion
    schwelle = SCHWELLE_MIN.get(s.get("phase"), SCHWELLE_STANDARD_MIN) * 60
    dauer = jetzt - max(float(jetzt if s.get("seit") is None else s["seit"]), frist or 0)
    beschaeftigt = s.get("agent_status") == "working" or s.get("hintergrund")  # #967
    if dauer > (OBERGRENZE_S if beschaeftigt else 2 * schwelle):
        return dict(basis, art="melden_haenger", minuten=int(dauer // 60), **_nachweis(s))
    if dauer > schwelle:
        return dict(basis, art="melden_steht", minuten=int(dauer // 60))
    return None


def _erledigt(s: dict) -> bool:
    """#915: geschlossen zaehlt nur ohne Abnahme-Angabe (Altweg) oder abgenommen als fertig."""
    return s.get("status") == "closed" and s.get("abnahme") in (None, "erreicht")


def _bereit(soll: list, belegt: set) -> list:
    """Bereite Issue-Nummern in Plan-Reihenfolge; #915: Abnahme-Status `po` startet nicht.
    #982: Teile aus fremden Repos (`fremd`) starten nie und erledigen keinen Vorgaenger."""
    erledigt = {s["n"] for s in soll if _erledigt(s) and not s.get("fremd")}
    out = []
    for s in soll:
        if (s.get("status") != "open" or s.get("fremd") or s["n"] in belegt or s.get("pr_offen")
                or s.get("abnahme") == "po" or s.get("vorgaenger_extern_offen")
                or "status:deferred" in (s.get("labels") or [])):
            continue
        if all(v in erledigt for v in s.get("vorgaenger") or []):
            out.append(s["n"])
    return out


def _erkennbar(ist: dict, n, g: dict) -> bool:
    """#969: frischer Start schon als arbeitend, wartend oder fertig erkennbar?"""
    for s in list(ist.get("sitzungen") or []) + list(ist.get("erkannt") or []):
        if (s.get("rechner") == g.get("rechner") and s.get("issue") == n
                and (not g.get("repo") or not s.get("repo") or s["repo"] == g["repo"])
                and (s.get("agent_status") in ERKENNBAR_STATUS or s.get("wartet")
                     or s.get("phase") == PHASE8)):
            return True
    return False


def _freie_rechner(ist: dict, plaetze: dict, frisch: dict) -> list:
    """Rechner mit freien Plaetzen in Ortswahl-Reihenfolge (#1049: die der Rechnerdatei,
    also von `plaetze`); #963: ohne gesperrte.
    #969: belegt = arbeitende Sitzungen aller Projekte (`ist["arbeitend"]`) plus frische
    Starts (eigene `frisch`, fremde `ist["gestartet_fremd"]`), die noch nicht erkennbar sind."""
    erreichbar = ist.get("erreichbar") or {}
    gesperrt = set(ist.get("gesperrt") or ())
    belegung = belegt_je_rechner(ist, frisch)
    return [r for r in plaetze if erreichbar.get(r, True) and r not in gesperrt
            and plaetze.get(r, 0) - belegung.get(r, 0) > 0]


def belegt_je_rechner(ist: dict, frisch: dict) -> dict:
    """#969: Rechner -> belegte Plaetze (arbeitende Sitzungen aller Projekte plus frische,
    noch nicht erkennbare Starts); #1062: auch fuer die Platzanzeige des Probelaufs."""
    belegung: dict = {}
    starts = list(frisch.items()) + [(int(g.get("n") or 0), g)
                                     for g in ist.get("gestartet_fremd") or []]
    for g in list(ist.get("arbeitend") or []) + [g for n, g in starts
                                                  if not _erkennbar(ist, n, g)]:
        belegung[g.get("rechner")] = belegung.get(g.get("rechner"), 0) + 1
    return belegung


def _eigene_meldung(aktion: dict, s: dict, eigene) -> bool:
    """#968: `melden_*` nur fuer eigene Sitzungen (`eigene`: Paare aus Repo und Issue);
    ohne `eigene` wie bisher; Sitzung ohne Repo-Angabe: Abgleich nur ueber die Nummer."""
    if eigene is None or not str(aktion.get("art")).startswith("melden_"):
        return True
    try:
        n = int(s.get("issue"))
    except (TypeError, ValueError):
        return False
    if s.get("repo") is None:
        return any(e[1] == n for e in eigene)
    return (s.get("repo"), n) in eigene


def _limit_aktion(s: dict, aktion, limit: dict, gesperrt: set):
    """#1012: pausierte Sitzung -> `melden_pausiert` (nach dem Fortsetzen: Ruhe); auf einem
    gesperrten Rechner keine Anstoesse, kein Wecken, keine Haenger-/Steht-Meldungen."""
    e = limit.get(anstoss_key(s))
    if aktion is not None and aktion.get("art") == "schliessen":
        return aktion
    if isinstance(e, dict) and not e.get("fort"):
        return {"issue": s.get("issue"), "rechner": s.get("rechner"), "pane": s.get("pane"),
                "art": "melden_pausiert", "bis": e.get("bis")}
    still = isinstance(e, dict) or s.get("rechner") in gesperrt
    return None if still and aktion is not None and aktion.get("art") in LIMIT_STILL else aktion


def _ohne_token_still(b: dict, aktion: dict, sitzungen: list) -> bool:
    """#1075: `melden_steht`/`melden_haenger` einer Sitzung ohne Token unterdruecken:
    arbeitend ohne Phasenwechsel nur bis zur Obergrenze (AC-2, nur `steht`); Workflow
    ausgeliefert (`fertig`, F002); dieselbe Aufgabe (Repo und Nummer) hat eine Sitzung mit
    Token (F001, Rest-Pane). `melden_wartet` bleibt immer."""
    art = aktion.get("art")
    if art not in ("melden_steht", "melden_haenger"):
        return False
    if art == "melden_steht" and (b.get("agent_status") == "working" or b.get("hintergrund")):
        return True
    if b.get("fertig"):
        return True
    return any(s.get("issue") == b.get("issue")
               and (s.get("repo") is None or b.get("repo") is None or s["repo"] == b["repo"])
               for s in sitzungen)


def _ohne_token_aktion(b: dict, geschlossen: set, jetzt: float, limit: dict,
                       gesperrt: set, sitzungen: list) -> "dict | None":
    """#1075: Sitzung ohne Token mit bekannter Aufgabe: ausschliesslich `melden_*`.
    Ohne Pane gerechnet, damit Anstoss- und Weckpfad entfallen und die Schwellen greifen;
    `schliessen` (geschlossene Aufgabe) faellt weg, das Schliessen bleibt bei #1071.
    Stille Faelle: `_ohne_token_still`."""
    if not b.get("ohne_token") or b.get("issue") is None:
        return None
    aktion = _sitzung_aktion(dict(b, pane=None), geschlossen, jetzt)
    if aktion is not None and _ohne_token_still(b, aktion, sitzungen):
        aktion = None
    if aktion is not None and b.get("pane"):
        aktion["pane"] = b["pane"]
    if limit:
        aktion = _limit_aktion(b, aktion, limit, gesperrt)
    return aktion if aktion and str(aktion.get("art")).startswith("melden_") else None


def plan(soll: list, ist: dict, plaetze: dict, jetzt: float, frei: "dict | None" = None) -> list:
    """Aktionen einer Runde; rein, deterministisch, Eingaben bleiben unveraendert.

    `plaetze` sind die laut Ortsregel begrenzten Plaetze, `frei` die ungekuerzten
    (fuer Issues mit Label `ort:<rechner>`, #888, #1049); Fallback `ist["frei"]`, sonst
    `plaetze`. Label-Issues starten nur auf ihrem Rechner, sonst warten sie. #963: Rechner in
    `ist["gesperrt"]` (Auslastung) bekommen keinen neuen Start. #968: mit `ist["eigene"]`
    melden nur eigene Sitzungen. #1012: `ist["limit"]` (wie `zustand.json`) pausiert
    Sitzungen und sperrt ihren Rechner bis zur Ruecksetzzeit.
    """
    import dirigent_limit
    limit = ist.get("limit") or {}
    limit_gesperrt = dirigent_limit.gesperrt(limit, jetzt)
    if limit_gesperrt:
        ist = dict(ist, gesperrt=set(ist.get("gesperrt") or ()) | limit_gesperrt)
    aktionen = [{"art": "melden_rechner", "rechner": r}
                for r, ok in (ist.get("erreichbar") or {}).items() if not ok]
    geschlossen = {s["n"] for s in soll if s.get("status") == "closed" and not s.get("fremd")}
    for s in ist.get("sitzungen") or []:
        aktion = _sitzung_aktion(s, geschlossen, jetzt, ist.get("angestossen") or {},
                                 ist.get("geweckt") or {})
        if limit:
            aktion = _limit_aktion(s, aktion, limit, limit_gesperrt)
        if aktion is not None and _eigene_meldung(aktion, s, ist.get("eigene")):
            aktionen.append(aktion)
    for b in ist.get("besetzt") or []:  # #1075: ohne Token mit bekannter Aufgabe
        aktion = _ohne_token_aktion(b, geschlossen, jetzt, limit, limit_gesperrt,
                                    ist.get("sitzungen") or [])
        if aktion is not None and _eigene_meldung(aktion, b, ist.get("eigene")):
            aktionen.append(aktion)
    aktionen += [a for a in _ohne_kennung(soll, ist, plaetze, jetzt, frei)
                 if _eigene_meldung(a, a, ist.get("eigene"))]
    ist, frisch, kandidaten = _kandidaten(soll, ist, plaetze, jetzt, frei)
    verwendet: set = set()
    for n, quelle in kandidaten:
        rechner = next((r for r in _freie_rechner(ist, quelle, frisch)
                        if r not in verwendet), None)
        if rechner is not None:
            verwendet.add(rechner)
            aktionen.append({"art": "starten", "issue": n, "rechner": rechner})
    return aktionen


def _ohne_kennung(soll: list, ist: dict, plaetze: dict, jetzt: float, frei) -> list:
    """#1061: `melden_ohne_kennung` je Sitzung ohne Token (mit Fenster, nicht angemeldet),
    deren Aufgabe ohne diese Sitzungen bereit waere (`_kandidaten`: offen, startbar, nicht
    frisch gestartet, nicht registriert, keine Sitzung mit Token, kein Fehlstart); einmal
    je Fenster und Aufgabe (Merker `ist["ohne_kennung"]`, `rechner|pane`)."""
    besetzt = ist.get("besetzt") or []
    ohne = [b for b in besetzt if b.get("ohne_token") and b.get("pane")
            and b.get("issue") is not None and not b.get("angemeldet")]
    if not ohne:
        return []
    rest = dict(ist, besetzt=[b for b in besetzt if not b.get("ohne_token")])
    bereit = {n for n, _q in _kandidaten(soll, rest, plaetze, jetzt, frei)[2]}
    merker = ist.get("ohne_kennung") or {}
    out = []
    for b in ohne:
        n, rechner = b["issue"], b.get("rechner")
        alt = merker.get(f"{rechner}|{b['pane']}")
        if n in bereit and not (isinstance(alt, dict) and alt.get("issue") == n):
            out.append({"art": "melden_ohne_kennung", "issue": n, "rechner": rechner,
                        "pane": b["pane"], "text": OHNE_KENNUNG_TEXT.format(
                            rechner=rechner, n=n)})
    return out


def _frisch(eintraege, jetzt: float) -> list:
    return [(n, g) for n, g in eintraege
            if isinstance(g, dict) and jetzt - float(g.get("ts") or 0) < FRISCH_S]


def _kandidaten(soll: list, ist: dict, plaetze: dict, jetzt: float, frei) -> tuple:
    """(ist mit frischen fremden Starts, eigene frische Starts, [(Issue, Platzquelle)] der
    bereiten Issues); #969: `gestartet_fremd` mit demselben 5-Min-Filter (F006)."""
    frei = frei or ist.get("frei") or plaetze
    frisch = {int(n): g for n, g in _frisch((ist.get("gestartet") or {}).items(), jetzt)
              if str(n).isdigit()}
    fremd = [g for _n, g in _frisch([(0, g) for g in ist.get("gestartet_fremd") or []], jetzt)]
    ist = dict(ist, gestartet_fremd=fremd)
    import dirigent_lagebild  # #1095: Starts nur aus `als_naechstes` der einen Zuordnung
    bereit = [z["n"] for z in dirigent_lagebild.zeilen(soll, ist, frisch)
              if z["zustand"] == "als_naechstes"]
    labels = {s["n"]: s.get("labels") or [] for s in soll if not s.get("fremd")}
    return ist, frisch, [(n, _ortsquelle(labels.get(n, []), frei, plaetze)) for n in bereit]


def _ortsquelle(labels: list, frei: dict, plaetze: dict) -> dict:
    """#888/#1049: Issue mit Label `ort:<rechner>` startet nur dort (ungekuerzte Plaetze)."""
    orte = {str(x) for x in labels if str(x).startswith("ort:")}
    if not orte:
        return plaetze
    return {r: n for r, n in frei.items() if dirigent_rechner.ort_label(r) in orte}


def ohne_platz(soll: list, ist: dict, plaetze: dict, jetzt: float,
               frei: "dict | None" = None) -> bool:
    """#969 (F002): Aufgaben bereit, aber kein Rechner hat einen freien Platz. F007: nur wenn
    eine bereite Aufgabe auf einem erreichbaren Rechner Plaetze hat (belegt oder gesperrt)."""
    ist, frisch, kandidaten = _kandidaten(soll, ist, plaetze, jetzt, frei)
    erreichbar = ist.get("erreichbar") or {}
    kapazitaet = any(n > 0 and erreichbar.get(r, True)
                     for _k, q in kandidaten for r, n in q.items())
    return kapazitaet and not any(_freie_rechner(ist, q, frisch) for _k, q in kandidaten)


def warten(quelle, uhr, schlaf, poll: float = 10) -> dict:
    """Blockiert, bis `quelle()` 60 s stabil anders ist als zu Beginn, hoechstens 20 min.

    Wirft `quelle` (gh-/Netzausfall), gilt die Abfrage als unveraendert."""
    start = uhr()

    def abfrage(vorgabe):
        try:
            return quelle()
        except Exception:
            return vorgabe
    basis, kandidat, seit = abfrage(None), None, None
    while uhr() - start < ZEITLIMIT_S:
        schlaf(poll)
        jetzt, aktuell = uhr(), abfrage(basis)
        if aktuell == basis:
            kandidat = None
        elif aktuell != kandidat:
            kandidat, seit = aktuell, jetzt
        elif jetzt - seit >= ENTPRELLEN_S:
            return {"ereignis": "aenderung", "t": jetzt}
    return {"ereignis": "zeitlimit", "t": uhr()}


# --- I/O-Huelle ------------------------------------------------------------

def _soll(root, epic: int) -> list:
    import shutil
    import next_suggestion as ns
    gh = shutil.which("gh")
    deadline = time.monotonic() + 30
    subs = ns._fetch_session(gh, root, deadline, {"epic": epic, "busy": []})["sub_issues"]
    prs = ns._open_pr_numbers(ns._gh_json(gh, "pulls?state=open&per_page=100", root, deadline))
    out, refs, fremde = [], {}, []
    for i in subs:
        n = ns._num(i.get("number")) if isinstance(i, dict) else None
        fremd = ns.fremd_repo(i)  # #982: vor dem Epic-Vergleich (gleiche Nummer moeglich)
        if n is None or (n == epic and not fremd):
            continue
        status = "closed" if i.get("state") == "closed" else "open"
        if fremd:  # #982: Teil aus anderem Repo zaehlt mit, startet nie
            fremde.append({"n": n, "status": status, "repo": fremd.split("/")[-1],
                           "fremd": True, "labels": sorted(ns._labels(i)), "vorgaenger": []})
            continue
        refs[n] = [(r, int(v)) for r, v in _VORGAENGER_RE.findall(i.get("body") or "")]
        out.append({"n": n, "status": status, "titel": str(i.get("title") or ""),  # #1095
                    "labels": sorted(ns._labels(i)), "pr_offen": n in prs,
                    "grund": i.get("state_reason"), "vorgaenger": []})
    nummern = {s["n"] for s in out}
    eigen = ("", Path(str(root)).name)
    for s in out:  # #938: Vorgaenger ausserhalb des Epics per gh (offen -> wartet)
        im_epic = [(r in eigen and v in nummern) for r, v in refs[s["n"]]]
        s["vorgaenger"] = [v for (r, v), ja in zip(refs[s["n"]], im_epic) if ja]
        extern = [rv for rv, ja in zip(refs[s["n"]], im_epic) if not ja]
        offen = [f"{r.split('/')[-1] or eigen[1]}#{v}" for r, v in extern  # #1095: welche
                 if s["status"] == "open" and _extern_offen(gh, root, r, v, deadline)]
        if offen:
            s["vorgaenger_extern_offen"], s["vorgaenger_extern"] = True, offen
    return out + fremde


def _extern_offen(gh, root, ref: str, n: int, deadline: float) -> bool:
    """#938: Vorgaenger ausserhalb des Epics noch offen? gh-Fehler blockieren nicht."""
    import subprocess
    if "/" in ref:
        pfad = f"repos/{ref}/issues/{n}"
    else:
        pfad = f"repos/{{owner}}/{ref or '{repo}'}/issues/{n}"
    try:
        res = subprocess.run([gh, "api", pfad], capture_output=True, text=True, cwd=str(root),
                             timeout=max(1.0, deadline - time.monotonic()),
                             stdin=subprocess.DEVNULL)
        return res.returncode == 0 and json.loads(res.stdout).get("state") == "open"
    except Exception:
        return False


def _seit(root, sitzungen: list, jetzt: float, nur_lesen: bool = False) -> None:
    """`seit` je Sitzung aus dem letzten Lauf: unveraendert seit Zustand+Phase gleich.

    #913: `steht_seit` analog mit Merkmal Status+`next`, nur fuer stehende Sitzungen (sonst None).
    #902: aendert sich der Wartevermerk (`wartet`, `wartet_bis`), beginnen beide Uhren neu;
    Alt-Eintraege ohne Vermerk (Index 5) setzen sie nicht zurueck.
    #967: Wechsel arbeitend <-> ruhend (idle = done) <-> Hintergrundlauf (Index 7) startet
    beide Uhren neu;
    waehrend eines Hintergrundlaufs ist `steht_seit` None (laeuft erst nach dessen Ende).
    #972: Schluessel je Sitzung (`anstoss_key`, ohne Pane `str(issue)`), Issue an Index 6;
    fehlt der Schluessel, gilt der Alt-Schluessel `str(issue)`.
    #1062: `nur_lesen` rechnet die Uhren, schreibt die Datei aber nicht (Probelauf)."""
    pfad = Path(root) / ".claude" / "auftrag" / "dirigent-seit.state"
    try:
        alt = json.loads(pfad.read_text(encoding="utf-8"))
    except Exception:
        alt = {}
    neu = {}
    for s in sitzungen:
        issue, merkmal = str(s["issue"]), [s["zustand"], s["phase"]]
        key = anstoss_key(s) if s.get("pane") else issue
        frueher = alt.get(key) if key in alt else alt.get(issue)
        vermerk = f"{s.get('wartet') or ''}|{s.get('wartet_bis') or ''}"
        klasse = ("hintergrund" if s.get("hintergrund") else "ruht"
                  if s.get("agent_status") in STEHEND_STATUS else s.get("agent_status"))
        if frueher and len(frueher) > 5 and frueher[5] != vermerk:
            frueher = None  # #902: Wartevermerk geaendert -> Uhr neu
        if frueher and len(frueher) > 6 and frueher[6] != issue:
            frueher = None  # #972: Pane traegt jetzt ein anderes Issue -> Uhr neu
        if frueher and len(frueher) > 7 and frueher[7] != klasse:
            frueher = None  # #967: arbeitend <-> ruhend -> Uhr neu
        s["seit"] = frueher[2] if frueher and frueher[:2] == merkmal else jetzt
        steh = (f"{s.get('agent_status')}|{s.get('next')}"
                if stehend(s) and not s.get("hintergrund") else None)
        if steh is None:
            s["steht_seit"] = None
        else:
            s["steht_seit"] = (frueher[4] if frueher and len(frueher) > 4
                               and frueher[3] == steh and frueher[4] is not None else jetzt)
        neu[key] = merkmal + [s["seit"], steh, s["steht_seit"], vermerk, issue, klasse]
    if nur_lesen:
        return
    try:
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(json.dumps(neu), encoding="utf-8")
    except OSError:
        pass


def _ist(root, d: dict, soll: list, jetzt: float, nur_lesen: bool = False) -> dict:
    """#963: `d["rechner"]` = weitere bekannte Rechner, deren Sitzungen mitzaehlen.
    #1062: `nur_lesen` (Probelauf) schreibt `dirigent-seit.state` nicht und blendet die
    eigene Pane nicht aus."""
    import lage_uebersicht as lu
    zusatz = {"zusatz": list(d["rechner"])} if d.get("rechner") else {}
    alle: list = []
    roh, unerreichbar = lu.collect_sessions(d["repo"].split("/")[-1] or Path(root).name,
                                            alle=alle, **zusatz)
    sitzungen: list = []
    # #1062 F002: der Probelauf sieht die Lage wie der Cron-Dienst (ohne HERDR_PANE_ID)
    eigen = None if nur_lesen else os.environ.get("HERDR_PANE_ID")
    arbeitend, erkannt, ruhend = _belegung(alle, eigen, lu)
    roh, alle = ([s for s in liste if not (eigen and s.get("pane") == eigen  # #891: Dirigent
                                           and s.get("machine") == lu.LOCAL_MACHINE)]
                 for liste in (roh, alle))
    for s in roh:
        n = lu._issue_of(s)
        if n is not None:
            sitzungen.append({"issue": n, **_lesedaten(s, lu)})
    besetzt = _besetzt(roh, alle, d["repo"].split("/")[-1] or Path(root).name, root, lu)
    _seit(root, sitzungen + [b for b in besetzt if b.get("ohne_token")], jetzt,
          **({"nur_lesen": True} if nur_lesen else {}))
    offen = [s["n"] for s in soll if s["status"] == "open" and not s.get("fremd")]
    claims = sorted(lu._github_info(offen, str(root))[1]) if offen else []
    gestartet = {int(n): dict(g, repo=g.get("repo") or _repo_name(root, d))
                 for n, g in (d.get("gestartet_um") or {}).items()
                 if str(n).isdigit() and isinstance(g, dict)}
    erreichbar = {r: r not in unerreichbar for r in list(d["plaetze"]) + list(unerreichbar)}
    return {"sitzungen": sitzungen, "claims": claims, "gestartet": gestartet,
            "erreichbar": erreichbar, "besetzt": besetzt, "arbeitend": arbeitend,
            "erkannt": erkannt, "ruhend": ruhend}


def _lesedaten(s: dict, lu) -> dict:
    """#1075: Lesedaten einer Sitzung, mit und ohne Token gleich."""
    return {"rechner": s.get("machine"), "phase": phase_schluessel(s.get("phase")),
            "pane": s.get("pane"), "agent_status": s.get("status"),
            "next": s.get("next") or "", "wartet": s.get("wartet") or "",
            "wartet_bis": s.get("wartet_bis") or "",  # #902
            "hintergrund": s.get("status") in STEHEND_STATUS  # #967
            and lu.hintergrund_laeuft(s.get("pane"), s.get("machine")),
            "zustand": "wartet_auf_dich" if wartet_auf_po(s) else "arbeitet"}


def _besetzt(roh: list, alle: list, repo: str, root, lu) -> list:
    """#938: Sitzungen ohne Token; #1075: mit bekannter Aufgabe gleiche Lesedaten wie andere
    Sitzungen, `fertig`, wenn der Workflow laut Registrierung ausgeliefert ist (Phase 8)."""
    besetzt = []
    for s, n in _ohne_token(roh, alle, repo, lu):
        if n is None:  # #938: lebt ohne Token (z. B. nach /99-reset) -> nur besetzt
            besetzt.append({"issue": None, "rechner": s.get("machine"), "pane": s.get("pane"),
                            "agent_status": s.get("status")})  # #981: Fehlstart
        else:  # #1075: bekannte Aufgabe -> gleiche Lesedaten und Uhr, nur Meldungen
            besetzt.append({"issue": n, **_lesedaten(s, lu), "ohne_token": True,
                            "angemeldet": bool(s.get("angemeldet"))})  # #1061
    nummern = sorted({b["issue"] for b in besetzt if b.get("ohne_token")})
    fertig = lu.workflow_fertig(nummern, str(root)) if nummern else set()
    for b in besetzt:
        if b.get("ohne_token") and b["issue"] in fertig:
            b["fertig"] = True
    return besetzt


def _ohne_token(roh: list, alle: list, repo: str, lu) -> list:
    """#1075: Sitzungen ohne Token als (Sitzung, Aufgabe oder None): aus `roh` mit
    Ersatz-Nummer (#938), aus `alle` (gleiches Repo, ohne Ersatz-Nummer) die nur ueber den
    Start-Merker aus #1071 (`dirigent_fenster.zuordnung()`, gleiches Repo) bekannten."""
    out = [(s, s.get("issue_ersatz")) for s in roh if lu._issue_of(s) is None]
    da = {(s.get("machine"), s.get("pane")) for s in roh}
    rest = [s for s in alle if s.get("repo") == repo and s.get("pane")
            and lu._issue_of(s) is None and not s.get("issue_ersatz")
            and (s.get("machine"), s.get("pane")) not in da]
    if not rest:
        return out
    import dirigent_fenster
    merker = dirigent_fenster.zuordnung()
    for s in rest:
        e = merker.get(f"{s.get('machine')}|{s.get('pane')}") or {}
        n = e.get("n")
        if e.get("terminal") and s.get("terminal") and e["terminal"] != s["terminal"]:
            continue  # F003: Pane-Kennung neu vergeben, anderes Fenster
        if (str(e.get("repo") or "").split("/")[-1] == repo and isinstance(n, int)
                and not isinstance(n, bool) and n > 0):
            out.append((s, n))
    return out


def _belegung(alle: list, eigen, lu) -> "tuple[list, list, list]":
    """#969: (arbeitende Agenten aller Projekte, Agenten mit Issue fuer `_erkennbar`),
    je {rechner, pane, repo, issue}; ohne die eigene Dirigenten-Pane (#891).
    #1012: dazu ruhende Agenten aller Projekte, auch ohne Issue (Limit-Pruefung)."""
    arbeitend, erkannt, ruhend = [], [], []
    for s in alle:
        if eigen and s.get("pane") == eigen and s.get("machine") == lu.LOCAL_MACHINE:
            continue
        eintrag = {"rechner": s.get("machine"), "pane": s.get("pane"), "repo": s.get("repo"),
                   "issue": lu._issue_of(s) or s.get("issue_ersatz")}
        if s.get("status") == "working":
            arbeitend.append(eintrag)
        if s.get("status") in STEHEND_STATUS:
            ruhend.append(dict(eintrag, agent_status=s.get("status")))
        if eintrag["issue"] is not None:
            erkannt.append(dict(eintrag, agent_status=s.get("status"),
                                wartet=s.get("wartet") or "",
                                phase=phase_schluessel(s.get("phase"))))
    return arbeitend, erkannt, ruhend


def _runde(root) -> list:
    import hook_utils
    grund = dirigent_rechner.fehler()  # F002: kaputte Rechnerdatei -> nichts planen
    if grund:
        return [{"art": "fehler", "text": grund}]
    d =(hook_utils.read_auftrag(root) or {}).get("dirigent")
    if not d:
        return [{"art": "fehler", "text": "kein Dirigent im Auftrag (/dirigent <Repo> #<Epic>)"}]
    cfg = dirigent_rechner.laden()  # #963: Plaetze, bekannte Rechner, Ordner
    bekannt = dirigent_rechner.bekannte_holen()
    d = dict(d, plaetze=d.get("plaetze") or dirigent_rechner.plaetze(cfg),
             rechner=dirigent_rechner.zusatz(bekannt, cfg))
    repo = Path(str(d.get("repo") or "").rstrip("/")).name
    jetzt = time.time()
    soll = _soll(root, d["epic"])
    ist = _ist(root, d, soll, jetzt)
    plaetze, ist["erreichbar"] = dirigent_rechner.anwenden(
        d["plaetze"], ist.get("erreichbar") or {}, cfg, bekannt)
    frei = dirigent_rechner.ordnerplaetze(repo, plaetze, cfg)
    begrenzt = ortsregel(repo, frei, cfg)
    return plan(soll, dict(ist, frei=frei), begrenzt, jetzt)


def _repo_name(root, d: dict) -> str:
    """Repo-Basisname wie bei Sitzungen (`henemm/x` -> `x`)."""
    return Path(str(d.get("repo") or "").rstrip("/")).name or Path(str(root)).name


def _gestartet(root, n: int, rechner: str) -> "str | None":
    """Start vermerken; Fehlertext statt stillem No-op (kein Dirigent, fremder Rechner)."""
    import hook_utils
    data = hook_utils.read_auftrag(root) or {}
    d = data.get("dirigent")
    if not d:
        return "kein Dirigent im Auftrag, Start nicht vermerkt"
    if rechner not in (d.get("plaetze") or dirigent_rechner.plaetze(dirigent_rechner.laden())):
        return f"unbekannter Rechner: {rechner}"
    d["gestartet_um"][str(n)] = {"rechner": rechner, "ts": time.time(),  # #969: mit Repo
                                 "repo": _repo_name(root, d)}
    hook_utils.write_auftrag(root, data)
    return None


def ausfall_pruefen(zustand: dict, down: list) -> list:
    """Rein (#882): Ausfallzaehler {rechner: {"runden", "gemeldet"}} in-place fortschreiben.
    Erreichbare Rechner fallen heraus; ab der 2. Runde in Folge einmal je Stoerung melden."""
    for rechner in [r for r in zustand if r not in down]:
        del zustand[rechner]
    neu = []
    for rechner in down:
        e = zustand.setdefault(rechner, {"runden": 0, "gemeldet": False})
        e["runden"] += 1
        if e["runden"] >= 2 and not e["gemeldet"]:
            e["gemeldet"] = True
            neu.append(rechner)
    return neu


def _ausfall(root) -> list:
    """CLI `ausfall`: Zustand im Auftrag fortschreiben, `senden`-Aktionen liefern."""
    import hook_utils
    aktionen = _runde(root)
    fehler = [a for a in aktionen if a["art"] == "fehler"]
    if fehler:
        return fehler
    down = [a["rechner"] for a in aktionen if a["art"] == "melden_rechner"]
    data = hook_utils.read_auftrag(root) or {}
    d = data.get("dirigent")
    if not d:
        return [{"art": "fehler", "text": "kein Dirigent im Auftrag (/dirigent <Repo> #<Epic>)"}]
    zustand = d.get("ausfall") or {}
    neu = ausfall_pruefen(zustand, down)
    d["ausfall"] = zustand
    hook_utils.write_auftrag(root, data)
    return [{"art": "senden", "rechner": r} for r in neu]


def _auftrag_aenderung(dd, unter: str, rest: list):
    """#1098: Aenderung der Auftragsliste als Funktion -> Ausgabe (dict) oder None (nichts
    auszugeben); None statt Funktion bei unbekanntem Unterbefehl."""
    if unter == "add" and len(rest) > 1:
        return lambda: dd.auftrag_add(rest[0], rest[1:])
    if unter == "remove" and len(rest) == 1:
        def entfernen():
            if not dd.auftrag_remove(rest[0]):
                raise ValueError(f"kein Auftrag {rest[0]}")
        return entfernen
    if unter in ("anhalten", "weiter") and len(rest) == 1:
        return lambda: {"art": unter, "vorhaben": dd.auftrag_anhalten(rest[0],
                                                                       unter == "anhalten")}
    if unter == "reihenfolge" and rest:
        return lambda: {"art": "reihenfolge", "vorhaben": dd.auftrag_reihenfolge(rest)}
    return None


def _nachziehen(jetzt: float) -> "dict | None":
    """#1098: Lagebild nachziehen; ein Fehler bricht die Aenderung nicht ab. None = ohne
    lesbares Lagebild (oder Fehler): sichtbar erst mit dem naechsten Lauf."""
    import dirigent_dienst as dd
    import dirigent_lagebild
    try:
        with dd.auftraege_sperre():
            return dirigent_lagebild.nachziehen()
    except Exception as exc:
        dirigent_lagebild._fehler(exc, jetzt)
        return None


def _auftrag_cli(args: list) -> int:
    """`auftrag add|list|remove` (#895), `anhalten|weiter|reihenfolge` (#1098); Ausgabe je
    Zeile JSON. Nach jeder Aenderung wird das vorhandene Lagebild nachgezogen und verteilt."""
    import dirigent_dienst as dd
    import dirigent_lagebild
    unter = args[0] if args else ""
    if unter == "list":
        for a in dd.auftrag_list():
            print(json.dumps(a, ensure_ascii=False))
        return 0
    aenderung = _auftrag_aenderung(dd, unter, args[1:])
    if aenderung is None:
        print(__doc__.strip())
        return 1
    jetzt = time.time()
    try:
        ausgabe = aenderung()
    except ValueError as exc:
        print(json.dumps({"art": "fehler", "text": str(exc)}, ensure_ascii=False))
        return 1
    daten = _nachziehen(jetzt)
    if ausgabe is not None:
        print(json.dumps(ausgabe, ensure_ascii=False))
    if daten is None:
        print(json.dumps({"art": "hinweis", "text": "kein lesbares Lagebild; die Änderung "
                          "wird mit dem nächsten Lauf sichtbar"}, ensure_ascii=False))
        return 0
    try:
        dirigent_lagebild.verteilen(daten, jetzt)
    except Exception as exc:
        dirigent_lagebild._fehler(exc, jetzt)
    return 0


def _abnahme_cli(args: list) -> int:
    """`abnahme neu <repo>#<n>` (#915): neuer Anlauf nach PO-Entscheidung."""
    import dirigent_abnahme as da
    import dirigent_epic as de
    if args[:1] != ["neu"] or len(args) < 2:
        print(__doc__.strip())
        return 1
    try:
        ok = da.neu(args[1]) or de.neu(args[1])  # #916: auch Epics an der Grenze
    except (ValueError, OSError) as exc:
        print(json.dumps({"art": "fehler", "text": str(exc)}, ensure_ascii=False))
        return 1
    if not ok:
        print(json.dumps({"art": "fehler", "text": f"keine Abnahme an der Grenze: {args[1]}"},
                         ensure_ascii=False))
        return 1
    print(json.dumps({"art": "abnahme_neu", "issue": args[1]}, ensure_ascii=False))
    return 0


def _abschluss_cli(args: list) -> int:
    """`abschluss <repo>#<Epic>` (#919): Bericht fuer ein registriertes, fertiges Epic."""
    import dirigent_abschluss
    if len(args) != 1:
        print(__doc__.strip())
        return 1
    try:
        ok, grund = dirigent_abschluss.anfordern(args[0])
    except Exception as exc:  # ungueltiger Schluessel, gh- oder Dateifehler
        ok, grund = False, f"{type(exc).__name__}: {str(exc)[:150]}"
    if not ok:
        print(json.dumps({"art": "fehler", "text": grund}, ensure_ascii=False))
        return 1
    print(json.dumps({"art": "abschluss", "issue": args[0]}, ensure_ascii=False))
    return 0


def _fehlstart_cli(args: list) -> int:
    """`fehlstart frei <repo>#<n>` (#981): Sperre und Vermerk eines Issues aufheben."""
    import dirigent_fehlstart
    if args[:1] != ["frei"] or len(args) != 2:
        print(__doc__.strip())
        return 1
    try:
        grund = None if dirigent_fehlstart.frei(args[1]) else f"kein Vermerk: {args[1]}"
    except (ValueError, OSError) as exc:
        grund = str(exc)[:200]
    if grund:
        print(json.dumps({"art": "fehler", "text": grund}, ensure_ascii=False))
        return 1
    print(json.dumps({"art": "fehlstart_frei", "issue": args[1]}, ensure_ascii=False))
    return 0


def main(argv: list) -> int:
    befehl = argv[1] if len(argv) > 1 else ""
    if befehl == "probe":  # #1062: Probelauf, schreibt nichts
        import dirigent_probe
        return dirigent_probe.probe(argv[2:])
    if befehl == "fehlstart":
        return _fehlstart_cli(argv[2:])
    if befehl == "run":
        import dirigent_dienst
        return dirigent_dienst.run()
    if befehl == "lage":  # #1095: ohne Abfrage bei GitHub oder herdr
        import dirigent_lagebild
        return dirigent_lagebild.lage_cli(argv[2:])
    if befehl == "auftrag":
        return _auftrag_cli(argv[2:])
    if befehl == "abnahme":
        return _abnahme_cli(argv[2:])
    if befehl == "abschluss":
        return _abschluss_cli(argv[2:])
    import hook_utils
    root = hook_utils.find_project_root()
    try:
        if befehl == "plan":
            for a in _runde(root):
                print(json.dumps(a, ensure_ascii=False))
        elif befehl == "warten":
            quelle = lambda: [a for a in _runde(root) if a["art"] != "fehler"]  # noqa: E731
            print(json.dumps(warten(quelle, time.time, time.sleep, poll=30)))
        elif befehl == "ausfall":
            for a in _ausfall(root):
                print(json.dumps(a, ensure_ascii=False))
        elif befehl == "gestartet" and len(argv) > 3:
            fehler = _gestartet(root, int(argv[2]), argv[3])
            if fehler:
                print(json.dumps({"art": "fehler", "text": fehler}, ensure_ascii=False))
        else:
            print(__doc__.strip())
    except Exception as exc:  # Befehlsschleife darf nicht abbrechen
        print(json.dumps({"art": "fehler", "text": str(exc)[:200]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
