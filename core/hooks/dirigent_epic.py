#!/usr/bin/env python3
"""Abnahme des ganzen Epics gegen sein Ziel (#916).

Der Dienst (`dirigent_dienst.run`) sammelt je Lauf die Epic-Auftraege mit ihrem Soll (nur
wenn das Soll ermittelt wurde) und ruft danach einmal `lauf`. Ausloeser: Epic offen, mindestens
ein Teil, alle Teile fertig (geschlossen und nach #915 abgenommen bzw. nicht abnahmepflichtig).
Dann startet genau eine frische Sitzung `Epic-Abnahme #n` (Opus, Ortsregel, hoechstens eine
gleichzeitig). Ihr Kommentar im Epic entscheidet: `erreicht` (#919: Status `abschluss`, das
Epic bleibt offen; Abschlussbericht, Schliessen und Melden in `dirigent_abschluss`),
`nicht erreicht` (neue Teile laufen, danach naechste Runde) oder
`warten bis <Zeitpunkt>`. Nach drei Runden gleicher Art in Folge entscheidet der PO
(`dirigent.py abnahme neu <repo>#<Epic>`).

Ablage `epic_abnahmen.json`: `repo#n` -> {status, gestartet, teile, pane, rechner, folge, ...}.
Status: `offen` -> `laeuft` -> `abschluss` (-> `erreicht`) | `nicht_erreicht` | `warten` | `po`
| `extern_geschlossen` (Epic waehrend der Runde von aussen geschlossen).
Austauschbare I/O-Stellen (Modulattribute): `kommentare`, `issue_schliessen`, `melden`
(die beiden letzten nutzt seit #919 `dirigent_abschluss`).
"""

import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "epic_abnahmen.json"
IDLE_S = 30 * 60
LUECKEN_S = 30 * 60
WARTEN_MAX_S = 7 * 24 * 3600
GRENZE = 3
STEHEND = ("idle", "done")
SCHREIBRECHT = ("OWNER", "MEMBER", "COLLABORATOR")
OHNE_ERGEBNIS = "epic_ohne_ergebnis"
OHNE_LUECKEN = "epic_ohne_luecken"
_KOPF_RE = re.compile(r"^epic-abnahme:\s*(erreicht|nicht erreicht|warten bis\s+(\S+))\s*$",
                      re.IGNORECASE)
_PO_RE = re.compile(r"^f(?:ü|ue)r den po:\s*(.+)$", re.IGNORECASE)
_LOG_AUFTRAG = {"schluessel": "epic-abnahme"}


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _da():
    import dirigent_abnahme
    return dirigent_abnahme


def _log(aktion: dict, ergebnis: str, jetzt: float) -> None:
    _dd()._log(_LOG_AUFTRAG, aktion, ergebnis, jetzt)


def _kurz(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:150]}"


# --- Ablage --------------------------------------------------------------------

def ablage() -> dict:
    daten = _dd()._lesen(ABLAGE, {})
    return {k: v for k, v in daten.items() if isinstance(v, dict)} \
        if isinstance(daten, dict) else {}


def _speichern(daten: dict, jetzt: float) -> bool:
    try:
        _dd()._schreiben(ABLAGE, daten)
        return True
    except Exception as exc:
        _log({"art": "epic_ablage"}, f"fehler: {_kurz(exc)}", jetzt)
        return False


def offene_panes() -> set:
    """`rechner|pane` aller Epic-Abnahmesitzungen (kein Platz, keine Aktion)."""
    return {f"{v.get('rechner')}|{v.get('pane')}" for v in ablage().values() if v.get("pane")}


# --- Rein: Ergebnis lesen ----------------------------------------------------------

def _zeitpunkt(text: str, zeit: float) -> "float | None":
    """ISO 8601 mit Zone, nach dem Kommentar und hoechstens 7 Tage voraus; sonst None."""
    roh = str(text).strip()
    if roh.endswith(("Z", "z")):
        roh = roh[:-1] + "+00:00"
    try:
        d = datetime.fromisoformat(roh)
    except ValueError:
        return None
    if d.tzinfo is None:
        return None
    bis = d.timestamp()
    return bis if zeit < bis <= zeit + WARTEN_MAX_S else None


