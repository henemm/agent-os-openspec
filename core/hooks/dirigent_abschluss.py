#!/usr/bin/env python3
"""Abschlussbericht mit Vorfuehrung fuer ein fertiges Epic (#919).

Ergibt die Epic-Abnahme (`dirigent_epic`) „erreicht", bleibt das Epic offen, bekommt den Status
`abschluss` und das Feld `abschluss` = {status: "angefordert"} in `epic_abnahmen.json`. Der
Dienst ruft je Lauf `lauf(epics, erreichbar, jetzt)` (nach der Epic-Abnahme). Dann startet genau
eine Sitzung `Abschluss Epic #n` (Opus, immer auf dem Rechner des Dienstes, kein Platz, keine
Aktion aus dem Plan). Ihre Kommentare im Epic entscheiden:
- `Epic-Abschluss: vorgestellt` (+ `Für den PO: <Satz>`): Dienst schliesst das Epic und meldet
  den Satz einmal (ist ein Teil wieder offen: Epic bleibt offen, Abschluss verworfen).
- `Epic-Abschluss: bestätigt`: Sitzung zu, sobald idle/done.
- `Epic-Abschluss: Einwände`: Sitzung zu, Epic wieder offen, Status `nicht_erreicht` (neue Teile
  laufen ueber den Plan, danach neue Abnahme-Runde; ohne neue Teile `epic_ohne_luecken`).
Ohne Antwort: war die Sitzung beim PO (blocked) und steht 30 min, letzte Ausgabe ins Epic und
zu; sonst zu 7 Tage nach dem Bericht. Ohne Bericht 30 min idle oder Pane weg: Stoerung
`abschluss_ohne_bericht` (Fragesitzung #897, Pseudo-Auftrag `epic-abschluss:<repo>`).

Status von `abschluss`: angefordert -> laeuft -> beendet | einwaende (-> beendet) | verworfen.
Austauschbare I/O-Stellen: `kommentare`, `issue_schliessen`, `issue_oeffnen`, `melden`.
"""

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

IDLE_S = 30 * 60
FRIST_S = 7 * 24 * 3600
STEHEND = ("idle", "done")
SCHREIBRECHT = ("OWNER", "MEMBER", "COLLABORATOR")
OHNE_BERICHT = "abschluss_ohne_bericht"
KOMMENTAR_MAX = 3000
_KOPF_RE = re.compile(r"^epic-abschluss:\s*(vorgestellt|best(?:ä|ae)tigt|einw(?:ä|ae)nde)\s*$",
                      re.IGNORECASE)
_PO_RE = re.compile(r"^f(?:ü|ue)r den po:\s*(.+)$", re.IGNORECASE)
_LOG_AUFTRAG = {"schluessel": "epic-abschluss"}


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _da():
    import dirigent_abnahme
    return dirigent_abnahme


def _de():
    import dirigent_epic
    return dirigent_epic


def _log(aktion: dict, ergebnis: str, jetzt: float) -> None:
    _dd()._log(_LOG_AUFTRAG, aktion, ergebnis, jetzt)


def _kurz(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:150]}"


def offene_panes() -> set:
    """`rechner|pane` aller offenen Abschluss-Sitzungen (kein Platz, keine Aktion)."""
    out = set()
    for e in _de().ablage().values():
        a = e.get("abschluss")
        if isinstance(a, dict) and a.get("pane"):
            out.add(f"{a.get('rechner')}|{a.get('pane')}")
    return out


def offen(key: str) -> bool:
    """Ist fuer das Epic `repo#n` eine Abschluss-Sitzung offen? (Leiste bleibt stehen)"""
    a = (_de().ablage().get(key) or {}).get("abschluss")
    return isinstance(a, dict) and bool(a.get("pane"))


# --- Rein: Kommentare lesen ------------------------------------------------------------

def _lesen(text: str, zeit: float) -> "dict | None":
    zeilen = [z.strip() for z in str(text or "").strip().splitlines()]
    m = _KOPF_RE.match(zeilen[0].strip("*_ ")) if zeilen else None
    if not m:
        return None
    kopf = _norm(m.group(1))
    wert = "vorgestellt" if kopf == "vorgestellt" else \
        "bestaetigt" if kopf.startswith("best") else "einwaende"
    po = next((p.group(1).strip() for p in map(_PO_RE.match, zeilen[1:]) if p), None)
    return {"wert": wert, "text": text, "po": po if wert == "vorgestellt" else None,
            "zeit": zeit}


def _norm(text: str) -> str:
    return str(text).lower().replace("ä", "ae")


