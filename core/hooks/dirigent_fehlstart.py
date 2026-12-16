#!/usr/bin/env python3
"""Nicht angenommener Start gilt als gescheitert (#981), Regel ohne Modell.

Der Dienst merkt je eigenem Start Pane, Rechner, Repo und Issue (`merken`). In jedem Lauf
prueft `pruefen` die Vermerke der Issues des Auftrags: Ruht die Sitzung (`idle`/`done`) nach
`FRIST_S` ohne je ein Token getragen zu haben, ist das Issue offen und ohne Registrierung,
ist der Start gescheitert. Erster Fehlstart: Protokoll `fehler`, Bereich schliessen, neuer
Versuch erlaubt. Zweiter Fehlstart: ebenso schliessen, Stoerung `start_gescheitert` mit
Bildschirmauszug, kein weiterer Start (`gesperrt`) ohne Zeitablauf.
Der Vermerk faellt weg, sobald das Issue geschlossen ist, eine Sitzung den Start angenommen
hat (Token oder Registrierung) oder `frei` ihn aufhebt (`dirigent.py fehlstart frei`).
Unbekannte Antwort beim Schliessen oder Lesen: Vermerk bleibt, naechster Lauf.
Ruht die Sitzung am Nutzungslimit (#1012, F009), zaehlt das nicht: die Frist beginnt neu.
`frei` hebt auch den Start-Zaehler `starten|<repo>#<n>` in `wiederholungen.json` auf (F010).

Ablage `fehlstart.json`: `<repo>#<n>` -> {repo, n, rechner, pane, ts, fehl, gesperrt, auszug}.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "fehlstart.json"
FRIST_S = 5 * 60
RUHT = ("idle", "done")
AUSZUG_MAX = 600
STOERUNG = "start_gescheitert"
VERFALL_S = 24 * 3600  # F003: Vermerk ohne Sperre
_KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+)#(\d+)$")


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _ablage() -> dict:
    daten = _dd()._lesen(ABLAGE, {})
    return {k: e for k, e in daten.items() if isinstance(e, dict)} \
        if isinstance(daten, dict) else {}


def merken(repo, n, rechner, pane, jetzt: float) -> None:
    """Start vermerken; Zaehlung und Sperre eines frueheren Fehlstarts bleiben. Wirft nie."""
    try:
        ablage = _ablage()
        key = f"{repo}#{int(n)}"
        ablage[key] = dict(ablage.get(key) or {}, repo=repo, n=int(n), rechner=rechner,
                           pane=pane, ts=jetzt)
        _dd()._schreiben(ABLAGE, ablage)
    except Exception:
        pass


def gesperrt(repo, n) -> bool:
    """Nach dem zweiten Fehlstart kein Start mehr; Lesefehler sperren nicht."""
    try:
        return bool((_ablage().get(f"{repo}#{int(n)}") or {}).get("gesperrt"))
    except Exception:
        return False


def frei(text: str) -> bool:
    """Vermerk und Sperre zu `<repo>#<n>` aufheben; False, wenn keiner da war."""
    if not _KEY_RE.match(str(text or "")):
        raise ValueError(f"erwartet <repo>#<n>: {text}")
    _zaehler_frei(text)
    ablage = _ablage()
    if ablage.pop(text, None) is None:
        return False
    _dd()._schreiben(ABLAGE, ablage)
    return True


def _zaehler_frei(text: str) -> None:
    """F010: Start-Zaehler `starten|<repo>#<n>` (#938) mit aufheben, sonst blockte die
    Startsperre den naechsten Start bis zu einer Stunde."""
    import dirigent_wiederholung as dw
    zaehler = _dd()._lesen(dw.ABLAGE, {})
    if isinstance(zaehler, dict) and zaehler.pop(f"starten|{text}", None) is not None:
        _dd()._schreiben(dw.ABLAGE, zaehler)


def auszug(text: str) -> str:
    """Letzte ganze Zeilen des Bildschirms, zusammen hoechstens `AUSZUG_MAX` Zeichen."""
    out: list = []
    for zeile in reversed(str(text or "").splitlines()):
        if len("\n".join([zeile] + out)) > AUSZUG_MAX:
            break
        out.insert(0, zeile)
    return "\n".join(out) or str(text or "")[-AUSZUG_MAX:]


def _meldung(e: dict) -> dict:
    """Stoerung mit Auszug; `aufheben` nennt den Rechner des Dienstes (nur dort wirkt es)."""
    return {"art": STOERUNG, "issue": int(e["n"]), "rechner": e.get("rechner"),
            "auszug": e.get("auszug") or "",
            "aufheben": f"auf dem Rechner des Dienstes ({_dd().eigener_rechner()}): "
                        f"dirigent.py fehlstart frei {e.get('repo')}#{int(e['n'])}"}


def _registriert(repo, n) -> "bool | None":
    """#981 F005: Registrierung einzeln lesen; None = unbekannt (gh-Fehler)."""
    import lage_uebersicht as lu
    info = lu._gh_issue(int(n), _dd().repo_ordner(repo))
    return bool(info.get("claim")) if info else None


def _faellig(e: dict, ist: dict, jetzt: float) -> bool:
    """Ruht genau die gestartete Sitzung (Rechner, Pane und Nummer des Bereichs, F003)
    nach der Frist?"""
    if not e.get("pane") or jetzt - float(e.get("ts") or 0) < FRIST_S:
        return False
    return any((b.get("rechner"), b.get("pane")) == (e.get("rechner"), e.get("pane"))
               and str(b.get("issue")) == str(e.get("n")) and b.get("agent_status") in RUHT
               for b in ist.get("besetzt") or [])


def _angenommen(e: dict, status: dict, ist: dict) -> bool:
    """Issue nicht mehr offen, registriert oder eine Sitzung mit Token dafuer (F002)."""
    paar = (e.get("repo"), int(e.get("n") or 0))
    claims = {int(c) for c in ist.get("claims") or [] if str(c).isdigit()}
    sitz = (e.get("rechner"), e.get("pane"))
    token = any((s.get("repo"), s.get("issue")) == paar
                or (e.get("pane") and (s.get("rechner"), s.get("pane")) == sitz)
                for s in ist.get("sitzungen") or [])
    return status.get(paar) != "open" or paar[1] in claims or token


def _am_limit(e: dict, jetzt: float) -> "bool | None":
    """F009: ruht die Sitzung am Nutzungslimit (#1012)? Pausiert, Rechner gesperrt oder
    eine Limit-Meldung auf dem Bildschirm (auch eine alte). None = unlesbar."""
    import dirigent_limit
    import herdr_bridge
    rechner, pane = e.get("rechner"), e.get("pane")
    if (f"{rechner}|{pane}" in dirigent_limit.pausierte_panes()
            or rechner in dirigent_limit.gesperrt_jetzt(jetzt)):
        return True
    machine = None if rechner == _dd().eigener_rechner() else rechner
    gelesen = herdr_bridge.pane_lesen(pane, machine, roh=True)
    if gelesen is None:
        return None
    return dirigent_limit.auswerten(gelesen[1], jetzt)[1] is not None


def _faellig_pruefen(auftrag: dict, e: dict, jetzt: float) -> "str | None":
    """Faelliger Vermerk: "limit" (Frist neu ab jetzt, kein Zaehlen), "zu" (Fehlstart,
    Bereich geschlossen) oder None (nichts geaendert, naechster Lauf)."""
    limit = _am_limit(e, jetzt)
    if limit:
        e["ts"] = jetzt
        return "limit"
    if (limit is False and _registriert(e.get("repo"), e["n"]) is False
            and _fehlstart(auftrag, e, jetzt)):
        return "zu"
    return None


def _fehlstart(auftrag: dict, e: dict, jetzt: float) -> bool:
    """Bereich schliessen, protokollieren, Vermerk fortschreiben; False = naechster Lauf."""
    import herdr_bridge
    dd = _dd()
    machine = None if e.get("rechner") == dd.eigener_rechner() else e.get("rechner")
    aktion = {"art": "fehlstart", "issue": int(e["n"]), "repo": e.get("repo"),
              "rechner": e.get("rechner"), "pane": e.get("pane")}
    zweiter, bild = int(e.get("fehl") or 0) >= 1, ""
    if zweiter:
        gelesen = herdr_bridge.pane_lesen(e.get("pane"), machine)
        if gelesen is None:
            dd._log(auftrag, dict(aktion, art="fehlstart_lesen"), "fehler: Lesen", jetzt)
            return False
        bild = auszug(gelesen[1])
    ok, grund = herdr_bridge.close_pane_workspace(e.get("pane"), machine)
    if not ok:
        dd._log(auftrag, dict(aktion, art="fehlstart_schliessen"), f"fehler: {grund}", jetzt)
        return False
    folge = "zweiter Fehlstart, Start gesperrt" if zweiter else "neuer Versuch"
    dd._log(auftrag, aktion, f"fehler: Start nicht angenommen, {grund} ({folge})", jetzt)
    e.update(pane=None, fehl=int(e.get("fehl") or 0) + 1, gesperrt=zweiter, auszug=bild)
    return True


def pruefen(auftrag: dict, soll: list, ist: dict, jetzt: float) -> "tuple[dict, list]":
    """Vermerke der Issues dieses Solls pruefen. Rueckgabe: Ist ohne geschlossene Sitzungen,
    gesperrte Issues als belegt ohne Platz (F001), Stoerungs-Aktionen `start_gescheitert`
    (fuer jedes gesperrte Issue in jedem Lauf). Wirft nie."""
    try:
        ablage, meldungen, zu, geaendert = _ablage(), [], set(), False
        status = {(s.get("repo"), int(s["n"])): s.get("status") for s in soll}
        for key, e in list(ablage.items()):
            sitz = (e.get("rechner"), e.get("pane"))
            if not e.get("gesperrt") and jetzt - float(e.get("ts") or 0) >= VERFALL_S:
                del ablage[key]  # F003: alter Vermerk ohne Sperre verfaellt
                geaendert = True
            elif (e.get("repo"), int(e.get("n") or 0)) not in status:
                continue
            elif _angenommen(e, status, ist):
                del ablage[key]
                geaendert = True
            elif not e.get("gesperrt") and _faellig(e, ist, jetzt):
                ergebnis = _faellig_pruefen(auftrag, e, jetzt)
                if ergebnis == "zu":
                    zu.add(sitz)
                geaendert = geaendert or ergebnis is not None
            if key in ablage and e.get("gesperrt"):
                meldungen.append(_meldung(e))
        if geaendert:
            _dd()._schreiben(ABLAGE, ablage)
        besetzt = [b for b in ist.get("besetzt") or []
                   if (b.get("rechner"), b.get("pane")) not in zu]
        besetzt += [{"issue": int(m["issue"]), "rechner": None, "pane": None,
                     "fehlstart": True} for m in meldungen]  # F001: nicht startbar
        return dict(ist, besetzt=besetzt), meldungen
    except Exception as exc:
        _dd()._log(auftrag, {"art": "fehlstart_pruefen"},
                   f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return ist, []
