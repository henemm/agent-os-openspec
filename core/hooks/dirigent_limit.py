"""#1012: Nutzungslimit erkennen, Rechner stillhalten, nach der Ruecksetzzeit fortsetzen.

`zustand["limit"]`: `"rechner|pane"` -> {"bis" (ISO mit Zone), "rechner", "eigen",
optional "frei_seit", "fort"}. Die zuerst ermittelte Ruecksetzzeit bleibt bestehen.
`limit.json`: je gesperrtem Rechner `{"rechner", "bis"}`, sonst `[]`.
`zustand["limit_alt"]`: `"rechner|pane"` -> Meldungszeile, deren Ruecksetzzeit schon vorbei
ist; steht sie unveraendert da, loest sie keine neue Pause aus.
"""

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

ZONE = "Europe/Berlin"
NACHLAUF_S = 60      # Fortsetzen ab 60 s nach der Ruecksetzzeit
RUHE_S = 5 * 60      # danach so lange kein Anstoss
FREI_S = 60          # Meldung so lange weg -> Konto wieder nutzbar
FUENF_H_S = 5 * 3600
ALT_S = 8 * 24 * 3600  # weiter voraus reicht kein Limit: alte Meldung
RUHEND = ("idle", "done")
FORTSETZEN = ("Das Nutzungslimit ist zurückgesetzt. Setze die unterbrochene Arbeit dort fort, "
              "wo sie stehen geblieben ist.")
_MELDUNG_RE = re.compile(r"^[\s⎿⏺]*You['’]ve hit your (.+?) limit · "
                         r"resets (.+?)\s*(?:\(([^()]*)\))?\s*$")
_ZEIT_RE = re.compile(r"^(?:([A-Z][a-z]{2}) (\d{1,2}) at )?(\d{1,2})(?::(\d{2}))?(am|pm)$")
_MONATE = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


# --- Rein: Erkennen --------------------------------------------------------------

def _weiter(zeile: str) -> bool:
    """Neue Antwort (`⏺`, `●`, `›` wie #970) oder Eingabe (`❯` mit Text) nach der Meldung."""
    if zeile.startswith(("\u23fa", "\u25cf", "\u203a")):
        return "How is Claude doing this session" not in zeile
    z = zeile.strip()
    return z.startswith("\u276f") and bool(z[1:].strip())


def _treffer(text):
    """Letzte Limit-Meldung ohne Antwort oder Eingabe danach (Match) oder None. Das
    Eingabefeld zwischen den letzten zwei Trennlinien und alles darunter zaehlt nicht."""
    zeilen = str(text or "").splitlines()
    linien = [i for i, z in enumerate(zeilen) if z.startswith("\u2500\u2500")]
    if len(linien) >= 2:
        zeilen = zeilen[:linien[-2]]
    treffer = None
    for zeile in zeilen:
        m = _MELDUNG_RE.match(zeile)
        if m:
            treffer = m
        elif treffer is not None and _weiter(zeile):
            treffer = None
    return treffer


def auswerten(text, jetzt) -> tuple:
    """(Ruecksetzzeit oder None, Meldungszeile oder None): Zeile auch bei alter oder
    unlesbarer Zeit (fuer `limit_alt`). Wirft nie."""
    try:
        m = _treffer(text)
        if m is None:
            return None, None
        return _ruecksetzzeit(m, float(jetzt)), m.group(0).strip().lstrip("\u23bf\u23fa \t")
    except Exception:
        return None, None


def erkennen(text, jetzt) -> "float | None":
    """Ruecksetzzeit (Unix-Zeit) einer gueltigen Limit-Meldung, sonst None. Wirft nie."""
    return auswerten(text, jetzt)[0]


def _zone(name):
    try:
        return ZoneInfo(name.strip()) if name and name.strip() else ZoneInfo(ZONE)
    except Exception:  # unbekannte Zone -> Berlin
        return ZoneInfo(ZONE)


def _ruecksetzzeit(m, jetzt: float) -> "float | None":
    """`3:40pm`, `3pm`, `Dec 4 at 1am`: naechster passender Zeitpunkt; 5-Stunden-Limit
    mehr als 5 h voraus = alte Meldung."""
    z = _ZEIT_RE.match(m.group(2).strip())
    if not z:
        return None
    monat, tag, h, mi = z.group(1), z.group(2), int(z.group(3)), int(z.group(4) or 0)
    if not (1 <= h <= 12 and mi < 60) or (monat and monat not in _MONATE):
        return None
    h = h % 12 + (12 if z.group(5) == "pm" else 0)
    tz = _zone(m.group(3))
    heute = datetime.fromtimestamp(jetzt, tz)
    if monat:
        tage = [(j, _MONATE.index(monat) + 1, int(tag)) for j in (heute.year, heute.year + 1)]
    else:
        tage = [(d.year, d.month, d.day) for d in (heute.date() + timedelta(days=i)
                                                  for i in (0, 1))]
    for j, mo, t in tage:
        try:
            bis = datetime(j, mo, t, h, mi, tzinfo=tz).timestamp()
        except ValueError:
            continue
        if bis > jetzt:
            zu_weit = bis - jetzt > (FUENF_H_S if "5-hour" in m.group(1) else ALT_S)
            return None if zu_weit else bis
    return None


