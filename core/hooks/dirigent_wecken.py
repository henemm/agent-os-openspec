#!/usr/bin/env python3
"""Leitstand wecken (#1099). Kein Hook (nicht in hooks.json): `dirigent_dienst.run` ruft
`lauf` am Ende jedes Laufs, nachdem `lagebild.json` geschrieben ist.

Wichtig sind nur: eine Aufgabe eines angemeldeten Vorhabens wartet auf den PO, haengt fest
oder ist fertig, oder ein Vorhaben ist fertig (abgemeldet mit Nachweis). Jede Adresse
(Terminal der Herdr-App oder Bereich im alten herdr), deren Vorhaben betroffen ist, bekommt
eine gebuendelte Nachricht, sobald ihre Sitzung ruht und die Eingabezeile leer ist. Der
Merker `geweckt.json` wird vor dem Senden geschrieben; nur eine eindeutige Ablehnung nimmt
ihn zurueck. Was der #1097-Hook an derselben Adresse schon gezeigt hat (`gezeigt/`), weckt
nicht mehr. Im Zweifel wird nicht gesendet. Wirft nie.
"""

import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MERKER = "geweckt.json"
GEZEIGT = "gezeigt"
FELDER = ("bekannt", "offen", "vorhaben", "stoerung")
TEXT_MAX = 600
TITEL_MAX = 80
STOERUNG_GLEICH_S = 30 * 60
FERTIG_S = 24 * 3600
BEKANNT_S = 7 * 24 * 3600
SENDEN_TIMEOUT_S = 15
RUHT = ("idle", "done")
WICHTIG = {"wartet_auf_po": "wartet auf PO", "haengt_fest": "Störung", "fertig": "fertig"}
BITTE = " Bitte melde das dem PO kurz und tu sonst nichts weiter."
_STEUER = re.compile(r"\x1b\[[0-9;:?]*[A-Za-z]|[\x00-\x1f\x7f-\x9f]+")


def _log(adresse, ergebnis: str, jetzt: float, ids=()) -> None:
    import dirigent_dienst as dd
    dd._log({"schluessel": "wecken"}, {"art": "wecken", "an": adresse, "ereignisse": list(ids)},
            ergebnis, jetzt)


def _adresse(auftrag: dict) -> "str | None":
    for feld in ("terminal", "bereich"):
        if isinstance(auftrag.get(feld), str) and auftrag[feld]:
            return f"{feld}:{auftrag[feld]}"
    return None


def _zahl(wert) -> bool:
    return isinstance(wert, (int, float)) and not isinstance(wert, bool)


def _merker() -> "dict | None":
    """Merker oder None, wenn er fehlt oder in irgendeinem Teil nicht passt (F008)."""
    import dirigent_dienst as dd
    d = dd._lesen(MERKER, None)
    if not (isinstance(d, dict) and all(isinstance(d.get(f), dict) for f in FELDER)):
        return None
    ok = all(_zahl(t) for t in list(d["bekannt"].values()) + list(d["stoerung"].values()))
    ok = ok and all(isinstance(v, dict) for v in d["vorhaben"].values())
    ok = ok and all(isinstance(e, dict) and isinstance(e.get("ziele"), dict) and _zahl(
        e.get("zeit")) and e.get("zustand") in (*WICHTIG, "vorhaben") for e in d["offen"].values())
    return d if ok else None


