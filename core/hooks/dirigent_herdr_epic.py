"""Fertiges Epic prüfen und vorstellen im neuen Dirigenten (#1188). Sind alle Aufgaben
abgenommen, prüft eine frische Sitzung das Ziel des Epics am laufenden Stand; der PO bestätigt,
erst dann schließt der Dirigent das Epic. Der Stand steht nur in Kommentaren des Epics (Marker in
der ersten Zeile, nur Autoren mit Schreibrecht). Siehe docs/dirigent.md, „Epic vorstellen“."""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_abnahme as da  # noqa: E402
import dirigent_dienst as dd  # noqa: E402

ERGEBNIS_FRIST_S = 30 * 60
L_PRUEF = "openspec.dirigent_epic_pruefung"
_MARKEN = (("Epic: Start", "start"), ("Epic: erreicht", "erreicht"),
           ("Epic: nicht erreicht", "nicht"), ("Epic: bestätigt", "bestaetigt"),
           ("Epic: zurückgestellt", "zurueck"), ("Epic: neu", "neu"),
           ("Epic: abgeschlossen", "abgeschlossen"))


# --- Austauschbare gh-Stellen (im Test ersetzt) ----------------------------------------

def epic_lesen(repo: str, n: int) -> dict:
    d = da._gh_json(["issue", "view", str(int(n)), "--json", "state,labels"], repo) or {}
    if not d.get("state"):
        raise RuntimeError(f"#{n}: gh-Antwort ohne state")
    return {"state": str(d["state"]).lower(),
            "labels": [x.get("name") for x in d.get("labels") or [] if isinstance(x, dict)]}


kommentare_lesen = da.kommentare


def kommentieren(repo: str, n: int, text: str) -> bool:
    return dd.issue_kommentar(repo, n, text)[0]


def schliessen(repo: str, n: int) -> "tuple[bool, str]":
    res = da._gh(["issue", "close", str(int(n))], repo)
    if res.returncode == 0:
        return True, "ok"
    zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
    return False, f"gh Exit {res.returncode}: {zeile[:150]}"


def auftrag(repo: str, n: int) -> str:
    return (f"Prüfung des Epics {repo}#{n} im Auftrag des Dirigenten: alle Aufgaben sind "
            f"abgenommen. Lies Ziel und „Fertig, wenn“ des Epics (gh issue view {n} --comments) "
            "und prüfe, ob das Ziel am laufenden Stand erreicht ist, nicht an Phase oder "
            "Testlauf. Setze nichts um, öffne und schließe nichts, keine Aktion auf Geräten des "
            f"PO. Ergebnis: genau ein Kommentar im Epic (gh issue comment {n}), dessen erste "
            "Zeile genau 'Epic: erreicht' oder 'Epic: nicht erreicht' lautet, darunter der Beleg.")


# --- Reiner Stand ----------------------------------------------------------------------

def _marken(kommentare: list) -> list:
    """[(Art, GitHub-Zeit)] der Marker von Autoren mit Schreibrecht."""
    out = []
    for k in kommentare or []:
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        erste = (str(k.get("text") or "").strip().splitlines() or [""])[0].strip()
        if str(k.get("rolle") or "").upper() in da.SCHREIBRECHT:
            out += [(art, zeit) for vor, art in _MARKEN
                    if erste == vor or erste.startswith(vor + " ")]
    return out


def _auswerten(epic_daten: dict, kommentare: list) -> dict:
    """{"stand", "start", "urteil" (Zeit), "bestaetigt" (Zeit)} nach den sieben Regeln."""
    x = {"stand": None, "start": None, "urteil": None, "bestaetigt": None}
    if str(epic_daten.get("state") or "").lower() == "closed":
        return dict(x, stand="zu")
    m = _marken(kommentare)
    nach = lambda arten, ab: [z for a, z in m if a in arten and z > ab]  # noqa: E731
    neu = max(nach(("neu",), float("-inf")), default=float("-inf"))
    if "status:deferred" in (epic_daten.get("labels") or []) or nach(("zurueck",), neu):
        return dict(x, stand="ruhend")
    s = max(nach(("start",), neu), default=None)
    if s is None:
        return dict(x, stand="pruefen")
    urteile = sorted((z, a) for a, z in m if a in ("erreicht", "nicht") and z > s)
    if not urteile:
        return dict(x, stand="laeuft", start=s)
    u, art = urteile[-1]
    b = max(nach(("bestaetigt",), u), default=None)
    stand = ("po_nicht_erreicht" if art == "nicht"
             else "bestaetigt" if b is not None else "po_bestaetigen")
    return {"stand": stand, "start": s, "urteil": u, "bestaetigt": b,
            "abgeschlossen": b is not None and bool(nach(("abgeschlossen",), b))}


def epic_stand(epic_daten: dict, kommentare: list) -> str:
    """"zu", "ruhend", "bestaetigt", "po_bestaetigen", "po_nicht_erreicht", "laeuft",
    "pruefen"; gilt erst, wenn alle Aufgaben fertig sind."""
    return _auswerten(epic_daten, kommentare)["stand"]


