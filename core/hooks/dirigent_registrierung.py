"""#966: verwaiste Registrierungen ("hier arbeitet jemand") freigeben.

Schliesst der Dienst eine Sitzung oder oeffnet die Abnahme ein Issue wieder, wird `repo#n`
mit Zeitpunkt vorgemerkt (`registrierung.json` im Dienst-Ordner). Im naechsten Lauf, vor
der Planung, setzt `lauf()` aktive OWNER-Eintraege mit `Erreichbar: herdr`, die vor dem
Vermerk angelegt wurden, auf `freigegeben`, sofern keine Sitzung des Issues mehr lebt, kein
frischer Start laeuft und jeder feste Rechner antwortet. Der Vermerk verfaellt nach 24 h.
Ohne Vermerk keine GitHub-Abfrage.
#1143: `beobachten()` setzt den Vermerk auch fuer aktive Registrierungen, deren Sitzung seit
30 Minuten fehlt; ist die Freigabe nicht sicher, meldet es die Aufgabe als Stoerung.
"""

import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATEI = "registrierung.json"
VERFALL_S = 24 * 3600
GH_TIMEOUT_S = 30
_LOG_AUFTRAG = {"schluessel": "registrierung"}


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _laden(jetzt: float) -> dict:
    """Gueltige Vermerke `repo#n` -> {repo, n, ts}; verfallene fallen heraus."""
    daten = _dd()._lesen(DATEI, {})
    daten = daten if isinstance(daten, dict) else {}
    out = {}
    for key, v in daten.items():
        try:
            if isinstance(v, dict) and jetzt - float(v["ts"]) < VERFALL_S:
                out[key] = {"repo": str(v["repo"]), "n": int(v["n"]), "ts": float(v["ts"])}
                if v.get("beobachtet"):  # #1143
                    out[key].update(beobachtet=True, rechner=v.get("rechner"))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def vormerken(repo, n, jetzt: float, beobachtet: bool = False, rechner=None) -> None:
    """`repo#n` mit Zeitpunkt merken. Wirft nie (Fehler: Protokollzeile).
    #1143: `beobachtet` (mit gemerktem `rechner`) kennzeichnet Vermerke aus `beobachten()`."""
    if not repo or not n:
        return
    key = f"{repo}#{int(n)}"
    try:
        daten = _laden(jetzt)
        daten[key] = {"repo": repo, "n": int(n), "ts": float(jetzt)}
        if beobachtet:
            daten[key].update(beobachtet=True, rechner=rechner)
        _dd()._schreiben(DATEI, daten)
    except Exception as exc:
        _log(key, f"fehler: Vermerk {type(exc).__name__}: {str(exc)[:150]}", jetzt, "vormerken")


def _log(key: str, ergebnis: str, jetzt: float, art: str = "freigeben") -> None:
    _dd()._log(_LOG_AUFTRAG, {"art": f"registrierung_{art}", "issue": key}, ergebnis, jetzt)


