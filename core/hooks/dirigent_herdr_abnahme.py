"""Abnahme je geschlossener Aufgabe im neuen Dirigenten (#1152). Der Stand steht nur in
GitHub-Kommentaren (Marker in der ersten Zeile, nur Autoren mit Schreibrecht); eine frische
Prüfsitzung prüft das Ziel, nicht erreicht öffnet einmal wieder, beim zweiten Mal entscheidet
der PO. Siehe docs/dirigent.md, Abschnitt „Abnahme“."""
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_abnahme as da  # noqa: E402
import dirigent_dienst as dd  # noqa: E402
import dirigent_herdr_plaetze as dhp  # noqa: E402
import dirigent_rechner  # noqa: E402
import dirigent_registrierung as dr  # noqa: E402

ERGEBNIS_FRIST_S = 30 * 60
L_PRUEF, L_EPIC = "openspec.dirigent_pruefung", "openspec.dirigent_epic"
_MARKEN = (("Abnahme: Stichtag", "stichtag"), ("Abnahme: Start", "start"),
           ("Abnahme: wieder geöffnet", "wieder"), ("Abnahme: PO entscheidet", "po"),
           ("Abnahme: neu", "neu"), ("Abnahme: zurückgestellt", "zurueck"))


# --- Austauschbare gh-Stellen (im Test ersetzt) ----------------------------------------

def issue_lesen(repo: str, n: int) -> dict:
    d = da._gh_json(["issue", "view", str(int(n)), "--json",
                     "state,stateReason,closedAt,labels"], repo) or {}
    if not d.get("state") or (str(d["state"]).lower() == "closed" and not d.get("closedAt")):
        raise RuntimeError(f"#{n}: gh-Antwort ohne state oder closedAt")
    return {"state": str(d.get("state") or "").lower(),
            "grund": str(d.get("stateReason") or "").lower() or None,
            "closed_at": da._ts(d.get("closedAt")),
            "labels": [x.get("name") for x in d.get("labels") or [] if isinstance(x, dict)]}


kommentare_lesen, oeffnen, freigeben = da.kommentare, da.issue_oeffnen, dr._freigeben


def kommentieren(repo: str, n: int, text: str) -> bool:
    return dd.issue_kommentar(repo, n, text)[0]


def auftrag(repo: str, n: int) -> str:
    return (da.auftrag_text(repo, n, False) + "\n\nIst der Nachweis erst ab einem Zeitpunkt "
            "möglich, kommentiere statt eines Urteils als erste Zeile `Abnahme: warten bis "
            "<ISO-Zeit mit Zone>` (z. B. `Abnahme: warten bis 2026-12-19T07:45:00+01:00`).")


# --- Reiner Stand ----------------------------------------------------------------------

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _marken(kommentare: list) -> list:
    """[(Art, GitHub-Zeit)] der Marker von Autoren mit Schreibrecht."""
    out = []
    for k in kommentare or []:
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        erste = (str(k.get("text") or "").strip().splitlines() or [""])[0].strip()
        if str(k.get("rolle") or "").upper() not in da.SCHREIBRECHT:
            continue
        out += [(art, zeit) for vor, art in _MARKEN if erste == vor or erste.startswith(vor + " ")]
    return out


_WARTEN = "Abnahme: warten bis "


def _warten_bis(kommentare: list, ab: float) -> "tuple | None":
    """(Zeitpunkt, Originaltext) des juengsten gueltigen Warte-Kommentars nach `ab` (#1189)."""
    best = None
    for k in kommentare or []:
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        erste = (str(k.get("text") or "").strip().splitlines() or [""])[0].strip()
        if (zeit <= ab or str(k.get("rolle") or "").upper() not in da.SCHREIBRECHT
                or not erste.startswith(_WARTEN)):
            continue
        text = erste[len(_WARTEN):].strip()
        try:
            bis = datetime.fromisoformat(text)
        except ValueError:
            continue
        if bis.tzinfo is not None and (best is None or zeit >= best[0]):
            best = (zeit, bis.timestamp(), text)
    return best[1:] if best else None


