#!/usr/bin/env python3
"""Plan-Fenster-Übersicht für steuernde Sitzungen (#765). Kein Hook.

Eine steuernde Sitzung hat keinen aktiven Workflow, aber einen eigenen Auftrag
(`.claude/auftrag/<key>.json`). Ihr Plan-Fenster zeigt statt des leeren Plans
die Übersicht: je Aufgabe Rechner, Zustand (arbeitet / wartet auf dich / ruht)
und Phase, erledigte Aufgaben, offene ohne Sitzung (rot) und nicht erreichbare
Rechner.

Quellen (alle nur lesend, jede darf ausfallen):
- herdr lokal `agent list` und je Rechner aus `herdr.plan_pane.machines` (sonst die
  Rechner mit Plaetzen aus der Rechnerdatei, #1049) `--machine <M> agent list`
  (`HERDR_BIN_PATH`); nur Sitzungen dieses Projekts;
- GitHub (`gh issue view`) für Titel und Registrierungen (`openspec-claim`).

Vorbild der Abfrage: henemm-infra `scripts/lage.py`. Nichts wird je in eine
Sitzung getippt; `uebersicht_text` wirft nie.
"""

import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

HERDR_TIMEOUT_S = 6.0
GH_TIMEOUT_S = 6.0
GH_CACHE_TTL_S = 300.0
TITLE_MAX = 48
RED = "\x1b[31m"
RESET = "\x1b[0m"

STATUS_TEXT = {"working": "arbeitet", "blocked": "wartet auf dich"}
REST_TEXT = "ruht"
NO_SESSION = "offen, keine Sitzung"

_WF_ISSUE_RE = re.compile(r"^\s*#(\d+)")
_PFAD_ISSUE_RE = re.compile(r"(?:^|/)issue-(\d+)$")
_MARKE_RE = re.compile(r"·\s*#(\d+)\s*$")  # #1061: Anmelde-Marke am Label-Ende
_LABEL_ENDE_RE = re.compile(r"#(\d+)\s*$")
_MAC_REPO_RE = re.compile(r"^/Users/[^/]+/Developer/([^/]+)")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
# #967: Hintergrundlauf: Zaehler in der Fussleiste ("· 1 shell ·"), laufender Teilagent
# (Zeile "◯ …" unter der Fussleiste) oder "✻ … · 1 shell still running" ueber der Eingabebox
_HINTERGRUND_RE = re.compile(r"·\s*\d+\s+(?:shells?|local agents?|monitors?|background tasks?)\b")
_NOCH_LAUFEND_RE = re.compile(r"^✻.*·\s*\d+\s+[^·]*\bstill running\b")
_TRENNER_RE = re.compile(r"^─{10,}$")
FUSSLEISTE_ZEILEN = 6  # ohne erkennbare Eingabebox
UEBER_BOX_ZEILEN = 3

_gh_cache: dict = {}  # {issue: (zeit, {"title": str|None, "claim": {...}})}


def _lokal() -> str:
    """#1049: Name des eigenen Rechners laut Rechnerdatei (Abfrage ohne `--machine`)."""
    import dirigent_rechner
    return dirigent_rechner.eigener()


def __getattr__(name: str):
    if name == "LOCAL_MACHINE":  # #1049: frueher fester Name, jetzt aus der Rechnerdatei
        return _lokal()
    raise AttributeError(name)


# --- rein -------------------------------------------------------------------

def _clean(value, limit: int = 80) -> str:
    return _CONTROL_RE.sub("", str(value or "")).strip()[:limit]


def status_text(status) -> str:
    """herdr `agent_status` -> Zustand in Alltagssprache."""
    return STATUS_TEXT.get(str(status or ""), REST_TEXT)


def _title_part(n: int, titles) -> str:
    title = (titles or {}).get(n) if isinstance(titles, dict) else None
    if not isinstance(title, str) or not title.strip():
        return f"#{n}"
    title = _clean(title, 200)
    if len(title) > TITLE_MAX:
        title = title[:TITLE_MAX - 1].rstrip() + "…"
    return f"#{n} {title}"


def _session_line(head: str, s: dict) -> str:
    parts = [head, _clean(s.get("machine")) or "?", status_text(s.get("status"))]
    phase = _clean(s.get("phase"))
    if phase:
        parts.append(phase)
    return " · ".join(parts)


