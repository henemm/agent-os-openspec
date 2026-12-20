#!/usr/bin/env python3
"""Naechster Vorschlag nach dem Abschluss (Issue #589, Teil A). KEIN Hook.

Utility fuer `workflow.py endstate`, Plan und Seitenleiste: Meldet ein Workflow
"fertig", nennt die Schlusszeile die passende naechste Aufgabe
(`/00-intake #M` mit kurzer Begruendung).

- `choose(raw, done_number, claimed, spur=None, now=None)`: reine Auswahl ohne
  Netz-, Datei- oder Config-Zugriff. Rangfolge Epic-Geschwister, gleicher
  Meilenstein, gleiche Spur (Label `spur:<name>`, #591), verwandte Aufgabe,
  wichtigste offene Aufgabe; Ergebnis `{"n", "source", "reason", "title"}` oder None.
  Sitzungs-Epic (#610, `raw["session"]` aus dem herdr-Workspace-Namen): dann
  allein dessen offene Kinder in Plan-Reihenfolge, sonst `n=None`/`epic-leer`;
  von anderen herdr-Sitzungen bearbeitete Issues (Token `wf`) fallen immer weg.
- `fetch(root, done_number, timeout_s)`: Rohdaten ausschliesslich per `gh api`
  (REST, nie GraphQL), fail-open: jeder Fehler ergibt None, nie eine Ausnahme.
- `write_cache`/`read_cache`: Rohdaten in `<root>/.claude/next_suggestion.json`
  (atomar, Schluessel erledigte Nummer, TTL); `choose` laeuft bei jedem Lesen
  frisch, damit das Session-Register nie veraltet.
- `issue_facts`/`write_issue_facts`/`read_issue_facts` (#600): Zustand, Labels und
  offene Unter-Issues eines Issues, Cache `<root>/.claude/issue_facts.json`.
- `settings(config)`: Kill-Switch `next_suggestion.enabled` (nur das Literal
  `false` schaltet ab), `timeout_s`, `cache_ttl_s`.

Netz nur in `workflow.py endstate`; `end_state`, Plan und Seitenleiste lesen
nur den Cache.
"""

import json
import os
import re
import time
import unicodedata
from pathlib import Path

CACHE_FILENAME = "next_suggestion.json"
DEFAULT_TIMEOUT_S = 8
DEFAULT_CACHE_TTL_S = 300
TITLE_MAX = 60
SOURCE_TEXT = {
    "epic": "gleiche Sammelaufgabe",
    "reihenfolge": "steht im Backlog oben",  # #1266
    "milestone": "gleicher Meilenstein",
    "spur": "gleiche Spur",
    "related": "knüpft an eine Aufgabe an",
    "priority": "wichtigste offene Aufgabe",
}
PRIORITY_RANK = {"priority:critical": 0, "priority:high": 1, "priority:medium": 2,
                 "priority:low": 3}
