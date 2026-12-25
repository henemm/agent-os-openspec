#!/usr/bin/env python3
"""Rechnerweite Sperre fuer Testvollaeufe (Issue #1033).

Zwei gleichzeitige Vollaeufe ueberlasten einen kleinen Server. Jeder angemeldete
Volllauf nimmt deshalb eine Kernel-Sperre (`fcntl.lockf` auf
`~/.openspec/volllauf/sperre.lock`, Override `OPENSPEC_VOLLLAUF_DIR`); der
zweite wartet sichtbar und startet von selbst. Die Sperre endet mit dem
haltenden Prozess (auch bei SIGKILL). `halter.json` und `warten-<pid>.json`
dienen nur der Anzeige.

    python3 volllauf_sperre.py status   # Halter und Wartende
"""

import json
import os
import sys
import time
from pathlib import Path

MELDE_ABSTAND = 300      # Sekunden zwischen zwei Wartemeldungen
VERSUCH_ABSTAND = 2      # Sekunden zwischen zwei Belegungsversuchen
HOECHSTDAUER = 90 * 60   # Sekunden, danach wird ein haengender Halter uebergangen
PID_VAR = "OPENSPEC_VOLLLAUF_PID"


def ablage() -> Path:
    return Path(os.environ.get("OPENSPEC_VOLLLAUF_DIR")
                or Path.home() / ".openspec" / "volllauf")


def _lebt(pid) -> bool:
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, ValueError, TypeError, OverflowError):
        return False
    except PermissionError:
        return True
    return True


def _lies(pfad: Path) -> dict:
    try:
        daten = json.loads(pfad.read_text())
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


def _schreib(pfad: Path, projekt: str) -> None:
    try:
        pfad.write_text(json.dumps({"pid": os.getpid(), "projekt": projekt,
                                    "seit": time.time()}))
    except OSError:
        pass


def _dauer(seit) -> str:
    try:
        sek = max(0, int(time.time() - float(seit)))
    except (TypeError, ValueError):
        return "unbekannt"
    return f"{sek // 60} min" if sek >= 120 else f"{sek} s"


def _beschreibe(info: dict) -> str:
    return (f"Projekt {info.get('projekt', '?')} (PID {info.get('pid', '?')}, "
            f"seit {_dauer(info.get('seit'))})")


def _hoechstdauer() -> float:
    try:
        return float(os.environ.get("OPENSPEC_VOLLLAUF_MAX", HOECHSTDAUER))
    except ValueError:
        return HOECHSTDAUER


def _haengt(info: dict) -> bool:
    """Haelt derselbe (lebende) Halter laut seiner Anzeige laenger als die Hoechstdauer?"""
    try:
        return time.time() - float(info["seit"]) > _hoechstdauer()
    except (KeyError, TypeError, ValueError):
        return False


class Sperre:
    """Gehaltene (oder leere) Sperre; `freigeben` ist mehrfach aufrufbar."""

    def __init__(self, datei=None, ordner: "Path | None" = None):
        self.datei, self.ordner = datei, ordner

    def freigeben(self) -> None:
        if self.datei is None:
            return
        import fcntl
        try:
            (self.ordner / "halter.json").unlink()
        except OSError:
            pass
        try:
            fcntl.lockf(self.datei, fcntl.LOCK_UN)
            self.datei.close()
        except OSError:
            pass
        self.datei = None
        if os.environ.get(PID_VAR) == str(os.getpid()):
            os.environ.pop(PID_VAR, None)


