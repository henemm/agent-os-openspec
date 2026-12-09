#!/usr/bin/env python3
"""
Secrets Guard — PreToolUse Bash + Read

Blockiert Zugriffe auf sensible Dateien (.env, Credentials, Private Keys).

Staging-Modus erlaubt .env-Zugriff während der Entwicklung (nach Freigabe des PO):
  touch .claude/staging im Arbeitsordner der Sitzung (im Worktree im Worktree-Ordner)
  oder OPENSPEC_ENV=staging, gesetzt vor dem Start der Sitzung (#864)

Immer blockiert (auch im Staging): credentials.json, Service-Accounts, .pem/.key

Konfigurierbar via openspec.yaml:
  secrets_guard:
    enabled: true
    sensitive_patterns: [...]
    always_blocked: [...]

Exit-Codes: 0 = erlaubt, 2 = blockiert
"""

import json
import os
import re
import shlex
import sys
from pathlib import Path


def _setup():
    hooks_dir = str(Path(__file__).parent)
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)


_setup()

from hook_utils import (  # noqa: E402
    strip_heredoc_bodies, log_gate_event,
    SECRETS_SENSITIVE_PATTERNS, SECRETS_ALWAYS_BLOCKED, SECRETS_FREETEXT_FLAGS,
    SECRETS_STAGING_HINT, secrets_staging_active, adopt_payload_cwd,
)

try:
    from config_loader import load_config
except ImportError:
    def load_config():
        return {}

# Standardmuster für sensible Dateien — geteilte Quelle in hook_utils
# (Issue #75: kein Drift mehr zwischen secrets_guard und bash_gate).
_DEFAULT_SENSITIVE = list(SECRETS_SENSITIVE_PATTERNS)

# Immer blockiert — auch im Staging-Modus
_DEFAULT_ALWAYS_BLOCKED = list(SECRETS_ALWAYS_BLOCKED)

# Shell-Befehle die Dateiinhalt ausgeben (nicht grep -l)
_DANGEROUS_CMD_RE = re.compile(
    r"\b(cat|head|tail|less|more)\b"
    r"|sed\s+.*-n.*p"
    r"|awk\s+.*print"
    r"|grep\b(?!.*\s-l)"
)

# Flags, deren Argument Freitext ist (Commit-Message, PR-/Issue-Body, Feld-
# werte) — nie ein Datei-Pfad. Deren Wert wird bei der Datei-Token-Analyse
# uebersprungen (Issue #53). Geteilte Quelle: hook_utils.
_FREETEXT_FLAGS = SECRETS_FREETEXT_FLAGS

# Verschachtelte Shell / eval: hier kann ein sensibler Datei-Zugriff in
# quoted Code stecken (`bash -c "cat .env"`) — konservativer Roh-Scan.
_NESTED_SHELL_RE = re.compile(r"\b(?:ba|z|da|k)?sh\s+-c\b|\beval\b")


def _get_config() -> dict:
    cfg = load_config().get("secrets_guard", {})
    try:
        from config_loader import secrets_guard_patterns  # Zweig-Muster mit Untergrenze (#292)
        sensitive, always = secrets_guard_patterns()
    except Exception:
        sensitive = cfg.get("sensitive_patterns", _DEFAULT_SENSITIVE)
        always = cfg.get("always_blocked", _DEFAULT_ALWAYS_BLOCKED)
    return {
        "enabled": cfg.get("enabled", True),
        "sensitive_patterns": sensitive,
        "always_blocked": always,
    }


def _is_staging() -> bool:
    return secrets_staging_active()


def _matches(text: str, patterns: list) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def _references_sensitive_file(command: str, patterns: list) -> bool:
    """True, wenn ein sensibles Muster auf ein echtes DATEI-Token des Befehls passt.

    Freitext-Argumente von -m/--body/--title/-F (Commit-Messages, PR-/Issue-
    Bodies, grep-Muster hinter diesen Flags) sind keine Datei-Token und werden
    ausgenommen — genau diese Freitexte erzeugten die False-Positives aus #53.

    Sicherheit: Bei verschachtelter Shell (`sh -c "…"`, `eval`) oder shlex-
    Parse-Fehler (kaputte Quotes) faellt die Pruefung auf den bisherigen Roh-
    Scan zurueck — sonst koennte ein Zugriff in quoted Code das Gate umgehen.
    Identisches Muster wie `_has_real_redirect()` in bash_gate.py (3.4.15).
    """
    if _NESTED_SHELL_RE.search(command):
        return _matches(command, patterns)
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        return _matches(command, patterns)
    skip_next = False
    for tok in tokens:
        if skip_next:
            skip_next = False
            continue
        if tok in _FREETEXT_FLAGS:
            skip_next = True
            continue
        if tok.startswith("-"):
            continue  # Flag (auch --body=… Attached-Form) — kein Datei-Token
        if _matches(tok, patterns):
            return True
    return False