EXCLUDED_LABELS = {"epic", "status:deferred", "spec-proposal"}
_HASH_NUM_RE = re.compile(r"#(\d+)(?!\d)")
# GitHub-Schliesswoerter im PR-Body (#593): nur sie schliessen ein Issue aus.
_CLOSE_RE = re.compile(
    r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s*#(\d+)(?!\d)")
# `/` am Wortanfang vor Buchstabe/Ziffer (Slash-Befehl); Pfade wie core/hooks bleiben.
_SLASH_CMD_RE = re.compile(r"(?<![\w/.])/(?=[^\W_])")
# Marker ausserhalb der Kategorie So: ‼ (Po), ⁉ (Po), ℹ (Ll), VS16, ZWJ.
_MARKER_EXTRA = frozenset("\u203c\u2049\u2139\ufe0f\u200d")
# Ersatzwoerter fuer Treffer von klartext_gate.MUSTER (#593); keines trifft MUSTER.
_GIT_ERSATZ = {
    **dict.fromkeys(("branch", "branches", "zweig", "zweige", "zweigen"), "Arbeitsstand"),
    **dict.fromkeys(("commit", "commits"), "Änderung"),
    **dict.fromkeys(("committe", "committet", "committed", "committen", "committest"),
                    "gespeichert"),
    **dict.fromkeys(("merge", "merges"), "Zusammenführung"),
    "gemergt": "übernommen", "mergen": "übernehmen",
    **dict.fromkeys(("pull request", "pull-request", "pull requests", "pull-requests",
                     "pr", "prs"), "Änderungsvorschlag"),
    **dict.fromkeys(("worktree", "worktrees"), "Arbeitsordner"),
    "push": "Hochladen", "gepusht": "hochgeladen", "pushen": "hochladen",
    "rebase": "Nachziehen", "rebasen": "nachziehen",
    **dict.fromkeys(("cherry-pick", "cherrypick", "cherry-picks", "cherrypicks"), "Übernahme"),
    "checkout": "Arbeitskopie", "origin/main": "Hauptstand", "main-zweig": "Hauptstand",
    "auf main": "auf dem Hauptstand", "stash": "Zwischenablage", "ci": "automatische Prüfung",
}


# --- Settings ----------------------------------------------------------------

def _positive(value, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return default
    return value


def settings(config=None) -> dict:
    """`{"enabled", "timeout_s", "cache_ttl_s"}` aus `next_suggestion` der Config.

    Nur das Literal `false` schaltet ab (Muster `auftrag_settings`); fehlender
    Abschnitt, andere Werte und kaputte Config bedeuten "an". Wirft nie.
    """
    out = {"enabled": True, "timeout_s": DEFAULT_TIMEOUT_S,
           "cache_ttl_s": DEFAULT_CACHE_TTL_S}
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        section = config.get("next_suggestion") if isinstance(config, dict) else None
        if isinstance(section, dict):
            if section.get("enabled") is False:
                out["enabled"] = False
            out["timeout_s"] = _positive(section.get("timeout_s"), DEFAULT_TIMEOUT_S)
            out["cache_ttl_s"] = _positive(section.get("cache_ttl_s"), DEFAULT_CACHE_TTL_S)
    except Exception:
        pass
    return out


# --- Reine Auswahl -------------------------------------------------------------

def _num(value) -> "int | None":
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str):
        text = value.strip().lstrip("#")
        if text.isdigit() and int(text) > 0:
            return int(text)
    return None


def _claimed_set(claimed) -> set:
    """Nummern aus int/str; ein str darf eine Komma-Liste sein ("711,712")."""
    out: set = set()
    if claimed is None:
        return out
    if isinstance(claimed, (str, int)):
        claimed = [claimed]
    try:
        items = list(claimed)
    except TypeError:
        return out
    for item in items:
        parts = item.split(",") if isinstance(item, str) else [item]
        for part in parts:
            n = _num(part)
            if n is not None:
                out.add(n)
    return out


def _labels(issue: dict) -> set:
    names = set()
    for label in issue.get("labels") or []:
        if isinstance(label, dict) and isinstance(label.get("name"), str):
            names.add(label["name"])
        elif isinstance(label, str):
            names.add(label)
    return names


def _open_pr_numbers(pulls) -> set:
    """Issue-Nummern mit offenem PR: `#N` im Titel, Schliesswort + `#N` im Body (#593),
    Nummer im Branch."""
    out: set = set()
    for pr in pulls if isinstance(pulls, list) else []:
        if not isinstance(pr, dict) or pr.get("state", "open") != "open":
            continue
        out.update(int(m) for m in _HASH_NUM_RE.findall(pr.get("title") or ""))
        out.update(int(m) for m in _CLOSE_RE.findall(pr.get("body") or ""))
        head = pr.get("head")
        ref = head.get("ref") if isinstance(head, dict) else None
        if isinstance(ref, str):
            try:
                from hook_utils import issue_number_from_name
                n = _num(issue_number_from_name(ref.rsplit("/", 1)[-1]) or "")
            except Exception:
                n = None
            if n is not None:
                out.add(n)
    return out


def _excluded(issue, done_number: int, claimed: set, pr_numbers: set) -> bool:
    if not isinstance(issue, dict):
        return True
    n = _num(issue.get("number"))
    if n is None or n == done_number or n in claimed or n in pr_numbers:
        return True
    if issue.get("state", "open") != "open" or "pull_request" in issue:
        return True
    if _labels(issue) & EXCLUDED_LABELS:
        return True
    summary = issue.get("sub_issues_summary")
    if isinstance(summary, dict):
        total = _num(summary.get("total")) or 0
        done = summary.get("completed")
        done = done if isinstance(done, int) and not isinstance(done, bool) else 0
        if total - done > 0:
            return True  # Eltern mit offenen Sub-Issues: nur Blaetter vorschlagen
    return False


def _milestone_due(issue: dict, milestones) -> "str | None":
    ms = issue.get("milestone")
    if not isinstance(ms, dict):
        return None
    due = ms.get("due_on")
    if not due and isinstance(milestones, list):
        for other in milestones:
            if isinstance(other, dict) and other.get("number") == ms.get("number"):
                due = other.get("due_on")
                break
    return due if isinstance(due, str) and due else None


def _sort_key(issue: dict, milestones):
    has_ms = isinstance(issue.get("milestone"), dict)
    due = _milestone_due(issue, milestones)
    prio = min((PRIORITY_RANK.get(name, 4) for name in _labels(issue)), default=4)
    return (0 if has_ms else 1, (0, due) if due else (1, ""), prio, _num(issue["number"]))


def _related_re(done_number: int):
    return re.compile(
        rf"(?<!\w)(?:Folge zu|aus|Follow-up (?:to|of))\s+#{done_number}(?!\d)",
        re.IGNORECASE)


def _git_free(text: str) -> str:
    """Git-Woerter des Klartext-Gates (#582) durch Alltagswoerter ersetzen (#593);
    Treffer ohne Tabelleneintrag entfallen; fail-open."""
    try:
        from klartext_gate import MUSTER
    except Exception:
        return text

    def _ersatz(m) -> str:
        return f" {_GIT_ERSATZ.get(m.group(0).lower(), '')} "
    return " ".join(MUSTER.sub(_ersatz, text).split())


def _ohne_marker(text: str) -> str:
    """Marker-Zeichen (Symbole, Emoji-Zusaetze) und fuehrende Slash-Befehle entfernen (#593)."""
    text = "".join(" " if unicodedata.category(ch) == "So" or ch in _MARKER_EXTRA else ch
                   for ch in text)
    return _SLASH_CMD_RE.sub("", text)


def short_title(title, limit: int = TITLE_MAX) -> str:
    """Eine Zeile, ohne Steuerzeichen, Marker, Slash-Befehle und Git-Woerter,
    hoechstens `limit` Zeichen."""
    if not isinstance(title, str):
        return ""
    text = "".join(ch if ch.isprintable() else " " for ch in title)
    text = _git_free(" ".join(_ohne_marker(text).split()))
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" .,;:-") + "…"


