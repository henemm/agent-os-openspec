"""Mindestversion Python 3.10 fuer die Hooks (#785).

Wird von den Hook-Modulen als erstes importiert. Unter aelterem Python (etwa dem
macOS-System-Python 3.9 ohne Homebrew im PATH, z. B. unter launchd oder
nicht-interaktivem ssh) brechen die Hooks sonst mit einem TypeError beim Import ab.
Statt dessen: eine klare Zeile auf stderr und Exit 1.

Bewusst nur Syntax, die unter Python 3.6 parst (keine Annotationen mit |,
kein from __future__, keine neueren f-String-Features).
"""

import sys

MIN_VERSION = (3, 10)

if tuple(sys.version_info[:2]) < MIN_VERSION:
    _found = "{}.{}".format(sys.version_info[0], sys.version_info[1])
    sys.stderr.write(
        "agent-os-openspec: Mindestversion Python 3.10 erforderlich, gefunden Python "
        + _found + " (" + sys.executable + "). Bitte ein neueres python3 in den PATH "
        "legen, z. B. Homebrew (/opt/homebrew/bin).\n"
    )
    sys.exit(1)