def _aktuell(daten: dict, auftraege: list) -> "tuple[dict, dict]":
    """({Ereignis-Id: Ereignis mit allen betroffenen Vorhaben}, {Schluessel: Vorhaben}).
    Eine Aufgabe in mehreren Vorhaben ist ein Ereignis (Beginn: fruehestes `seit`)."""
    adressen = {a["schluessel"]: _adresse(a) for a in auftraege}
    vorhaben, zeilen, beginn = {}, [], {}
    liste = daten.get("vorhaben") if isinstance(daten.get("vorhaben"), list) else []
    for v in (v for v in liste if isinstance(v, dict) and v.get("schluessel") in adressen):
        s = v["schluessel"]
        vorhaben[s] = {"titel": str(v.get("titel") or s), "adresse": adressen[s],
                       "ok": not v.get("ausfall")}
        zeilen += [(s, z) for z in (v.get("zeilen") if isinstance(v.get("zeilen"), list)
                                    else []) if isinstance(z, dict) and z.get("zustand") in WICHTIG]
    for _, z in zeilen:
        k = (f"{z.get('repo')}#{z.get('n')}", z["zustand"])
        beginn[k] = min([t for t in (beginn.get(k), z.get("seit")) if _zahl(t)], default=None)
    ev = {}
    for s, z in zeilen:
        k = (f"{z.get('repo')}#{z.get('n')}", z["zustand"])
        e = ev.setdefault(f"{k[0]}|{k[1]}|{beginn[k]}", {
            "aufgabe": k[0], "schluessel": f"{z.get('kennung')}|{k[0]}", "n": z.get("n"),
            "titel": str(z.get("titel") or ""), "zustand": k[1], "seit": beginn[k],
            "vorhaben": []})
        e["vorhaben"].append(s)
    return ev, vorhaben


def _vorhaben_fertig(m: dict, vorhaben: dict, daten: dict, jetzt: float) -> set:
    """Abgemeldete Vorhaben mit Nachweis vormerken (an die zuletzt bekannte Adresse);
    liefert die frischen Vorhaben: neu oder noch nie erfolgreich gelesen (F005)."""
    import dirigent_sitzung as ds
    nachweis = ds._nachweise(daten)
    for s, alt in list(m["vorhaben"].items()):
        if s in vorhaben:
            continue
        del m["vorhaben"][s]
        t = nachweis.get(s, float("-inf"))
        if alt.get("adresse") and t >= ds._zeit(alt.get("seit")):
            m["offen"][f"vorhaben|{s}"] = {"titel": alt.get("titel"), "zustand": "vorhaben",
                                           "seit": t, "zeit": jetzt, "ziele": {s: alt["adresse"]}}
    frisch = {s for s in vorhaben if not m["vorhaben"].get(s, {}).get("ok")}
    for s, v in vorhaben.items():
        alt = m["vorhaben"].get(s, {})
        m["vorhaben"][s] = dict(v, seit=alt.get("seit", jetzt), ok=bool(alt.get("ok") or v["ok"]))
    return frisch


def _fortschreiben(m: dict, ev: dict, frisch: set, jetzt: float) -> None:
    for i, e in ev.items():
        if i in m["bekannt"]:
            continue
        m["bekannt"][i] = jetzt
        ende = m["stoerung"].get(e["aufgabe"]) if e["zustand"] == "haengt_fest" else None
        gleich = _zahl(ende) and jetzt - ende <= STOERUNG_GLEICH_S
        ziele = {s: m["vorhaben"][s]["adresse"] for s in e["vorhaben"]
                 if s not in frisch and m["vorhaben"][s]["adresse"]}
        if ziele and not gleich:
            m["offen"][i] = dict(e, zeit=jetzt, ziele=ziele)
    m["stoerung"].update({e["aufgabe"]: jetzt for e in ev.values()
                          if e["zustand"] == "haengt_fest"})
    for i, e in list(m["offen"].items()):
        dauerhaft = e["zustand"] in ("fertig", "vorhaben")
        if (dauerhaft and jetzt - e["zeit"] > FERTIG_S) or (not dauerhaft and i not in ev):
            del m["offen"][i]
            continue
        e["ziele"] = {s: m["vorhaben"].get(s, {}).get("adresse") or a  # F003: letzte Anmeldung
                      for s, a in e["ziele"].items()}
    m["bekannt"] = {i: t for i, t in m["bekannt"].items() if i in ev or jetzt - t < BEKANNT_S}
    m["stoerung"] = {a: t for a, t in m["stoerung"].items() if jetzt - t <= STOERUNG_GLEICH_S}


def _vermerk_pfad(adresse: str) -> Path:
    import dirigent_dienst as dd
    return dd.ordner() / GEZEIGT / (re.sub(r"[^A-Za-z0-9_-]", "_", adresse)[:100] + ".json")


