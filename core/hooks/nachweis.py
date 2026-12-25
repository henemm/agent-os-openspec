#!/usr/bin/env python3
"""Intake-Weg „nur der Nachweis fehlt“ (#994): `workflow.py nachweis <N>`.

Wertet Issue, verknuepfte gemergte PRs und die juengste gueltige Abnahme (nach dem
letzten Merge, Autor mit Schreibrecht) aus und nennt den Weg:
`WEG=nachweis` (Abnahme „nicht erreicht“ mit Zeile `Fehlt: Nachweis`), `WEG=bau`
(Code fehlt, kein gemergter PR, keine gueltige Abnahme, „erreicht“, geschlossen,
Abfrage gescheitert) oder `WEG=pruefen` (ohne `Fehlt:`-Zeile; `--nur-nachweis`
macht daraus `nachweis`). Bei `WEG=nachweis` registriert sich die Sitzung am Issue
(issue_claim), ohne Workflow; der Stand liegt je Sitzung in `.claude/nachweis/`,
`--fertig` gibt ihn frei. Ohne eingeschaltete Registrierung rein lesend.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCHREIBRECHT = ("OWNER", "MEMBER", "COLLABORATOR")
_ERGEBNIS = {"abnahme: erreicht": "erreicht", "abnahme: nicht erreicht": "nicht_erreicht"}
FEHLT_RE = re.compile(r"(?im)^\s*(?:[-*+]\s+)?[*_]*fehlt[*_]*\s*:(.*)$")
SCHALTER = ("--uebernehmen", "--nur-nachweis", "--fertig")
_PRS_QUERY = (
    "query($owner:String!,$name:String!,$n:Int!){repository(owner:$owner,name:$name){"
    "issue(number:$n){closedByPullRequestsReferences(first:20,includeClosedPrs:true){"
    "nodes{number merged mergedAt}}}}}")


# --- Austauschbare I/O-Stellen (gh im Projektordner) --------------------------

def _gh_json(args: list):
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("gh fehlt")
    res = subprocess.run([gh] + args, capture_output=True, text=True, timeout=30,
                         stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
        raise RuntimeError(f"gh Exit {res.returncode}: {zeile[:150]}")
    return json.loads(res.stdout or "null")


def _ts(text) -> "float | None":
    if not text:
        return None
    return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()


def issue_daten(n: int) -> "tuple[bool, list]":
    """(Issue offen?, Kommentare im Format von `ergebnis`)."""
    daten = _gh_json(["issue", "view", str(int(n)), "--json", "state,comments"]) or {}
    kommentare = [{"rolle": c.get("authorAssociation"), "text": c.get("body") or "",
                   "zeit": _ts(c.get("createdAt"))} for c in daten.get("comments") or []]
    return str(daten.get("state") or "").upper() == "OPEN", kommentare


def merge_zeiten(n: int) -> list:
    """Merge-Zeitpunkte der PRs, die das Issue schliessen (Closes)."""
    daten = _gh_json(["api", "graphql", "-f", f"query={_PRS_QUERY}", "-F", "owner={owner}",
                      "-F", "name={repo}", "-F", f"n={int(n)}"])
    knoten = ((((daten or {}).get("data") or {}).get("repository") or {}).get("issue") or {})
    knoten = (knoten.get("closedByPullRequestsReferences") or {}).get("nodes") or []
    return [_ts(p.get("mergedAt")) for p in knoten if p.get("merged") and p.get("mergedAt")]


# --- Bewertung (rein) ------------------------------------------------------------

def ergebnis(kommentare: list, seit: float) -> "tuple[str, str] | None":
    """Rein: juengster gueltiger Ergebnis-Kommentar nach `seit` von Autoren mit
    Schreibrecht; erste Zeile `Abnahme: erreicht` / `Abnahme: nicht erreicht`."""
    best = None
    for k in kommentare or []:
        if str(k.get("rolle") or "").upper() not in SCHREIBRECHT:
            continue
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        if zeit <= float(seit):
            continue
        text = str(k.get("text") or "").strip()
        erste = text.splitlines()[0] if text else ""
        wert = _ERGEBNIS.get(erste.strip().strip("*_").strip().rstrip(".").strip().lower())
        if wert and (best is None or zeit >= best[2]):
            best = (wert, text, zeit)
    return None if best is None else (best[0], best[1])


def bewerten(offen: bool, merges: list, kommentare: list, nur_nachweis: bool = False):
    """(Weg, Grund, Befundtext) aus Issue-Stand, Merge-Zeiten und Kommentaren."""
    if not offen:
        return "bau", "Issue ist geschlossen", ""
    if not merges:
        return "bau", "kein verknuepfter gemergter PR", ""
    res = ergebnis(kommentare, max(merges))
    if res is None:
        return "bau", "keine gueltige Abnahme nach dem Merge", ""
    wert, text = res
    if wert == "erreicht":
        return "bau", "juengste Abnahme: erreicht", text
    fehlt = " ".join(FEHLT_RE.findall(text)).lower()
    if "code" in fehlt:
        return "bau", "Abnahme nennt fehlenden Code", text
    if "nachweis" in fehlt:
        return "nachweis", "Abnahme: nur der Nachweis fehlt", text
    if nur_nachweis:
        return "nachweis", "Befund gelesen: nur Nachweise fehlen (--nur-nachweis)", text
    return "pruefen", "Abnahme ohne Zeile 'Fehlt:', Befund lesen", text


def pruefen(n: int, nur_nachweis: bool = False):
    """Wie `bewerten`, aber mit Abfrage; Fehler ergeben `bau` mit Fehlergrund."""
    try:
        offen, kommentare = issue_daten(n)
        merges = [] if not offen else merge_zeiten(n)
    except Exception as exc:
        return "bau", f"Abfrage gescheitert ({str(exc)[:150]}), Intake wie bisher", ""
    return bewerten(offen, merges, kommentare, nur_nachweis)


# --- Registrierung ohne Workflow (Stand je Sitzung in .claude/nachweis/) -------------

def sitzung() -> str:
    """Kurze Sitzungskennung: CLAUDE_CODE_SESSION_ID, sonst Hash des Worktree-Ordners."""
    sid = re.sub(r"[^A-Za-z0-9]", "", os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if sid:
        return sid[:8]
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, timeout=5).stdout.strip()
    except Exception:
        top = ""
    return hashlib.sha1((top or os.getcwd()).encode()).hexdigest()[:8]


def _name(n: int) -> str:
    return f"nachweis-{int(n)}-{sitzung()}"


def _ablage(n: int) -> Path:
    from hook_utils import find_project_root
    return find_project_root() / ".claude" / "nachweis" / f"{int(n)}-{sitzung()}.json"


def _gespeichert(pfad: Path) -> dict:
    """Gespeicherter eigener Stand; fehlende oder kaputte Datei ergibt {}."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except Exception:
        return {}