def _gueltige(kommentare: list, seit: float) -> list:
    """Gueltige Abschluss-Kommentare nach `seit` von Autoren mit Schreibrecht, nach Zeit."""
    out = []
    for k in kommentare or []:
        if str(k.get("rolle") or "").upper() not in SCHREIBRECHT:
            continue
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        e = _lesen(str(k.get("text") or "").strip(), zeit) if zeit > float(seit) else None
        if e is not None:
            out.append(e)
    return sorted(out, key=lambda e: e["zeit"])


def ergebnis(kommentare: list, seit: float, jetzt: float) -> "dict | None":
    """Rein: juengster gueltiger Kommentar {wert, text, po, zeit} oder None. `jetzt` bleibt
    fuer die Schnittstelle."""
    gueltig = _gueltige(kommentare, seit)
    return gueltig[-1] if gueltig else None


def _bericht(kommentare: list, seit: float) -> "dict | None":
    vorgestellt = [e for e in _gueltige(kommentare, seit) if e["wert"] == "vorgestellt"]
    return vorgestellt[-1] if vorgestellt else None


# --- Austauschbare I/O-Stellen --------------------------------------------------------

def kommentare(repo: str, n: int) -> list:
    return _da().kommentare(repo, n)


def issue_schliessen(repo: str, n: int) -> "tuple[bool, str]":
    return _de().issue_schliessen(repo, n)


def issue_oeffnen(repo: str, n: int) -> "tuple[bool, str]":
    return _da().issue_oeffnen(repo, n)


def melden(text: str) -> "tuple[bool, str]":
    """Meldung im herdr (`herdr notification show`)."""
    import dirigent_leiste
    code, _aus = dirigent_leiste.herdr(["notification", "show", "Dirigent: Epic abgeschlossen",
                                        "--body", str(text)[:300], "--sound", "done"])
    return (True, "ok") if code == 0 else (False, f"herdr Exit {code}")


# --- Auftrag der Sitzung ------------------------------------------------------------------

def auftrag_text(repo: str, n: int) -> str:
    """Einzeiliger Auftrag der Abschluss-Sitzung."""
    return (f"Abschluss von {repo}#{n} im Auftrag des Dirigenten: Das Epic ist abgenommen, "
            "stelle es dem PO vor. Lies Ziel, PO-Vorgaben und Teile (gh issue view "
            f"{n} --comments). 1) Bericht, kurz und in Alltagssprache, ohne Technikwoerter, "
            "Nummern nur als Verweis: das Ziel des Epics in einem Satz; was jetzt anders ist "
            "und was es für den PO bedeutet; was bewusst nicht gemacht wurde; offene "
            "Folgepunkte. 2) Vorführung: zeige das Ziel am echten System und bereite sie "
            "vollstaendig vor, bevor du dich meldest. Dienst: Live-Lauf und Protokollauszug in "
            "Klartext; Sichtbares: Screenshots oder Aufnahme aus dem Simulator (auf dem iMac); "
            "Seite: gerenderte Seite. Geht keine Vorführung, sage im Bericht in einem Satz, "
            "warum. In oeffentlichen Repos nur erfundene Daten. Keine Aktion auf Geräten des "
            "PO, ausser er schreibt in dieser Sitzung wörtlich 'jetzt ist ein Test möglich', "
            "und dann nur fuer diesen einen Durchgang. 3) Schreibe zuerst genau einen Kommentar "
            f"im Epic (gh issue comment {n}): erste Zeile genau 'Epic-Abschluss: vorgestellt', "
            "zweite Zeile 'Für den PO: <ein Satz>', darunter Bericht und Vorführung; Bilder auf "
            "einem eigenen Zweig, eingebettet ueber die feste Commit-Adresse. 4) Danach gib "
            "Bericht und Vorführung vollständig als normalen Textblock in dieser Sitzung aus "
            "(Ziel, was jetzt anders ist, was bewusst nicht gemacht wurde, Folgepunkte, "
            "Live-Lauf und Protokollauszug in Klartext, Bild als Markdown-Bild); eine Kurzfassung "
            "in der Frage oder ein Verweis auf den Kommentar im Epic genügt nicht. Erst dieser "
            "Textblock, dann die Auswahlfrage per AskUserQuestion, ob es passt. "
            "Passt es: Kommentar 'Epic-Abschluss: bestätigt'. Hat er Einwaende: je Einwand ein "
            "Teil-Issue im Epic anlegen (vorher Duplikatsuche), dann Kommentar "
            "'Epic-Abschluss: Einwände' mit der Liste. Schliesse oder oeffne das Epic nie selbst.")