def _gh(args: list, root: str) -> str:
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("gh fehlt")
    res = subprocess.run([gh] + args, cwd=root, capture_output=True, text=True,
                         timeout=GH_TIMEOUT_S, stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
        raise RuntimeError(f"gh Exit {res.returncode}: {zeile[:150]}")
    return res.stdout or ""


def _ts(text) -> "float | None":
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def _verwaist(c, seit: float) -> "dict | None":
    """Felder eines freizugebenden Eintrags oder None."""
    import issue_claim
    f = issue_claim.parse_comment(c.get("body")) if isinstance(c, dict) else None
    if (not f or f.get("status") != issue_claim.ACTIVE or f.get("reach") != "herdr"
            or str(c.get("author_association") or "").upper() != "OWNER"):
        return None
    erstellt = _ts(c.get("created_at"))
    return f if erstellt is not None and erstellt < seit else None


def _freigeben(repo: str, n: int, seit: float) -> int:
    """Verwaiste Eintraege am Issue freigeben; Anzahl. Wirft bei gh-Fehlern."""
    import issue_claim
    root = _dd().repo_ordner(repo)
    roh = _gh(["api", f"repos/{{owner}}/{{repo}}/issues/{int(n)}/comments?per_page=100",
               "--paginate"], root)
    kommentare = issue_claim._json_stream(roh) if roh.strip() else []
    zahl = 0
    for c in kommentare if isinstance(kommentare, list) else []:
        felder = _verwaist(c, seit)
        if felder is None:
            continue
        text = issue_claim.build_comment(dict(felder, status=issue_claim.RELEASED))
        _gh(["api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/issues/comments/{c.get('id')}",
             "-f", f"body={text}"], root)
        zahl += 1
    return zahl


def _lebend(ist: dict, zustand: dict, repo: str) -> set:
    """Issues mit lebender Sitzung (mit/ohne Kennung) oder frischem Start."""
    lebt = {s.get("issue") for s in ist.get("sitzungen") or []}
    lebt |= {b.get("issue") for b in ist.get("besetzt") or []}
    lebt |= {int(g.get("n") or 0) for g in (zustand.get("gestartet") or {}).values()
             if g.get("repo") == repo}
    return {int(n) for n in lebt if str(n).isdigit()}


def _repo_lauf(repo: str, vermerke: list, zustand: dict, jetzt: float) -> "tuple[bool, list]":
    """(alles ok, erledigte Schluessel) fuer ein Repo."""
    try:
        ist = _dd().ist_sammeln({"repo": repo}, [], jetzt)
    except Exception as exc:
        _log(repo, f"fehler: Sitzungen {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False, []
    fest_ok = all((ist.get("erreichbar") or {}).values())  # sonst: #966-Vermerk bleibt
    lebt, ok, fertig = _lebend(ist, zustand, repo), True, []
    for key, v in vermerke:
        if v.get("beobachtet"):  # #1143: dieselbe Pruefung wie beim Vermerken, sonst weg
            grund = ("Sitzung lebt" if v["n"] in lebt else "Vermerk veraltet"
                     if jetzt - v["ts"] > LUECKE_S else _unsicher("herdr", v["rechner"], ist))
            if grund:
                _log(key, f"verworfen: {grund}", jetzt)
                fertig.append(key)
                continue
        elif not fest_ok or v["n"] in lebt:
            continue
        try:
            zahl = _freigeben(repo, v["n"], v["ts"])
        except Exception as exc:
            _log(key, f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
            ok = False
            continue
        _log(key, f"ok: {zahl} freigegeben", jetzt)
        fertig.append(key)
    return ok, fertig


def _rechner_bekannt() -> bool:
    """Ohne lesbare Rechnerliste kann eine Sitzung auf einem nicht konfigurierten Rechner
    unsichtbar bleiben: dann nichts freigeben."""
    import dirigent_rechner
    return dirigent_rechner.bekannte(dirigent_rechner.maschinen_text()) is not None


def lauf(zustand: dict, jetzt: float) -> bool:
    """Vorgemerkte Issues freigeben; False, wenn etwas scheiterte. Wirft nie."""
    try:
        alle = _laden(jetzt)
        if not alle:
            return True
        if not _rechner_bekannt():
            _log("-", "wartet: herdr machine list unlesbar, nichts freigegeben", jetzt)
            return True
        ok, fertig = True, []
        for repo in sorted({v["repo"] for v in alle.values()}):
            teil = [(k, v) for k, v in sorted(alle.items()) if v["repo"] == repo]
            r_ok, r_fertig = _repo_lauf(repo, teil, zustand, jetzt)
            ok, fertig = ok and r_ok, fertig + r_fertig
        rest = {k: v for k, v in _laden(jetzt).items()
                if k not in fertig or v["ts"] != alle[k]["ts"]}
        _dd()._schreiben(DATEI, rest)
        return ok
    except Exception as exc:
        _log("-", f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False


# --- #1143: aktive Registrierungen ohne Sitzung beobachten -----------------------------

UHR_DATEI = "registrierung_uhr.json"
FRIST_S = 30 * 60
LUECKE_S = 10 * 60  # laenger nicht beobachtet: Frist beginnt neu


def _uhr_lesen() -> dict:
    """`repo#n` -> {seit, zuletzt, rechner, vermerkt, gemeldet}; ueberlebt den Neustart."""
    daten = _dd()._lesen(UHR_DATEI, {})
    daten = daten if isinstance(daten, dict) else {}
    return {k: v for k, v in daten.items() if isinstance(v, dict)}


def _sitzungsrechner(ist: dict, n: int) -> "str | None":
    for s in list(ist.get("sitzungen") or []) + list(ist.get("besetzt") or []):
        if s.get("issue") == n and s.get("rechner"):
            return s["rechner"]
    return None


def _unsicher(reach, rechner, ist: dict) -> "str | None":
    """Grund, warum eine Freigabe nicht sicher ist; None, wenn sie sicher ist."""
    import dirigent_rechner
    if reach != "herdr":
        return f"Erreichbar: {reach}"
    bekannt = dirigent_rechner.bekannte(dirigent_rechner.maschinen_text())
    if bekannt is None:
        return "herdr machine list unlesbar"
    erreichbar, eigen = ist.get("erreichbar") or {}, _dd().eigener_rechner()
    if not all(erreichbar.values()):
        return "fester Rechner antwortet nicht"
    pruefen = [rechner] if rechner else sorted(bekannt)
    weg = [r for r in pruefen if r != eigen and erreichbar.get(r) is not True]
    return f"Rechner nicht erreichbar: {', '.join(weg)}" if weg else None


def _eins(e: dict, repo: str, n: int, reach, ist: dict, zustand: dict,
          jetzt: float) -> "dict | None":
    """Uhr eines Issues fortschreiben; Stoerung oder None. Sitzung lebt oder Luecke in der
    Beobachtung: Frist neu, #1143-Vermerk weg (gemerkter Rechner bleibt)."""
    key, rechner = f"{repo}#{n}", _sitzungsrechner(ist, n)
    if rechner:
        e["rechner"] = rechner
    lebt = n in _lebend(ist, zustand, repo)
    luecke = jetzt - float(e.get("zuletzt", jetzt)) > LUECKE_S
    e["zuletzt"] = jetzt
    if lebt or luecke:  # nach einer Luecke bleibt eine Meldung bestehen
        for feld in ("seit", "vermerkt") + (("gemeldet",) if lebt else ()):
            e.pop(feld, None)
        _vermerk_weg(key, jetzt)
    if lebt:
        return None
    e.setdefault("seit", jetzt)
    if jetzt - float(e["seit"]) < FRIST_S:
        return _stoerung(repo, n, e) if e.get("gemeldet") else None
    grund = _unsicher(reach, e.get("rechner"), ist)
    if grund is not None:
        e.pop("vermerkt", None)
        _vermerk_weg(key, jetzt)
        e["gemeldet"] = grund
        return _stoerung(repo, n, e)
    e.pop("gemeldet", None)
    if not e.get("vermerkt"):
        _log(key, "ok: 30 min ohne Sitzung, vorgemerkt", jetzt, "beobachten")
    e["vermerkt"] = jetzt
    if (_laden(jetzt).get(key) or {"beobachtet": True}).get("beobachtet"):  # #966 bleibt
        vormerken(repo, n, jetzt, beobachtet=True, rechner=e.get("rechner"))
    return None


def _stoerung(repo: str, n: int, e: dict) -> dict:
    return {"art": "registrierung_unsicher", "issue": n, "repo": repo,
            "grund": e.get("gemeldet"), "rechner": e.get("rechner"), "seit": e.get("seit")}


def _vermerk_weg(key: str, jetzt: float) -> None:
    """#1143-Vermerk entfernen; einen #966-Vermerk nicht anfassen."""
    daten = _laden(jetzt)
    if (daten.get(key) or {}).get("beobachtet"):
        del daten[key]
        _dd()._schreiben(DATEI, daten)


def _info(n: int, repo: str) -> dict:
    """Titel und Registrierung im richtigen Repo; ohne `title` = gh-Fehler. Aus dem Cache
    von `lage_uebersicht`, wenn er fuer den Ordner des Repos gilt, sonst eigene Abfrage."""
    import lage_uebersicht as lu
    root = str(_dd().repo_ordner(repo))
    eintrag = lu._gh_cache.get(n)
    if eintrag and eintrag[1].get("cwd") == root:
        return eintrag[1]
    return lu._gh_issue(n, root)


def _aufgabe(uhr: dict, s: dict, ist: dict, zustand: dict, jetzt: float) -> "dict | None":
    import issue_claim
    repo, n = s.get("repo"), int(s["n"])
    key, claim = f"{repo}#{n}", None
    if s.get("status") == "open":
        info = _info(n, repo)
        if "title" not in info:  # gh-Fehler: Uhr, Rechner und Meldung bleiben
            e = uhr.get(key) or {}
            return _stoerung(repo, n, e) if e.get("gemeldet") else None
        claim = info.get("claim")
    if not isinstance(claim, dict) or claim.get("reach") == issue_claim.CLOUD_REACH:
        if uhr.pop(key, None) is not None:
            _vermerk_weg(key, jetzt)
        return None
    return _eins(uhr.setdefault(key, {}), repo, n, claim.get("reach"), ist, zustand, jetzt)


def beobachten(soll: list, ist: dict, zustand: dict, jetzt: float) -> list:
    """#1143: eigene Aufgaben mit aktiver Registrierung (nicht Cloud) beobachten. Nach
    FRIST_S ohne Sitzung und ohne frischen Start: gekennzeichneter Vermerk wie #966, falls
    sicher, sonst Stoerung `registrierung_unsicher`. Nicht mehr offen oder ohne
    Registrierung: Uhr und Vermerk weg. Liefert die Stoerungen. Wirft nie."""
    try:
        uhr, out = _uhr_lesen(), []
        vorher = json.dumps(uhr, sort_keys=True)
        for s in soll:
            if s.get("fremd"):
                continue
            aktion = _aufgabe(uhr, s, ist, zustand, jetzt)
            out += [aktion] if aktion else []
        if json.dumps(uhr, sort_keys=True) != vorher:
            _dd()._schreiben(UHR_DATEI, uhr)
        return out
    except Exception as exc:
        _log("-", f"fehler: Beobachtung {type(exc).__name__}: {str(exc)[:150]}", jetzt,
             "beobachten")
        return []
