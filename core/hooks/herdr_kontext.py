#!/usr/bin/env python3
"""Sitzungen leeren ihren Kontext selbst (#1178), nur in der neuen Herdr-App.

Unterbefehle (Hook-Eingabe als JSON auf stdin, Exit immer 0, fail-open):
- `post`   PostToolUse (alle Werkzeuge ausser Bash, das misst `post_bash.py`): Kontext
           messen, ab der Schwelle einmal je Stufe Hinweis (`track_context`), unter einer
           Dateisperre je Sitzung; Aufrufe von Teilagenten (`agent_id`) zaehlen nicht.
- `stop`   Stop: ueber der Schwelle ohne gesicherten Stand einmal je Ueberschreitung
           `decision: block` mit der Aufforderung `herdr_kontext.py stand`; mit Stand
           startet der losgeloeste Helfer. Nichts, wenn die Sitzung auf den PO wartet,
           Hintergrundaufgaben laufen, die Stop-Sperre gilt, sie uebergeben hat oder das
           Selbstschliessen (#1214) greift.
- `prompt` UserPromptSubmit: neue Marke je Terminal (laufende Helfer brechen ab).
- `start`  SessionStart: bei `source=clear` Marke „geleert“ je Terminal.
- `stand`  Text auf stdin -> `~/.claude/openspec-kontext/<Terminal>.stand.md`, gueltig nur
           fuer die Sitzungs-ID aus `CLAUDE_CODE_SESSION_ID`.
- `helfer <terminal> <marke> <hc> <daten-base64>` wartet auf done/idle, liest die
           Eingabezeile (`hc attach --observe` im eigenen Pseudo-Terminal), tippt `/clear`,
           wartet auf `SessionStart` (source=clear) und sendet dann den Auftrag. Steht
           angefangener Text da, uebernimmt eine frische Sitzung, die alte bleibt offen.

Abschaltbar mit `OPENSPEC_KONTEXT_LEEREN=0` bzw. `context_budget.enabled: false`.
Protokoll: `~/.openspec/kontext.log`.
"""

import base64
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

from herdr_needs_you import (_ANSI_RE, _textzeilen, geraet, hc_status,  # noqa: E402
                             kurztext, workflow_wartet)
from hook_utils import (auftrag_autark_open, context_bucket, context_budget_settings,  # noqa: E402
                        context_cut_note, context_stop_applies, context_tokens_from_transcript,
                        context_usage_dir, effective_context_threshold, find_project_root,
                        framework_disabled, record_context_usage, _de_thousands)

