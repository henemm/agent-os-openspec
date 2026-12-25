#!/usr/bin/env python3
"""
Post-Implementation Gate — PreToolUse Edit|Write|MultiEdit

Seit #1491 ohne Sperre: die GREEN-Freigabe gibt `workflow.py auto-green`
in jedem Modus anhand des Test-Artefakts, nicht mehr der PO per Freigabewort.
Das Gate erlaubt deshalb jeden Aufruf, legt keinen Pending-Lock mehr an und
wertet keinen Freigabe-Marker aus. Ein noch liegender Lock eines frueheren
Laufs bleibt unberuehrt (`workflow.py cleanup-stale-locks` raeumt ihn auf).

Die Datei bleibt als Hook registriert, damit bestehende Installationen
(settings.json, hooks.json) ohne Fehler weiterlaufen.
"""

import sys
from pathlib import Path


def _setup():
    hooks_dir = str(Path(__file__).parent)
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)


_setup()

from hook_utils import allow  # noqa: E402


def main() -> None:
    allow()


if __name__ == "__main__":
    main()