def _ts(iso) -> float:
    try:
        return datetime.fromisoformat(str(iso)).timestamp()
    except (TypeError, ValueError):
        return 0.0


def gesperrt(limit, jetzt: float) -> set:
    """Rechner mit pausierter Sitzung vor der Ruecksetzzeit."""
    return {e.get("rechner") for e in (limit or {}).values()
            if isinstance(e, dict) and not e.get("fort") and jetzt < _ts(e.get("bis"))}


# --- Zustand auf der Platte (fuer Module ohne Laufzustand) ---------------------------

def _gesichert() -> dict:
    import dirigent_dienst
    roh = dirigent_dienst._lesen("zustand.json", {})
    return roh if isinstance(roh, dict) else {}


def gesperrt_jetzt(jetzt: float) -> set:
    """Gesperrte Rechner laut gesichertem `zustand.json`. Wirft nie."""
    try:
        return gesperrt(_gesichert().get("limit"), jetzt)
    except Exception:
        return set()


def pausierte_panes() -> set:
    """`rechner|pane` aller Eintraege (Pause oder Ruhe nach dem Fortsetzen). Wirft nie."""
    try:
        return set(_gesichert().get("limit") or {})
    except Exception:
        return set()


def am_limit(pane, machine, text, jetzt: float) -> bool:
    """Fuer `pane_lesen`: gueltige Meldung, die nicht als alt vermerkt ist. Wirft nie."""
    try:
        bis, zeile = auswerten(text, jetzt)
        if bis is None:
            return False
        import dirigent_dienst
        rechner = machine or dirigent_dienst.eigener_rechner()
        return (_gesichert().get("limit_alt") or {}).get(f"{rechner}|{pane}") != zeile
    except Exception:
        return False


# --- Beobachten -------------------------------------------------------------------

def kandidaten(ist: dict, repos: set) -> list:
    """Sitzungen eines Ist; eigen = mit Issue in einem Repo der Auftraege."""
    out = []
    for s in (list(ist.get("sitzungen") or []) + list(ist.get("erkannt") or [])
              + list(ist.get("ruhend") or [])):
        out.append({"rechner": s.get("rechner"), "pane": s.get("pane"),
                    "agent_status": s.get("agent_status"),
                    "eigen": s.get("issue") is not None and s.get("repo") in repos})
    return out


def sonder_kandidaten() -> list:
    """Eigene Frage-, Abnahme-, Epic- und Abschluss-Sitzungen (immer lesen, immer eigen)."""
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_stoerung
    keys: set = set()
    for quelle in (dirigent_stoerung.offene_panes, dirigent_abnahme.offene_panes,
                   dirigent_epic.offene_panes, dirigent_abschluss.offene_panes):
        try:
            keys |= quelle()
        except Exception:
            pass
    return [{"rechner": r, "pane": p, "agent_status": "idle", "eigen": True}
            for r, p in (k.split("|", 1) for k in sorted(keys))]


def _pane(rechner, pane, jetzt: float):
    """(Status, Ruecksetzzeit, Zeile) frisch gelesen; None bei Lesefehler."""
    import dirigent_dienst
    import herdr_bridge
    machine = None if rechner == dirigent_dienst.eigener_rechner() else rechner
    gelesen = herdr_bridge.pane_lesen(pane, machine, roh=True)
    if gelesen is None:
        return None
    if gelesen[0] not in RUHEND:
        return gelesen[0], None, None
    return (gelesen[0],) + auswerten(gelesen[1], jetzt)


def _ausmustern(zustand: dict, key: str) -> None:
    """Eintrag entfernen; seine Meldung gilt ab jetzt als alt."""
    e = zustand.setdefault("limit", {}).pop(key, None) or {}
    if e.get("zeile"):
        zustand.setdefault("limit_alt", {})[key] = e["zeile"]


def _fortschreiben(zustand: dict, key: str, k: dict, bis, zeile, jetzt: float) -> None:
    """Eine Beobachtung (`zeile` None = keine Meldung zu sehen) eintragen."""
    limit, alt = zustand.setdefault("limit", {}), zustand.setdefault("limit_alt", {})
    e = limit.get(key)
    if e is not None and e.get("fort"):
        if jetzt - float(e["fort"]) < RUHE_S:
            return
        _ausmustern(zustand, key)  # Ruhe vorbei: Ruecksetzzeit neu ermitteln
        e = None
    if key in alt and alt[key] != zeile:
        alt.pop(key)  # die alte Zeile steht nicht mehr da
    if e is None:
        if bis is not None and alt.get(key) != zeile:
            limit[key] = {"bis": datetime.fromtimestamp(bis, ZoneInfo(ZONE)).isoformat(),
                          "rechner": k.get("rechner"), "eigen": bool(k.get("eigen")),
                          "zeile": zeile}
    elif jetzt < _ts(e.get("bis")):
        if zeile is None:
            e.setdefault("frei_seit", jetzt)
            e["frei_zuletzt"] = jetzt
        else:
            e.pop("frei_seit", None)
            e.pop("frei_zuletzt", None)