def _claim_line(head: str, claim: dict) -> str:
    parts = [head, (_clean(claim.get("place")) or "anderswo") + ", registriert"]
    phase = _clean(claim.get("phase"))
    if phase and phase != "–":
        parts.append(phase)
    return " · ".join(parts)


def _issue_of(s) -> "int | None":
    try:
        n = int(s.get("issue"))
        return n if n > 0 else None
    except Exception:
        return None


def render_uebersicht(auftrag, sessions, unreachable=(), titles=None,
                      claims=None) -> str:
    """Übersicht als Text. Rein.

    `auftrag` wie `hook_utils.read_auftrag()` oder None; `sessions` Dicts mit
    `issue`, `machine`, `status` (Agent-Status der Herdr-App), `phase`; `unreachable`
    Rechnernamen ohne Antwort; `titles` {Nummer: Titel}; `claims` {Nummer:
    Registrierung (Felder `place`, `phase`)} für offene Aufgaben ohne herdr-Sitzung.
    """
    issues = []
    if isinstance(auftrag, dict):
        issues = [e for e in auftrag.get("issues") or [] if isinstance(e, dict)]
    open_n = [e.get("n") for e in issues if e.get("status") != "done"]
    done_n = [e.get("n") for e in issues if e.get("status") == "done"]
    by_issue: dict = {}
    for s in sessions or []:
        if not isinstance(s, dict):
            continue
        n = _issue_of(s)
        if n is not None:
            by_issue.setdefault(n, []).append(s)
    claims = claims if isinstance(claims, dict) else {}

    if issues:
        head = f"Übersicht · Auftrag: {len(open_n)} offen, {len(done_n)} erledigt"
    else:
        head = "Übersicht · kein Auftrag"
    lines = [head, ""]
    for n in open_n:
        label = _title_part(n, titles)
        if by_issue.get(n):
            lines += [_session_line(label, s) for s in by_issue[n]]
        elif isinstance(claims.get(n), dict):
            lines.append(_claim_line(label, claims[n]))
        else:
            lines.append(f"{RED}{label} · {NO_SESSION}{RESET}")
    known = set(open_n) | set(done_n)
    extra = [n for n in by_issue if n not in known]
    if extra:
        if open_n:
            lines.append("")
        lines.append("Weitere Sitzungen im Projekt:")
        for n in sorted(extra):
            lines += [_session_line(_title_part(n, titles), s) for s in by_issue[n]]
    if done_n:
        lines += ["", "erledigt: " + ", ".join(f"#{n}" for n in done_n)]
    if not open_n and not extra and not done_n:
        lines.append("Keine Aufgaben und keine Sitzungen im Projekt.")
    bad = [m for m in (unreachable or ()) if isinstance(m, str) and m]
    if bad:
        lines.append("")
        lines += [f"{_clean(m)}: nicht erreichbar" for m in bad]
    return "\n".join(lines)


# --- Abfragen (fail-open) -------------------------------------------------------

def repo_from_path(path) -> str:
    """Repo-Name aus einem Sitzungs-Pfad (Worktree- und Mac-Pfad beruecksichtigt)."""
    text = str(path or "").rstrip("/")
    m = _MAC_REPO_RE.match(text)
    if m:
        return m.group(1)
    return os.path.basename(text.split("/.claude/worktrees/")[0])


def _phase_of(tokens: dict) -> str:
    wf = str(tokens.get("wf") or "")
    if " · " in wf:
        return wf.split(" · ", 1)[1].strip()
    return " ".join(p for p in (str(tokens.get("phase") or ""),
                                str(tokens.get("step") or "")) if p).strip()


def _ersatz_nummer(a: dict, label: str = "") -> "int | None":
    """#938: Nummer ohne Token aus dem Pfad (`.../issue-<N>`), ersatzweise `#<N>` am
    Titelanfang, dann am Anfang des Bereichs-Labels; nur fuer den Dirigenten
    (Besetzt-Erkennung), nicht fuer die Anzeige. #1061: Marke `· #N` am Label-Ende zuerst,
    `#N` am Label-Ende zuletzt."""
    m = _MARKE_RE.search(str(label or ""))
    if not m:
        m = _PFAD_ISSUE_RE.search(str(a.get("cwd") or "").rstrip("/"))
    if not m:
        m = _WF_ISSUE_RE.match(str(a.get("title") or ""))
    if not m:
        m = _WF_ISSUE_RE.match(str(label or ""))
    if not m:
        m = _LABEL_ENDE_RE.search(str(label or ""))
    n = int(m.group(1)) if m else 0
    return n if n > 0 else None