def _auswerten(iss: dict, kommentare: list, stichtag: float, jetzt: "float | None" = None) -> tuple:
    """(Stand, Urteil "erreicht"|"nicht_erreicht"|None, Startmarke) nach den Regeln der Spec."""
    if iss.get("state") != "closed" or iss.get("grund") == "not_planned":
        return None, None, None
    m = _marken(kommentare)
    zeiten = lambda art, ab: [z for a, z in m if a == art and z > ab]  # noqa: E731
    neu = max(zeiten("neu", float("-inf")), default=float("-inf"))
    zu = float(iss.get("closed_at") or 0)
    if "status:deferred" in (iss.get("labels") or []) or zeiten("zurueck", neu) or zu < stichtag:
        return None, None, None
    p = max(zeiten("po", neu), default=None)
    if p is not None:
        return (None if zu > p else "po"), None, None
    s, w = max(zeiten("start", neu), default=None), zeiten("wieder", neu)
    if s is not None and zu > s and not [x for x in w if x > s]:
        return None, None, s  # der PO hat waehrend der Pruefung geschlossen (#1068)
    if s is not None and s >= zu:  # Gleichstand: Pruefung zu dieser Schliessung
        erg = da.ergebnis(kommentare, s)
        wert = erg[0] if erg else None
        warten = None if wert else _warten_bis(kommentare, s)
        if warten:  # #1189: Nachweis erst ab dem Zeitpunkt moeglich
            jetzt = time.time() if jetzt is None else jetzt
            return ("wartet" if jetzt < warten[0] else "pruefen"), None, s
        if wert == "erreicht":
            return "erreicht", wert, s
        return ("po" if wert and [x for x in w if x < s] else "laeuft"), wert, s
    if [x for x in w if x > zu]:
        return "laeuft", "nicht_erreicht", s  # Kommentar steht, Oeffnen scheiterte
    return "pruefen", None, s


def abnahme_stand(issue_daten: dict, kommentare: list, stichtag: float, jetzt: float):
    """None (zaehlt als erledigt), "pruefen", "laeuft", "wartet", "erreicht" oder "po"."""
    return _auswerten(issue_daten, kommentare, stichtag, jetzt)[0]


# --- Runde -----------------------------------------------------------------------------

def _stichtag(repo: str, epic: int, zustand: dict, jetzt: float) -> "float | None":
    if "stichtag" not in zustand:
        lesen = lambda: [z for a, z in _marken(kommentare_lesen(repo, epic))  # noqa: E731
                         if a == "stichtag"]
        zeiten = lesen()
        if not zeiten:
            if not kommentieren(repo, epic, f"Abnahme: Stichtag {_iso(jetzt)}"):
                return None
            zeiten = lesen()  # GitHub-Zeit (createdAt) statt lokaler Uhr
        if not zeiten:
            raise RuntimeError("Stichtag nach dem Schreiben nicht lesbar")
        zustand["stichtag"] = min(zeiten)
    return zustand["stichtag"]


def anhaengen(repo: str, epic: int, soll: list, zustand: dict, jetzt: float) -> dict:
    """`abnahme` an geschlossene Aufgaben haengen; {n: Lage}. Wirft bei jedem gh-Fehler."""
    fest = zustand.setdefault("abnahme_fest", {})
    lage = {}
    for s in soll:
        n = s["n"]
        if s.get("fremd"):  # #1090: fremder Teil gleicher Nummer beruehrt die eigene nicht
            continue
        if s.get("status") != "closed":
            fest.pop(n, None)
        elif n in fest:
            s["abnahme"] = fest[n]
        else:
            stichtag = _stichtag(repo, epic, zustand, jetzt)
            if stichtag is None:
                raise RuntimeError("Stichtag im Epic nicht schreibbar")
            iss, komm = issue_lesen(repo, n), kommentare_lesen(repo, n)
            stand, wert, start = _auswerten(iss, komm, stichtag, jetzt)
            s["abnahme"] = stand
            urteil = [float(k["zeit"]) for k in komm
                      if start is not None and da.ergebnis([k], start)]
            lage[n] = {"stand": stand, "wert": wert, "start": start, "komm": komm,
                       "urteil_zeit": max(urteil, default=float("-inf")),
                       "bis": stand == "wartet" and _warten_bis(komm, start)[1]}
            zu = float(iss.get("closed_at") or 0)
            if stand == "erreicht" or (stand is None and (
                    iss.get("grund") == "not_planned" or zu < stichtag)):
                fest[n] = stand  # endgueltig: spart gh-Aufrufe bis zum Neustart
    return lage