# --- Runde -----------------------------------------------------------------------------

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _sitzungen(dh, repo: str, epic: int, terms: list, x: dict, jetzt: float, out: list) -> bool:
    """Prüfsitzungen beenden, wenn fällig; True, wenn danach noch eine lebt."""
    lebend = False
    for info in terms:
        if info["labels"].get(L_PRUEF) != f"{repo}#{epic}":
            continue
        u = x["urteil"]
        ruhig = (u is not None and dh.fertig({"status": "closed"}, info, jetzt)
                 and jetzt - u >= dh.RUHE_S)
        grund = ("hinfällig" if x["stand"] in ("zu", "ruhend")
                 else "Urteil liegt vor" if ruhig
                 else "stumm" if dh._stumm(info, jetzt) else None)
        res = dh._hc(["kill", info.get("address")]) if grund else None
        if res is None or res[0] != 0:
            lebend = True
            continue
        out.append(f"Epic #{epic}: Prüfsitzung {info.get('address')} beendet ({grund})")
    return lebend


def _starten(dh, repo: str, epic: int, terms: list, jetzt: float, out: list) -> None:
    """Startmarke schreiben (wirft, wenn das scheitert), dann Prüfsitzung per `hc run`."""
    if not kommentieren(repo, epic, f"Epic: Start {_iso(jetzt)}"):
        raise RuntimeError(f"Startmarke an #{epic} nicht geschrieben")
    ich = next((t for t in terms if t.get("address") == os.environ.get("HC_TERMINAL_ID")), {})
    labels = [f"{L_PRUEF}={repo}#{epic}"]
    space = ich.get("labels", {}).get("herdr.space")
    labels += [f"herdr.space={space}"] if space else []
    res = dh._hc(["run", "--bg", "--no-parent", "--outlive-parent", "--no-notify",
                  "--cwd", dd.repo_ordner(repo), *[x for lab in labels for x in ("--label", lab)],
                  "--", "claude", auftrag(repo, epic)])
    ok = res is not None and res[0] == 0
    out.append(f"Epic #{epic}: Prüfsitzung " + ("gestartet" if ok else "nicht gestartet (hc run)"))


def _abschliessen(repo: str, epic: int, x: dict, zustand: dict, out: list) -> None:
    """`Epic: abgeschlossen` (nur einmal), dann schließen; wirft bei jedem gh-Fehler."""
    if not x.get("abgeschlossen") and not kommentieren(repo, epic, "Epic: abgeschlossen"):
        raise RuntimeError(f"Kommentar „abgeschlossen“ an #{epic} nicht geschrieben")
    ok, text = schliessen(repo, epic)
    if not ok:
        raise RuntimeError(f"Schließen von #{epic} gescheitert: {text}")
    zustand["epic_ende"] = "Epic bestätigt und geschlossen"
    out.append(f"Epic #{epic}: bestätigt, abgeschlossen und geschlossen")


def _grund(epic: int, x: dict, lebend: bool, jetzt: float) -> list:
    if x["stand"] == "po_bestaetigen":
        return [f"Epic #{epic}: Das Ziel ist am laufenden Stand erreicht, Beleg steht im Epic. "
                "Bestätige mit `Epic: bestätigt`."]
    if x["stand"] == "po_nicht_erreicht":
        return [f"Epic #{epic}: Ziel nicht erreicht (siehe Beleg im Epic). Füge Aufgaben hinzu "
                "und kommentiere `Epic: neu`, oder schließe das Epic selbst."]
    if x["stand"] == "laeuft" and not lebend and jetzt - x["start"] >= ERGEBNIS_FRIST_S:
        return [f"Epic #{epic}: Prüfung des Epics ohne Ergebnis, die Prüfsitzung endete ohne "
                "Urteil. Kommentiere `Epic: neu`, um sie neu zu starten."]
    return []


def schritt(dh, repo, epic, soll, terms, belegt, lokal_frei, zustand, jetzt, out) -> None:
    """Epic-Prüfung einer Runde (nur bei `zustand["fertig"]`); setzt `zustand["epic_ende"]`
    und `zustand["epic_gruende"]`. Jeder gh-Fehler: nicht prüfbar, eine Meldungszeile."""
    zustand["epic_gruende"] = []
    if zustand.get("epic_ende"):
        return
    try:
        x = _auswerten(epic_lesen(repo, epic), kommentare_lesen(repo, epic))
        lebend = _sitzungen(dh, repo, epic, terms, x, jetzt, out)
        if x["stand"] == "zu":
            zustand["epic_ende"] = "Epic geschlossen"
        elif x["stand"] == "ruhend":
            zustand["epic_ende"] = "Epic zurückgestellt"
        elif x["stand"] == "pruefen" and not lebend and lokal_frei():
            _starten(dh, repo, epic, terms, jetzt, out)
        elif x["stand"] == "bestaetigt":
            _abschliessen(repo, epic, x, zustand, out)
        zustand["epic_gruende"] = _grund(epic, x, lebend, jetzt)
    except Exception as exc:
        out.append(f"Epic nicht prüfbar ({str(exc)[:120]}): diese Runde startet, schreibt und "
                   "schließt nichts")