def _lesen(text: str, zeit: float) -> "dict | None":
    zeilen = [z.strip() for z in str(text or "").strip().splitlines()]
    m = _KOPF_RE.match(zeilen[0].strip("*_ ")) if zeilen else None
    if not m:
        return None
    kopf = m.group(1).lower()
    if kopf.startswith("warten"):
        bis = _zeitpunkt(m.group(2), zeit)
        return None if bis is None else {"wert": "warten", "text": text, "po": None, "bis": bis}
    if kopf == "erreicht":  # `Für den PO:` irgendwo darunter (Leerzeilen erlaubt)
        po = next((m.group(1).strip() for m in map(_PO_RE.match, zeilen[1:]) if m), None)
        return {"wert": "erreicht", "text": text, "po": po, "bis": None}
    return {"wert": "nicht_erreicht", "text": text, "po": None, "bis": None}


def ergebnis(kommentare: list, seit: float, jetzt: float) -> "dict | None":
    """Rein: juengster gueltiger Ergebnis-Kommentar nach `seit` von Autoren mit
    Schreibrecht. `warten bis` gilt nur mit Zone, nach dem Kommentar und hoechstens 7 Tage
    voraus (gemessen am Kommentar, damit spaete Auswertung nichts entwertet). `jetzt` bleibt
    fuer die Schnittstelle. Rueckgabe {wert, text, po, bis} oder None."""
    best, best_zeit = None, None
    for k in kommentare or []:
        if str(k.get("rolle") or "").upper() not in SCHREIBRECHT:
            continue
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        if zeit <= float(seit):
            continue
        e = _lesen(str(k.get("text") or "").strip(), zeit)
        if e is not None and (best_zeit is None or zeit >= best_zeit):
            best, best_zeit = e, zeit
    return best


# --- Austauschbare I/O-Stellen --------------------------------------------------------

def kommentare(repo: str, n: int) -> list:
    return _da().kommentare(repo, n)


def issue_schliessen(repo: str, n: int) -> "tuple[bool, str]":
    res = _da()._gh(["issue", "close", str(int(n)), "--reason", "completed"], repo)
    if res.returncode == 0:
        return True, "ok"
    zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
    return False, f"gh Exit {res.returncode}: {zeile[:150]}"


def melden(text: str) -> "tuple[bool, str]":
    """Meldung im herdr (`herdr notification show`)."""
    import dirigent_leiste
    code, _aus = dirigent_leiste.herdr(["notification", "show", "Dirigent: Epic erreicht",
                                        "--body", str(text)[:300], "--sound", "done"])
    return (True, "ok") if code == 0 else (False, f"herdr Exit {code}")


# --- Schritte ------------------------------------------------------------------------

def auftrag_text(repo: str, n: int) -> str:
    """Einzeiliger Auftrag der Epic-Abnahmesitzung."""
    return (f"Epic-Abnahme von {repo}#{n} im Auftrag des Dirigenten. Lies das Ziel des Epics "
            f"(Einleitung und PO-Vorgaben in den Kommentaren: gh issue view {n} --comments) "
            "und pruefe am laufenden Zustand, ob es als Ganzes erreicht ist: Luecken zwischen "
            "den Teilen, vereinbarte, aber nie angelegte Schritte und Betrieb ueber mindestens "
            "einen echten Zyklus (z. B. eine Nacht Protokoll ohne Fehlbild). Setze nichts um, "
            "schliesse nichts, keine Aktion auf Geraeten des PO. Fuer jede Luecke lege ein "
            "Teil-Issue im Epic an (vorher Duplikatsuche). Ergebnis: genau ein Kommentar im "
            f"Epic (gh issue comment {n}), erste Zeile genau 'Epic-Abnahme: erreicht', "
            "'Epic-Abnahme: nicht erreicht' oder 'Epic-Abnahme: warten bis <Zeitpunkt ISO 8601 "
            "mit Zone, hoechstens 7 Tage voraus>', darunter der Beleg. Bei erreicht lautet die "
            "zweite Zeile 'Für den PO: <ein Satz in Alltagssprache>'.")


def _machine(rechner):
    return None if not rechner or rechner == _dd().eigener_rechner() else rechner


def teile_von(info: dict) -> list:
    """#989: Teile eines Epics als sortierte Liste `repo#n` (ohne `repo`: Epic-Repo)."""
    return sorted({f"{s.get('repo') or info.get('repo')}#{int(s['n'])}"
                   for s in info.get("soll") or []})