def _claim_cfg():
    """(issue_claim, Einstellungen) bei eingeschalteter Registrierung, sonst None."""
    try:
        import issue_claim
        cfg = issue_claim.settings()
        return (issue_claim, cfg) if cfg.get("enabled") else None
    except Exception:
        return None


def eigener_stand(n: int, mod, cfg) -> "tuple[Path, dict]":
    """(Ablage, Stand) dieser Sitzung; ein am Issue nicht mehr aktiver Eintrag (etwa
    uebernommen) wird verworfen statt reaktiviert. Lesefehler: Stand bleibt (fail-open)."""
    pfad = _ablage(n)
    stand = _gespeichert(pfad)
    if stand.get("comment_id"):
        try:
            status = mod.remote_status(stand, cfg=cfg)
        except Exception:
            status = None
        if status and status != mod.ACTIVE:
            pfad.unlink(missing_ok=True)
            return pfad, {}
    return pfad, stand


def registrieren(n: int, take_over: bool) -> int:
    ctx = _claim_cfg()
    if ctx is None:
        return 0
    mod, cfg = ctx
    name = _name(n)
    pfad, existing = eigener_stand(n, mod, cfg)  # eigener Eintrag: kein zweiter Kommentar
    res = mod.register(n, name, "nachweis", take_over=take_over, existing=existing, cfg=cfg)
    if res["result"] == "conflict":
        pfad.unlink(missing_ok=True)  # eigener Eintrag ist nun zurueckgezogen
        text = mod.conflict_text(n, res["winner"], name)
        text = text.replace("es wurde kein Workflow angelegt", "nichts wurde registriert")
        print(text.replace(f"workflow.py start {name} --uebernehmen",
                           f"workflow.py nachweis {int(n)} --uebernehmen"), file=sys.stderr)
        return 1
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(res["claim"], ensure_ascii=False), encoding="utf-8")
    if res["result"] == "pending":
        print(f"WARNUNG: Registrierung an Issue #{n} nicht moeglich "
              f"({res.get('error') or 'unbekannt'}).", file=sys.stderr)
    else:
        print(f"REGISTRIERT=#{int(n)}")
    return 0


def fertig(n: int) -> int:
    """Eintrag dieser Sitzung freigeben; fremde Eintraege bleiben unberuehrt. Fail-open."""
    pfad = _ablage(n)
    ctx = _claim_cfg()
    if ctx is None or not pfad.is_file():
        print(f"Diese Sitzung hat keine Registrierung an Issue #{int(n)}, nichts freizugeben. "
              f"Gehoert der Eintrag einer anderen Sitzung: `workflow.py nachweis {int(n)} "
              "--uebernehmen`, danach `--fertig`.")
        return 0
    mod, cfg = ctx
    claim = _gespeichert(pfad)
    if not claim.get("comment_id"):  # nie am Issue angelegt
        pfad.unlink()
        print(f"FREIGEGEBEN=#{int(n)} (kein Kommentar am Issue)")
        return 0
    _, fehler = mod.release(claim, _name(n), "fertig", cfg=cfg)
    if fehler:
        print(f"WARNUNG: Eintrag an Issue #{int(n)} nicht freigegeben ({fehler}).",
              file=sys.stderr)
        return 0
    pfad.unlink()
    print(f"FREIGEGEBEN=#{int(n)}")
    return 0


def main(args: list) -> int:
    """`nachweis <N> [--uebernehmen] [--nur-nachweis] | <N> --fertig`. Exit-Code zurueck."""
    falsch = [a for a in args if a.startswith("--") and a not in SCHALTER]
    nummern = [a for a in args if not a.startswith("--")]
    if falsch or len(nummern) != 1 or not re.fullmatch(r"#?\d+", nummern[0].strip()):
        print(f"Unbekannt: {' '.join(falsch or nummern) or '(keine Nummer)'}\n"
              f"Usage: workflow.py nachweis <N> [{' | '.join(SCHALTER)}]", file=sys.stderr)
        return 1
    n = int(nummern[0].strip().lstrip("#"))
    if "--fertig" in args:
        return fertig(n)
    weg, grund, befund = pruefen(n, "--nur-nachweis" in args)
    print(f"WEG={weg}")
    print(f"GRUND={grund}")
    if befund:
        print("BEFUND:")
        print(befund)
    if weg != "nachweis":
        return 0
    return registrieren(n, "--uebernehmen" in args)
