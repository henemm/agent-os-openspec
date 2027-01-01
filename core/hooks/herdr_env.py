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


def _repo_ordner() -> str:
    """Haupt-Ordner des Repos (#1104): CLAUDE_PROJECT_DIR, sonst cwd, ohne Worktree-Teil."""
    try:
        pfad = os.environ.get("CLAUDE_PROJECT_DIR", "").strip() or os.getcwd()
    except OSError:
        return ""
    return pfad.split("/.claude/worktrees/")[0]


def start_hinweis() -> str:
    """Umgebung und passende Befehle fuer den Claude-Kontext (#1115), max. 800 Zeichen."""
    art = umgebung()
    if art == "hc":
        text = (
            f"Umgebung: neue Herdr-App, Terminal {hc_terminal()}; statt `herdr …`:\n"
            "- Start: `herdr-app do space.new --name \"<Name>\" --folder <Pfad> "
            "--argv '[\"claude\"]' --task \"<Auftrag>\" --focus false`\n"
            # Ohne herdr.space fehlt die Sitzung in der Seitenleiste „Klassisch“ (#1536).
            "- Ohne Fenster: `hc run --bg --no-parent --keep --label herdr.space=sp<neu> "
            "--label where=\"<Name> / 1\" --cwd <Pfad> env PATH=\"/opt/homebrew/bin:$PATH\" "
            "claude \"<Auftrag>\"`\n"
            "- `hc send <Terminal> \"<Text>\"`, `hc --skill`, `herdr-app --skill`\n"
            # `ssh <rechner> hc send` kennt keinen Absender, die Meldung gälte als Eingabe des PO (#1786).
            "- Anderer Rechner: `workflow.py melden <Rechner>/<t> …`\n"
            "- Schließen: `herdr-app do space.close --id <herdr.space> "
            "--confirmed true`, nie ohne --id; selbst: `close-self`\n"
            "- Nur das eigene Projekt (außer PO nennt andere)")
        ordner = _repo_ordner()
        # Sehr langer Pfad: Platzhalter statt Pfad, damit die Grenze von 800 haelt (#1104).
        for p in (ordner, "<Repo>") if ordner else ():
            befehl = (f": `hc ls --json | jq -r --arg p \"{p}\" '.terminals[] | "
                      "select((.cwd + \"/\") | contains($p + \"/\")) | "
                      "\"\\(.address) \\(.status)\"'`")
            if len(text + befehl) <= 800:
                return text + befehl
        return text
    return (
        "Umgebung: gewöhnliches Terminal (keine neue Herdr-App).\n"
        "- Sitzung starten: neues Terminalfenster öffnen, dort `claude`\n"
        "- Anschreiben: `SendMessage`, auflisten: `ListAgents`")