def teile_lesen(teile, repo: str) -> list:
    """#989: gemerkte Teile als `repo#n`; alte Ablage mit reinen Zahlen gilt als `repo#n`."""
    return [f"{repo}#{int(t)}" if isinstance(t, int) or str(t).isdigit() else str(t)
            for t in teile or []]


def _fertig(info: dict, abnahmen: dict) -> bool:
    """Mindestens ein Teil, alle geschlossen und abgenommen bzw. nicht abnahmepflichtig."""
    soll = info.get("soll") or []
    return bool(soll) and all(
        s.get("status") == "closed"
        and (abnahmen.get(f"{s.get('repo')}#{int(s['n'])}") or {}).get("status")
        in (None, "erreicht") for s in soll)


def _starten(key, info, e, daten, erreichbar, jetzt) -> bool:
    import herdr_bridge
    if any(v.get("status") == "laeuft" for k, v in daten.items() if k != key):
        return True
    repo, n = info["repo"], int(info["n"])
    rechner = _da()._rechner(repo, erreichbar)
    if rechner is None:
        _log({"art": "epic_starten", "issue": key}, "wartet: kein Rechner erreichbar", jetzt)
        return True
    pane: dict = {}
    try:
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(repo, n), _da()._ordner(repo, rechner), f"Epic-Abnahme #{n}",
            _machine(rechner), model="opus", info=pane, track=False)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "epic_starten", "issue": key, "rechner": rechner},
         "ok" if ok else f"fehler: {grund}", jetzt)
    if not ok:
        return False
    e.update(status="laeuft", gestartet=jetzt, rechner=rechner, pane=pane.get("pane"),
             workspace=pane.get("workspace"),
             teile=teile_von(info))
    for feld in ("idle_seit", "ohne_ergebnis", "ohne_luecken", "bis", "ergebnis_um"):
        e.pop(feld, None)
    daten[key] = e
    return True


def _pane(key, e, schliessen, jetzt) -> "tuple[bool, str | None]":
    """Pane pruefen; mit `schliessen` (Ergebnis liegt vor) bei idle/done schliessen."""
    import herdr_bridge
    if not e.get("pane"):
        return True, None
    gelesen = herdr_bridge.pane_lesen(e["pane"], _machine(e.get("rechner")))
    if gelesen is None:
        return True, None
    status = gelesen[0]
    if status == "weg":
        _log({"art": "epic_sitzung_schliessen", "issue": key, "grund": "Pane weg"}, "ok", jetzt)
        for feld in ("pane", "workspace", "idle_seit"):
            e.pop(feld, None)
        return True, status
    if status not in STEHEND:
        e.pop("idle_seit", None)
        return True, status
    e.setdefault("idle_seit", jetzt)
    if not schliessen:
        return True, status
    try:
        ok, grund = herdr_bridge.close_pane_workspace(e["pane"], _machine(e.get("rechner")))
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "epic_sitzung_schliessen", "issue": key, "grund": "Ergebnis liegt vor"},
         "ok" if ok else f"fehler: {grund}", jetzt)
    if ok:
        for feld in ("pane", "workspace", "idle_seit"):
            e.pop(feld, None)
    return bool(ok), status


def _erreicht(key, info, e, erg, fertig, jetzt) -> bool:
    """#919: Abschluss anfordern (Epic bleibt offen, Status `abschluss`; schliessen und
    melden uebernimmt `dirigent_abschluss`); ist ein Teil wieder offen, neue Runde spaeter."""
    if not fertig:
        e.update(status="offen", seit=jetzt)
        _log({"art": "epic_ergebnis", "issue": key, "ergebnis": "erreicht"},
             "Teil wieder offen: neue Runde nach dessen Abschluss", jetzt)
        return True
    e.update(status="abschluss", seit=jetzt, befund=str(erg["text"])[:500], po=erg.get("po"),
             abschluss={"status": "angefordert", "seit": jetzt})
    e.pop("folge", None)
    _log({"art": "epic_ergebnis", "issue": key, "ergebnis": "erreicht"},
         "ok: Abschluss angefordert", jetzt)
    return True


