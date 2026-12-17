#!/usr/bin/env python3
"""Probelauf `dirigent.py probe <Repo> '#<Epic>'` (#1062): zeigt, was der Dienst im naechsten
Lauf taete; ohne Auftrag und Sperre, fuehrt nichts aus, schreibt nichts. Lage wie in
`dirigent_dienst._auftrag_lauf` (nur lesende/reine Teile), Entscheidung allein `dirigent.plan`."""

import copy
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_dienst as dd  # noqa: E402

HILFE = ("Aufruf: dirigent.py probe <Repo> '#<Epic>' (ein Epic; die Anführungszeichen schützen "
         "das # vor der Shell). Der Probelauf zeigt den nächsten Lauf und ändert nichts.")
HINWEIS = ("Nichts wurde ausgeführt oder geändert. Nicht gezeigt werden: Abnahmen, die "
           "Epic-Abnahme, der Abschluss, Fragesitzungen bei Störungen, das Schließen von "
           "Fenstern ohne Kennung und die Wirkung anderer Aufträge.")
FOLGT = "(folgt in einem der nächsten Läufe, sobald ein Platz frei ist)"
FEHLSTART, WIEDERHOLUNG = ("zwei Fehlstarts, Start gesperrt",
                           "zu viele Starts kurz hintereinander, Start gesperrt")
_S = "Sitzung zu #{issue} auf {rechner}"
VORLAGEN = {"starten": "würde #{issue} auf {rechner} starten",
            "schliessen": "würde das Fenster von #{issue} auf {rechner} schließen ({grund})",
            "anstossen": "würde die ruhende " + _S + " anstoßen",
            "wecken": "würde die " + _S + " wecken (Frist {bis} ist um)",
            "melden_rechner": "würde melden: Rechner {rechner} ist nicht erreichbar",
            "melden_wartet": "würde melden: " + _S + " wartet auf dich",
            "melden_geplant": "würde melden: " + _S + " wartet planmäßig bis {bis}",
            "melden_steht": "würde melden: " + _S + " steht seit {minuten} Minuten",
            "melden_haenger": "würde melden: " + _S + " hängt seit {minuten} Minuten",
            "melden_pausiert": ("würde nichts tun: " + _S
                                + " pausiert wegen Nutzungslimit bis {bis}")}


class _Felder(dict):
    def __missing__(self, key):
        return "Aufgabe erledigt" if key == "grund" else "?"


def probe(args: list) -> int:
    """CLI: Exit 0 mit Text; Exit 1 mit einer Zeile bei falschen Argumenten oder Fehlern."""
    import dirigent_rechner
    try:
        if len(args) != 2 or not re.fullmatch(r"#\d+", str(args[1])):
            raise ValueError
        auftrag = dd._neuer_auftrag(args[0], [args[1]])
    except ValueError:
        return print(HILFE) or 1
    if dirigent_rechner.fehler():
        return print("Probelauf nicht möglich: Die Rechnerdatei ist fehlerhaft "
                     f"({dirigent_rechner.datei()}).") or 1
    jetzt = time.time()
    try:
        soll = dd._soll_von(auftrag)
        ist = dd.ist_sammeln(auftrag, soll, jetzt, nur_lesen=True)
    except Exception:
        return print("Probelauf nicht möglich: Aufgaben (GitHub) oder Sitzungen (herdr) sind "
                     "nicht abrufbar.") or 1
    try:
        text = _text(auftrag, _lauf(auftrag, soll, ist, jetzt), jetzt)
    except Exception as exc:  # nie ein Traceback
        return print(f"Probelauf nicht möglich: unerwarteter Fehler ({type(exc).__name__}).") or 1
    print(text)
    return 0