def parse_agents(text: str, machine: str, labels: "dict | None" = None) -> list:
    """`agent list`-Antwort -> Sitzungs-Dicts (mit `repo`); ValueError bei Unlesbarem.
    #938: `labels` = workspace_id -> Label des Bereichs (Ersatz-Nummer nach Pfad/Titel)."""
    labels = labels if isinstance(labels, dict) else {}
    try:
        agents = json.loads(text)["result"]["agents"]
        if not isinstance(agents, list):
            raise TypeError
    except Exception:
        raise ValueError(f"{machine}: unlesbare Antwort") from None
    out = []
    for a in agents:
        if not isinstance(a, dict):
            continue
        tokens = a.get("tokens") if isinstance(a.get("tokens"), dict) else {}
        issue = tokens.get("issue")
        if not issue:
            m = _WF_ISSUE_RE.match(str(tokens.get("wf") or ""))
            issue = m.group(1) if m else None
        out.append({"issue": issue, "machine": machine, "status": a.get("agent_status"),
                    "phase": _phase_of(tokens), "repo": repo_from_path(a.get("cwd")),
                    "pane": a.get("pane_id"),
                    # #913: naechster Schritt und Wartegrund fuer den Dirigenten
                    "next": str(tokens.get("next") or ""),
                    "wartet": str(tokens.get("wartet") or ""),
                    "wartet_bis": str(tokens.get("wartet_bis") or ""),  # #902
                    "state": str(tokens.get("state") or ""),  # #990: `du` = wartet auf PO
                    "workspace_id": a.get("workspace_id"),
                    "bereich": labels.get(a.get("workspace_id")),  # #1071: None = unbekannt
                    "terminal": a.get("terminal_id"), "seq": a.get("state_change_seq"),
                    "issue_ersatz": _ersatz_nummer(a, labels.get(a.get("workspace_id"))),
                    "angemeldet": bool(_MARKE_RE.search(  # #1061
                        str(labels.get(a.get("workspace_id")) or "")))})
    return out


def hintergrund_aus_text(text) -> bool:
    """#967: laeuft ein Hintergrundlauf? Rein. Ausgewertet wird der ganze Block nach der
    Eingabebox (Fussleiste, Teilagenten-Liste) und die Zeilen direkt ueber der Box."""
    zeilen = [z.strip() for z in str(text or "").splitlines() if z.strip()]
    trenner = [i for i, z in enumerate(zeilen) if _TRENNER_RE.match(z)]
    if len(trenner) >= 2:
        unten = zeilen[trenner[-1] + 1:]
        oben = zeilen[max(0, trenner[-2] - UEBER_BOX_ZEILEN):trenner[-2]]
    else:
        unten, oben = zeilen[-FUSSLEISTE_ZEILEN:], []
    return (any(_HINTERGRUND_RE.search(z) or z.startswith("◯") for z in unten)
            or any(_NOCH_LAUFEND_RE.search(z) for z in oben))


def eingabe_aus_text(text) -> "str | None":
    """#1071: Inhalt der Eingabebox (`❯ …` zwischen zwei `─`-Linien); None ohne Box (Dialog)."""
    zeilen = [z.strip() for z in str(text or "").splitlines() if z.strip()]
    trenner = [i for i, z in enumerate(zeilen) if _TRENNER_RE.match(z)]
    box = zeilen[trenner[-2] + 1:trenner[-1]] if len(trenner) >= 2 else []
    if not box or not box[0].startswith("❯"):
        return None
    return "\n".join([box[0][1:].strip()] + box[1:])


def bildschirm(pane, machine) -> "str | None":
    """#1071: sichtbaren Bildschirm per Herdr-Binary (`pane read`) lesen; None = unlesbar. Wirft nie."""
    binary = _binary()
    if binary is None or not pane:
        return None
    ort = ["--machine", machine] if machine and machine != _lokal() else []
    try:
        res = subprocess.run([binary] + ort + ["pane", "read", "--source", "visible", str(pane)],
                             stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=HERDR_TIMEOUT_S, close_fds=True)
    except Exception:
        return None
    return res.stdout if res.returncode == 0 else None