FRIST_S = 600.0
START_FRIST_S = 20.0
TAKT_S = 1.0
LESE_S = 1.5
# Was `hc attach --observe` allein liefert, wenn es ablehnt; ein echter Bildschirm beginnt
# ebenfalls damit (Betriebsbefund 19.12.2026).
_ABFRAGEN = b"\x1b]10;?\x1b\\\x1b]11;?\x1b\\\x1b]12;?\x1b\\\x1b[16t\x1b[c"
_FERTIG = ("done", "idle")
_SID_RE = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_KOPF = "<!-- openspec-kontext sitzung={} -->"
_TOKEN_RE = re.compile(r"\x1b\[([0-9;:]*)m|\x1b\[[0-?]*[ -/]*[@-~]"
                       r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b.?|(.)", re.S)


# --- Dateien je Terminal ------------------------------------------------------

def _pfad(term: str, endung: str) -> Path:
    sicher = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".claude" / "openspec-kontext" / f"{sicher}.{endung}"


@contextmanager
def _datei_sperre(pfad: Path):
    import fcntl
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with open(pfad, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def _sperre(term: str):
    return _datei_sperre(_pfad(term, "lock"))


def _lies(pfad: Path) -> "str | None":
    try:
        return pfad.read_text(encoding="utf-8")
    except Exception:
        return None


def _schreibe(pfad: Path, text: str) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(f"{pfad.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, pfad)


def _marke(term: str) -> "str | None":
    return (_lies(_pfad(term, "marke")) or "").strip() or None


def _setze(term: str, endung: str = "marke") -> str:
    marke = uuid.uuid4().hex
    _schreibe(_pfad(term, endung), marke)
    return marke


def _zustand(term: str, sid: str) -> dict:
    """Zustand der Sitzung `sid` im Terminal (gefragt, helfer, uebergeben); fremd -> {}."""
    try:
        data = json.loads(_lies(_pfad(term, "zustand.json")) or "{}")
    except ValueError:
        data = {}
    return data if isinstance(data, dict) and data.get("sid") == sid else {"sid": sid}


def _zustand_setze(term: str, sid: str, **felder) -> None:
    data = _zustand(term, sid)
    data.update(felder)
    _schreibe(_pfad(term, "zustand.json"), json.dumps(data))


def _stand(term: str, sid: str) -> "Path | None":
    """Pfad des Stands, wenn ihn die Sitzung `sid` geschrieben hat."""
    pfad = _pfad(term, "stand.md")
    kopf = (_lies(pfad) or "").split("\n", 1)[0]
    return pfad if sid and kopf == _KOPF.format(sid) else None


def _zahl(name: str, standard: float) -> float:
    try:
        return max(0.0, float(os.environ[name]))
    except (KeyError, ValueError):
        return standard


def _protokoll(zeile: str) -> None:
    try:
        pfad = Path.home() / ".openspec" / "kontext.log"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with open(pfad, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {zeile}\n")
    except Exception:
        pass


# --- Wann greift es -------------------------------------------------------------

def _abgeschaltet() -> bool:
    return os.environ.get("OPENSPEC_KONTEXT_LEEREN", "").strip() == "0"


def ziel() -> "tuple[str, str] | None":
    """(hc-Pfad, eigene Terminal-ID), wenn die Sitzung sich selbst leeren kann; sonst None."""
    import herdr_bridge
    if _abgeschaltet() or not context_budget_settings()["enabled"]:
        return None
    target = herdr_bridge._app_target()
    if target is None or framework_disabled():
        return None
    if not (os.environ.get("OPENSPEC_KONTEXT_GERAET") or geraet()):
        return None
    return target


def _wartet(message: str) -> bool:
    """Wartet die Sitzung auf den PO? (Endzustand you, ❗-Du-Zeile, Frage am Ende)"""
    if workflow_wartet() or kurztext(message) is not None:
        return True
    zeilen = [z.strip() for z in _textzeilen(message) if z.strip()]
    return bool(zeilen) and zeilen[-1].endswith("?")


def _schliesst_selbst(message: str) -> bool:
    try:
        import herdr_selbst_schliessen as hs
        if not hs.erledigt(message):
            return False
        nummern = hs.sitzungs_issues()
        return bool(nummern) and hs.workflow_fertig() and hs.issues_geschlossen(nummern)
    except Exception:
        return False


def _uebergeben_wf() -> bool:
    try:
        import workflow
        return workflow.own_pane_handed_over()
    except (Exception, SystemExit):
        return False


# --- Messen und Hinweis ------------------------------------------------------------

def _messung(payload: dict, root, ansagen: bool = False):
    """(tokens, schwelle, stufe, neu) unter Sperre je Sitzung; None ohne Messung."""
    settings = context_budget_settings()
    sid = str(payload.get("session_id") or "")
    transcript = payload.get("transcript_path")
    if not settings["enabled"] or not _SID_RE.fullmatch(sid) or not transcript:
        return None
    tokens = context_tokens_from_transcript(transcript)
    if tokens is None:
        return None
    with _datei_sperre(context_usage_dir(root) / f"{sid}.lock"):
        usage = record_context_usage(sid, tokens, root) or {}
        last = usage.get("announced_bucket", 0)
        last = last if type(last) is int else 0
        schwelle = effective_context_threshold(settings, usage.get("baseline_tokens"))
        stufe = context_bucket(tokens, schwelle)
        neu = ansagen and stufe > last
        if neu:
            record_context_usage(sid, tokens, root, announced_bucket=stufe)
    return tokens, schwelle, stufe, neu


def _kopf(tokens: int, schwelle: int) -> str:
    return (f"KONTEXT-SCHWELLE: Dieser Kontext hat ~{_de_thousands(tokens)} Token "
            f"(Schwelle {_de_thousands(schwelle)}). ")


def _stand_befehl() -> str:
    return f"python3 {Path(__file__).resolve()} stand"


def _hinweis(tokens: int, schwelle: int, root) -> str:
    if ziel() is not None:
        return _kopf(tokens, schwelle) + (
            "Diese Sitzung leert ihren Kontext selbst (Herdr-App): bring den laufenden Block "
            f"zu Ende, sichere den Stand mit `{_stand_befehl()}` (Text über stdin: Auftrag, "
            "Erledigtes, Entscheidungen, Offenes, nächster Schritt) und beende den Zug; das "
            "Leeren per `/clear` und die Fortsetzung kommen von selbst.")
    try:
        stop = context_stop_applies(root)
    except Exception:
        stop = True
    return context_cut_note(tokens, schwelle, autark=auftrag_autark_open(root), stop=stop)


def track_context(payload: dict, root) -> "str | None":
    """Hinweis einmal je Stufe ab der wirksamen Schwelle (frueher `post_bash._track_context`).
    Teilagenten (`agent_id`) zaehlen nicht. Fail-open: jeder Fehler ergibt None."""
    try:
        if not isinstance(payload, dict) or payload.get("agent_id"):
            return None
        m = _messung(payload, root, ansagen=True)
        if m is None or not m[3]:
            return None
        return _hinweis(m[0], m[1], root)
    except Exception:
        return None


def post(payload: dict) -> None:
    if not isinstance(payload, dict) or payload.get("tool_name") == "Bash":
        return  # Bash misst post_bash.py
    if framework_disabled():
        return
    note = track_context(payload, find_project_root())
    if note:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": note}}, ensure_ascii=False))


# --- Stop ---------------------------------------------------------------------

def _wf_auftrag() -> "str | None":
    try:
        import workflow
        return workflow.handoff_clear_prompt()
    except (Exception, SystemExit):
        return None


def _auftrag(stand: "Path | None", wf: "str | None") -> str:
    teile = []
    if stand is not None:
        teile.append(f"Der Kontext dieser Sitzung wurde geleert (#1178). Lies zuerst den "
                     f"gesicherten Stand in `{stand}` (Auftrag, Erledigtes, Entscheidungen, "
                     "Offenes, nächster Schritt) und arbeite dort weiter.")
    if wf:
        teile.append(wf)
    return "\n\n".join(teile)


def _startschalter() -> list:
    """Startschalter des interaktiven `claude` (herdr_resume.kept_flags), sonst []."""
    try:
        import herdr_resume
        gefunden = herdr_resume.find_claude(herdr_resume.process_table(), os.getppid())
        if not gefunden:
            return []
        argv = list(herdr_resume.process_argv(gefunden[0]))
        return herdr_resume.kept_flags(argv[1:])
    except Exception:
        return []


def starte(binary: str, term: str, sid: str, auftrag: str) -> None:
    """Neue Marke setzen und den Helfer starten (losgeloest, mit SYNC=1 im Prozess)."""
    daten = {"auftrag": auftrag, "flags": _startschalter(), "cwd": os.getcwd(), "sid": sid}
    b64 = base64.b64encode(json.dumps(daten).encode("utf-8")).decode("ascii")
    with _sperre(term):
        marke = _setze(term)
        _zustand_setze(term, sid, helfer=marke)
    argv = [term, marke, binary, b64]
    if os.environ.get("OPENSPEC_KONTEXT_SYNC") == "1":
        helfer(*argv)
        return
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "helfer", *argv],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def _stand_anfordern(term: str, sid: str, stufe: int, tokens: int, schwelle: int) -> None:
    with _sperre(term):
        if int(_zustand(term, sid).get("gefragt") or 0) >= stufe:
            return
        _zustand_setze(term, sid, gefragt=stufe)
    print(json.dumps({"decision": "block", "reason": _kopf(tokens, schwelle) + (
        f"Sichere jetzt den Stand mit `{_stand_befehl()}` (Text über stdin: Auftrag, "
        "Erledigtes, Entscheidungen, Offenes, nächster Schritt) und beende dann den Zug; "
        "die Sitzung leert ihren Kontext danach selbst und arbeitet weiter.")},
        ensure_ascii=False))


def stop(payload: dict) -> None:
    z = ziel()
    if z is None or payload.get("background_tasks"):
        return
    binary, term = z
    sid = str(payload.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")
    root = find_project_root()
    m = _messung(payload, root)
    if m is None or m[2] == 0:
        return
    message = payload.get("last_assistant_message") or ""
    from hook_utils import is_stop_locked
    if _wartet(message) or is_stop_locked(root) or _uebergeben_wf():
        return
    with _sperre(term):
        zustand = _zustand(term, sid)
    if zustand.get("uebergeben") or (zustand.get("helfer") and zustand["helfer"] == _marke(term)):
        return
    if _schliesst_selbst(message):
        return
    stand = _stand(term, sid)
    if stand is None:
        _stand_anfordern(term, sid, m[2], m[0], m[1])
        return
    starte(binary, term, sid, _auftrag(stand, _wf_auftrag()))


def leeren_starten(wf: "str | None") -> "tuple[str, str] | None":
    """Fuer `workflow.py handoff --same --start` (#1178): (STARTED, REASON) oder None,
    wenn die Sitzung sich nicht selbst leeren kann (alter Weg)."""
    z = ziel()
    if z is None:
        return None
    binary, term = z
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    stand = _stand(term, sid)
    if stand is None and not wf:
        return "no", f"kein gesicherter Stand (`{_stand_befehl()}`)"
    starte(binary, term, sid, _auftrag(stand, wf))
    return "yes", ""


# --- Eingabezeile ------------------------------------------------------------------

def _sgr(params: str, fg: bool, dim: bool) -> "tuple[bool, bool]":
    teile, i = params.replace(":", ";").split(";"), 0
    while i < len(teile):
        p = teile[i]
        if p in ("", "0"):
            fg, dim = False, False
        elif p == "2":
            dim = True
        elif p == "22":
            dim = False
        elif p in ("38", "48", "58") and teile[i + 1:i + 2] == ["2"]:
            if p == "38":  # Hinter- (48) und Unterstreichfarbe (58) zaehlen nicht
                fg = teile[i + 2:i + 5] == ["95", "95", "95"]
            i += 4
        elif p in ("38", "48", "58") and teile[i + 1:i + 2] == ["5"]:
            fg, i = (False if p == "38" else fg), i + 2
        elif p == "39" or p in {str(n) for n in (*range(30, 38), *range(90, 98))}:
            fg = False
        i += 1
    return fg, dim


def _zeichen(roh: str) -> list:
    """Sichtbare Zeichen einer Zeile mit Grau-Kennung (38;2;95;95;95 oder SGR 2)."""
    aus, fg, dim = [], False, False
    for m in _TOKEN_RE.finditer(roh):
        if m.group(2) is not None:
            aus.append((m.group(2), fg or dim))
        elif m.group(1) is not None:
            fg, dim = _sgr(m.group(1), fg, dim)
    return aus


def _trennlinie(zeile: str) -> bool:
    s = _ANSI_RE.sub("", zeile).strip()
    # Auch mit Namen, z. B. "──── leitstand ─" (Leitstand-Sitzungen)
    return len(s) >= 3 and bool(re.fullmatch(r"─{2,}(?: [^─\n]+ ─+)?", s))


def _eingabe(daten: bytes) -> "list | None":
    """Zeichen hinter `❯` zwischen den letzten zwei Trennlinien; None, wenn unlesbar oder
    mehrzeilig."""
    try:
        zeilen = [z.rstrip("\r") for z in daten.decode("utf-8").split("\n")]
    except UnicodeDecodeError:
        return None
    trenn = [i for i, z in enumerate(zeilen) if _trennlinie(z)]
    if len(trenn) < 2 or trenn[-1] - trenn[-2] < 2:
        return None
    innen = zeilen[trenn[-2] + 1:trenn[-1]]
    if any(_ANSI_RE.sub("", z).strip() for z in innen[1:]):
        return None
    zeichen = _zeichen(innen[0])
    sicht = [c for c, _g in zeichen]
    if "❯" not in sicht or any(not c.isspace() for c in sicht[:sicht.index("❯")]):
        return None
    return zeichen[sicht.index("❯") + 1:]


def eingabe_art(daten: bytes) -> str:
    """leer | vorschlag | text (auch unlesbar)."""
    zeichen = _eingabe(daten)
    if zeichen is None:
        return "text"
    sicht = [g for c, g in zeichen if not c.isspace()]
    if not sicht:
        return "leer"
    return "vorschlag" if all(sicht) else "text"


def _getippt(daten: bytes) -> "str | None":
    zeichen = _eingabe(daten)
    return None if zeichen is None else "".join(c for c, g in zeichen if not g).strip()


def _bildschirm(binary: str, term: str) -> bytes:
    """Ausgabe von `hc attach <t> --observe` in einem eigenen Pseudo-Terminal."""
    import fcntl
    import pty
    import select
    import struct
    import termios
    import tty
    master, slave = pty.openpty()
    try:
        tty.setraw(slave)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 200, 0, 0))
        # Ohne die eigene Terminal-ID: sonst lehnt hc ab, weil der Helfer im Terminal der
        # Sitzung läuft und sie "an sich selbst" anhängen würde (Betriebsbefund #1178).
        env = {k: v for k, v in os.environ.items() if k != "HC_TERMINAL_ID"}
        proc = subprocess.Popen([binary, "attach", term, "--observe"], stdin=slave,
                                stdout=slave, stderr=subprocess.DEVNULL, close_fds=True,
                                start_new_session=True, env=env)
    finally:
        os.close(slave)
    daten, ende = b"", time.monotonic() + LESE_S
    try:
        while time.monotonic() < ende:
            if select.select([master], [], [], 0.05)[0]:
                try:
                    stueck = os.read(master, 65536)
                except OSError:
                    break
                if not stueck:
                    break
                daten += stueck
            elif proc.poll() is not None:
                break
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=2)
        os.close(master)
    return daten


# --- Helfer ------------------------------------------------------------------------

def _hc(binary: str, *args) -> bool:
    try:
        return subprocess.run([binary, *args], capture_output=True, timeout=10,
                              stdin=subprocess.DEVNULL).returncode == 0
    except Exception:
        return False


def _warte_fertig(binary: str, term: str, marke: str) -> "str | None":
    """None, sobald done/idle; sonst Abbruchgrund."""
    ende = time.monotonic() + _zahl("OPENSPEC_KONTEXT_FRIST", FRIST_S)
    while True:
        if _abgeschaltet():
            return "abgeschaltet"
        if _marke(term) != marke:
            return "neue Marke (neue Eingabe)"
        state = hc_status(binary, term)
        if state == "blocked":
            return "Terminal meldet blocked"
        if state in _FERTIG:
            return None
        if time.monotonic() >= ende:
            return "Frist bis done/idle abgelaufen"
        time.sleep(_zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S))