def _fehlstarts(soll: list, ist: dict, jetzt: float, limit: dict) -> tuple:
    """Wie `dirigent_fehlstart.pruefen`, lesend: faellige Fehlstarts geben ihr Fenster frei,
    gesperrte Issues belegen ohne Platz. (ist, Sperren, Schliess-Aktionen, Ablage kaputt)."""
    import dirigent_fehlstart
    sperre, faellig = dirigent_fehlstart.vorschau(soll, ist, jetzt, limit)
    kaputt, sperre = sperre is None, sperre or set()  # wie `pruefen` im Fehlerfall
    zu = {(e.get("rechner"), e.get("pane")) for e in faellig}
    besetzt = [b for b in ist.get("besetzt") or [] if (b.get("rechner"), b.get("pane")) not in zu]
    besetzt += [{"issue": n, "rechner": None, "pane": None, "fehlstart": True} for n in sperre]
    aktionen = [{"art": "schliessen", "issue": int(e["n"]), "rechner": e.get("rechner"),
                 "grund": "Start nicht angenommen, " + ("danach gesperrt" if int(
                     e.get("fehl") or 0) >= 1 else "neuer Versuch")} for e in faellig]
    return dict(ist, besetzt=besetzt), sperre, aktionen, kaputt


def _lauf(auftrag: dict, soll: list, ist: dict, jetzt: float) -> dict:
    """Lage in der Reihenfolge von `_auftrag_lauf`; Zustand nur als Kopie."""
    import dirigent
    import dirigent_abnahme
    import dirigent_lagebild
    import dirigent_limit
    import dirigent_rechner
    try:
        soll = dirigent_abnahme.markieren(soll, jetzt, nur_lesen=True)
    except Exception:
        pass  # wie der Dienst: Soll ohne Abnahme-Status
    ist, zustand = dd._ohne_fragesitzungen(ist), copy.deepcopy(dd._zustand_lesen(jetzt))
    dirigent_limit.beobachten(dirigent_limit.kandidaten(ist, {auftrag.get("repo")}), zustand,
                              jetzt, set())  # wie `_limit_vorab` vor den Fehlstarts; wirft nie
    ist, sperre, schliessen, kaputt = _fehlstarts(soll, ist, jetzt, zustand.get("limit") or {})
    ist = dirigent_lagebild.halten(auftrag, ist, {})  # #1095: liest nur `lagebild.json`
    ist = dict(ist, angehalten=dd.angehalten(auftrag))  # #1098 (F002): wie `_auftrag_lauf`
    dd.anstoss_verfall_rein(ist, zustand)
    ist, begrenzt, frei = dd._vorbereiten(auftrag, soll, ist, zustand)
    limit = dirigent_limit.gesperrt(zustand.get("limit"), jetzt)
    last = dirigent_rechner.sperren(dirigent_rechner.kapazitaet_holen())  # None: keine Sperre
    ist_plan = dict(ist, gesperrt=last | limit, limit=dict(zustand.get("limit") or {}))
    eigene = dd._eigene(auftrag, soll, {})
    aktionen = dirigent.plan(soll, dict(ist_plan, eigene=eigene), begrenzt, jetzt, frei=frei)
    ist_k, frisch, kandidaten = dirigent._kandidaten(soll, ist_plan, begrenzt, jetzt, frei)
    starts = {a.get("issue") for a in aktionen if a.get("art") == "starten"}
    belegt = dirigent_lagebild.belegt(ist, frisch)  # gesperrte zeigt `_aufgabe` vorher
    return {"repo": auftrag.get("repo"), "soll": soll, "ist": ist, "frei": frei, "last": last,
            "limit": limit, "aktionen": schliessen + aktionen, "sperre": sperre, "kaputt": kaputt,
            "danach": [n for n, _q in kandidaten if n not in starts], "belegt": belegt,
            "belegung": dirigent.belegt_je_rechner(ist_k, frisch), "repos": dd._nr_repos(soll),
            "erledigt": {s["n"] for s in soll if dirigent._erledigt(s) and not s.get("fremd")}}