def _versuch(datei) -> bool:
    import fcntl
    try:
        fcntl.lockf(datei, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except (BlockingIOError, PermissionError):  # EAGAIN/EACCES: belegt
        return False  # jeder andere Fehler (z.B. ENOLCK) geht an `belegen`


def _warte(datei, ordner: Path, projekt: str, melden) -> bool:
    """Wartet auf die Sperre; False, wenn derselbe Halter die Hoechstdauer ueberzieht."""
    eigene = ordner / f"warten-{os.getpid()}.json"
    _schreib(eigene, projekt)
    zuletzt = None
    try:
        while not _versuch(datei):
            info = _lies(ordner / "halter.json")
            lebt = _lebt(info.get("pid"))
            if lebt and _haengt(info):
                melden(f"WARNUNG: Volllauf startet ohne Sperre: {_beschreibe(info)} haelt "
                       f"die Sperre laenger als {int(_hoechstdauer())} s, "
                       f"Prozess {info.get('pid')} haengt vermutlich.")
                return False
            if zuletzt is None or time.monotonic() - zuletzt >= MELDE_ABSTAND:
                halter = _beschreibe(info) if lebt else "einen anderen Lauf"
                melden(f"Volllauf wartet: Server belegt durch {halter}. Neuer Versuch alle "
                       f"{VERSUCH_ABSTAND} s, Start von selbst nach dessen Ende. Eine eigene "
                       "kurze Zeitgrenze (z.B. timeout) bricht den Wartenden ab.")
                zuletzt = time.monotonic()
            time.sleep(VERSUCH_ABSTAND)
        return True
    finally:
        try:
            eigene.unlink()
        except OSError:
            pass


def belegen(projekt: str, melden=None) -> Sperre:
    """Belegt die rechnerweite Sperre; wartet, solange ein anderer Lauf sie haelt."""
    melden = melden or (lambda text: print(text, file=sys.stderr, flush=True))
    if _lebt(os.environ.get(PID_VAR)):
        return Sperre()  # Kindprozess eines haltenden Laufs (AC-6)
    if not sys.platform.startswith("linux"):
        melden("Hinweis: Volllauf-Sperre gibt es nur unter Linux, Lauf startet ohne Sperre.")
        return Sperre()
    try:
        ordner = ablage()
        ordner.mkdir(parents=True, exist_ok=True)
        if not os.access(ordner, os.W_OK | os.X_OK):
            raise PermissionError(f"Ablage {ordner} nicht beschreibbar")
        datei = open(ordner / "sperre.lock", "a+")
        if not _warte(datei, ordner, projekt, melden):
            datei.close()
            return Sperre()
        _schreib(ordner / "halter.json", projekt)
    except Exception as exc:
        melden(f"Hinweis: Volllauf-Sperre nicht verfuegbar ({exc}), Lauf startet ohne Sperre.")
        return Sperre()
    os.environ[PID_VAR] = str(os.getpid())
    return Sperre(datei, ordner)


def _ist_volllauf(config) -> bool:
    opt = config.option
    if (getattr(opt, "keyword", "") or getattr(opt, "collectonly", False)
            or getattr(opt, "help", False) or getattr(opt, "version", 0)
            or hasattr(config, "workerinput") or os.environ.get("PYTEST_XDIST_WORKER")):
        return False
    basis = Path(config.invocation_params.dir)
    ziele = [str(a).split("::")[0] for a in (config.args or [])] or ["."]
    return any((basis / z).is_dir() for z in ziele)


def pytest_anmelden(config, projekt: str) -> None:
    """Aus `pytest_configure`: belegt nur beim Volllauf, Freigabe am Laufende."""
    if not _ist_volllauf(config):
        return
    capman = config.pluginmanager.getplugin("capturemanager")

    def melden(text: str) -> None:
        if capman is None:
            print(text, file=sys.stderr, flush=True)
            return
        with capman.global_and_fixture_disabled():
            print(text, file=sys.stderr, flush=True)

    config.add_cleanup(belegen(projekt, melden).freigeben)


def status() -> str:
    ordner = ablage()
    info = _lies(ordner / "halter.json")
    zeilen = [f"Halter: {_beschreibe(info)}" if _lebt(info.get("pid")) else "Halter: keiner"]
    for pfad in sorted(ordner.glob("warten-*.json")) if ordner.is_dir() else []:
        wart = _lies(pfad)
        if _lebt(wart.get("pid")):
            zeilen.append(f"Wartet: {_beschreibe(wart)}")
    return "\n".join(zeilen)


if __name__ == "__main__":
    if sys.argv[1:] != ["status"]:
        print("Usage: volllauf_sperre.py status", file=sys.stderr)
        sys.exit(1)
    print(status())
