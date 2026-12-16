"""#966: verwaiste Registrierungen ("hier arbeitet jemand") freigeben.

Schliesst der Dienst eine Sitzung oder oeffnet die Abnahme ein Issue wieder, wird `repo#n`
mit Zeitpunkt vorgemerkt (`registrierung.json` im Dienst-Ordner). Im naechsten Lauf, vor
der Planung, setzt `lauf()` aktive OWNER-Eintraege mit `Erreichbar: herdr`, die vor dem
Vermerk angelegt wurden, auf `freigegeben`, sofern keine Sitzung des Issues mehr lebt, kein
frischer Start laeuft und jeder feste Rechner antwortet. Der Vermerk verfaellt nach 24 h.
Ohne Vermerk keine GitHub-Abfrage.
"""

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
        except (KeyError, TypeError, ValueError):
            continue
    return out


def vormerken(repo, n, jetzt: float) -> None:
    """`repo#n` mit Zeitpunkt merken. Wirft nie (Fehler: Protokollzeile)."""
    if not repo or not n:
        return
    key = f"{repo}#{int(n)}"
    try:
        daten = _laden(jetzt)
        daten[key] = {"repo": repo, "n": int(n), "ts": float(jetzt)}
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
    if not all((ist.get("erreichbar") or {}).values()):
        return True, []  # fester Rechner antwortet nicht: Vermerk bleibt
    lebt, ok, fertig = _lebend(ist, zustand, repo), True, []
    for key, v in vermerke:
        if v["n"] in lebt:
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