def _text(auftrag: dict, lage: dict, jetzt: float) -> str:
    geplant = ["  " + _zeile(a, lage, jetzt) for a in lage["aktionen"]]
    geplant += [f"  würde #{n} nicht starten ({FEHLSTART})" for n in sorted(lage["sperre"])]
    ist = lage["ist"]
    sitz = [f"  #{s.get('issue')} auf {s.get('rechner')}: {_sitz(s)}"
            for s in ist.get("sitzungen") or []]
    sitz += [f"  Fenster {b['pane']} auf {b.get('rechner')} ohne Kennung ("
             + (f"gehört offenbar zu #{b['issue']}" if b.get("issue") is not None
                else "ohne erkennbare Aufgabe") + f"): {_sitz(b)}"
             for b in ist.get("besetzt") or [] if b.get("pane")]
    z = [f"Probelauf für {auftrag['repo']} #{auftrag['epic']}", "", "Aufgaben"]
    if ist.get("angehalten"):  # #1098 (F002)
        z[1:1] = ["Vorhaben angehalten: startet nichts (`dirigent.py auftrag weiter`)"]
    z += [f"  #{s['n']}  {_aufgabe(s, lage)}" for s in lage["soll"]] or ["  keine"]
    z += ["", "Erkannte Sitzungen"] + (sitz or ["  keine"])
    z += ["", "Plätze"] + (_plaetze(lage) or ["  keine"])
    z += ["", "Geplant im nächsten Lauf"] + (geplant or ["  keine"])
    if lage["danach"]:
        z += ["", "Danach an der Reihe"] + [f"  #{n} {FOLGT}" for n in lage["danach"]]
    return "\n".join(z + ["", HINWEIS])


def _aufgabe(s: dict, lage: dict) -> str:
    import dirigent
    vorgaenger = s.get("vorgaenger_extern_offen") or any(
        v not in lage["erledigt"] for v in s.get("vorgaenger") or [])
    for bedingung, text in (
            (s.get("fremd"), "aus anderem Repo (zählt mit)"),
            (s.get("status") == "closed", "erledigt" if dirigent._erledigt(s)
             else "geschlossen, Abnahme offen"),
            ("status:deferred" in (s.get("labels") or []), "zurückgestellt"),
            (s.get("pr_offen"), "offener PR"), (vorgaenger, "wartet auf Vorgänger"),
            (s["n"] in lage["sperre"], "gesperrt nach zwei Fehlstarts"),
            (s["n"] in lage["belegt"], "in Arbeit")):
        if bedingung:
            return text
    return "offen"


def _sitz(s: dict) -> str:
    if s.get("zustand") == "wartet_auf_dich" or s.get("agent_status") == "blocked":
        return "wartet auf dich"
    return "ruht" if s.get("agent_status") in ("idle", "done") else "arbeitet"


def _plaetze(lage: dict) -> list:
    erreichbar, out = lage["ist"].get("erreichbar") or {}, []
    for r, gesamt in lage["frei"].items():
        if erreichbar.get(r) is False:
            out.append(f"  {r}: nicht erreichbar")
        elif r in lage["limit"] or r in lage["last"]:
            grund = "Nutzungslimit erreicht" if r in lage["limit"] else "Auslastung zu hoch"
            out.append(f"  {r}: gesperrt ({grund})")
        elif gesamt > 0:
            out.append(f"  {r}: {max(0, gesamt - lage['belegung'].get(r, 0))} von {gesamt} frei")
    return out


def _zeile(a: dict, lage: dict, jetzt: float) -> str:
    """Aktionszeile; `starten` mit den Sperren aus `_ausfuehren` (kaputte Ablage: `gesperrt`)."""
    import dirigent_fehlstart
    art = a.get("art")
    if art == "starten":
        voll = dict(a, repo=lage["repos"].get(a.get("issue")) or lage["repo"])
        fehl = a.get("issue") in lage["sperre"] or (
            lage["kaputt"] and dirigent_fehlstart.gesperrt(voll["repo"], a.get("issue")))
        if fehl or dd._start_gesperrt(voll, jetzt):
            grund = FEHLSTART if fehl else WIEDERHOLUNG
            return f"würde #{a.get('issue')} nicht starten ({grund})"
    if art == "melden_ohne_kennung":
        return "würde melden: " + str(a.get("text") or "")
    if art not in VORLAGEN:
        return f"würde etwas tun, das der Probelauf nicht kennt: {art}"
    return VORLAGEN[art].format_map(_Felder(a))
