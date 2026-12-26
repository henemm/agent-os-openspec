"""#1665: Testordner abgebrochener pytest-Laeufe beim Laufstart loeschen.

pytest loescht Ordner `pytest-<N>` mit Sperre (`.lock`, PID des Laufs) erst nach
drei Tagen. Hart beendete Laeufe (SIGKILL, Zeitlimit) lassen ihre Sperre stehen.
`cleanup_stale` loescht genau die Ordner, deren Lauf nachweislich beendet ist.
Reine Funktion; `tests/conftest.py` ruft sie in `pytest_sessionstart` auf.
"""

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

_NAME = re.compile(r"pytest-\d+")


def is_main_process(environ) -> bool:
    """False in xdist-Workern (`PYTEST_XDIST_WORKER` gesetzt)."""
    return not environ.get("PYTEST_XDIST_WORKER")


def default_root(environ=None) -> Path:
    """Wurzel `pytest-of-<user>` wie bei pytest (`PYTEST_DEBUG_TEMPROOT` oder Temp-Ordner)."""
    environ = os.environ if environ is None else environ
    temproot = Path(environ.get("PYTEST_DEBUG_TEMPROOT") or tempfile.gettempdir()).resolve()
    try:
        from _pytest.tmpdir import get_user
        user = get_user() or "unknown"
    except Exception:
        user = "unknown"
    return temproot / f"pytest-of-{user}"


def _lebt(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _startzeit(pid: int):
    """Startzeit des Prozesses (epoch, Sekunden) per `ps -o etime`; None, wenn unbekannt."""
    try:
        out = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    try:
        tage, _, rest = out.rpartition("-")
        sek = 0
        for teil in rest.split(":"):
            sek = sek * 60 + int(teil)
        sek += int(tage) * 86400 if tage else 0
    except ValueError:
        return None
    return time.time() - sek


def _ist_tot(lock: Path) -> bool:
    """True nur, wenn die Sperre eine gueltige PID eines beendeten Laufs enthaelt."""
    try:
        if lock.is_symlink() or not lock.is_file():
            return False
        pid_text = lock.read_text().strip()
        lock_mtime = lock.stat().st_mtime
    except (OSError, UnicodeDecodeError):
        return False
    if not pid_text.isdigit():
        return False
    pid = int(pid_text)
    if pid <= 0:
        return False
    if not _lebt(pid):
        return True
    start = _startzeit(pid)
    if start is None:
        return False  # lebt, Alter unbekannt: nicht anfassen
    # etime hat Sekundenaufloesung: 2 s Spielraum, im Zweifel als laufend werten.
    return start > lock_mtime + 2


def cleanup_stale(root, own_base=None) -> list:
    """Ordner `pytest-<N>` unter `root` mit Sperre eines beendeten Laufs loeschen.

    Rueckgabe: Liste der geloeschten Ordner. Eigener Basisordner und Symlinks bleiben;
    Fehler beim Loeschen werden ignoriert."""
    root = Path(root)
    eigen = None
    if own_base is not None:
        try:
            eigen = Path(own_base).resolve()
        except OSError:
            eigen = Path(own_base)
    try:
        eintraege = sorted(root.iterdir())
    except OSError:
        return []
    geloescht = []
    for ordner in eintraege:
        try:
            if not _NAME.fullmatch(ordner.name) or ordner.is_symlink() or not ordner.is_dir():
                continue
            if eigen is not None and ordner.resolve() == eigen:
                continue
            if not _ist_tot(ordner / ".lock"):
                continue
            shutil.rmtree(ordner, ignore_errors=True)  # rmtree folgt Symlinks nicht
            if not ordner.exists():
                geloescht.append(ordner)
        except OSError:
            continue
    return geloescht