def _part_of_re(epic: int):
    """#982: auch „Teil von Epic #E“ und mit Repo-Praefix (Gruppe 1, `[owner/]repo`)."""
    return re.compile(rf"(?<!\w)(?:Teil von|Part of)\s+(?:Epic(?:\s+|(?=#)))?"
                      rf"([\w.-]+(?:/[\w.-]+)?)?#{epic}(?!\d)", re.IGNORECASE)


_REPO_URL_RE = re.compile(r"/repos/([^/]+/[^/]+)")


def _repo_of(url) -> str:
    m = _REPO_URL_RE.search(url) if isinstance(url, str) else None
    return m.group(1).lower() if m else ""


def fremd_repo(issue) -> "str | None":
    """#982: `owner/name` eines Unter-Issues aus einem anderen Repo als sein Eltern-Issue.

    None, wenn `repository_url` oder `parent_issue_url` fehlen (gilt als eigener Teil)."""
    if not isinstance(issue, dict):
        return None
    eigen, eltern = _repo_of(issue.get("repository_url")), _repo_of(issue.get("parent_issue_url"))
    if not eigen or not eltern or eigen == eltern:
        return None
    return _REPO_URL_RE.search(issue["repository_url"]).group(1)


def _teil_von(issue: dict, epic: int) -> bool:
    """#982: Text nennt Epic #E ohne Praefix oder mit dem eigenen Repo als Praefix."""
    eigen = _repo_of(issue.get("repository_url"))
    for m in _part_of_re(epic).finditer(issue["body"]):
        p = (m.group(1) or "").lower()
        if not p or (eigen and p in (eigen, eigen.split("/")[-1])):
            return True
    return False


