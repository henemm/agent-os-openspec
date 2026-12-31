#!/usr/bin/env python3
"""Leitstand-Rolle bei bewusstem Ende abraeumen (#1255).

Ereignis SessionEnd (hooks/hooks.json): Nur bei `reason == "prompt_input_exit"`
(Ende per `/exit`) leert der Hook `openspec.rolle` des eigenen Terminals
(`hc label $HC_TERMINAL_ID openspec.rolle=`). Bei allen anderen Gruenden, auch
`clear`, bleibt die Rolle stehen; ein Absturz hinterlaesst sie ebenso, damit der
Server-Waechter (henemm-infra#798) den Ausfall erkennt.

Nur in der neuen Herdr-App und mit eingeschaltetem Framework. Fail-open:
immer Exit 0, keine Ausgabe.
"""

import json
import subprocess
import sys
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

TIMEOUT_S = 3


def main() -> None:
    try:
        import herdr_env

        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict) or payload.get("reason") != "prompt_input_exit":
            return
        terminal, hc = herdr_env.hc_terminal(), herdr_env.hc_binary()
        if not terminal or not hc:
            return
        subprocess.run([hc, "label", terminal, "openspec.rolle="], timeout=TIMEOUT_S,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
        import leitstand_po
        leitstand_po.pfad(terminal).unlink(missing_ok=True)  # #1763: Terminal-Nummern kehren wieder
    except Exception:
        pass


if __name__ == "__main__":
    main()
    sys.exit(0)