def _warte_geleert(term: str, vorher: "str | None") -> bool:
    ende = time.monotonic() + _zahl("OPENSPEC_KONTEXT_START_FRIST", START_FRIST_S)
    while time.monotonic() < ende:
        if _lies(_pfad(term, "geleert")) != vorher:
            return True
        time.sleep(min(0.1, _zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S)))
    return False


def _frisch(binary: str, term: str, daten: dict) -> bool:
    """Angefangener Text: frische Sitzung mit demselben Auftrag, die alte bleibt offen."""
    import herdr_app
    text = (f"Übernahme aus Terminal {term} (#1178): dort steht angefangener Text des PO in "
            "der Eingabe; jene Sitzung bleibt offen und wird nicht geschlossen.\n\n"
            + daten.get("auftrag", ""))
    cwd = daten.get("cwd") or os.getcwd()
    neu, grund = herdr_app.starten(binary, term, text, cwd, Path(cwd).name[:40] or term,
                                   list(daten.get("flags") or []), "")
    if neu:
        _schreibe(_pfad(neu, "ersatz"), "1")
    _protokoll(f"{term}: angefangener Text, frische Sitzung "
               + (f"in {neu} gestartet" if neu else f"nicht gestartet: {grund}"))
    return neu is not None


def _zuruecknehmen(binary: str, term: str, grund: str, getippt: "str | None" = None) -> bool:
    """Abbruch nach den eigenen Tasten: sechs Ruecktasten, nur wenn die Zeile auf `/clear`
    endet (sonst ist unklar, was steht: nichts druecken). Immer False."""
    if getippt is None:
        getippt = _getippt(_bildschirm(binary, term))
    if (getippt or "").endswith("/clear"):
        ok = _hc(binary, "keys", term, *["backspace"] * 6)
        grund += f", /clear {'zurückgenommen' if ok else 'nicht zurückgenommen (hc keys)'}"
    _protokoll(f"{term}: {grund}")
    return False