def _sitzungen(dh, repo: str, epic: int, terms: list, lage: dict, fest: dict, jetzt: float,
               out: list) -> set:
    """Pruefsitzungen beenden, wenn faellig; Aufgaben mit danach noch lebender Pruefsitzung."""
    lebend = set()
    for info in terms:
        lab = info["labels"]
        m = re.fullmatch(rf"{re.escape(repo)}#(\d+)", str(lab.get(L_PRUEF) or ""))
        if not m or lab.get(L_EPIC) != f"{repo}#{epic}":
            continue
        n = int(m.group(1))
        x = lage.get(n) or {"stand": fest.get(n), "urteil_zeit": float("-inf"),
                            "wert": "erreicht" if fest.get(n) == "erreicht" else None}
        stand, wert = x["stand"], x["wert"]
        ruhig = (dh.fertig({"status": "closed"}, info, jetzt)  # Ruhe auch seit dem Urteil
                 and jetzt - x["urteil_zeit"] >= dh.RUHE_S)
        grund = ("hinfällig" if not wert and stand in (None, "po")
                 else "Urteil liegt vor" if (wert or stand == "wartet") and ruhig
                 else None if stand == "wartet"
                 else "stumm" if dh._stumm(info, jetzt) else None)
        res = dh._hc(["kill", info.get("address")]) if grund else None
        if res is None or res[0] != 0:
            lebend.add(n)
            continue
        out.append(f"#{n}: Prüfsitzung {info.get('address')} beendet ({grund})")
    return lebend


def _wiederoeffnen(repo: str, n: int, stichtag: float, komm: list, zustand: dict, jetzt: float,
                   out: list) -> bool:
    """Erstes „nicht erreicht“: True geoeffnet, False nicht mehr noetig; wirft bei Fehlern."""
    iss = issue_lesen(repo, n)  # #1068: vor jedem Oeffnen neu lesen
    stand, wert, _ = _auswerten(iss, komm, stichtag)
    if stand != "laeuft" or wert != "nicht_erreicht":
        return False
    freigeben(repo, n, jetzt)  # wirft bei gh-Fehlern: dann wird nichts geoeffnet
    neu = max([z for a, z in _marken(komm) if a == "neu"], default=float("-inf"))
    zu = float(iss.get("closed_at") or 0)
    if not [z for a, z in _marken(komm) if a == "wieder" and z > max(zu, neu)]:
        if not kommentieren(repo, n, "Abnahme: wieder geöffnet"):
            raise RuntimeError(f"Kommentar „wieder geöffnet“ an #{n} nicht geschrieben")
    ok, text = oeffnen(repo, n)
    if not ok:
        raise RuntimeError(f"Wiederöffnen von #{n} gescheitert: {text}")
    zustand.setdefault("starts", {})[n] = 0
    zustand.setdefault("aufgegeben", set()).discard(n)
    out.append(f"#{n}: Abnahme nicht erreicht, Issue wieder geöffnet")
    return True


