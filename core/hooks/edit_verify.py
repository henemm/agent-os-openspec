#!/usr/bin/env python3
"""
Edit Verify — PostToolUse Edit|Write|MultiEdit

Prüft nach jedem Edit/Write, dass der neue Inhalt tatsächlich auf Disk
gelandet ist. Gibt bei stiller Fehlfunktion eine Warnung aus.

Die frühere Spur für Änderungen an freigegebenen Specs (#439) ist mit dem
Rückbau der Phasen entfallen (#1712).

Fail-open: Jede Exception → exit(0). Blockiert nie.
"""

import json
import sys


def _verify(payload: dict) -> None:
    """Warnung, wenn der neue Inhalt nicht in der Datei steht."""
    tool_input = payload.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return
    file_path = tool_input.get("file_path")
    if not file_path or not isinstance(file_path, str):
        return
    key = "content" if payload.get("tool_name", "") == "Write" else "new_string"
    search_string = tool_input.get(key)
    if not search_string or not isinstance(search_string, str):
        return
    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            file_content = fh.read()
    except (OSError, UnicodeDecodeError):
        return  # Binärdateien oder fehlende Rechte → kein Problem
    if search_string[:200] not in file_content:
        print(
            f"WARNUNG [edit_verify]: Inhalt nach Edit NICHT in {file_path} gefunden.\n"
            f"  Erwartet: {repr(search_string[:80])}",
            file=sys.stderr,
        )


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)
    if not isinstance(payload, dict):
        sys.exit(0)
    try:
        _verify(payload)
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