def hintergrund_laeuft(pane, machine) -> bool:
    """#967: sichtbaren Bildschirm über `bildschirm()` lesen; jeder Fehler -> False."""
    text = bildschirm(pane, machine)
    return text is not None and hintergrund_aus_text(text)


def _herdr_agents(binary: str, machine: "str | None") -> list:
    argv = [binary] + (["--machine", machine] if machine else []) + ["agent", "list"]
    res = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         timeout=HERDR_TIMEOUT_S, close_fds=True)
    if res.returncode != 0:
        raise RuntimeError(f"Exit {res.returncode}")
    return parse_agents(res.stdout, machine or _lokal(),
                        labels=_workspace_labels(binary, machine))


def _workspace_labels(binary: str, machine: "str | None") -> dict:
    """#938: workspace_id -> Label per `workspace list`; {} bei jedem Fehler."""
    argv = [binary] + (["--machine", machine] if machine else []) + ["workspace", "list"]
    try:
        res = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=HERDR_TIMEOUT_S, close_fds=True)
        if res.returncode != 0:
            return {}
        spaces = json.loads(res.stdout)["result"]["workspaces"]
        return {w["workspace_id"]: str(w.get("label") or "") for w in spaces
                if isinstance(w, dict) and w.get("workspace_id")}
    except Exception:
        return {}


def _machines() -> list:
    """#943: Projekteintrag `herdr.plan_pane.machines`; leer (Cron im Home) -> #1049: die
    Rechner mit Plaetzen aus der Rechnerdatei ausser dem eigenen."""
    try:
        import herdr_bridge
        machines = list(herdr_bridge.plan_pane_settings().get("machines") or [])
    except Exception:
        machines = []
    if machines:
        return machines
    try:
        import dirigent_rechner
        cfg = dirigent_rechner.laden()
        eigen = dirigent_rechner.eigener(cfg)
        return [r for r, n in dirigent_rechner.plaetze(cfg).items() if n > 0 and r != eigen]
    except Exception:
        return []


def _binary() -> "str | None":
    try:
        import herdr_bridge
        return herdr_bridge._binary()
    except Exception:
        return None


def _arbeitsordner() -> dict:
    """#1046: {Rechner: {Ordnername: Issue-Repo}} aus der Plugin-Datei, sonst rechner.json;
    bei Fehlern leer."""
    try:
        import dirigent_rechner
        return dirigent_rechner.arbeitsordner_zuordnung()
    except Exception:
        return {}


def collect_sessions(repo: str, zusatz: "list | None" = None,
                     alle: "list | None" = None) -> "tuple[list, list]":
    """(Sitzungen dieses Projekts mit Issue, nicht erreichbare Rechner). Wirft nie.
    #938: auch Sitzungen ohne Token mit Ersatz-Nummer (`issue_ersatz`).
    #963: `zusatz` = weitere bekannte Rechner (herdr), zusaetzlich zu `config.yaml`.
    #969: `alle` (Liste) wird mit allen Agenten aller Projekte gefuellt."""
    weitere = list(dict.fromkeys(list(_machines()) + list(zusatz or [])))
    lokal = _lokal()
    machines = [None] + [m for m in weitere if m != lokal]
    binary = _binary()
    if binary is None:
        return [], [m or lokal for m in machines]
    sessions, unreachable = [], []

    def ask(machine):
        try:
            return machine, _herdr_agents(binary, machine)
        except Exception:
            return machine, None

    with ThreadPoolExecutor(max_workers=max(1, len(machines))) as pool:
        results = list(pool.map(ask, machines))
    zuordnung = _arbeitsordner()
    for machine, found in results:
        if found is None:
            unreachable.append(machine or lokal)
            continue
        eigen = zuordnung.get(machine or lokal) or {}
        for s in found:  # #1046: Sitzung im Arbeitsordner zaehlt fuer das Issue-Repo
            if s.get("repo") in eigen:
                s["repo"] = eigen[s["repo"]]
        if alle is not None:
            alle.extend(found)
        sessions += [s for s in found if s.get("repo") == repo
                     and (_issue_of(s) or s.get("issue_ersatz"))]
    return sessions, unreachable


