#!/usr/bin/env python3
"""Am Issue eintragen ohne Workflow-Datei (#1712, Teil 3).

`workflow.py claim <N> [--uebernehmen]`  traegt die Sitzung am Issue ein,
`workflow.py claim status [<N>]`         zeigt die Eintraege samt offenen PRs,
`workflow.py claim freigeben [<N>]`      gibt den eigenen Eintrag frei.

Der eigene Stand liegt in `<Projekt>/.claude/claims/<N>.json`; ohne Nummer
wird sie aus dem Sitzungsregister genommen. Konflikt: Exit 1. Netzfehler:
Warnung, Exit 0 (die Arbeit laeuft weiter).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

USAGE = "Usage: workflow.py claim <N> [--uebernehmen] | claim status [<N>] | claim freigeben [<N>]"


def _claims_dir() -> Path:
    from hook_utils import find_project_root
    return find_project_root() / ".claude" / "claims"


def _state_path(issue: str) -> Path:
    return _claims_dir() / f"{issue}.json"


def _read_state(issue: str) -> "dict | None":
    from hook_utils import find_project_root, read_state_json
    try:
        data = read_state_json(_state_path(issue), find_project_root())
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _write_state(issue: str, claim: dict) -> None:
    from hook_utils import atomic_write_json, find_project_root
    path = _state_path(issue)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, claim, root=find_project_root())


def session_name() -> str:
    """Ordnername der Arbeitskopie (sonst des Projekts)."""
    from hook_utils import find_project_root, find_worktree_root
    root = find_worktree_root() or find_project_root()
    return Path(root).name


def issue_from_register() -> "str | None":
    """Erste Issue-Nummer, die das Sitzungsregister fuer diese Sitzung fuehrt."""
    try:
        import session_singleton_guard as guard
        target = guard._find_claim_target(guard._locks_dir())
        entry = (target or (None, None, None))[2] or {}
    except Exception:
        return None
    m = re.search(r"\d+", str(entry.get("issue") or ""))
    return m.group(0) if m else None


def _issue_arg(rest: list) -> "str | None":
    if rest:
        m = re.fullmatch(r"#?(\d+)", rest[0])
        return str(int(m.group(1))) if m and int(m.group(1)) > 0 else None
    return issue_from_register()


def cmd_register(mod, cfg, issue: str, take_over: bool) -> int:
    name = session_name()
    result = mod.register(issue, name, "", take_over, _read_state(issue), cfg)
    _write_state(issue, result["claim"])
    if result["result"] == "conflict":
        text = mod.conflict_text(issue, result["winner"], name)
        text = text.replace(f"workflow.py start {name} --uebernehmen",
                            f"workflow.py claim {issue} --uebernehmen")
        text = text.replace("es wurde kein Workflow angelegt", "bitte nicht weiterarbeiten")
        print(text, file=sys.stderr)
        return 1
    if result["result"] == "pending":
        print(f"⚠ WARNUNG: Eintrag an Issue #{issue} nicht moeglich "
              f"({result.get('error')}). Die Arbeit laeuft weiter; nachholen mit "
              f"`workflow.py claim {issue}`.", file=sys.stderr)
        return 0
    print(f"Eingetragen an Issue #{issue} als {name}.")
    return 0


def cmd_status(mod, cfg, issue: str) -> int:
    try:
        lines = mod.status_lines(issue, _read_state(issue), cfg=cfg)
    except Exception as exc:
        print(f"⚠ WARNUNG: Eintraege an Issue #{issue} nicht lesbar ({exc}).", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


def cmd_release(mod, cfg, issue: str) -> int:
    claim = _read_state(issue)
    if not claim or not claim.get("comment_id"):
        print(f"Kein eigener Eintrag an Issue #{issue}.")
        return 0
    new_claim, error = mod.release(claim, session_name(), "", cfg=cfg)
    _write_state(issue, new_claim)
    if error:
        print(f"⚠ WARNUNG: Eintrag an Issue #{issue} nicht freigegeben ({error}).",
              file=sys.stderr)
        return 1
    print(f"Eintrag an Issue #{issue} freigegeben.")
    return 0


def main(args: list) -> int:
    take_over = "--uebernehmen" in args
    rest = [a for a in args if not a.startswith("--")]
    action = "register"
    if rest and rest[0] in ("status", "freigeben"):
        action, rest = rest[0], rest[1:]
    issue = _issue_arg(rest)
    if not issue:
        print(USAGE + "\n(keine Issue-Nummer angegeben oder im Sitzungsregister)",
              file=sys.stderr)
        return 1
    import issue_claim
    cfg = issue_claim.settings()
    if not cfg["enabled"]:
        print("Keine Registrierung: abgeschaltet.")
        return 0
    if action == "status":
        return cmd_status(issue_claim, cfg, issue)
    if action == "freigeben":
        return cmd_release(issue_claim, cfg, issue)
    return cmd_register(issue_claim, cfg, issue, take_over)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