def _session_choice(session: dict, issues: list, done_n: int, claimed_set: set,
                    prs: set) -> dict:
    """Vorschlag aus dem Sitzungs-Epic (#610): erstes freies Kind in Plan-Reihenfolge.

    Kandidaten sind die Sub-Issues in der Reihenfolge der Liste, danach offene
    Issues mit „Teil von #E“ nach Nummer. Kein Kandidat: `epic-leer`, nie ein
    Ersatz von ausserhalb.
    """
    epic = session["epic"]
    alle = session.get("sub_issues") if isinstance(session.get("sub_issues"), list) else []
    subs = [i for i in alle if fremd_repo(i) is None]  # #982: fremde Teile nie vorschlagen
    fremd_offen = [f"{fremd_repo(i).split('/')[-1]}#{_num(i.get('number'))}" for i in alle
                   if fremd_repo(i) and i.get("state", "open") == "open"]
    texted = sorted((i for i in issues if isinstance(i, dict) and isinstance(i.get("body"), str)
                     and _teil_von(i, epic) and _num(i.get("number"))),
                    key=lambda i: _num(i["number"]))
    for issue in subs + texted:
        if _num(issue.get("number") if isinstance(issue, dict) else None) == epic:
            continue
        if not _excluded(issue, done_n, claimed_set, prs):
            n = _num(issue["number"])
            title = short_title(issue.get("title")) or f"Aufgabe #{n}"
            return {"n": n, "source": "epic", "title": title,
                    "reason": f"{SOURCE_TEXT['epic']}: {title}"}
    rest = (f"offen in anderen Repos: {', '.join(fremd_offen)}" if fremd_offen
            else "Abschlusskriterium des Epics prüfen")
    return {"n": None, "source": "epic-leer", "epic": epic, "title": "",
            "reason": f"Sammelaufgabe #{epic} hat keine freie offene Aufgabe mehr; {rest}"}


def _reihenfolge_kandidaten(reihe, issues: list) -> list:
    """#1266: Einsortierte Issues des eigenen Repos in Backlog-Reihenfolge.

    Erst je Epic (in Folge) dessen Unter-Issues in GitHub-Reihenfolge, dann
    „Ohne Epic“ in Folge (Issue-Objekte aus der offenen Liste; fehlt eins, ist es zu).
    """
    if not isinstance(reihe, dict):
        return []
    teile = reihe.get("teile") if isinstance(reihe.get("teile"), dict) else {}
    out = []
    for e in reihe.get("epics") or []:
        subs = teile.get(str(e))
        out.extend(i for i in (subs if isinstance(subs, list) else [])
                   if isinstance(i, dict) and fremd_repo(i) is None)
    by_n = {_num(i.get("number")): i for i in issues if isinstance(i, dict)}
    # inzwischen einem Epic zugeordnet (parent_issue_url gesetzt): nicht mehr „Ohne Epic“
    out.extend(by_n[n] for n in (reihe.get("ohneEpic") or [])
               if n in by_n and not by_n[n].get("parent_issue_url"))
    return out