def _vermerk(adresse: str) -> dict:
    try:
        daten = json.loads(_vermerk_pfad(adresse).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: t for k, t in daten.items() if _zahl(t)} if isinstance(daten, dict) else {}


def vermerken(adresse: str, gezeigt: list, jetzt: float) -> None:
    """Fuer den #1097-Hook: an `adresse` wirklich angezeigte Eintraege `<Schluessel>|<Zustand>`
    (Vorhaben fertig: `<Vorhaben>|vorhaben`) mit Zeit merken. Wirft nie."""
    if not gezeigt:
        return
    try:
        stand = {k: t for k, t in _vermerk(adresse).items() if jetzt - t < BEKANNT_S}
        stand.update(dict.fromkeys(gezeigt, jetzt))
        pfad = _vermerk_pfad(adresse)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        tmp = pfad.with_name(f".{pfad.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(stand, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, pfad)
    except Exception:
        pass


def _gezeigt(m: dict) -> None:
    """Was der Hook an derselben Adresse nach Beginn des Ereignisses gezeigt hat, entfaellt."""
    vermerke: dict = {}
    for i, e in list(m["offen"].items()):
        for s, adresse in list(e["ziele"].items()):
            v = vermerke.setdefault(adresse, _vermerk(adresse))
            k = f"{s}|vorhaben" if e["zustand"] == "vorhaben" else \
                f"{e.get('schluessel')}|{e['zustand']}"
            if k in v and (not _zahl(e.get("seit")) or v[k] >= e["seit"]):
                del e["ziele"][s]
        if not e["ziele"]:
            del m["offen"][i]


def _sauber(text) -> str:
    return " ".join(_STEUER.sub(" ", str(text or "")).split())[:TITEL_MAX]


def nachricht(eintraege: list) -> str:
    teile = [f"{_sauber(e.get('titel'))} (Vorhaben fertig)" if e.get("zustand") == "vorhaben"
             else f"#{e.get('n')} {_sauber(e.get('titel'))} ({WICHTIG[e['zustand']]})"
             for e in sorted(eintraege, key=lambda e: e.get("zeit", 0))]
    aus = "Dirigent:"
    for i, teil in enumerate(teile):
        rest = len(teile) - i - 1
        weiter = f" +{rest} weitere." if rest else ""
        if len(f"{aus} {teil};{weiter}{BITTE}") > TEXT_MAX:
            return f"{aus} +{len(teile) - i} weitere.{BITTE}"
        aus = f"{aus} {teil};"
    return aus + BITTE


def _hc_ziel(ident: str):
    import herdr_app
    import herdr_env
    import plugin_refresh as pr
    hc = herdr_env.hc_binary()
    if hc is None:
        return None, "hc fehlt"
    if not herdr_env._ID_RE.fullmatch(ident):
        return None, "ungueltiges Terminal"
    status = herdr_app.zustand(hc, ident)
    if status not in RUHT:
        return None, f"Sitzung {status}"
    if not pr.input_box_empty(herdr_app.bildschirm(hc, ident) or ""):  # F001
        return None, "Eingabezeile nicht leer oder nicht lesbar"
    bedingung = ["--if", "idle"] if status == "idle" else []
    return (lambda text: _hc_senden([hc, "send", *bedingung, ident, text])), ""


def _hc_senden(argv: list) -> str:
    try:
        res = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=SENDEN_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return "unklar: Zeitlimit"
    except Exception as exc:
        return f"abgelehnt: {type(exc).__name__}"
    return "ok" if res.returncode == 0 else f"abgelehnt: Exit {res.returncode}"


def _juengste(kandidaten: list) -> list:
    """Bei mehreren Sitzungen die mit dem juengsten Lesestand, sonst keine."""
    import dirigent_sitzung as ds
    zeiten = []
    for a in kandidaten:
        sitzung = a.get("agent_session")
        sitzung = sitzung.get("value") if isinstance(sitzung, dict) else sitzung
        stand = ds._lesestand(ds._lesestand_pfad(sitzung)) if sitzung else None
        zeiten.append(ds._zeit(stand.get("zeit")) if stand else float("-inf"))
    beste = max(zeiten, default=float("-inf"))
    treffer = [a for a, z in zip(kandidaten, zeiten) if z == beste]
    return treffer if beste != float("-inf") and len(treffer) == 1 else []


def _herdr_ziel(bereich: str):
    import herdr_bridge
    import plugin_refresh as pr
    binary = herdr_bridge._binary()
    if binary is None:
        return None, "herdr fehlt"
    herdr = pr.Herdr(binary)
    kandidaten = [a for a in herdr.agents() if a.get("agent") == "claude"
                  and a.get("workspace_id") == bereich and pr._valid_pane(a.get("pane_id"))]
    kandidaten = kandidaten if len(kandidaten) == 1 else _juengste(kandidaten)
    if len(kandidaten) != 1:
        return None, "keine eindeutige Sitzung"
    pane, status = kandidaten[0]["pane_id"], kandidaten[0].get("agent_status")
    if status not in RUHT:
        return None, f"Sitzung {status}"
    if not pr.input_box_empty(herdr.screen(pane)):
        return None, "Eingabezeile nicht leer"

    def senden(text: str) -> str:
        ok, grund = herdr_bridge.prompt_pane(pane, text)
        return "ok" if ok else ("unklar: " if "Zeitlimit" in grund else "abgelehnt: ") + grund
    return senden, ""


def _speichern(m: dict) -> bool:
    import dirigent_dienst as dd
    try:
        dd._schreiben(MERKER, m)
        return True
    except OSError:
        return False


def _senden(m: dict, jetzt: float) -> None:
    """Je Adresse eine Nachricht; jedes Ereignis darin genau einmal (F004)."""
    gruppen: dict = {}
    for i, e in m["offen"].items():
        for adresse in dict.fromkeys(e["ziele"].values()):
            gruppen.setdefault(adresse, []).append(i)
    for adresse, ids in gruppen.items():
        text = nachricht([m["offen"][i] for i in ids])
        art, _, wert = adresse.partition(":")
        senden, grund = _hc_ziel(wert) if art == "terminal" else _herdr_ziel(wert)
        if senden is None:
            _log(adresse, f"nicht gesendet: {grund}", jetzt, ids)
            continue
        vorher = copy.deepcopy(m["offen"])
        for i in ids:
            ziele = {s: a for s, a in m["offen"][i]["ziele"].items() if a != adresse}
            m["offen"][i]["ziele"] = ziele
            if not ziele:
                del m["offen"][i]
        if not _speichern(m):
            m["offen"] = vorher
            _log(adresse, "nicht gesendet: Merker nicht schreibbar", jetzt, ids)
            continue
        ergebnis = senden(text)
        if ergebnis.startswith("abgelehnt"):
            m["offen"] = vorher
            _speichern(m)
        _log(adresse, ergebnis, jetzt, ids)


def _lauf(jetzt: float) -> None:
    import dirigent_dienst as dd
    import dirigent_lagebild as dl
    daten = dd._lesen(dl.DATEI, None)
    if not isinstance(daten, dict):
        return
    m = _merker()
    neu = m is None
    if neu and (dd.ordner() / MERKER).exists():
        _log(None, "Merker unlesbar: neu angelegt, keine Altereignisse", jetzt)
    m = m or {f: {} for f in FELDER}
    ev, vorhaben = _aktuell(daten, dd.auftrag_list())
    frisch = _vorhaben_fertig(m, vorhaben, daten, jetzt)
    _fortschreiben(m, ev, frisch, jetzt)  # neuer Merker: alle Vorhaben frisch (AC-6)
    if m["offen"]:
        _gezeigt(m)
    _speichern(m)
    if m["offen"]:
        _senden(m, jetzt)


def lauf(jetzt: float) -> None:
    """Ein Weckdurchgang; wirft nie, Fehler landen in `dirigent.log`."""
    try:
        _lauf(jetzt)
    except Exception as exc:
        _log(None, f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
