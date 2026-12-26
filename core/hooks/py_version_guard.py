"""Mindestversion Python 3.10 fuer die Hooks (#785, #1673).

Wird von den Hook-Modulen als erstes importiert. Unter aelterem Python (etwa dem
macOS-System-Python 3.9, wenn eine ohne Fenster gestartete Sitzung nur einen
kurzen PATH ohne /opt/homebrew/bin erbt) gilt:

1. Das Modul sucht selbst ein passendes Python (Homebrew, /usr/local) und startet
   den Hook damit neu (gleiche Argumente, gleiche Eingabe).
2. Findet sich keins, kommt eine klare Meldung auf stderr. Schreibende Werkzeuge
   (Edit, Write, Bash ...) werden dann gesperrt (Exit 2), damit kein Schutz
   still ausfaellt; alles andere, vor allem Lesen, laeuft weiter (Exit 1).

Bewusst nur Syntax, die unter Python 3.6 parst (keine Annotationen mit |,
kein from __future__, keine neueren f-String-Features).
"""

import os
import sys

MIN_VERSION = (3, 10)
_REEXEC_ENV = "OPENSPEC_PY_REEXEC"
_DEFAULT_CANDIDATES = (
    "/opt/homebrew/bin/python3",
    "/usr/local/bin/python3",
    "/opt/homebrew/bin/python3.15",
    "/opt/homebrew/bin/python3.14",
    "/opt/homebrew/bin/python3.13",
    "/opt/homebrew/bin/python3.12",
    "/opt/homebrew/bin/python3.11",
    "/opt/homebrew/bin/python3.10",
    "/usr/local/bin/python3.13",
    "/usr/local/bin/python3.12",
    "/usr/local/bin/python3.11",
    "/usr/local/bin/python3.10",
)
_WRITE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")


def _candidates():
    override = os.environ.get("OPENSPEC_PY_CANDIDATES")
    if override is not None:
        return [c for c in override.split(":") if c]
    return list(_DEFAULT_CANDIDATES)


def _is_new_enough(path):
    import subprocess
    try:
        r = subprocess.run(
            [path, "-c", "import sys;sys.exit(0 if sys.version_info[:2]>=(3,10) else 1)"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=5)
        return r.returncode == 0
    except Exception:
        return False


def _find_python():
    for cand in _candidates():
        if os.path.isfile(cand) and os.access(cand, os.X_OK) and _is_new_enough(cand):
            return cand
    return None


def _try_reexec():
    script = sys.argv[0] if sys.argv else ""
    if os.environ.get(_REEXEC_ENV) or not script or not os.path.isfile(script):
        return
    found = _find_python()
    if not found:
        return
    os.environ[_REEXEC_ENV] = "1"
    try:
        os.execv(found, [found] + list(sys.argv))
    except OSError:
        pass


def _writes_tool():
    """True, wenn die Hook-Eingabe ein schreibendes Werkzeug meldet (Edit, Write, Bash ...)."""
    try:
        import json
        import select
        if sys.stdin is None or sys.stdin.isatty():
            return False
        ready, _, _ = select.select([sys.stdin], [], [], 1.0)
        if not ready:
            return False
        data = json.loads(sys.stdin.read() or "{}")
        return data.get("tool_name") in _WRITE_TOOLS
    except Exception:
        return False


if tuple(sys.version_info[:2]) < MIN_VERSION:
    _try_reexec()
    _found = "{}.{}".format(sys.version_info[0], sys.version_info[1])
    _blocked = _writes_tool()
    sys.stderr.write(
        "agent-os-openspec: Mindestversion Python 3.10 erforderlich, gefunden Python "
        + _found + " (" + sys.executable + "), kein neueres python3 in /opt/homebrew/bin "
        "oder /usr/local/bin gefunden. Bitte Python 3.10+ installieren oder in den PATH legen."
        + (" Schreibende Aktion gesperrt, weil die Schutzregeln so nicht laufen.\n"
           if _blocked else "\n")
    )
    sys.exit(2 if _blocked else 1)
