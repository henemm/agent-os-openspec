#!/usr/bin/env python3
"""Lagebild (#1095): eine Zuordnung je Aufgabe, aus der der Dienst startet und die er nach
`lagebild.json` (Ordner des Dienstes, atomar) schreibt; `dirigent.py lage` zeigt die Datei
ohne eigene Abfrage bei GitHub oder herdr.

Zustaende: arbeitet, steht, wartet_auf_po, ausgeliefert, als_naechstes, wartet, haengt_fest,
fertig. Kennungen `A<n>` je Aufgabe (`repo#n`) stehen in `kennungen.json` (Ersatz: die
Zeilen der letzten Datei) und werden nie zweimal vergeben. Ereignisse: gestartet,
wartet_auf_po, stoerung, fertig, vorhaben_fertig, sonst `zustand`; hoechstens 50.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

VERSION = 1
DATEI = "lagebild.json"
KENNUNGEN = "kennungen.json"
EREIGNISSE_MAX = 50
VERALTET_S = 6 * 60
STEHT_S = 15 * 60
MODELL_RE = re.compile(r"(Fable|Opus|Sonnet|Haiku) \d+(?:\.\d+)?")
GRUENDE = {"abnahme_po": "Abnahme", "epic_po": "Epic-Abnahme",
           "stillstand": "Stillstand", "fehler": "Störung"}  # #1144
EREIGNIS = {"arbeitet": "gestartet", "wartet_auf_po": "wartet_auf_po", "haengt_fest": "stoerung",
            "fertig": "fertig"}
TEXTE = {"als_naechstes": "als Nächstes", "wartet_auf_po": "wartet auf dich",
         "haengt_fest": "hängt fest"}
AKTIV = ("arbeitet", "steht", "wartet_auf_po", "ausgeliefert")
SPERRE = "Startsperre nach Fehlstarts"
ANGEHALTEN = "angehalten"  # #1098
NEU_TEXT = "neu aufgenommen, Aufgaben folgen beim nächsten Lauf"


# --- Zuordnung (rein; dieselbe fuer Plan, stand.json und Lagebild) ----------------

def belegt(ist: dict, frisch) -> set:
    """Belegte Nummern: Sitzungen, Registrierungen, frische Starts, ohne Token (#938, #885),
    gesperrte (#981) und auf nicht erreichbaren Rechnern gehaltene (F002)."""
    return ({s.get("issue") for s in ist.get("sitzungen") or []}
            | set(ist.get("claims") or []) | set(frisch) | set(ist.get("gehalten") or {})
            | {b.get("issue") for b in ist.get("besetzt") or []})


def _sitzung(s: dict, ist: dict) -> "dict | None":
    """Beste Sitzung der Aufgabe, auch ohne Token: arbeitend vor wartend vor Rest.
    Vermerke einer Startsperre (`fehlstart`) sind keine Sitzung (F001)."""
    treffer = [b for b in list(ist.get("sitzungen") or []) + list(ist.get("besetzt") or [])
               if b.get("issue") == s["n"] and not b.get("fehlstart")
               and (not b.get("repo") or not s.get("repo") or b["repo"] == s["repo"])]
    return min(treffer, key=lambda b: 0 if b.get("agent_status") == "working"
               else 1 if b.get("zustand") == "wartet_auf_dich" else 2, default=None)


def _mit_sitzung(s: dict, b: dict) -> tuple:
    import dirigent
    if b.get("zustand") == "wartet_auf_dich":
        return "wartet_auf_po", "Sitzung wartet"
    if b.get("phase") == dirigent.PHASE8 or b.get("fertig") or s.get("status") == "closed":
        return ("fertig" if dirigent._erledigt(s) else "ausgeliefert"), ""
    if b.get("agent_status") in dirigent.STEHEND_STATUS and not b.get("hintergrund"):
        return "steht", ""
    return "arbeitet", ""


def _ohne_sitzung(s: dict, frisch, lage: dict) -> tuple:
    import dirigent
    eigen = not s.get("fremd")
    if s.get("status") == "closed":
        if dirigent._erledigt(s):
            return "fertig", ""
        return ("wartet_auf_po", "Abnahme") if s.get("abnahme") == "po" else ("ausgeliefert", "")
    if eigen and s["n"] in lage["gesperrt"]:
        return "wartet", SPERRE
    if eigen and s["n"] in frisch:
        return "arbeitet", "gestartet"
    if eigen and s["n"] in lage["bereit"]:  # #1098: angehaltenes Vorhaben startet nicht
        return ("wartet", ANGEHALTEN) if lage["angehalten"] else ("als_naechstes", "")
    if s["n"] in lage["claims"]:
        return "steht", "registriert, keine Sitzung sichtbar"
    if s.get("pr_offen") or s.get("abnahme") == "po":
        return ("ausgeliefert", "PR offen") if s.get("pr_offen") else ("wartet_auf_po", "Abnahme")
    if not eigen:
        return "wartet", "anderes Repo"
    return "wartet", "zurückgestellt" if "status:deferred" in (s.get("labels") or []) else ""


def zeilen(soll: list, ist: dict, frisch) -> list:
    """Je Teil des Solls eine Zeile; `als_naechstes` genau fuer `dirigent._bereit`.
    Gehaltene Aufgaben (F002) behalten ihre letzte Zeile."""
    import dirigent
    lage = {"bereit": set(dirigent._bereit(soll, belegt(ist, frisch))),
            "claims": set(ist.get("claims") or []), "angehalten": bool(ist.get("angehalten")),
            "gesperrt": {b.get("issue") for b in ist.get("besetzt") or [] if b.get("fehlstart")}}
    repos = {int(s["n"]): s.get("repo") for s in soll if not s.get("fremd")}
    offen = {int(s["n"]) for s in soll if not s.get("fremd") and not dirigent._erledigt(s)}
    gehalten, out = ist.get("gehalten") or {}, []
    for s in soll:
        if s["n"] in gehalten and not s.get("fremd") and s.get("status") != "closed":  # F012
            out.append(dict(gehalten[s["n"]]))
            continue
        b = _sitzung(s, ist)
        zustand, grund = _mit_sitzung(s, b) if b else _ohne_sitzung(s, frisch, lage)
        quelle = b or (frisch.get(s["n"]) if not s.get("fremd") else None) or {}
        warten = [f"{repos.get(v)}#{v}" for v in s.get("vorgaenger") or [] if v in offen]
        out.append({"repo": s.get("repo"), "n": int(s["n"]), "titel": s.get("titel") or "",
                    "zustand": zustand, "phase": (b or {}).get("phase"), "modell": None,
                    "rechner": quelle.get("rechner"), "pane": (b or {}).get("pane"),
                    "seit": None, "grund": grund,
                    "wartet_auf": warten + list(s.get("vorgaenger_extern") or [])
                    if zustand == "wartet" and grund != SPERRE else []})
    return out


# --- Lagebild schreiben (Dienst) --------------------------------------------------

def halten(auftrag: dict, ist: dict, lage: dict) -> dict:
    """F002: Aufgaben, deren letzte Zeile auf einem jetzt nicht erreichbaren Rechner lief,
    behalten diese Zeile (belegt, kein Start); das Vorhaben gilt als `ausfall`."""
    weg = {r for r, ok in (ist.get("erreichbar") or {}).items() if ok is False}
    if not weg:
        return ist
    if "alt" not in lage:
        lage["alt"] = _alt()
    alt = next((v for v in lage["alt"][0] if v["schluessel"] == auftrag.get("schluessel")), {})
    gehalten = {z["n"]: _vollstaendig(z) for z in alt.get("zeilen") or []
                if isinstance(z.get("n"), int) and z.get("rechner") in weg
                and z.get("zustand") in AKTIV}
    if not gehalten:
        return ist
    return dict(ist, gehalten=gehalten, gehalten_zeit=alt.get("zeitpunkt"))


def _vollstaendig(z: dict) -> dict:
    """F015: alte Zeile mit allen Feldern und passenden Typen (von Hand veraenderte Datei)."""
    leer = {"kennung": None, "repo": None, "titel": "", "phase": None, "modell": None,
            "rechner": None, "pane": None, "seit": None, "grund": ""}
    z = dict(leer, **z)
    z["wartet_auf"] = [str(w) for w in z.get("wartet_auf") or [] if isinstance(w, str)] \
        if isinstance(z.get("wartet_auf"), list) else []
    return z


def modell(rechner, pane, cache: "dict | None" = None) -> "str | None":
    """Modell vom sichtbaren Bildschirm, je Pane einmal im Lauf (F011);
    `OPENSPEC_MODELL_LESEN=0` schaltet ab (Tests)."""
    if not pane or os.environ.get("OPENSPEC_MODELL_LESEN") == "0":
        return None
    cache = {} if cache is None else cache
    if (rechner, pane) not in cache:
        import lage_uebersicht as lu
        treffer = list(MODELL_RE.finditer(lu.bildschirm(pane, rechner) or ""))
        cache[(rechner, pane)] = treffer[-1].group(0) if treffer else None
    return cache[(rechner, pane)]


def vorhaben(auftrag: dict, liste: list, jetzt: float, lage: dict, ist: dict) -> dict:
    import dirigent_dienst as dd
    gehalten = ist.get("gehalten") or {}
    for z in liste:
        if z["zustand"] in ("arbeitet", "steht", "wartet_auf_po") and z["n"] not in gehalten:
            z["modell"] = modell(z["rechner"], z["pane"], lage.setdefault("modelle", {}))
    zeit = ist.get("gehalten_zeit") if gehalten else jetzt
    return {"schluessel": auftrag.get("schluessel"), "art": auftrag.get("art"),
            "titel": dd._vorhaben(auftrag), "bereich": auftrag.get("bereich"),
            "zeitpunkt": zeit if isinstance(zeit, (int, float)) else jetzt,
            "ausfall": bool(gehalten), "angehalten": bool(ist.get("angehalten")), "neu": False,
            "zeilen": liste}


def rechner(ist: dict, gestartet: list) -> list:
    """Name, Erreichbarkeit, Plaetze, frei (Plaetze minus arbeitende Sitzungen aller Projekte
    und noch nicht erkennbare frische Starts), in der Reihenfolge der Rechnerdatei."""
    import dirigent
    import dirigent_rechner
    plaetze = ist.get("plaetze") or dirigent_rechner.plaetze(dirigent_rechner.laden())
    erreichbar, weg = ist.get("erreichbar") or {}, set(ist.get("ausgeschlossen") or ())
    belegung: dict = {}
    starts = [g for g in gestartet if not dirigent._erkennbar(ist, int(g.get("n") or 0), g)]
    for g in list(ist.get("arbeitend") or []) + starts:
        belegung[g.get("rechner")] = belegung.get(g.get("rechner"), 0) + 1
    return [{"name": r, "erreichbar": erreichbar.get(r, True), "plaetze": p,
             "frei": max(0, p - belegung.get(r, 0)) if erreichbar.get(r, True) else 0}
            for r, p in plaetze.items() if r not in weg]


def _unbekannt() -> list:
    """F005: ohne Ist und ohne alte Liste: Plaetze laut Rechnerdatei, Rest unbekannt."""
    import dirigent_rechner
    return [{"name": r, "erreichbar": None, "plaetze": p, "frei": None}
            for r, p in dirigent_rechner.plaetze(dirigent_rechner.laden()).items()]


def _liste(wert, pruefen) -> list:
    return [x for x in wert if isinstance(x, dict) and pruefen(x)] if isinstance(wert, list) \
        else []


def _alt() -> "tuple[list, list, list | None]":
    """(Vorhaben, Ereignisse, Rechner) der alten Datei; Unlesbares und falsche Typen zaehlen
    als fehlend (AC-7, F010)."""
    import dirigent_dienst as dd
    daten = dd._lesen(DATEI, {})
    daten = daten if isinstance(daten, dict) else {}
    einfach = (str, type(None))
    liste = _liste(daten.get("vorhaben"), lambda v: isinstance(v.get("schluessel"), str))
    for v in liste:
        v["zeilen"] = _liste(v.get("zeilen"), lambda z: isinstance(z.get("kennung"), einfach)
                             and isinstance(z.get("zustand"), einfach)
                             and isinstance(z.get("repo"), einfach))
    rechner_alt = _liste(daten.get("rechner"), lambda r: isinstance(r.get("name"), str))
    return (liste, _liste(daten.get("ereignisse"), lambda e: True),
            rechner_alt if isinstance(daten.get("rechner"), list) else None)


def _bekannt(liste: list, neu: list, auftraege: list) -> "tuple[set, set]":
    """(Aufgaben aller angemeldeten Vorhaben samt Epics und Kettenglieder, Repos der nie
    ermittelten Epics), F003. #1126 (F013): nur ein Epic ohne Zeilen, das in diesem Lauf nicht
    ermittelt wurde, ist eine Luecke, und nur fuer Vorgaenger aus seinem Repo; Ketten kennen
    ihre Glieder. Ein frueher ermitteltes (Zeitpunkt gesetzt) bleibt auch im Ausfall bekannt."""
    alle = {f"{z.get('repo')}#{z.get('n')}" for v in liste for z in v["zeilen"]}
    eintrag = {v["schluessel"]: v for v in liste}
    ermittelt = {v["schluessel"] for v in neu}
    luecke = set()
    for a in auftraege:
        if a.get("art") == "epic":
            alle.add(f"{a.get('repo')}#{a.get('epic')}")
            v = eintrag.get(a.get("schluessel")) or {}
            if a.get("schluessel") not in ermittelt and not v.get("zeilen") \
                    and v.get("zeitpunkt") is None:
                luecke.add(str(a.get("repo")))
        alle |= {f"{g.get('repo')}#{g.get('n')}" for g in a.get("glieder") or []}
    return alle, luecke


def _po_und_fest(liste: list, neu: list, wartend: dict, auftraege: list) -> None:
    """Wartende aus der vollstaendigen Warteliste; Vorgaenger ausserhalb aller Vorhaben
    -> `haengt_fest` (AC-4); ein Epic, das auf den PO wartet, bekommt eine eigene Zeile."""
    grund: dict = {}
    for w in wartend.get("liste") or []:
        grund.setdefault(str(w.get("issue")), GRUENDE.get(w.get("grund"), "Sitzung wartet"))
    alle, luecke = _bekannt(liste, neu, auftraege)
    zeilen_da = {f"{z.get('repo')}#{z.get('n')}" for v in liste for z in v["zeilen"]}
    for v in neu:
        epic = str(v["schluessel"]).split(":", 1)[-1]
        if v["art"] == "epic" and epic in grund and epic not in zeilen_da:
            v["zeilen"].append({"repo": epic.split("#")[0], "n": int(epic.split("#")[1]),
                                "titel": v["titel"], "zustand": "wartet_auf_po",
                                "phase": None, "modell": None, "rechner": None, "pane": None,
                                "seit": None, "grund": "", "wartet_auf": []})
        for z in v["zeilen"]:
            if f"{z['repo']}#{z['n']}" in grund:
                z["zustand"], z["grund"] = "wartet_auf_po", grund[f"{z['repo']}#{z['n']}"]
            elif z["zustand"] == "wartet":
                fremd = [w for w in z["wartet_auf"]
                         if w not in alle and str(w).split("#")[0] not in luecke]
                if fremd:
                    z["zustand"], z["fremde_vorgaenger"] = "haengt_fest", fremd  # F021
                    z["grund"] = z["grund"] or "Vorgänger gehört zu keinem Vorhaben"
    _anker_ausfall(liste, neu, wartend)


def _anker_ausfall(liste: list, neu: list, wartend: dict) -> None:
    """#1144: Anker eines nicht ermittelten Vorhabens wartet auf den PO; seine übrigen
    Zeilen bleiben, ein fehlendes Anker-Issue (etwa das Epic) bekommt eine eigene Zeile."""
    anker = wartend.get("anker_ausfall") or {}
    for v in liste:
        if any(v is n for n in neu) or not anker.get(v["schluessel"]):
            continue
        da = {f"{z.get('repo')}#{z.get('n')}": z for z in v["zeilen"]}
        for issue in anker[v["schluessel"]]:
            repo, _, n = str(issue).rpartition("#")
            if issue not in da and n.isdigit():
                v["zeilen"] = v["zeilen"] + [{
                    "repo": repo, "n": int(n), "titel": v.get("titel"), "phase": None,
                    "modell": None, "rechner": None, "pane": None, "seit": None,
                    "grund": "", "wartet_auf": []}]
                da[issue] = v["zeilen"][-1]
            if issue in da:
                da[issue]["zustand"], da[issue]["grund"] = "wartet_auf_po", GRUENDE["fehler"]


def _kennungen(liste: list, alt: list, jetzt: float) -> "dict | None":
    """Bekannte Aufgaben behalten ihre Kennung; ohne lesbare `kennungen.json` gilt die Zuordnung
    der letzten Datei (F004). Neue zaehlen ueber jede je vergebene hinaus. Rueckgabe: neuer
    Inhalt von `kennungen.json` oder None ohne Aenderung (geschrieben wird erst nach dem
    Aufbau, #1126 F014)."""
    import dirigent_dienst as dd
    daten = dd._lesen(KENNUNGEN, None)
    if daten is None and (dd.ordner() / KENNUNGEN).exists():
        dd._log({"schluessel": "lagebild"}, {"art": "kennungen"},
                "fehler: kennungen.json unlesbar, aus lagebild.json wiederhergestellt", jetzt)
    roh = daten.get("vergeben") if isinstance(daten, dict) else None
    vergeben = {k: v for k, v in roh.items() if isinstance(v, str)} \
        if isinstance(roh, dict) else {}
    vorher = dict(vergeben)
    for z in (z for v in alt for z in v["zeilen"]):
        k = z.get("kennung")
        if isinstance(k, str) and re.fullmatch(r"A\d+", k) and k not in vergeben.values():
            vergeben.setdefault(f"{z.get('repo')}#{z.get('n')}", k)
    naechste = max([int(k[1:]) for k in vergeben.values() if re.fullmatch(r"A\d+", k)],
                   default=0) + 1
    for z in (z for v in liste for z in v["zeilen"]):
        if f"{z.get('repo')}#{z.get('n')}" not in vergeben:
            vergeben[f"{z.get('repo')}#{z.get('n')}"], naechste = f"A{naechste}", naechste + 1
        z["kennung"] = vergeben[f"{z.get('repo')}#{z.get('n')}"]
    return {"vergeben": vergeben} if vergeben != vorher else None


def _ereignisse(alt: list, neu: list, schluss: list, jetzt: float) -> list:
    """Ein Ereignis je Aufgabe und Zustandswechsel (auch in zwei Vorhaben nur einmal, F011),
    je abgemeldetem Vorhaben `vorhaben_fertig` (F006); `seit` bleibt ohne Wechsel stehen.
    Neue Zeilen melden sich nur, wenn sie arbeiten, warten oder feststecken."""
    vorher = {(v["schluessel"], z.get("kennung")): z for v in alt for z in v["zeilen"]}
    ev, gesehen = [], set()
    for v in neu + schluss:
        for z in v["zeilen"]:
            a = vorher.get((v["schluessel"], z["kennung"])) or {}
            if a.get("zustand") == z["zustand"]:
                z["seit"] = a.get("seit") if isinstance(a.get("seit"), (int, float)) else jetzt
                continue
            z["seit"] = jetzt
            if (z["kennung"], z["zustand"]) in gesehen or not (
                    a or z["zustand"] in ("arbeitet", "wartet_auf_po", "haengt_fest")):
                continue
            gesehen.add((z["kennung"], z["zustand"]))
            ev.append({"zeitpunkt": jetzt, "art": EREIGNIS.get(z["zustand"], "zustand"),
                       "kennung": z["kennung"], "aufgabe": f"{z['repo']}#{z['n']}",
                       "vorhaben": v["schluessel"], "von": a.get("zustand"), "zu": z["zustand"]})
    return ev + [{"zeitpunkt": jetzt, "art": "vorhaben_fertig", "kennung": None,
                  "aufgabe": None, "vorhaben": v["schluessel"], "von": None, "zu": "fertig"}
                 for v in schluss]


def _leer(a: dict) -> dict:
    import dirigent_dienst as dd
    return {"schluessel": a["schluessel"], "art": a.get("art"), "titel": dd._vorhaben(a),
            "bereich": a.get("bereich"), "zeitpunkt": None, "ausfall": False,
            "angehalten": False, "neu": False, "zeilen": []}


def _anhalten(v: dict, an: bool) -> dict:
    """#1098: `angehalten` am Vorhaben; startbare Zeilen `wartet`/angehalten und zurueck."""
    zeilen = []
    for z in (dict(z) for z in v.get("zeilen") or [] if isinstance(z, dict)):
        if an and z.get("zustand") == "als_naechstes":  # F007: ohne Dauer des alten Zustands
            z["zustand"], z["grund"], z["seit"] = "wartet", ANGEHALTEN, None
        elif not an and z.get("zustand") == "wartet" and z.get("grund") == ANGEHALTEN:
            z["zustand"], z["grund"], z["seit"] = "als_naechstes", "", None
        zeilen.append(z)
    v["angehalten"], v["zeilen"], v["neu"] = an, zeilen, bool(v.get("neu"))
    return v


def angleichen(neu_v: dict, alt_v: dict, auftraege: list, bekannt=None) -> list:
    """#1098: Vorhaben in der Folge der Auftragsliste mit frischem `angehalten`. Ohne Ergebnis
    dieses Laufs: dem Lauf bekannt (`bekannt`, None = alle) -> letzte Zeilen mit `ausfall`;
    erst danach aufgenommen -> letzter Eintrag oder `neu`, kein Ausfall."""
    liste = []
    for a in auftraege:
        k, v = a["schluessel"], neu_v.get(a["schluessel"])
        if v is None and (bekannt is None or k in bekannt):
            v = dict(alt_v.get(k) or _leer(a), ausfall=True, neu=False)
        elif v is None:
            v = dict(alt_v.get(k) or dict(_leer(a), neu=True))
        liste.append(_anhalten(v, bool(a.get("angehalten"))))
    return liste


def nachziehen() -> "dict | None":
    """#1098: vorhandenes Lagebild an die Auftragsliste angleichen, ohne Abfrage bei GitHub
    oder herdr; `zeitpunkt` bleibt der des letzten Laufs. None ohne lesbares Lagebild (dann
    wird keins erfunden). Aufruf unter `auftraege_sperre`; Rueckgabe: die geschriebenen Daten."""
    import dirigent_dienst as dd
    daten = dd._lesen(DATEI, None)
    if not isinstance(daten, dict) or not isinstance(daten.get("zeitpunkt"), (int, float)) \
            or not isinstance(daten.get("vorhaben"), list):  # F006: wie unlesbar
        return None
    alt_v = {v["schluessel"]: v for v in _alt()[0]}
    daten["vorhaben"] = angleichen({}, alt_v, dd.auftrag_list(), set())
    dd._schreiben(DATEI, daten)
    return daten


def _bauen(lage: dict, wartend: dict, gestartet: list, jetzt: float, alt: tuple) -> dict:
    import dirigent_dienst as dd
    alt_liste, ereignisse, alt_rechner = alt
    alt_v, neu_v = {v["schluessel"]: v for v in alt_liste}, lage.get("vorhaben") or {}
    auftraege = dd.auftrag_list()  # #1098: frisch, unter der Sperre (Befehl mitten im Lauf)
    liste = angleichen(neu_v, alt_v, auftraege, wartend.get("bekannt"))
    neu = [v for v in liste if v is neu_v.get(v["schluessel"])]
    schluss = list((lage.get("abgemeldet") or {}).values())
    _po_und_fest(liste, neu, wartend, auftraege)
    kennungen = _kennungen(liste + schluss, alt_liste, jetzt)
    ereignisse = (ereignisse + _ereignisse(alt_liste, neu, schluss, jetzt))[-EREIGNISSE_MAX:]
    return {"version": VERSION, "zeitpunkt": jetzt,
            "rechner": rechner(lage["ist"], gestartet) if lage.get("ist")
            else alt_rechner or _unbekannt(),
            "ereignisse": ereignisse, "vorhaben": liste, KENNUNGEN: kennungen}


def _fehler(exc: Exception, jetzt: float) -> None:
    import dirigent_dienst as dd
    dd._log({"schluessel": "lagebild"}, {"art": "lagebild"},
            f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)


def _zweimal(tun, jetzt: float) -> bool:
    for _ in range(2):
        try:
            tun()
            return True
        except Exception as exc:
            _fehler(exc, jetzt)
    return False


def schreiben(lage: dict, wartend: dict, gestartet: list, jetzt: float) -> None:
    """`lagebild.json` am Laufende: ermittelte Vorhaben neu, die uebrigen mit ihren letzten
    Zeilen und `ausfall`. Nur wenn der Aufbau an der alten Datei scheitert, ohne sie (F010);
    scheitert das Schreiben, werden dieselben Daten erneut geschrieben (#1126 F014). Wirft nie.
    #1098: Aufbau und Schreiben unter `auftraege_sperre`, Verteilen danach."""
    import dirigent_dienst as dd
    try:
        with dd.auftraege_sperre():
            daten = _bauen_schreiben(lage, wartend, gestartet, jetzt)
    except Exception as exc:  # Sperre nicht zu bekommen
        _fehler(exc, jetzt)
        return
    if daten is not None:
        try:
            verteilen(daten, jetzt)
        except Exception as exc:
            _fehler(exc, jetzt)


def _bauen_schreiben(lage: dict, wartend: dict, gestartet: list, jetzt: float) -> "dict | None":
    import dirigent_dienst as dd
    daten = None
    for versuch in range(2):
        try:
            alt = (lage.get("alt") or _alt()) if versuch == 0 else ([], [], None)
            daten = _bauen(lage, wartend, gestartet, jetzt, alt)
            break
        except Exception as exc:
            _fehler(exc, jetzt)
    if daten is None:
        return None
    kennungen = daten.pop(KENNUNGEN, None)
    if kennungen is not None:
        _zweimal(lambda: dd._schreiben(KENNUNGEN, kennungen), jetzt)
    return daten if _zweimal(lambda: dd._schreiben(DATEI, daten), jetzt) else None



# --- Kopie auf die anderen Rechner (Seitenleiste dort) ----------------------------

VERTEILEN_TIMEOUT_S = 20
ZIEL_BEFEHL = ("mkdir -p ~/.openspec/dirigent && t=~/.openspec/dirigent/.lagebild.$$ && "
               "cat > \"$t\" && test $(wc -l < \"$t\") -eq 1 && "
               "mv \"$t\" ~/.openspec/dirigent/lagebild.json; s=$?; rm -f \"$t\"; exit $s")
# #1126 (F019): die Kopie ist eine Zeile JSON mit Zeilenende; fehlt es, brach die Uebertragung
# ab, und die alte Datei bleibt stehen.


def _ssh(argv: list, eingabe: str) -> None:
    import subprocess
    subprocess.run(argv, input=eingabe, capture_output=True, text=True,
                   timeout=VERTEILEN_TIMEOUT_S, close_fds=True, check=True)


def verteilen(daten: dict, jetzt: float, lauf=None) -> None:
    """Kopie an jeden Rechner der Rechnerdatei mit `ssh`, ausser dem eigenen, der im Lagebild
    erreichbar ist (F018: ausgeschaltete mobile fehlen dort); `bereich` ist dort null (gilt
    nur hier). Wirft nie; Fehlerzeilen zaehlen nicht als Wiederholung (`NIE`)."""
    if lauf is None and os.environ.get("OPENSPEC_LAGEBILD_VERTEILEN") == "0":
        return
    import dirigent_dienst as dd
    import dirigent_messung
    import dirigent_rechner
    try:
        cfg = dirigent_rechner.laden()
        eigen = dirigent_rechner.eigener(cfg)
        da = {r.get("name") for r in daten.get("rechner") or [] if r.get("erreichbar") is True}
        kopie = dict(daten, vorhaben=[dict(v, bereich=None) for v in daten.get("vorhaben") or []])
        text = json.dumps(kopie, ensure_ascii=False) + "\n"
    except Exception as exc:
        dd._log({"schluessel": "lagebild"}, {"art": "verteilen"},
                f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return
    for name, werte in cfg.items():
        alias = werte.get("ssh") if isinstance(werte, dict) else None
        if not isinstance(alias, str) or not alias.strip() or name == eigen or name not in da:
            continue
        try:
            (lauf or _ssh)(["ssh", *dirigent_messung.SSH_OPTIONEN, "--", alias, ZIEL_BEFEHL], text)
        except Exception as exc:
            dd._log({"schluessel": "lagebild"}, {"art": "verteilen"},
                    f"fehler: Kopie nach {name} ({alias}): {type(exc).__name__}", jetzt)

# --- Anzeige (`dirigent.py lage`) -------------------------------------------------

def hinweis(daten, jetzt: float) -> "str | None":
    """Zeile unter dem Kopf: fehlt, unlesbar, veraltet (ab 6 Min), Dienst steht (ab 15 Min)."""
    if daten is None:
        return "Kein Lagebild vorhanden"
    z = daten.get("zeitpunkt") if isinstance(daten, dict) else None
    if not isinstance(z, (int, float)):
        return "Lagebild nicht lesbar"
    alter = jetzt - z
    if alter >= STEHT_S:
        return f"Dienst steht, Stand vor {int(alter // 60)} Min"
    return f"VERALTET, Stand vor {int(alter // 60)} Min" if alter >= VERALTET_S else None


def _uhr(t) -> str:
    return time.strftime("%H:%M", time.localtime(t)) if isinstance(t, (int, float)) else "?"


def _zeile_text(z: dict, jetzt: float) -> str:
    zustand, warten = str(z.get("zustand")), ", ".join(map(str, z.get("wartet_auf") or []))
    text = TEXTE.get(zustand, zustand)
    fremd = z.get("fremde_vorgaenger")  # F021: nur die fremden; alte Zeilen ohne Feld: alle
    fremd = ", ".join(map(str, fremd)) if isinstance(fremd, list) and fremd else warten
    if zustand == "haengt_fest" and fremd:
        text = f"hängt fest: {fremd} gehört zu keinem Vorhaben"
    elif zustand == "wartet" and warten:
        text = f"wartet auf {warten}"
    seit = z.get("seit")
    teile = [z.get("phase"), z.get("modell"), z.get("rechner"), z.get("grund"),
             f"seit {int((jetzt - seit) // 60)} Min" if isinstance(seit, (int, float)) else None]
    rest = " · ".join(str(t) for t in teile if t)
    return (f"  {z.get('kennung')} {z.get('repo')} #{z.get('n')} {z.get('titel') or ''}"
            f": {text}" + (f" ({rest})" if rest else ""))


def anzeige(daten: dict, jetzt: float) -> list:
    aus = [f"Lagebild, Stand {_uhr(daten.get('zeitpunkt'))}"] + \
        [h for h in [hinweis(daten, jetzt)] if h]
    rechner_text = [f"{r.get('name')} nicht erreichbar" if r.get("erreichbar") is False
                    else f"{r.get('name')} unbekannt" if r.get("frei") is None  # F017
                    else f"{r.get('name')} {r.get('frei')} von {r.get('plaetze')} frei"
                    for r in daten.get("rechner") or [] if isinstance(r, dict)]
    if rechner_text:
        aus.append("Rechner: " + ", ".join(rechner_text))
    for v in (v for v in daten.get("vorhaben") or [] if isinstance(v, dict)):
        kopf = str(v.get("titel") or v.get("schluessel"))
        if v.get("ausfall"):
            kopf += f" (Ausfall, Stand {_uhr(v.get('zeitpunkt'))})"
        elif v.get("neu"):  # #1098
            kopf += f" ({NEU_TEXT})"
        if v.get("angehalten"):
            kopf += " (angehalten)"
        aus += ["", kopf] + [_zeile_text(z, jetzt) for z in v.get("zeilen") or []
                             if isinstance(z, dict)]
    ereignisse = [e for e in daten.get("ereignisse") or [] if isinstance(e, dict)][-5:]
    if ereignisse:
        aus += ["", "Letzte Ereignisse:"] + [
            f"  {_uhr(e.get('zeitpunkt'))} {e.get('art')} {e.get('aufgabe') or e.get('vorhaben')}"
            for e in ereignisse]
    return aus


def lage_cli(args: list) -> int:
    """`lage [--json]`: nur die Datei, keine Abfrage. Exit 1 ohne lesbares Lagebild; eine
    kaputte Datei endet nie mit Traceback (F009)."""
    import dirigent_dienst as dd
    pfad = dd.ordner() / DATEI
    if not pfad.exists():
        print(hinweis(None, time.time()))
        return 1
    try:
        text = pfad.read_text(encoding="utf-8")
        daten = text if "--json" in args else json.loads(text)
        ausgabe = text.rstrip("\n") if "--json" in args else "\n".join(anzeige(daten, time.time()))
    except Exception:
        print("Lagebild nicht lesbar")
        return 1
    print(ausgabe)
    return 0