def _leeren(binary: str, term: str, marke: str, auftrag: str) -> bool:
    vorher = _lies(_pfad(term, "geleert"))
    if not _hc(binary, "keys", term, *"/clear"):
        return _zuruecknehmen(binary, term, "hc keys /clear fehlgeschlagen")
    time.sleep(min(0.5, _zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S)))
    getippt = _getippt(_bildschirm(binary, term))
    if getippt != "/clear":
        return _zuruecknehmen(binary, term, "Eingabezeile zeigt nicht genau /clear, kein enter",
                              getippt)
    with _sperre(term):
        if _marke(term) != marke or hc_status(binary, term) not in _FERTIG:
            return _zuruecknehmen(binary, term, "vor enter abgebrochen (neue Marke oder "
                                  "nicht mehr fertig)", getippt)
        if not _hc(binary, "keys", term, "enter"):
            return _zuruecknehmen(binary, term, "hc keys enter fehlgeschlagen")
    if not _warte_geleert(term, vorher):
        _protokoll(f"{term}: kein SessionStart (source=clear) in der Frist, Auftrag nicht "
                   "gesendet")
        return False
    ok = _hc(binary, "send", term, auftrag)
    _protokoll(f"{term}: geleert, Auftrag {'gesendet' if ok else 'nicht gesendet (hc send)'}")
    return ok


