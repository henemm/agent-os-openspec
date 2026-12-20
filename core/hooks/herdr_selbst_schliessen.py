#!/usr/bin/env python3
"""Sitzung schliesst sich nach korrektem Abschluss selbst (#1214).

Ereignisse Stop und UserPromptSubmit (hooks/hooks.json):
- Jedes Ereignis setzt eine neue Marke je Terminal; ein aelterer Schliesser bricht ab.
- Stop: ist die letzte Fusszeile „✅ Erledigt“ (nicht in Zitat oder Code), traegt die
  Sitzung Issues, ist ein aktiver Workflow im Endzustand `done` und jedes Issue laut `gh`
  CLOSED, startet ein losgeloester Schliesser.
- Der Schliesser wartet per `hc get`, bis das eigene Terminal `done`/`idle` meldet, dann
  `OPENSPEC_SELBST_SCHLIESSEN_WARTE` Sekunden (Standard 20), prueft Marke und Zustand
  erneut, ruft `hc kill <t>` und `hc rm <t>` und bestaetigt per `hc get`, dass es weg ist.

Nur in der neuen Herdr-App, interaktiv, mit eingeschaltetem Framework; abschaltbar mit
`OPENSPEC_SELBST_SCHLIESSEN=0`. Fail-open: immer Exit 0, keine Ausgabe, keine Sperre.
"""

import json
import os
import re
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

from herdr_needs_you import DU_LINE_RE, _textzeilen, geraet, hc_status  # noqa: E402,F401
from hook_utils import framework_disabled  # noqa: E402

_ERLEDIGT_RE = re.compile(r"^\s*✅️?\s*Erledigt")
_LAEUFT_RE = re.compile(r"^\s*⏳️?\s*Läuft noch")
WARTE_S = 20.0
FRIST_S = 600.0
TAKT_S = 1.0
GH_TIMEOUT_S = 3.0
_FERTIG = ("done", "idle")


def erledigt(message) -> bool:
    """True, wenn die letzte Fusszeile (ohne Code und Zitat) „✅ Erledigt“ ist."""
    if not isinstance(message, str):
        return False
    letzte = None
    for line in _textzeilen(message):
        if line.lstrip().startswith(">"):
            continue
        if _ERLEDIGT_RE.match(line) or _LAEUFT_RE.match(line) or DU_LINE_RE.match(line):
            letzte = line
    return letzte is not None and bool(_ERLEDIGT_RE.match(letzte))


def sitzungs_issues(session_id: str = "") -> list:
    """Alle Issue-Nummern des eigenen Auftrags (offen und abgehakt).

    Ohne Auftrag (#1247: `/00-intake #N` und ein Workflow-Start legen keinen an) gilt der
    Issue-Eintrag der eigenen Sitzung im Sitzungsregister; [] ohne beides.
    """
    import hook_utils
    auftrag = hook_utils.read_auftrag()
    if isinstance(auftrag, dict):
        nummern = [e["n"] for e in auftrag.get("issues") or []
                   if isinstance(e, dict) and isinstance(e.get("n"), int)]
        if nummern:
            return nummern
    return _register_issues(session_id)


def _register_issues(session_id: str) -> list:
    """Nummern aus `issue` (kommagetrennt) des eigenen Registereintrags; [] bei Fehler."""
    sid = (session_id or os.environ.get("CLAUDE_CODE_SESSION_ID") or "").strip()
    if not sid:
        return []
    try:
        import session_singleton_guard as ssg
        eintrag = ssg._read_lock(ssg._locks_dir() / f"{ssg._safe_sid(sid)}.json")
        roh = str((eintrag or {}).get("issue") or "")
        return [int(t) for t in roh.split(",") if t.strip().isdigit()]
    except Exception:
        return []


def workflow_fertig() -> bool:
    """True ohne aktiven Workflow oder bei Endzustand `done`; bei Fehler False."""
    try:
        import workflow
        aktiv = workflow.read_active_workflow_fast()
        if not aktiv:
            return True
        name, data = aktiv
        data = dict(data)
        data.setdefault("name", name)
        state = workflow.end_state(data, **workflow.end_state_kwargs(data))
        return isinstance(state, dict) and state.get("kind") == "done"
    except (Exception, SystemExit):
        return False


def issues_geschlossen(nummern) -> bool:
    """True, wenn `gh` jedes Issue als CLOSED meldet; bei Fehler False."""
    import shutil
    gh = shutil.which("gh")
    if not gh or not nummern:
        return False
    for n in nummern:
        try:
            res = subprocess.run([gh, "issue", "view", str(n), "--json", "state", "-q", ".state"],
                                 capture_output=True, text=True, timeout=GH_TIMEOUT_S)
        except Exception:
            return False
        if res.returncode != 0 or res.stdout.strip().upper() != "CLOSED":
            return False
    return True


# --- Marke je Terminal ----------------------------------------------------------

def _pfad(term: str, endung: str) -> Path:
    sicher = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".claude" / "openspec-selbst-schliessen" / f"{sicher}.{endung}"


@contextmanager
def _sperre(term: str):
    pfad = _pfad(term, "lock")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with open(pfad, "a") as fh:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def _marke(term: str) -> "str | None":
    try:
        return _pfad(term, "marke").read_text(encoding="utf-8").strip()
    except Exception:
        return None