# --- Schritte -------------------------------------------------------------------------------

def _starten(key, info, e, a, fertig, jetzt) -> bool:
    import herdr_bridge
    if not fertig:  # ein Teil ist wieder offen: kein Abschluss
        return _verwerfen(key, e, a, jetzt)
    import dirigent_limit
    if _dd().eigener_rechner() in dirigent_limit.gesperrt_jetzt(jetzt):
        return True  # #1012: Nutzungslimit, Start im naechsten freien Lauf
    repo, n = info["repo"], int(info["n"])
    pane: dict = {}
    try:
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(repo, n), _dd().repo_ordner(repo), f"Abschluss Epic #{n}", None,
            model="opus", info=pane, track=False)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abschluss_starten", "issue": key}, "ok" if ok else f"fehler: {grund}", jetzt)
    if not ok:
        return False
    for feld in ("idle_seit", "ohne_bericht", "beim_po", "bericht_um", "po", "epic_zu",
                 "gemeldet", "kommentiert", "epic_offen"):
        a.pop(feld, None)
    a.update(status="laeuft", gestartet=jetzt, rechner=_dd().eigener_rechner(),
             pane=pane.get("pane"), workspace=pane.get("workspace"))
    e.setdefault("teile", _de().teile_von(info))
    return True


def _pane(a, jetzt) -> "tuple[str | None, str]":
    """Pane lesen und `idle_seit`/`beim_po` pflegen; (Status, letzte Ausgabe)."""
    import herdr_bridge
    if not a.get("pane"):
        return None, ""
    gelesen = herdr_bridge.pane_lesen(a["pane"], None)
    if gelesen is None:
        return None, ""
    status, text = gelesen
    if status == "weg":
        for feld in ("pane", "workspace", "idle_seit"):
            a.pop(feld, None)
    elif status in STEHEND:
        a.setdefault("idle_seit", jetzt)
    else:
        a.pop("idle_seit", None)
    if status == "blocked":
        a["beim_po"] = True
    return status, text or ""


def _zu(key, a, grund, jetzt) -> bool:
    """Arbeitsbereich der Sitzung schliessen; Protokollzeile. True bei Erfolg."""
    import herdr_bridge
    try:
        ok, why = herdr_bridge.close_pane_workspace(a["pane"], None)
    except Exception as exc:
        ok, why = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abschluss_sitzung_schliessen", "issue": key, "grund": grund},
         "ok" if ok else f"fehler: {why}", jetzt)
    if ok:
        for feld in ("pane", "workspace", "idle_seit"):
            a.pop(feld, None)
    return bool(ok)


def _verwerfen(key, e, a, jetzt) -> bool:
    """Teil wieder offen: Abschluss verworfen, nach dessen Abschluss neue Abnahme-Runde."""
    a["status"] = "verworfen"
    if e.get("status") == "abschluss":
        e.update(status="offen", seit=jetzt)
    _log({"art": "abschluss", "issue": key}, "Teil wieder offen: neue Runde nach dessen "
         "Abschluss", jetzt)
    return _zu(key, a, "Teil wieder offen", jetzt) if a.get("pane") else True


def _melden(key, a, jetzt) -> None:
    """PO-Satz einmal als Meldung und ins Protokoll; Fehler nur im Protokoll."""
    a["gemeldet"] = True
    po = a.get("po")
    if not po:
        _log({"art": "abschluss_meldung", "issue": key}, "fehlt: kein PO-Satz im Bericht", jetzt)
        return
    try:
        ok, grund = melden(po)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abschluss_meldung", "issue": key, "text": po},
         "ok" if ok else f"fehler: {grund}", jetzt)


def _epic_schliessen(key, info, e, a, st, fertig, jetzt) -> bool:
    """Bericht liegt vor: Epic schliessen (schon zu: nur vermerken) und PO-Satz melden."""
    if a.get("epic_zu"):
        return True
    if st != "closed":
        if not fertig:
            return _verwerfen(key, e, a, jetzt)
        try:
            ok, grund = issue_schliessen(info["repo"], int(info["n"]))
        except Exception as exc:
            ok, grund = False, f"Fehler {_kurz(exc)}"
        _log({"art": "abschluss_epic_schliessen", "issue": key},
             "ok" if ok else f"fehler: {grund}", jetzt)
        if not ok:
            return False
    a["epic_zu"] = True
    if not a.get("gemeldet"):
        _melden(key, a, jetzt)
    return True


