#!/usr/bin/env python3
"""Uebergabe-Datei je Workflow (#739, Epic #734).

`<Haupt-Repo>/.claude/workflows/_handoff/<workflow>.md`: kurzer Stand fuer den
Wiedereinstieg (frische Sitzung, `/clear`, `compact`), abgeleitet aus dem
Workflow-State. Unversioniert (`.claude/workflows/` ist ignoriert) und fuer
Edit/Write/Bash gesperrt, also nur ueber `workflow.py` beschreibbar.

Abschnitte: Ziel, Stand, Entscheidungen, Offene Punkte, Naechster Schritt,
Dateien. Hoechstens 60 Zeilen und 4000 Bytes; die aeltesten Notizen fallen
zuerst weg, danach wird die Dateiliste gekuerzt.

`write_handoff(data)` schreibt nur bei geaendertem Inhalt, atomar (temporaere
Datei + `os.replace`) und wirft nie: jeder Fehler wird als Warnung auf stderr
gemeldet, ein Phasenwechsel scheitert daran nie.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

MAX_LINES = 60
MAX_BYTES = 4000
HANDOFF_DIR = "_handoff"
NOTES_FIELD = "handoff_notes"
NOTE_TEXT_MAX = 300

_UNSET = object()
_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _root() -> Path:
    from hook_utils import find_project_root
    return find_project_root()


def handoff_path(name: str, root=None) -> "Path | None":
    """Pfad der Uebergabe-Datei oder None bei unbrauchbarem Namen."""
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        return None
    base = Path(root) if root is not None else _root()
    return base / ".claude" / "workflows" / HANDOFF_DIR / f"{name}.md"


def _line(value, limit: int = NOTE_TEXT_MAX) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _rel(value, root: Path) -> str:
    """Pfad repo-relativ (Haupt-Repo oder Worktree-Wurzel); relative Pfade bleiben."""
    text = str(value or "").strip()
    if not text or not os.path.isabs(text):
        return text
    bases = [root]
    try:
        from hook_utils import _find_worktree_root
        wt = _find_worktree_root()
        if wt is not None:
            bases.insert(0, Path(wt))
    except Exception:
        pass
    for base in bases:
        for b in (str(base), os.path.realpath(str(base))):
            for t in (text, os.path.realpath(text)):
                try:
                    return Path(t).relative_to(b).as_posix()
                except ValueError:
                    continue
    return text


def _next_step(data: dict) -> "str | None":
    try:
        import workflow
        return workflow.expected_footer_command(data)
    except (Exception, SystemExit):
        return None


def _goal(data: dict) -> str:
    brief = data.get("issue_brief")
    if isinstance(brief, dict):
        for key in ("goal", "problem", "title"):
            if str(brief.get(key) or "").strip():
                return _line(brief[key])
    try:
        from hook_utils import workflow_issue_number
        number = workflow_issue_number(data)
    except Exception:
        number = None
    return f"siehe Issue #{number}" if number else "(kein Kurzbrief im Workflow-State)"


def _notes(data: dict) -> list:
    raw = data.get(NOTES_FIELD)
    return [n for n in raw if isinstance(n, dict)] if isinstance(raw, list) else []


def _file_entries(data: dict, root: Path) -> list:
    out = []
    for label, key in (("Spec", "spec_file"), ("Kontext", "context_file")):
        if data.get(key):
            out.append(f"{label}: {_rel(data[key], root)}")
    briefing = data.get("po_briefing")
    if isinstance(briefing, dict) and briefing.get("file"):
        out.append(f"Briefing: {_rel(briefing['file'], root)}")
    for art in data.get("test_artifacts") or []:
        path = art.get("path") if isinstance(art, dict) else art
        if path:
            out.append(f"Test-Artefakt: {_rel(path, root)}")
    for path in data.get("affected_files") or []:
        if isinstance(path, str) and path.strip():
            out.append(_rel(path, root))
    return out


def _testing_lines(data: dict) -> list:
    """Abschnitt „Testen“ nur bei `ablauf=rollen` (#1158); reine Information, nie ausgefuehrt."""
    if data.get("ablauf") != "rollen":
        return []
    missing = "nicht angegeben"
    return ["## Testen", "",
            f"- Testbefehl: {_line(data.get('test_command')) or missing}",
            f"- Testumgebung: {_line(data.get('test_env')) or missing}", ""]


def _render(data: dict, next_cmd, root: Path, notes: list, files: list,
            file_limit: "int | None") -> str:
    name = str(data.get("name") or "")
    decisions = [n for n in notes if n.get("kind") == "decision"]
    opens = [n for n in notes if n.get("kind") == "open"]
    refs = [n for n in notes if n.get("kind") == "file"]
    lines = [f"# Übergabe {name}", "",
             "Automatisch aus dem Workflow-State (#739); Pfade relativ zum Repo.", "",
             "## Ziel", "", _goal(data), "",
             "## Stand", "",
             f"- Phase: {data.get('current_phase') or 'unbekannt'}",
             f"- Freigabe: {'ja' if data.get('spec_approved') else 'nein'}",
             f"- Verdict: {data.get('adversary_verdict') or 'keins'}", "",
             "## Entscheidungen", ""]
    lines += [f"- {_line(n.get('text'))}" for n in decisions] or ["- keine notiert"]
    lines += ["", "## Offene Punkte", ""]
    pending = []
    if data.get("waiting_on"):
        pending.append(f"- Wartet: {_line(data['waiting_on'])}")
    pending += [f"- {_line(n.get('text'))}" for n in opens]
    lines += pending or ["- keine"]
    lines += ["", "## Nächster Schritt", "", _line(next_cmd) if next_cmd else "-", ""]
    lines += _testing_lines(data) + ["## Dateien", ""]
    shown = files if file_limit is None else files[:file_limit]
    entries = [f"- {f}" for f in shown]
    if len(shown) < len(files):
        entries.append(f"- … und {len(files) - len(shown)} weitere (workflow.py status)")
    for n in refs:
        ref = _rel(n.get("ref"), root)
        text = _line(n.get("text"))
        entries.append(f"- {ref}" + (f" ({text})" if text else ""))
    lines += entries or ["- keine"]
    return "\n".join(lines) + "\n"


def _fits(text: str) -> bool:
    return len(text.encode("utf-8")) <= MAX_BYTES and len(text.splitlines()) <= MAX_LINES


def _hard_cut(text: str) -> str:
    out, size = [], 0
    for line in text.splitlines()[:MAX_LINES]:
        extra = len(line.encode("utf-8")) + 1
        if size + extra > MAX_BYTES:
            break
        out.append(line)
        size += extra
    return "\n".join(out) + "\n"


def build_handoff(data: dict, next_cmd=None, root=None) -> str:
    """Inhalt der Uebergabe-Datei innerhalb der Grenzen. Pure bis auf Wurzel-Ermittlung."""
    base = Path(root) if root is not None else _root()
    notes = _notes(data)
    files = _file_entries(data, base)
    text = _render(data, next_cmd, base, notes, files, None)
    while not _fits(text) and notes:
        notes = notes[1:]  # aelteste Notiz zuerst
        text = _render(data, next_cmd, base, notes, files, None)
    limit = len(files)
    while not _fits(text) and limit > 0:
        limit -= 1
        text = _render(data, next_cmd, base, notes, files, limit)
    return text if _fits(text) else _hard_cut(text)


def _warn(what: str, exc: BaseException) -> None:
    try:
        print(f"WARNUNG: Übergabe-Datei {what} ({type(exc).__name__}: {exc}); "
              "der Workflow läuft trotzdem weiter.", file=sys.stderr)
    except Exception:
        pass


def write_handoff(data: dict, next_cmd=_UNSET) -> "Path | None":
    """Uebergabe-Datei aus dem State schreiben (#739). Wirft nie.

    Nur bei geaendertem Inhalt, atomar ueber `hook_utils.atomic_write_text`
    (temporaere Datei + `os.replace`, Ordnerkette ohne Verweise). `next_cmd`
    nicht angegeben -> `workflow.expected_footer_command(data)`. Rueckgabe: Pfad oder None.
    """
    try:
        if not isinstance(data, dict):
            return None
        root = _root()
        path = handoff_path(data.get("name"), root)
        if path is None:
            return None
        if next_cmd is _UNSET:
            next_cmd = _next_step(data)
        text = build_handoff(data, next_cmd, root)
        payload = text.encode("utf-8")
        try:
            if path.is_file() and not path.is_symlink() and path.read_bytes() == payload:
                return path
        except OSError:
            pass
        from hook_utils import atomic_write_text
        atomic_write_text(path, text, root=root)
        return path
    except BaseException as exc:  # noqa: BLE001 - fail-open, auch UnsafeStateError
        _warn("nicht geschrieben", exc)
        return None


def remove_handoff(name: str) -> None:
    """Uebergabe-Datei entfernen (bei `complete`). Wirft nie."""
    try:
        path = handoff_path(name)
        if path is not None and (path.is_file() or path.is_symlink()):
            path.unlink()
    except BaseException as exc:  # noqa: BLE001
        _warn("nicht entfernt", exc)


def read_handoff(name: str, max_bytes: "int | None" = None) -> "str | None":
    """Inhalt der Uebergabe-Datei oder None; optional hart gekuerzt. Wirft nie."""
    try:
        path = handoff_path(name)
        if path is None or path.is_symlink() or not path.is_file():
            return None
        text = path.read_text(encoding="utf-8")
        if max_bytes is not None and len(text.encode("utf-8")) > max_bytes:
            text = text.encode("utf-8")[:max_bytes].decode("utf-8", "ignore")
            text = text.rsplit("\n", 1)[0] + "\n…\n"
        return text
    except Exception:
        return None