def helfer(term: str, marke: str, binary: str, b64: str) -> bool:
    """Einmaliger Helfer: warten, Eingabezeile pruefen, leeren oder frisch starten."""
    daten = json.loads(base64.b64decode(b64).decode("utf-8"))
    grund = _warte_fertig(binary, term, marke)
    if grund:
        _protokoll(f"{term}: abgebrochen, {grund}")
        return False
    with _sperre(term):
        if _marke(term) != marke:
            _protokoll(f"{term}: abgebrochen, neue Marke")
            return False
        for versuch in range(3):
            schirm = _bildschirm(binary, term)
            if schirm.replace(_ABFRAGEN, b"").strip():  # nicht leer und nicht nur Abfragen
                break
            time.sleep(min(0.5, _zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S)))
        if not schirm.replace(_ABFRAGEN, b"").strip():
            # Nie stiller Stillstand: wie Unlesbares behandeln (Ersatzsitzung, höchstens eine).
            _protokoll(f"{term}: kein Bildschirm von hc attach")
            art = "text"
        else:
            art = eingabe_art(schirm)
        if art == "text" and _lies(_pfad(term, "ersatz")):
            _protokoll(f"{term}: abgebrochen, Ersatzsitzung startet keine weitere Ersatzsitzung")
            return False
        if art == "text":
            _zustand_setze(term, str(daten.get("sid") or ""), uebergeben=True)
    if art == "text":
        return _frisch(binary, term, daten)
    return _leeren(binary, term, marke, daten.get("auftrag", ""))