def _read_payload() -> tuple[str, dict]:
    """Gibt (tool_name, tool_input) zurück."""
    ti_env = os.environ.get("CLAUDE_TOOL_INPUT", "")
    tn_env = os.environ.get("CLAUDE_TOOL_NAME", "")
    if ti_env and tn_env:
        try:
            return tn_env, json.loads(ti_env)
        except json.JSONDecodeError:
            return tn_env, {}
    try:
        data = json.load(sys.stdin)
        adopt_payload_cwd(data)  # Worktree-Sitzungen der Desktop-App (#384, #864)
        return data.get("tool_name", ""), data.get("tool_input", {})
    except Exception:
        return "", {}


def _decide(tool_name: str, tool_input: dict, sensitive: list, always: list,
            staging: bool) -> "tuple[str, str, str] | None":
    """(Log-Grund, Meldung, Auszug) bei Blockade, sonst None."""
    if tool_name == "Bash":
        # Heredoc-Bodies sind stdin-Daten, kein Kommandotext (Issues #64/#75):
        # Freitext darin (Commit-Messages, Doku) darf die Datei-Token- und
        # Ausgabe-Kommando-Scans nicht ausloesen. Interpreter-Heredocs
        # (python/sh/... auf der Oeffner-Zeile) bleiben ungestrippt.
        cmd = strip_heredoc_bodies(tool_input.get("command", ""))
        if _references_sensitive_file(cmd, sensitive) and _DANGEROUS_CMD_RE.search(cmd):
            if _references_sensitive_file(cmd, always):
                return ("Befehl würde geschützte Credentials/Keys ausgeben (always_blocked)",
                        "BLOCKED [secrets_guard]: Befehl würde geschützte Credentials/Keys ausgeben.\n"
                        "  Diese Dateien sind immer geschützt (auch im Staging-Modus).\n"
                        "  Tipp: 'grep -l' zeigt Dateipfade ohne Inhalt.", cmd)
            if not staging:
                return ("Befehl würde sensible Datei ausgeben",
                        "BLOCKED [secrets_guard]: Befehl würde sensible Datei ausgeben.\n"
                        f"  Für .env-Zugriff: {SECRETS_STAGING_HINT}", cmd)
    elif tool_name == "Read":
        file_path = tool_input.get("file_path", "")
        if _matches(file_path, sensitive):
            if _matches(file_path, always):
                return ("Datei enthält Credentials/Keys (always_blocked)",
                        f"BLOCKED [secrets_guard]: {Path(file_path).name} enthält Credentials/Keys.\n"
                        "  Diese Datei ist immer geschützt.", file_path)
            if not staging:
                return ("Sensible Datei",
                        f"BLOCKED [secrets_guard]: Sensible Datei: {Path(file_path).name}\n"
                        f"  Für .env-Zugriff: {SECRETS_STAGING_HINT}", file_path)
    return None


def main() -> None:
    cfg = _get_config()
    if not cfg["enabled"]:
        sys.exit(0)

    tool_name, tool_input = _read_payload()
    staging = _is_staging()

    def _block(verdict: "tuple[str, str, str]") -> None:
        reason, message, excerpt = verdict
        try:
            log_gate_event(hook="secrets_guard", tool=tool_name, reason=reason,
                           command_excerpt=excerpt)
        except Exception:
            pass
        print(message, file=sys.stderr)
        sys.exit(2)

    # #292: wirken Muster aus dem eigenen Zweig, entscheiden zuerst die
    # eingebauten Grundmuster allein — ein Zweig-Muster (ReDoS, Absturz) kann
    # die Blockade von .env & Co. dann nicht mehr verhindern.
    try:
        from config_loader import secrets_guard_floor
        floor = secrets_guard_floor()
    except Exception:
        floor = None
    if floor is not None:
        verdict = _decide(tool_name, tool_input, floor[0], floor[1], staging)
        if verdict:
            _block(verdict)
    try:
        verdict = _decide(tool_name, tool_input, cfg["sensitive_patterns"],
                          cfg["always_blocked"], staging)
    except Exception as exc:  # fehlerhaftes Muster: blockieren statt Exit 1 (fail-closed)
        verdict = ("secrets_guard-Muster nicht auswertbar",
                   f"BLOCKED [secrets_guard]: Muster nicht auswertbar ({type(exc).__name__}) — "
                   "secrets_guard-Abschnitt der Config pruefen.", "")
    if verdict:
        _block(verdict)

    sys.exit(0)


if __name__ == "__main__":
    main()