def _letzte_ausgabe(key, info, a, text, jetzt) -> bool:
    """Letzte Ausgabe der Sitzung als Kommentar ins Epic (einmal). True bei Erfolg."""
    if a.get("kommentiert"):
        return True
    rest = str(text or "").replace("```", "'''")[-KOMMENTAR_MAX:]
    body = ("Abschluss-Sitzung vom Dirigenten geschlossen (PO bedient, danach 30 min ohne "
            f"Antwort). Letzte Ausgabe:\n\n```\n{rest}\n```")
    try:
        ok, grund = _dd().issue_kommentar(info["repo"], int(info["n"]), body)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abschluss_kommentar", "issue": key}, "ok" if ok else f"fehler: {grund}",
         jetzt)
    if ok:
        a["kommentiert"] = True
    return bool(ok)


def _sitzung_pruefen(key, info, e, a, erg, status, text, jetzt) -> bool:
    """Bericht liegt vor, Epic zu: Sitzung schliessen, wenn bestaetigt und idle/done, PO
    bedient und 30 min idle, oder 7 Tage nach dem Bericht."""
    if not a.get("pane"):
        return _beendet(e, a)
    stehend = status in STEHEND
    if erg["wert"] == "bestaetigt" and stehend:
        grund = "PO zufrieden"
    elif jetzt - float(a.get("bericht_um") or jetzt) >= FRIST_S:
        grund = "7 Tage nach dem Bericht"
    elif a.get("beim_po") and stehend and \
            jetzt - float(a.get("idle_seit") or jetzt) >= IDLE_S:
        if not _letzte_ausgabe(key, info, a, text, jetzt):
            return False
        grund = "PO bedient, 30 min idle"
    else:
        return True
    if not _zu(key, a, grund, jetzt):
        return False
    return _beendet(e, a)


def _beendet(e, a) -> bool:
    a["status"] = "beendet"
    if e.get("status") == "abschluss":
        e["status"] = "erreicht"
    return True


def _einwaende(key, info, e, a, st, jetzt) -> bool:
    """Sitzung schliessen und Epic wieder oeffnen (je ein neuer Versuch, falls gescheitert)."""
    a["status"] = "einwaende"
    ok = _zu(key, a, "Einwände", jetzt) if a.get("pane") else True
    if not a.get("epic_offen"):
        if st == "closed":
            try:
                auf, grund = issue_oeffnen(info["repo"], int(info["n"]))
            except Exception as exc:
                auf, grund = False, f"Fehler {_kurz(exc)}"
            _log({"art": "abschluss_epic_oeffnen", "issue": key},
                 "ok" if auf else f"fehler: {grund}", jetzt)
            if not auf:
                return False
        a["epic_offen"] = True
        e.update(status="nicht_erreicht", seit=jetzt, ergebnis_um=jetzt)
        e.pop("ohne_luecken", None)
    if not a.get("pane"):
        a["status"] = "beendet"
    return ok