def choose(raw, done_number, claimed, spur=None, now=None) -> "dict | None":
    """Naechste Aufgabe aus den Rohdaten oder None. Rein, wirft nie.

    `spur` (#591): Stufe 3 nach dem Meilenstein, offene Issues mit Label
    `spur:<spur>` (case-insensitiv, getrimmt); None oder "" = keine Spur.
    `raw["session"]` (#610, `{"epic", "busy", "sub_issues"}`): `busy` zaehlt als
    belegt; mit Epic gilt allein `_session_choice` (Ergebnis ggf. `n=None`,
    Quelle `epic-leer`). `now` ist ohne Wirkung.
    """
    try:
        done_n = _num(done_number)
        if not isinstance(raw, dict) or done_n is None:
            return None
        claimed_set = _claimed_set(claimed)
        prs = _open_pr_numbers(raw.get("pulls"))
        milestones = raw.get("milestones")
        issues = raw.get("issues") if isinstance(raw.get("issues"), list) else []
        done = raw.get("done") if isinstance(raw.get("done"), dict) else {}
        session = raw.get("session") if isinstance(raw.get("session"), dict) else {}
        claimed_set |= _claimed_set(session.get("busy"))
        if _num(session.get("epic")) is not None:
            return _session_choice({**session, "epic": _num(session["epic"])}, issues,
                                   done_n, claimed_set, prs)

        stages = []
        if isinstance(raw.get("parent"), dict):
            subs = raw.get("sub_issues")
            stages.append(("epic", [i for i in subs if fremd_repo(i) is None]  # #982
                           if isinstance(subs, list) else []))
        want = f"spur:{spur.strip().lower()}" if isinstance(spur, str) and spur.strip() else None
        stages.append(("reihenfolge", [i for i in _reihenfolge_kandidaten(raw.get("reihenfolge"), issues)
                                       if want is None
                                       or want in {lb.strip().lower() for lb in _labels(i)}]))
        ms = done.get("milestone")
        ms_n = ms.get("number") if isinstance(ms, dict) else None
        if ms_n is not None:
            stages.append(("milestone", [i for i in issues if isinstance(i, dict)
                                         and isinstance(i.get("milestone"), dict)
                                         and i["milestone"].get("number") == ms_n]))
        if isinstance(spur, str) and spur.strip():
            want = f"spur:{spur.strip().lower()}"
            stages.append(("spur", [i for i in issues if isinstance(i, dict)
                                    and want in {lb.strip().lower() for lb in _labels(i)}]))
        related = _related_re(done_n)
        stages.append(("related", [i for i in issues if isinstance(i, dict)
                                   and isinstance(i.get("body"), str)
                                   and related.search(i["body"])]))
        stages.append(("priority", issues))

        for source, candidates in stages:
            pool = [i for i in candidates if not _excluded(i, done_n, claimed_set, prs)]
            if not pool:
                continue
            # #1266: Epic-Geschwister und Backlog-Reihenfolge in Listenfolge, sonst Rangfolge
            best = (pool[0] if source in ("epic", "reihenfolge")
                    else min(pool, key=lambda i: _sort_key(i, milestones)))
            n = _num(best["number"])
            title = short_title(best.get("title")) or f"Aufgabe #{n}"
            return {"n": n, "source": source, "title": title,
                    "reason": f"{SOURCE_TEXT[source]}: {title}"}
        return None
    except Exception:
        return None


# --- Abruf per gh api (REST) ----------------------------------------------------

class _NotFound(Exception):
    pass