def _gh_issue(n: int, cwd: str) -> dict:
    """Titel und aktive Registrierung eines Issues; {} bei jedem Fehler."""
    import shutil
    gh = shutil.which("gh")
    if not gh:
        return {}
    try:
        res = subprocess.run([gh, "issue", "view", str(n), "--json", "title,state,comments"],
                             stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=GH_TIMEOUT_S, cwd=cwd, close_fds=True)
        if res.returncode != 0:
            return {}
        data = json.loads(res.stdout)
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    out = {"title": data.get("title") if isinstance(data.get("title"), str) else None}
    try:
        import issue_claim
        if str(data.get("state") or "open").lower() == "open":
            active, eigene = [], []
            for c in data.get("comments") or []:
                fields = issue_claim.parse_comment(c.get("body")) if isinstance(c, dict) else None
                if fields and str(c.get("authorAssociation") or "").upper() == "OWNER":
                    eigene.append((str(c.get("createdAt") or "9999"), fields))
                    if fields.get("status") == issue_claim.ACTIVE:
                        active.append(eigene[-1])
            if active:
                out["claim"] = min(active, key=lambda x: x[0])[1]
            # #1075: juengster Eintrag nach Auslieferung freigegeben -> Workflow fertig
            letzter = max(eigene, key=lambda x: x[0])[1] if eigene else {}
            out["fertig"] = (not active and letzter.get("status") == issue_claim.RELEASED
                             and letzter.get("phase") == "phase8_complete")
    except Exception:
        pass
    return out


def _github_info(numbers, cwd: str) -> "tuple[dict, dict]":
    """({n: Titel}, {n: Registrierung}) mit Cache (GH_CACHE_TTL_S). Wirft nie."""
    now = time.monotonic()
    todo = [n for n in numbers
            if n not in _gh_cache or now - _gh_cache[n][0] > GH_CACHE_TTL_S]
    if todo:
        try:
            with ThreadPoolExecutor(max_workers=min(6, len(todo))) as pool:
                for n, info in zip(todo, pool.map(lambda x: _gh_issue(x, cwd), todo)):
                    _gh_cache[n] = (now, dict(info, cwd=cwd))  # #1143: Ordner des Repos
        except Exception:
            pass
    titles, claims = {}, {}
    for n in numbers:
        info = (_gh_cache.get(n) or (0, {}))[1]
        if info.get("title"):
            titles[n] = info["title"]
        if isinstance(info.get("claim"), dict):
            claims[n] = info["claim"]
    return titles, claims


def workflow_fertig(numbers, cwd: str) -> set:
    """#1075: offene Issues, deren juengste Registrierung in Phase 8 freigegeben ist (der
    Workflow ist ausgeliefert, die Sitzung traegt keine Tokens mehr). Gleicher Cache wie
    `_github_info`, also im Takt ohne weitere Abfrage. Wirft nie."""
    _github_info(list(numbers), cwd)
    return {n for n in numbers if (_gh_cache.get(n) or (0, {}))[1].get("fertig") is True}


def _project_root(root) -> Path:
    if root is not None:
        return Path(root)
    from hook_utils import find_project_root
    return find_project_root()


def read_auftrag(root=None) -> "dict | None":
    try:
        from hook_utils import read_auftrag as _read
        return _read(root)
    except Exception:
        return None


def uebersicht_text(root=None) -> str:
    """Übersicht der steuernden Sitzung als Text; wirft nie, nur lesend."""
    try:
        base = _project_root(root)
        repo = repo_from_path(str(base))
        auftrag = read_auftrag(root)
        sessions, unreachable = collect_sessions(repo)
        numbers = []
        for e in (auftrag or {}).get("issues") or []:
            if isinstance(e, dict) and isinstance(e.get("n"), int):
                numbers.append(e["n"])
        for s in sessions:
            n = _issue_of(s)
            if n is not None and n not in numbers:
                numbers.append(n)
        titles, claims = _github_info(numbers, str(base))
        return render_uebersicht(auftrag, sessions, unreachable, titles, claims)
    except BaseException:
        try:
            return render_uebersicht(read_auftrag(root), [], ())
        except BaseException:
            return "Übersicht nicht verfügbar"


if __name__ == "__main__":
    sys.stdout.write(uebersicht_text() + "\n")