# --- Kleine Hooks und Einstieg -----------------------------------------------------------

def _terminal() -> "str | None":
    import herdr_env
    return herdr_env.hc_terminal()


def prompt(_payload: dict) -> None:
    term = _terminal()
    if term:
        with _sperre(term):
            _setze(term)


def start(payload: dict) -> None:
    term = _terminal()
    if term and payload.get("source") == "clear":
        _setze(term, "geleert")


def stand(text: str) -> None:
    term = _terminal()
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    if not term or not sid:
        print("STAND=no (kein Terminal der Herdr-App oder keine Sitzungs-ID)")
        return
    pfad = _pfad(term, "stand.md")
    _schreibe(pfad, _KOPF.format(sid) + "\n" + text)
    print(f"STAND={pfad}")


_HOOKS = {"post": post, "stop": stop, "prompt": prompt, "start": start}


def main() -> None:
    try:
        args = sys.argv[1:]
        if len(args) == 5 and args[0] == "helfer":
            helfer(*args[1:])
        elif args[:1] == ["stand"]:
            stand(sys.stdin.read())
        elif args[:1] and args[0] in _HOOKS:
            payload = json.loads(sys.stdin.read() or "{}")
            if isinstance(payload, dict):
                _HOOKS[args[0]](payload)
    except BaseException:  # noqa: BLE001 — fail-open
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