def _starten(dh, repo: str, epic: int, n: int, terms: list, jetzt: float, out: list) -> None:
    """Startmarke schreiben (wirft, wenn das scheitert), dann Pruefsitzung per `hc run`;
    #1111: im Ordner des Repos laut rechner.json (ohne Ordner: wirft, startet nichts)."""
    cfg = dirigent_rechner.laden()
    ordner = dhp.arbeitsordner(repo, dirigent_rechner.eigener(cfg), cfg)
    if not ordner:
        raise RuntimeError(f"kein Ordner fuer {repo} auf diesem Rechner")
    if not kommentieren(repo, n, f"Abnahme: Start {_iso(jetzt)}"):
        raise RuntimeError(f"Startmarke an #{n} nicht geschrieben")
    ich = next((t for t in terms if t.get("address") == os.environ.get("HC_TERMINAL_ID")), {})
    labels = [f"{L_PRUEF}={repo}#{n}", f"{L_EPIC}={repo}#{epic}"]
    space = ich.get("labels", {}).get("herdr.space")
    labels += [f"herdr.space={space}"] if space else []
    res = dh._hc(["run", "--bg", "--no-parent", "--outlive-parent", "--no-notify",
                  "--cwd", ordner, *[x for lab in labels for x in ("--label", lab)],
                  "--", "claude", auftrag(repo, n)])
    ok = res is not None and res[0] == 0
    out.append(f"#{n}: Prüfsitzung " + ("gestartet" if ok else "nicht gestartet (hc run)"))


def _gruende(lage: dict, lebend: set, jetzt: float) -> list:
    out = []
    for n, x in lage.items():
        if x["stand"] == "po":
            out.append(f"#{n} wurde zweimal nicht erreicht, der Dirigent öffnet es nicht noch "
                       "einmal. Kommentiere im Issue `Abnahme: neu`, um einen neuen Anlauf zu "
                       "starten, oder schließe es selbst.")
        elif x["stand"] == "wartet":
            out.append(f"Abnahme von #{n} wartet bis {x['bis']}")
        elif (x["stand"] == "laeuft" and not x["wert"] and x["start"] is not None
              and n not in lebend and jetzt - x["start"] >= ERGEBNIS_FRIST_S):
            out.append(f"Abnahme von #{n} ohne Ergebnis: die Prüfsitzung endete ohne Urteil. "
                       "Kommentiere im Issue `Abnahme: neu`, um sie neu zu starten.")
    return out


def schritt(dh, repo, epic, soll, terms, belegt, lokal_frei, zustand, jetzt,
            out) -> "bool | None":
    """Abnahme einer Runde; None = nicht pruefbar (nichts starten), sonst True, wenn eine
    Pruefsitzung lebt oder startet. `lokal_frei()`: ist auf dem eigenen Rechner ein Platz frei
    (#1153: die Pruefsitzung laeuft lokal und belegt dort einen Platz)?"""
    try:
        lage = anhaengen(repo, epic, soll, zustand, jetzt)
        lebend = _sitzungen(dh, repo, epic, terms, lage, zustand["abnahme_fest"], jetzt, out)
        eigene = [s for s in soll if not s.get("fremd")]  # #1090: wie `anhaengen`
        for s in eigene:
            x = lage.get(s["n"], {})
            if x.get("stand") == "po" and x["wert"]:
                kommentieren(repo, s["n"], "Abnahme: PO entscheidet")
            elif (x.get("wert") == "nicht_erreicht" and s["n"] not in lebend | belegt
                  and _wiederoeffnen(repo, s["n"], zustand["stichtag"], x["komm"], zustand,
                                     jetzt, out)):
                s.update(status="open", abnahme=None)
        zustand["abnahme_gruende"] = _gruende(lage, lebend, jetzt)
        if lebend:
            return True
        for s in eigene:
            if s.get("abnahme") == "pruefen":
                if not lokal_frei():
                    return False
                _starten(dh, repo, epic, s["n"], terms, jetzt, out)
                s["abnahme"] = "laeuft"
                return True
        return False
    except Exception as exc:
        out.append(f"Abnahme nicht prüfbar ({str(exc)[:120]}): diese Runde öffnet und startet "
                   "nichts")
        return None
