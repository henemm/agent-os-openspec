#!/usr/bin/env python3
"""In welcher herdr-Umgebung laeuft diese Sitzung? (Issue #1114, Vertrag in #1112)

Kein Hook (nicht in hooks.json), sondern ein Utility: die eine Stelle, an der
altes herdr (`HERDR_ENV=1`) und neue Herdr-App (`HC_TERMINAL_ID`, Befehl `hc`)
unterschieden werden. Nur Standardbibliothek, liest nur, wirft nie.
"""

import os
import re
import shutil

# Erstes Zeichen nie `-`: die ID darf im Aufruf nicht als Option gelten.
_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/:-]{0,127}")


def hc_terminal() -> "str | None":
    """ID des eigenen Terminals in der neuen App oder None."""
    ident = os.environ.get("HC_TERMINAL_ID", "").strip()
    return ident if _ID_RE.fullmatch(ident) else None


def umgebung() -> "str | None":
    """"herdr" (altes herdr, gewinnt auch bei beiden), "hc" (neue App) oder None."""
    if os.environ.get("HERDR_ENV") == "1":
        return "herdr"
    return "hc" if hc_terminal() else None


def hc_binary() -> "str | None":
    """Pfad von `hc` aus dem PATH oder None."""
    try:
        return shutil.which("hc")
    except Exception:
        return None


def hc_socket_da() -> bool:
    """False nur, wenn HC_TERMINAL_SOCKET auf einen fehlenden Pfad zeigt."""
    path = os.environ.get("HC_TERMINAL_SOCKET", "").strip()
    return not path or os.path.exists(path)