def _ohne_erfolg(key, e, erg, jetzt) -> None:
    """`nicht_erreicht` / `warten` mit Zaehlung in Folge; ab der dritten Status `po`."""
    wert = erg["wert"]
    folge = e.get("folge") if isinstance(e.get("folge"), dict) else {}
    anzahl = int(folge.get("anzahl") or 0) + 1 if folge.get("art") == wert else 1
    e.update(status="po" if anzahl >= GRENZE else wert, seit=jetzt, ergebnis_um=jetzt,
             folge={"art": wert, "anzahl": anzahl}, befund=str(erg["text"])[:500])
    if wert == "warten":
        e["bis"] = erg["bis"]
    _log({"art": "epic_ergebnis", "issue": key, "ergebnis": wert, "folge": anzahl}, "ok", jetzt)


def _ohne_ergebnis(key, e, jetzt, wartend) -> None:
    """Kein Ergebnis: Pane pruefen, wartet auf den PO, 30 min idle oder weg -> Stoerung."""
    _ok, status = _pane(key, e, False, jetzt)
    if status == "blocked":
        wartend.append({"issue": key, "rechner": e.get("rechner")})
    ohne = status == "weg" or (
        status in STEHEND and jetzt - float(e.get("idle_seit") or jetzt) >= IDLE_S)
    if ohne and not e.get("ohne_ergebnis"):
        e["ohne_ergebnis"] = True
        _log({"art": OHNE_ERGEBNIS, "issue": key, "grund": status}, "ok", jetzt)


def _laeuft(key, info, e, fertig, jetzt, wartend) -> "bool | None":
    """Ergebnis auswerten; None, wenn (noch) keins vorliegt oder die Abfrage scheiterte."""
    try:
        erg = ergebnis(kommentare(info["repo"], int(info["n"])),
                       float(e.get("gestartet") or 0), jetzt)
    except Exception as exc:
        _log({"art": "epic_ergebnis", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
        return None
    if erg is None:
        _ohne_ergebnis(key, e, jetzt, wartend)
        return None
    e.pop("ohne_ergebnis", None)
    if erg["wert"] == "erreicht":
        return _erreicht(key, info, e, erg, fertig, jetzt)
    _ohne_erfolg(key, e, erg, jetzt)
    return True


def _po(key, info, e, jetzt, wartend) -> bool:
    wartend.append({"issue": key, "rechner": None, "grund": "epic_po"})
    if e.get("po_kommentiert"):
        return True
    text = (f"Epic-Abnahme {GRENZE}-mal in Folge ohne Erfolg. Der Dirigent startet keine "
            "weitere Runde; der PO entscheidet. Offene Teil-Issues laufen weiter. Neuer "
            f"Anlauf: `dirigent.py abnahme neu {key}`.")
    try:
        ok, grund = _dd().issue_kommentar(info["repo"], int(info["n"]), text)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "epic_kommentar", "issue": key, "zweck": "po"},
         "ok" if ok else f"fehler: {grund}", jetzt)
    if ok:
        e["po_kommentiert"] = True
    return bool(ok)


def _naechste_runde(e, info, fertig, jetzt) -> bool:
    """Darf eine neue Runde starten? Setzt nebenbei `ohne_luecken`."""
    status = e.get("status")
    if status in (None, "offen", "extern_geschlossen"):  # wieder geoeffnet: neue Runde
        return fertig
    if status == "warten":
        return fertig and jetzt >= float(e.get("bis") or 0)
    if status != "nicht_erreicht":
        return False
    soll = info.get("soll") or []
    neue = set(teile_von(info)) - set(teile_lesen(e.get("teile"), info["repo"]))
    offen = any(s.get("status") != "closed" for s in soll)
    if fertig and neue:
        return True
    if not neue and not offen and jetzt - float(e.get("ergebnis_um") or jetzt) >= LUECKEN_S:
        e["ohne_luecken"] = True
    return False