def _gh_json(gh: str, path: str, root, deadline: float):
    import subprocess
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Zeitbudget aufgebraucht")
    res = subprocess.run([gh, "api", f"repos/{{owner}}/{{repo}}/{path}"],
                         capture_output=True, text=True, timeout=remaining,
                         cwd=str(root), stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        if "HTTP 404" in (res.stderr or ""):
            raise _NotFound(path)
        raise RuntimeError(f"gh api Exit {res.returncode}")
    return json.loads(res.stdout)


MAX_NESTED_EPICS = 10


def _open_children(issue) -> bool:
    summary = issue.get("sub_issues_summary") if isinstance(issue, dict) else None
    if not isinstance(summary, dict):
        return False
    done = summary.get("completed")
    done = done if isinstance(done, int) and not isinstance(done, bool) else 0
    return (_num(summary.get("total")) or 0) - done > 0


def _sub_issues(gh: str, epic: int, root, deadline: float) -> list:
    try:
        top = _gh_json(gh, f"issues/{epic}/sub_issues?per_page=100", root, deadline)
    except _NotFound:
        top = []
    return top if isinstance(top, list) else []


def _resolve_epic(gh: str, root, deadline: float, epic: int, issues) -> tuple:
    """#1003: Sitzungs-Epic N ohne Unter-Issues pruefen -> (Epic oder None, Unter-Issues).

    N bleibt bei Label `epic` oder offenem Issue „Teil von #N“; sonst gilt das
    Eltern-Issue im selben Repo, ohne Eltern None. N oder Eltern unlesbar: N bleibt.
    """
    try:
        own = _gh_json(gh, f"issues/{epic}", root, deadline)
        if not isinstance(own, dict) or "epic" in {lb.lower() for lb in _labels(own)} \
                or any(isinstance(i, dict) and isinstance(i.get("body"), str)
                       and "pull_request" not in i and _teil_von(i, epic)
                       for i in issues or []):
            return epic, []
        try:
            parent = _gh_json(gh, f"issues/{epic}/parent", root, deadline)
        except _NotFound:
            return None, []
    except Exception:
        return epic, []
    p_n = _num(parent.get("number")) if isinstance(parent, dict) else None
    if p_n is None or _repo_of(parent.get("repository_url")) not in (
            "", _repo_of(own.get("repository_url"))):
        return None, []
    return p_n, _sub_issues(gh, p_n, root, deadline)


def _fetch_session(gh: str, root, deadline: float, scope, issues=None) -> "dict | None":
    """`raw["session"]` (#610) aus `herdr_bridge.session_scope()` oder None.

    Mit Epic: dessen Sub-Issues in Listenreihenfolge; ein Kind mit offenen
    Unter-Issues wird eine Ebene tief aufgeloest (Unter-Issues direkt dahinter).
    Ohne Unter-Issues prueft `_resolve_epic` (#1003), ob N wirklich ein Epic ist;
    nur mit `issues` (Vorschlagsweg `fetch`), nie fuer den Dirigenten (`_soll`).
    """
    if not isinstance(scope, dict):
        return None
    epic = _num(scope.get("epic"))
    busy = sorted(_claimed_set(scope.get("busy")))
    subs: list = []
    if epic is not None:
        top = _sub_issues(gh, epic, root, deadline)
        if not top and issues is not None:  # nur der Vorschlagsweg, nie der Dirigent
            epic, top = _resolve_epic(gh, root, deadline, epic, issues)
        nested = 0
        for child in top if isinstance(top, list) else []:
            subs.append(child)
            n = _num(child.get("number")) if isinstance(child, dict) else None
            if (n is not None and _open_children(child) and nested < MAX_NESTED_EPICS
                    and fremd_repo(child) is None):  # #982: nie unter eigener Nummer abfragen
                nested += 1
                inner = _gh_json(gh, f"issues/{n}/sub_issues?per_page=100", root, deadline)
                subs.extend(inner if isinstance(inner, list) else [])
    return {"epic": epic, "busy": busy, "sub_issues": subs}


REIHENFOLGE_REPO = "henemm/gate-audit-data"
REIHENFOLGE_REF = "backlog-reihenfolge"
REIHENFOLGE_PFAD = "backlog-reihenfolge.json"
MAX_REIHENFOLGE_EPICS = 10


def _reihenfolge_datei(gh: str, root, deadline: float) -> "str | None":
    """#1266: Text von `backlog-reihenfolge.json` im privaten Daten-Repo oder None (fehlt)."""
    import subprocess
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Zeitbudget aufgebraucht")
    res = subprocess.run([gh, "api", "-H", "Accept: application/vnd.github.raw",
                          f"repos/{REIHENFOLGE_REPO}/contents/{REIHENFOLGE_PFAD}"
                          f"?ref={REIHENFOLGE_REF}"],
                         capture_output=True, text=True, timeout=remaining,
                         cwd=str(root), stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        if "HTTP 404" in (res.stderr or ""):
            return None
        raise RuntimeError(f"gh api Exit {res.returncode}")
    return res.stdout


def _eigene_nummern(eintraege, repo: str) -> list:
    """Nummern der Eintraege "repo#nr" des eigenen Repos (Name ohne Owner), in Folge."""
    out = []
    for e in eintraege if isinstance(eintraege, list) else []:
        if not isinstance(e, str) or "#" not in e:
            continue
        name, _, nr = e.rpartition("#")
        n = _num(nr) if nr.isdigit() else None
        if n is not None and name.strip().lower() == repo and n not in out:
            out.append(n)
    return out


def _fetch_reihenfolge(gh: str, root, deadline: float, done, issues=None) -> "dict | None":
    """#1266: `raw["reihenfolge"]` = {"epics", "ohneEpic", "teile"} oder None. Wirft nie.

    Datei fehlt, unlesbar, kein Objekt oder ohne Eintraege des eigenen Repos: None.
    Mit `issues` (offene Liste) zaehlen nur offene Epics; Teile hoechstens der
    ersten MAX_REIHENFOLGE_EPICS davon.
    """
    try:
        repo = _repo_of(done.get("repository_url") if isinstance(done, dict) else None)
        repo = repo.split("/")[-1]
        if not repo:
            return None
        text = _reihenfolge_datei(gh, root, deadline)
        data = json.loads(text) if isinstance(text, str) else None
        if not isinstance(data, dict):
            return None
        epics = _eigene_nummern(data.get("epics"), repo)
        ohne = _eigene_nummern(data.get("ohneEpic"), repo)
        if not epics and not ohne:
            return None
        if isinstance(issues, list):  # geschlossene Epics (nicht offen) vor dem Kuerzen weglassen
            offen = {_num(i.get("number")) for i in issues if isinstance(i, dict)}
            epics = [e for e in epics if e in offen]
        teile = {}
        for e in epics[:MAX_REIHENFOLGE_EPICS]:
            try:
                subs = _gh_json(gh, f"issues/{e}/sub_issues?per_page=100", root, deadline)
            except _NotFound:
                subs = []
            except Exception:
                break  # Zeitbudget/Netz: mit dem bisher Gesammelten weiter
            teile[str(e)] = subs if isinstance(subs, list) else []
        return {"epics": epics, "ohneEpic": ohne, "teile": teile}
    except Exception:
        return None


def fetch(root, done_number, timeout_s=DEFAULT_TIMEOUT_S, scope=None) -> "dict | None":
    """Rohdaten fuer `choose` per `gh api` (REST) oder None. Wirft nie.

    `timeout_s` ist das Zeitbudget fuer alle Aufrufe zusammen. `issues/N/parent`
    mit HTTP 404 heisst "kein Eltern-Issue"; der PR-Abruf ist optional ([] bei
    Fehler). Die Issue-Liste ist auf eine 100er-Seite gedeckelt. `scope` (#610)
    ist das Ergebnis von `herdr_bridge.session_scope()` und ergibt `raw["session"]`.
    """
    try:
        import shutil
        done_n = _num(done_number)
        gh = shutil.which("gh")
        if done_n is None or not gh:
            return None
        deadline = time.monotonic() + float(_positive(timeout_s, DEFAULT_TIMEOUT_S))
        done = _gh_json(gh, f"issues/{done_n}", root, deadline)
        try:
            parent = _gh_json(gh, f"issues/{done_n}/parent", root, deadline)
        except _NotFound:
            parent = None
        subs = []
        eltern_fremd = (isinstance(parent, dict) and isinstance(done, dict)  # #982
                        and _repo_of(parent.get("repository_url"))
                        not in ("", _repo_of(done.get("repository_url"))))
        if isinstance(parent, dict) and _num(parent.get("number")) and not eltern_fremd:
            subs = _gh_json(gh, f"issues/{_num(parent['number'])}/sub_issues?per_page=100",
                            root, deadline)
        issues = _gh_json(gh, "issues?state=open&per_page=100", root, deadline)
        milestones = _gh_json(gh, "milestones?state=open", root, deadline)
        try:
            pulls = _gh_json(gh, "pulls?state=open&per_page=100", root, deadline)
        except Exception:
            pulls = []
        session = _fetch_session(gh, root, deadline, scope,
                                 issues if isinstance(issues, list) else [])
        if not isinstance(done, dict) or not isinstance(issues, list) \
                or not isinstance(milestones, list) or not isinstance(subs, list):
            return None
        raw = {"done": done, "parent": parent if isinstance(parent, dict) else None,
               "sub_issues": subs, "issues": issues, "milestones": milestones,
               "pulls": pulls if isinstance(pulls, list) else []}
        if session is not None:
            raw["session"] = session
        reihe = _fetch_reihenfolge(gh, root, deadline, done, issues)  # #1266
        if reihe is not None:
            raw["reihenfolge"] = reihe
        return raw
    except Exception:
        return None


# --- Cache -------------------------------------------------------------------------

def cache_path(root) -> Path:
    return Path(root) / ".claude" / CACHE_FILENAME


def _workspace() -> str:
    """herdr-Workspace der laufenden Sitzung (#610), "" ausserhalb von herdr."""
    return (os.environ.get("HERDR_WORKSPACE_ID") or "").strip()


def write_cache(root, done_number, raw, now=None) -> bool:
    """Rohdaten atomar nach `<root>/.claude/next_suggestion.json`. Wirft nie.

    Der Cache traegt den herdr-Workspace (#610): Sitzungs-Epic und belegte Issues
    gelten nur fuer diese Sitzung.
    """
    try:
        from hook_utils import atomic_write_text
        stamp = float(now) if now is not None else time.time()
        payload = {"done": _num(done_number), "ts": stamp, "workspace": _workspace(),
                   "raw": raw}
        atomic_write_text(cache_path(root), json.dumps(payload, ensure_ascii=False),
                          root=Path(root))
        return True
    except Exception:
        return False


def read_cache(root, done_number, ttl_s=DEFAULT_CACHE_TTL_S, now=None) -> "dict | None":
    """Rohdaten aus dem Cache, wenn gueltig (gleiche Nummer, gleicher Workspace,
    innerhalb TTL). Wirft nie."""
    try:
        from hook_utils import read_state_text
        data = json.loads(read_state_text(cache_path(root), Path(root)))
        if not isinstance(data, dict) or data.get("done") != _num(done_number):
            return None
        if str(data.get("workspace") or "") != _workspace():
            return None
        stamp = data.get("ts")
        if isinstance(stamp, bool) or not isinstance(stamp, (int, float)):
            return None
        age = (float(now) if now is not None else time.time()) - stamp
        if age < 0 or age > _positive(ttl_s, DEFAULT_CACHE_TTL_S):
            return None
        raw = data.get("raw")
        return raw if isinstance(raw, dict) else None
    except Exception:
        return None


# --- Issue-Fakten (#600): Zustand, Labels, offene Unter-Issues ----------------------

FACTS_FILENAME = "issue_facts.json"


def issue_facts(root, number, timeout_s=DEFAULT_TIMEOUT_S) -> "dict | None":
    """`{"state", "labels", "open_children"}` per `gh api issues/N` oder None. Wirft nie.

    `labels` klein geschrieben; `open_children` aus `sub_issues_summary`.
    """
    try:
        import shutil
        n = _num(number)
        gh = shutil.which("gh")
        if n is None or not gh:
            return None
        deadline = time.monotonic() + float(_positive(timeout_s, DEFAULT_TIMEOUT_S))
        return facts_from_issue(_gh_json(gh, f"issues/{n}", root, deadline))
    except Exception:
        return None


def facts_from_issue(issue) -> "dict | None":
    """Fakten aus einem `gh api issues/N`-Objekt (auch `raw["done"]`), sonst None. Rein."""
    if not isinstance(issue, dict) or not isinstance(issue.get("state"), str):
        return None
    return {"state": issue["state"].lower(),
            "labels": sorted({name.lower() for name in _labels(issue)}),
            "open_children": _open_children(issue)}


def facts_path(root) -> Path:
    return Path(root) / ".claude" / FACTS_FILENAME


def _read_facts_file(root) -> dict:
    try:
        from hook_utils import read_state_text
        data = json.loads(read_state_text(facts_path(root), Path(root)))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_issue_facts(root, number, facts, now=None) -> bool:
    """Fakten zu Issue N atomar nach `<root>/.claude/issue_facts.json`. Wirft nie."""
    try:
        from hook_utils import atomic_write_text
        n = _num(number)
        if n is None or not isinstance(facts, dict):
            return False
        data = _read_facts_file(root)
        data[str(n)] = {"ts": float(now) if now is not None else time.time(),
                        "facts": facts}
        atomic_write_text(facts_path(root), json.dumps(data, ensure_ascii=False),
                          root=Path(root))
        return True
    except Exception:
        return False


def read_issue_facts(root, number, ttl_s=DEFAULT_CACHE_TTL_S, now=None) -> "dict | None":
    """Fakten zu Issue N aus dem Cache, wenn innerhalb der TTL. Wirft nie."""
    try:
        n = _num(number)
        entry = _read_facts_file(root).get(str(n)) if n is not None else None
        if not isinstance(entry, dict):
            return None
        stamp = entry.get("ts")
        if isinstance(stamp, bool) or not isinstance(stamp, (int, float)):
            return None
        age = (float(now) if now is not None else time.time()) - stamp
        if age < 0 or age > _positive(ttl_s, DEFAULT_CACHE_TTL_S):
            return None
        facts = entry.get("facts")
        return facts if isinstance(facts, dict) else None
    except Exception:
        return None