def _setze(term: str) -> str:
    marke = uuid.uuid4().hex
    pfad = _pfad(term, "marke")
    tmp = pfad.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(marke, encoding="utf-8")
    os.replace(tmp, pfad)
    return marke


_INTAKE_RE = re.compile(r"^\s*/(?:[\w-]+:)?00-intake\s+#(\d+)")


def intake_nummer(prompt) -> "int | None":
    """Nummer direkt hinter `/00-intake` am Anfang des Prompts (#1247); sonst None."""
    treffer = _INTAKE_RE.match(prompt) if isinstance(prompt, str) else None
    return int(treffer.group(1)) if treffer else None


def _erzeugt(binary: str, term: str) -> str:
    """Erzeugungszeit des Terminals laut `hc get` (`created_ms`); "" bei Fehler."""
    try:
        out = subprocess.run([binary, "get", term, "--json"], capture_output=True,
                             text=True, timeout=3).stdout
        return str(json.loads(out).get("created_ms") or "")
    except Exception:
        return ""


def _intake_setzen(binary: str, term: str, nummer: int) -> None:
    """Nummer samt Erzeugungszeit des Terminals; eine neu vergebene Kennung erbt sie nicht."""
    pfad = _pfad(term, "intake")
    tmp = pfad.with_suffix(f".{os.getpid()}.itmp")
    tmp.write_text(f"{nummer} {_erzeugt(binary, term)}", encoding="utf-8")
    os.replace(tmp, pfad)


def _intake_lesen(binary: str, term: str) -> list:
    """[Nummer], wenn sie zu diesem Terminal gehoert (gleiche Erzeugungszeit); sonst []."""
    try:
        nummer, _, zeit = _pfad(term, "intake").read_text(encoding="utf-8").strip().partition(" ")
        if not zeit or zeit != _erzeugt(binary, term):
            return []
        return [int(nummer)]
    except Exception:
        return []


def _intake_loeschen(term: str) -> None:
    try:
        _pfad(term, "intake").unlink()
    except OSError:
        pass


def _abgeschaltet() -> bool:
    return os.environ.get("OPENSPEC_SELBST_SCHLIESSEN", "").strip() == "0"


def _warte() -> float:
    try:
        return max(0.0, float(os.environ["OPENSPEC_SELBST_SCHLIESSEN_WARTE"]))
    except (KeyError, ValueError):
        return WARTE_S


def _protokoll(zeile: str) -> None:
    try:
        pfad = Path.home() / ".openspec" / "selbst-schliessen.log"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with open(pfad, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {zeile}\n")
    except Exception:
        pass


# --- Hook und Schliesser ---------------------------------------------------------

def _ziel() -> "tuple[str, str] | None":
    """(hc-Pfad, eigene Terminal-ID), wenn der Hook greift; sonst None."""
    import herdr_bridge
    if _abgeschaltet():
        return None
    target = herdr_bridge._app_target()
    if target is None or framework_disabled() or not geraet():
        return None
    return target


def _starte_schliesser(argv: list) -> None:
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "schliessen", *argv],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def handle(payload: dict) -> None:
    event = payload.get("hook_event_name") if isinstance(payload, dict) else None
    if event not in ("Stop", "UserPromptSubmit"):
        return
    ziel = _ziel()
    if ziel is None:
        return
    binary, term = ziel
    with _sperre(term):
        marke = _setze(term)
        nummer = intake_nummer(payload.get("prompt")) if event == "UserPromptSubmit" else None
        if nummer is not None:
            try:
                _intake_setzen(binary, term, nummer)
            except Exception:
                pass
    if event != "Stop" or not erledigt(payload.get("last_assistant_message") or ""):
        return
    sid = payload.get("session_id") or ""
    nummern = sitzungs_issues(sid) if sid else sitzungs_issues()
    nummern = sorted(set(nummern) | set(_intake_lesen(binary, term)))
    if nummern and workflow_fertig() and issues_geschlossen(nummern):
        _starte_schliesser([term, marke, binary])


def _hc(binary: str, *args) -> bool:
    try:
        return subprocess.run([binary, *args], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def _gueltig(term: str, marke: str) -> bool:
    return not _abgeschaltet() and _marke(term) == marke


def schliessen(term: str, marke: str, binary: str,
               frist: float = FRIST_S, takt: float = TAKT_S) -> bool:
    """Eigenes Terminal nach done/idle und Pause entfernen; True, wenn es danach weg ist."""
    ende = time.monotonic() + frist
    while hc_status(binary, term) not in _FERTIG:
        if not _gueltig(term, marke) or time.monotonic() >= ende:
            return False
        time.sleep(takt)
    time.sleep(_warte())
    with _sperre(term):
        if not _gueltig(term, marke) or hc_status(binary, term) not in _FERTIG:
            return False
        if not _hc(binary, "kill", term) or not _hc(binary, "rm", term):
            _protokoll(f"{term}: hc kill/rm fehlgeschlagen")
            return False
    weg = not _hc(binary, "get", term, "--json")
    if weg:
        _intake_loeschen(term)
    _protokoll(f"{term}: {'entfernt' if weg else 'noch da nach hc rm'}")
    return weg


def main() -> None:
    try:
        if len(sys.argv) == 5 and sys.argv[1] == "schliessen":
            schliessen(*sys.argv[2:])
        else:
            handle(json.loads(sys.stdin.read() or "{}"))
    except BaseException:  # noqa: BLE001 — fail-open
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