def _schritt(key, info, e, daten, abnahmen, erreichbar, jetzt, wartend) -> bool:
    try:
        st = _dd().issue_status(info["repo"], int(info["n"]))
    except Exception as exc:
        _log({"art": "epic_status", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
        return True
    if st.get("status") == "closed":  # nie pruefen; nur eine fertige Sitzung schliessen
        if e.get("status") == "laeuft":  # extern geschlossen: Runde endet, blockiert nichts
            e.update(status="extern_geschlossen", seit=jetzt)
            e.pop("ohne_ergebnis", None)
            _log({"art": "epic_ergebnis", "issue": key}, "Epic extern geschlossen", jetzt)
        return _pane(key, e, True, jetzt)[0]
    fertig = _fertig(info, abnahmen)
    ok = True
    if e.get("status") == "laeuft":
        erg_ok = _laeuft(key, info, e, fertig, jetzt, wartend)
        if erg_ok is None or e.get("status") == "laeuft":
            return True if erg_ok is None else erg_ok
        ok = erg_ok
    if e.get("status") == "po":
        ok = _po(key, info, e, jetzt, wartend) and ok
    elif _naechste_runde(e, info, fertig, jetzt):
        ok = _starten(key, info, e, daten, erreichbar, jetzt) and ok
    if e.get("status") != "laeuft" and e.get("pane"):
        ok = _pane(key, e, True, jetzt)[0] and ok
    return ok


def _stoerungen(daten: dict, epics: dict, jetzt: float) -> bool:
    """Stoerungen je Repo an `dirigent_stoerung` (Fragesitzung #897, Pseudo-Auftrag
    `epic-abnahme:<repo>`)."""
    import dirigent_stoerung
    je_repo: dict = {info["repo"]: [] for info in epics.values()}
    for key, e in daten.items():
        repo, _, n = key.rpartition("#")
        if not n.isdigit():
            continue
        if e.get("status") == "laeuft" and e.get("ohne_ergebnis"):
            je_repo.setdefault(repo, []).append({"art": OHNE_ERGEBNIS, "issue": int(n)})
        elif e.get("status") == "nicht_erreicht" and e.get("ohne_luecken"):
            je_repo.setdefault(repo, []).append({"art": OHNE_LUECKEN, "issue": int(n)})
    ok = True
    for repo, aktionen in sorted(je_repo.items()):
        auftrag = {"schluessel": f"epic-abnahme:{repo}", "repo": repo}
        repos = {a["issue"]: repo for a in aktionen}
        ok = dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, repos) and ok
        ok = dirigent_stoerung.behandeln(auftrag, aktionen, jetzt, repos) and ok
    return ok


def lauf(epics: dict, erreichbar: dict, jetzt: float) -> "tuple[bool, list]":
    """Epic-Abnahme fuer die im Lauf gesehenen Epics (`repo#n` -> {repo, n, soll}).
    (Erfolg, wartende Eintraege fuer `wartet.json`). Erfolg False bei gescheitertem
    Start, Schliessen oder Kommentar; Abfragefehler nie."""
    daten, alles_ok, wartend = ablage(), True, []
    abnahmen = _da().ablage()
    for key in sorted(epics):
        e = daten.get(key) or {}
        vorher = dict(e)
        try:
            alles_ok = _schritt(key, epics[key], e, daten, abnahmen, erreichbar, jetzt,
                                wartend) and alles_ok
        except Exception as exc:
            _log({"art": "epic_abnahme", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
            alles_ok = False
        if e != vorher:
            daten[key] = e
            alles_ok = _speichern(daten, jetzt) and alles_ok
    try:
        alles_ok = _stoerungen(daten, epics, jetzt) and alles_ok
    except Exception as exc:
        _log({"art": OHNE_ERGEBNIS}, f"fehler: {_kurz(exc)}", jetzt)
        alles_ok = False
    return alles_ok, wartend


def neu(key: str, jetzt: "float | None" = None) -> bool:
    """`abnahme neu <repo>#<Epic>`: Status `po` -> `offen`. ValueError bei ungueltigem
    Schluessel; False, wenn kein Epic im Status `po`."""
    jetzt = time.time() if jetzt is None else float(jetzt)
    repo, n = _da()._teile(key)
    key = f"{repo}#{n}"
    daten = ablage()
    e = daten.get(key)
    if e is None or e.get("status") != "po":
        return False
    e.update(status="offen", seit=jetzt)
    for feld in ("folge", "po_kommentiert", "befund", "bis", "ergebnis_um", "ohne_luecken"):
        e.pop(feld, None)
    _dd()._schreiben(ABLAGE, daten)
    _log({"art": "epic_abnahme_neu", "issue": key}, "ok", jetzt)
    return True