def _laeuft(key, info, e, a, st, fertig, jetzt, wartend) -> bool:
    """Kommentare auswerten; Abfragefehler: nichts passiert."""
    try:
        liste = kommentare(info["repo"], int(info["n"]))
    except Exception as exc:
        _log({"art": "abschluss_ergebnis", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
        return True
    seit = float(a.get("gestartet") or 0)
    erg, bericht = ergebnis(liste, seit, jetzt), _bericht(liste, seit)
    status, text = _pane(a, jetzt)
    if status == "blocked":
        wartend.append({"issue": key, "rechner": a.get("rechner")})
    if erg is not None and erg["wert"] == "einwaende":
        a.pop("ohne_bericht", None)
        return _einwaende(key, info, e, a, st, jetzt)
    if bericht is None:  # ohne `vorgestellt` schliesst nichts das Epic (auch nicht bestaetigt)
        stehend = status in STEHEND and jetzt - float(a.get("idle_seit") or jetzt) >= IDLE_S
        if (not a.get("pane") or stehend) and not a.get("ohne_bericht"):
            a["ohne_bericht"] = True
            _log({"art": OHNE_BERICHT, "issue": key, "grund": status or "Pane weg"}, "ok", jetzt)
        return True
    a.pop("ohne_bericht", None)
    a.setdefault("bericht_um", bericht["zeit"])
    if not a.get("po"):
        a["po"] = bericht.get("po")
    ok = _epic_schliessen(key, info, e, a, st, fertig, jetzt)
    if a.get("status") != "laeuft" or not a.get("epic_zu"):
        return ok
    return _sitzung_pruefen(key, info, e, a, erg, status, text, jetzt) and ok


def _schritt(key, info, e, abnahmen, jetzt, wartend) -> bool:
    a = e.get("abschluss")
    if not isinstance(a, dict) or a.get("status") not in ("angefordert", "laeuft", "einwaende",
                                                          "verworfen"):
        return True
    if a["status"] == "verworfen":
        return _zu(key, a, "Teil wieder offen", jetzt) if a.get("pane") else True
    try:
        st = _dd().issue_status(info["repo"], int(info["n"])).get("status")
    except Exception as exc:
        _log({"art": "abschluss_status", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
        return True
    if a["status"] == "einwaende":
        return _einwaende(key, info, e, a, st, jetzt)
    fertig = _de()._fertig(info, abnahmen)
    if a["status"] == "angefordert":
        return _starten(key, info, e, a, fertig, jetzt)
    return _laeuft(key, info, e, a, st, fertig, jetzt, wartend)


def _stoerungen(daten: dict, epics: dict, jetzt: float) -> bool:
    """`abschluss_ohne_bericht` je Repo an `dirigent_stoerung` (Fragesitzung #897)."""
    import dirigent_stoerung
    je_repo: dict = {info["repo"]: [] for info in epics.values()}
    for key, e in daten.items():
        repo, _, n = key.rpartition("#")
        a = e.get("abschluss")
        if n.isdigit() and isinstance(a, dict) and a.get("status") == "laeuft" \
                and a.get("ohne_bericht"):
            je_repo.setdefault(repo, []).append({"art": OHNE_BERICHT, "issue": int(n)})
    ok = True
    for repo, aktionen in sorted(je_repo.items()):
        auftrag = {"schluessel": f"epic-abschluss:{repo}", "repo": repo}
        repos = {a["issue"]: repo for a in aktionen}
        ok = dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, repos) and ok
        ok = dirigent_stoerung.behandeln(auftrag, aktionen, jetzt, repos) and ok
    return ok


def lauf(epics: dict, erreichbar: dict, jetzt: float) -> "tuple[bool, list]":
    """Abschluss fuer die im Lauf gesehenen Epics (`repo#n` -> {repo, n, soll}).
    (Erfolg, wartende Eintraege fuer `wartet.json`). Erfolg False bei gescheitertem Start,
    Schliessen, Oeffnen oder Kommentar; Abfragefehler nie."""
    de = _de()
    daten, alles_ok, wartend = de.ablage(), True, []
    abnahmen = _da().ablage()
    for key in sorted(epics):
        e = daten.get(key)
        if not isinstance(e, dict):
            continue
        vorher = repr(e)
        try:
            alles_ok = _schritt(key, epics[key], e, abnahmen, jetzt, wartend) and alles_ok
        except Exception as exc:
            _log({"art": "abschluss", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
            alles_ok = False
        if repr(e) != vorher:
            alles_ok = de._speichern(daten, jetzt) and alles_ok
    try:
        alles_ok = _stoerungen(daten, epics, jetzt) and alles_ok
    except Exception as exc:
        _log({"art": OHNE_BERICHT}, f"fehler: {_kurz(exc)}", jetzt)
        alles_ok = False
    return alles_ok, wartend


# --- Befehl `abschluss <repo>#<Epic>` ---------------------------------------------------------

def anfordern(key: str, jetzt: "float | None" = None) -> "tuple[bool, str]":
    """Bericht fuer ein registriertes, fertiges Epic anfordern (auch geschlossen).
    (ok, Grund). ValueError bei ungueltigem Schluessel."""
    jetzt = time.time() if jetzt is None else float(jetzt)
    repo, n = _da()._teile(key)
    key = f"{repo}#{n}"
    dd = _dd()
    if not any(a.get("art") == "epic" and a.get("repo") == repo and int(a.get("epic")) == n
               for a in dd.auftrag_list()):
        return False, f"kein Epic-Auftrag: {key}"
    soll = [{"repo": repo, **s} for s in dd.epic_soll(repo, n)]  # #982: Repo je Teil
    if not _de()._fertig({"soll": soll}, _da().ablage()):
        return False, f"Teile nicht fertig: {key}"
    daten = _de().ablage()
    e = daten.setdefault(key, {})
    if (e.get("abschluss") or {}).get("pane"):  # laufende Sitzung nie ueberschreiben
        return False, f"Abschluss-Sitzung laeuft schon: {key}"
    if e.get("status") in (None, "erreicht", "abschluss"):
        e["status"] = "abschluss"
    e["abschluss"] = {"status": "angefordert", "seit": jetzt}
    dd._schreiben(_de().ABLAGE, daten)
    _log({"art": "abschluss_anfordern", "issue": key}, "ok", jetzt)
    return True, "ok"