def beobachten(liste: list, zustand: dict, jetzt: float, gesehen: set) -> None:
    """Ruhende (und schon pausierte) Sitzungen lesen, `zustand["limit"]` fortschreiben.
    Lesefehler aendern nichts. Wirft nie."""
    limit = zustand.setdefault("limit", {})
    for k in liste:
        key = f"{k.get('rechner')}|{k.get('pane')}"
        if not k.get("pane") or key in gesehen:
            continue
        gesehen.add(key)
        if k.get("agent_status") not in RUHEND:
            if key in limit:
                _fortschreiben(zustand, key, k, None, None, jetzt)
            continue
        try:
            gelesen = _pane(k.get("rechner"), k.get("pane"), jetzt)
        except Exception:
            continue
        if gelesen is not None and gelesen[0] != "weg":
            _fortschreiben(zustand, key, k, gelesen[1], gelesen[2], jetzt)


# --- Laufende: frueher frei, fortsetzen, sichtbar machen ------------------------------

def _senden(zustand: dict, key: str, e: dict, jetzt: float) -> bool:
    """Frisch lesen; nur ruhend mit Meldung ansprechen. `fort` wird vor dem Senden
    gesichert (Schreibfehler: kein Senden). False bei Fehler."""
    import dirigent_dienst as dd
    import herdr_bridge
    rechner, pane = e.get("rechner"), key.split("|", 1)[1]
    gelesen = _pane(rechner, pane, jetzt)
    if gelesen is None:
        return True  # unlesbar: naechster Lauf
    if gelesen[0] not in RUHEND or gelesen[2] is None:
        zustand["limit"].pop(key, None)  # arbeitet wieder, weg oder ohne Meldung
        return True
    e["fort"] = jetzt
    try:
        dd._schreiben("zustand.json", zustand)
    except Exception as exc:
        e.pop("fort", None)
        dd._log({"schluessel": "limit"}, {"art": "fortsetzen", "rechner": rechner,
                                          "pane": pane}, f"fehler: Zustand {exc}"[:200], jetzt)
        return False
    machine = None if rechner == dd.eigener_rechner() else rechner
    try:
        ok, grund = herdr_bridge.prompt_pane(pane, FORTSETZEN, machine)
    except Exception as exc:
        ok, grund = False, f"Fehler {type(exc).__name__}"
    dd._log({"schluessel": "limit"}, {"art": "fortsetzen", "rechner": rechner, "pane": pane},
            "ok" if ok else f"fehler: {grund}", jetzt)
    return bool(ok)


def _sichtbar(limit: dict, jetzt: float) -> None:
    """`limit.json` schreiben; Beginn und Ende je Rechner eine Protokollzeile."""
    import dirigent_dienst as dd
    neu: dict = {}
    for e in limit.values():
        r = e.get("rechner")
        if r in gesperrt(limit, jetzt) and _ts(e.get("bis")) > _ts(neu.get(r)):
            neu[r] = e.get("bis")
    alt = dd._lesen("limit.json", [])
    alt = {a.get("rechner") for a in alt if isinstance(a, dict)} if isinstance(alt, list) else set()
    dd._schreiben("limit.json", [{"rechner": r, "bis": b} for r, b in sorted(neu.items())])
    for r in sorted(set(neu) - alt):
        dd._log({"schluessel": "limit"}, {"art": "limit_beginn", "rechner": r, "bis": neu[r]},
                "ok", jetzt)
    for r in sorted(alt - set(neu)):
        dd._log({"schluessel": "limit"}, {"art": "limit_ende", "rechner": r}, "ok", jetzt)


def _frei(e: dict) -> bool:
    """Mindestens 60 s ohne Meldung, belegt durch zwei Beobachtungen."""
    return (not e.get("fort") and "frei_seit" in e
            and float(e.get("frei_zuletzt") or 0) - float(e["frei_seit"]) >= FREI_S)


def abschluss(zustand: dict, jetzt: float) -> bool:
    """Am Laufende: frueher frei, fortsetzen, `limit.json`. False bei Fehler."""
    import dirigent_dienst as dd
    limit = zustand.setdefault("limit", {})
    frei = {e.get("rechner") for e in limit.values() if _frei(e)}
    ok = True
    for key, e in list(limit.items()):
        if e.get("fort"):
            if jetzt - float(e["fort"]) >= RUHE_S:
                _ausmustern(zustand, key)
        elif "frei_seit" in e and e.get("rechner") in frei:
            del limit[key]  # arbeitet wieder
        elif e.get("rechner") in frei or jetzt >= _ts(e.get("bis")) + NACHLAUF_S:
            if not e.get("eigen"):
                _ausmustern(zustand, key)  # fremde Sitzungen werden nie angesprochen
            else:
                ok = _senden(zustand, key, e, jetzt) and ok
    try:
        _sichtbar(limit, jetzt)
    except Exception as exc:
        dd._log({"schluessel": "limit"}, {"art": "limit"},
                f"fehler: limit.json {type(exc).__name__}", jetzt)
        ok = False
    return ok
