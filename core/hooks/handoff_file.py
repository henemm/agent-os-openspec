#!/usr/bin/env python3
"""Reste der Uebergabe-Datei des alten Workflows (#739, Rueckbau #1712).

Geschrieben und gelesen wird nichts mehr. Das Modul loescht nur noch liegengebliebene
`<Haupt-Repo>/.claude/workflows/_handoff/<workflow>.md` (`remove_handoff`, aufgerufen
beim Abschluss eines Workflows) und wirft dabei nie: jeder Fehler wird als Warnung auf
stderr gemeldet.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HANDOFF_DIR = "_handoff"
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


def _warn(what: str, exc: BaseException) -> None:
    try:
        print(f"WARNUNG: Übergabe-Datei {what} ({type(exc).__name__}: {exc}); "
              "der Workflow läuft trotzdem weiter.", file=sys.stderr)
    except Exception:
        pass


def remove_handoff(name: str) -> None:
    """Uebergabe-Datei entfernen (bei `complete`). Wirft nie."""
    try:
        path = handoff_path(name)
        if path is not None and (path.is_file() or path.is_symlink()):
            path.unlink()
    except BaseException as exc:  # noqa: BLE001
        _warn("nicht entfernt", exc)
