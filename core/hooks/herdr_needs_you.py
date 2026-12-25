#!/usr/bin/env python3
"""Warten auf den PO erscheint in der Herdr-App unter „Needs you“ (#1176).

Ereignisse Stop, UserPromptSubmit und SessionEnd (hooks/hooks.json):
- Stop: wartet der aktive Workflow auf den PO (Endzustand `you`, #1205) oder endet
  sonst die letzte Antwort mit einer „❗ Du: …“-Zeile, startet ein losgeloester
  Nachsender. Er wartet per `hc get` (hoechstens 60 s), bis Claude selbst `done`/`idle`
  gemeldet hat, und schreibt dann `state=blocked` auf das Terminal-Geraet von `claude`
  (ein Hook hat kein eigenes Terminal; Claudes `done` kommt erst nach den Stop-Hooks).
- Jedes Ereignis setzt eine neue Marke je Terminal; ein aelterer Nachsender sendet dann
  nichts mehr. Pruefen und Schreiben geschehen unter einer Dateisperre.
- SessionEnd (Ende, `/clear`): `state=clear`, wenn etwas gemeldet war oder noch wartete.
- #1378: Wartet die Sitzung, liegt ihre ganze letzte Antwort mit Ticket und Thema in
  ~/.openspec/antworten/<Terminal>.json (0600) fuer den Leitstand; neue Eingabe, Ende und
  Anhalten ohne Warten raeumen sie weg. Die Statusmeldung bleibt der Kurztext.

Nur in der neuen Herdr-App, interaktiv und mit eingeschaltetem Framework. Fail-open:
immer Exit 0, keine Ausgabe.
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

import herdr_env  # noqa: E402
from hook_utils import framework_disabled  # noqa: E402

# Wie footer_gate.DU_LINE_RE: „❗ Du: …“ bzw. „‼️ Du: …“
DU_LINE_RE = re.compile(r"^\s*(?:❗|‼)️?\s*Du\s*:")
# Fusszeilen, die das Warten aufheben (F005): die letzte Fusszeile entscheidet
_NICHTS_RE = re.compile(r"(?:nichts|keine?|nix)\b", re.IGNORECASE)
_ENDE_RE = re.compile(r"^\s*(?:✅\ufe0f?\s*Erledigt|⏳\ufe0f?\s*Läuft noch)")
# Codezaun nur am Zeilenanfang (hoechstens 3 Leerzeichen), ``` oder ~~~, ab Laenge 3
# auch direkt hinter einem Listenzeichen (F008); Schliesser ohne Listenzeichen
_ZAUN_RE = re.compile(r"^ {0,3}(?:(?:[-*+]|\d{1,9}[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
_SCHLUSS_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*$")
_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?")
MAX_TEXT = 100
FRIST_S = 60.0
TAKT_S = 0.5
PROMPT_TIMEOUT_S = 1.5  # UserPromptSubmit: Hook-Timeout 5 s
_FERTIG = ("done", "idle")
_NUR_PO_RE = (re.compile(r"\boverride\b", re.IGNORECASE), re.compile(r"test\b.*möglich", re.IGNORECASE))
NUR_PO_LABEL = "openspec.nurpo"  # #1378 F009: Signal fuer das Cockpit, Karte bleibt beim PO
_TICKET_RE = re.compile(r"(?<![\w&])#(\d+)\b")  # wie genannte() im Cockpit
_ESC = "\x1b"


def _textzeilen(message: str):
    """Zeilen ausserhalb von Codeblöcken (Zaun, ungeschlossen bis Ende, eingerückt)."""
    zaun, spalte = None, 0
    for line in message.splitlines():
        if zaun is None:
            m = _ZAUN_RE.match(line)
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                zaun, spalte = m.group(1), m.start(1)
            elif not line.startswith(("    ", "\t")):
                yield line
            continue
        m = _SCHLUSS_RE.match(line)
        if (m and m.group(2)[0] == zaun[0] and len(m.group(2)) >= len(zaun)
                and len(m.group(1).expandtabs(4)) <= spalte + 3):
            zaun = None


def kurztext(message: str) -> "str | None":
    """Text der „❗ Du:“-Zeile, wenn sie die letzte Fusszeile ist (ohne Code und Zitat),
    lesbar gekuerzt; sonst None."""
    zeile = du_zeile(message)
    if zeile is None:
        return None
    text = _bereinigt(zeile)
    # „❗ Du: nichts, …“ ist keine Frage an den PO (#1205, wie das Cockpit seit 4.84.1)
    return None if _NICHTS_RE.match(text) else text


def nur_po(message: str) -> bool:
    """#1378 F009: Nennt die ungekuerzte „❗ Du:“-Zeile ein Wort, das nur der PO geben kann
    (override, „Test möglich“)? Die Statusmeldung ist gekuerzt, das Cockpit sieht es nicht."""
    zeile = du_zeile(message) or ""
    return any(re_.search(zeile) for re_ in _NUR_PO_RE)


def du_zeile(message: str) -> "str | None":
    """Ungekuerzter Text hinter der letzten „❗ Du:“-Fusszeile oder None."""
    if not isinstance(message, str):
        return None
    zeile = None
    for line in _textzeilen(message):
        if line.lstrip().startswith(">"):
            continue
        m = DU_LINE_RE.match(line)
        if m:
            zeile = line[m.end():]
        elif _ENDE_RE.match(line):
            zeile = None
    return zeile


def _bereinigt(zeile: str) -> str:
    text = _ANSI_RE.sub("", zeile).replace("`", "").replace("**", "")
    text = " ".join("".join(c for c in text if c.isprintable()).split())
    text = text or "Du"
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 1].rstrip() + "…"


def workflow_wartet() -> "str | None":
    """Kurzgrund, wenn der aktive Workflow auf den PO wartet (Endzustand `you`, #1205):
    Text hinter „❗ Du: “ wie `workflow.py endstate` (ohne Netz), gekuerzt wie
    `kurztext`. Sonst und bei jedem Fehler None (fail-open)."""
    try:
        import workflow
        aktiv = workflow.read_active_workflow_fast()
        if not aktiv:
            return None
        name, data = aktiv
        data = dict(data)
        data.setdefault("name", name)
        state = workflow.end_state(data, **workflow.end_state_kwargs(data))
        if not isinstance(state, dict) or state.get("kind") != "you":
            return None
        line = state.get("line")
        m = DU_LINE_RE.match(line) if isinstance(line, str) else None
        return _bereinigt(line[m.end():]) if m else None
    except (Exception, SystemExit):
        return None


def sequenz(state: str, msg: "str | None" = None) -> bytes:
    """7501-Meldung der App: blocked mit Frage-Text oder clear."""
    body = f"state={state}:app=openspec"
    if msg is not None:
        body += ":kind=question:msg=" + base64.b64encode(msg.encode("utf-8")).decode("ascii")
    return f"{_ESC}]7501;{body}{_ESC}\\".encode("utf-8")


# --- Antwortdatei fuer den Leitstand (#1378) -------------------------------------------

def ticket_thema(message: str) -> "tuple[str, str]":
    """(Ticket, Thema) ohne Netz: Ticket aus dem aktiven Workflow, sonst das erste `#N`
    der Antwort; Thema ist der zwischengespeicherte Ticket-Titel, sonst der Workflow-Name.
    Unbekanntes bleibt leer. Wirft nie."""
    ticket, name, titel = "", "", None
    try:
        import workflow
        aktiv = workflow.read_active_workflow_fast()
        if aktiv:
            name, data = aktiv[0] or "", dict(aktiv[1] or {})
            name = str(data.get("name") or name)
            ticket = workflow.workflow_issue_number(dict(data, name=name)) or ""
            titel = data.get("issue_title")
        if not ticket:
            m = _TICKET_RE.search(message if isinstance(message, str) else "")
            ticket = m.group(1) if m else ""
        if not (isinstance(titel, str) and titel.strip()) and ticket:
            titel = workflow.cached_issue_title(ticket)
    except (Exception, SystemExit):
        pass
    thema = titel.strip() if isinstance(titel, str) and titel.strip() else name
    return ticket, thema


def antwort_pfad(term: str) -> Path:
    sicher = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".openspec" / "antworten" / f"{sicher}.json"


def antwort_ablegen(term: str, message: str) -> None:
    """Ganze letzte Antwort unverkuerzt ablegen, nur fuer den eigenen Benutzer lesbar.
    Fail-open: jeder Fehler bleibt still; dann bleibt weder eine alte Antwort noch ein
    Zwischenstand liegen (F007)."""
    tmp = None
    try:
        pfad = antwort_pfad(term)
        pfad.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(pfad.parent, 0o700)
        ticket, thema = ticket_thema(message)
        inhalt = json.dumps({"terminal": term, "ticket": ticket, "thema": thema, "zeit": int(time.time()),
                             "antwort": message}, ensure_ascii=False)
        tmp = pfad.with_name(f"{pfad.name}.{os.getpid()}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, inhalt.encode("utf-8", errors="replace"))  # einzelne Surrogate
        finally:
            os.close(fd)
        os.chmod(tmp, 0o600)
        os.replace(tmp, pfad)
    except Exception:
        antwort_weg(term)
        try:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        except Exception:
            pass


def antwort_weg(term: str) -> None:
    try:
        antwort_pfad(term).unlink(missing_ok=True)
    except Exception:
        pass


def _entscheidung():
    """scripts/entscheidung.py liegt neben core/ (Repo und installiertes Plugin)."""
    skripte = str(_HOOK_DIR.parents[1] / "scripts")
    if skripte not in sys.path:
        sys.path.insert(0, skripte)
    import entscheidung
    return entscheidung


def abgebrochen(protokoll) -> bool:
    """Esc: kein Stop; im Protokoll steht nach der letzten Antwort `[Request interrupted by user`."""
    try:
        with open(protokoll, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 262144))
            zeilen = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return False
    for zeile in reversed(zeilen):
        try:
            d = json.loads(zeile)
            if d["type"] == "assistant" and d.get("message", {}).get("model") != "<synthetic>":
                return False  # "<synthetic>": Füllzeile der Harness, z. B. nach dem Abbruch
            inhalt = d["message"]["content"]
            if d["type"] == "user" and any(str(b.get("text")).startswith("[Request interrupted by user")
                                           for b in inhalt if isinstance(b, dict)):
                return True
        except (ValueError, KeyError, TypeError):
            continue
    return False


def ist_leitstand(binary: str, term: str) -> bool:
    """#1401: Terminal-Label `openspec.rolle=leitstand` laut `hc get <t> --json`; Fehler: nein."""
    try:
        out = subprocess.run([binary, "get", term, "--json"], capture_output=True, text=True,
                             timeout=PROMPT_TIMEOUT_S, stdin=subprocess.DEVNULL).stdout
        labels = json.loads(out).get("labels")
        return isinstance(labels, dict) and labels.get("openspec.rolle") == "leitstand"
    except Exception:
        return False


def thema_zug(event: str, payload: dict, term: str, binary: str = "") -> None:
    """#1379: Marke `[Thema <schluessel>]` ergibt einen Eintrag „PO“; Stop haengt die ganze
    Antwort an die Themen des Zugs (Marke, `ablegen` oder `zuordnen` an diesem Terminal). #1502: Marke
    mit Wahl oder „Keine davon“ setzt den Vorschlag; Eingabe an einer Wartestelle ergibt „PO“. Fail-open."""
    try:
        e = _entscheidung()
        zug, eingabe = e.zug_lesen(term), e.spur(term, "eingabe")
        if event == "UserPromptSubmit":
            prompt = payload.get("prompt") if isinstance(payload.get("prompt"), str) else ""
            prompt = e.HUELLE.sub("", prompt)
            fremd, m = e.FREMD.match(prompt), e.MARKE.match(prompt)
            # Zug läuft noch (nicht gestoppt, nicht abgebrochen): Themen und gemerkte Eingabe bleiben
            laeuft = not zug.get("ende") and not abgebrochen(payload.get("transcript_path"))
            if not laeuft:
                e.spur(term).unlink(missing_ok=True)
                eingabe.unlink(missing_ok=True)
            if m:
                if e.eintragen(m.group(1), "PO", prompt[m.end():]) is not None:
                    e.merken(term, m.group(1))
                    e.marke_auswerten(m.group(1), prompt[m.end():], term)  # #1502: Wahl, „Keine davon“
            elif not fremd and prompt.strip():  # #1502 AC-2: Antwort in der wartenden Sitzung
                e.wartestelle_eintragen(term, prompt)
            if not m and not fremd and prompt and next(e.offene_themen(), None) and ist_leitstand(binary, term):
                z = e.zug_lesen(term)
                if z.pop("po", None):  # schon zugeordnet: nur die neue Nachricht merken
                    e.privat_schreiben(e.spur(term), json.dumps(z))
                elif eingabe.is_file():
                    prompt = f"{eingabe.read_text(encoding='utf-8')}\n\n{prompt}"
                e.privat_schreiben(eingabe, prompt)  # für `entscheidung.py zuordnen`
        elif event == "Stop" and (zug or eingabe.is_file()):
            nochmal = bool(payload.get("stop_hook_active"))  # blockierter Stop: Nachtrag anhängen
            antwort, themen = payload.get("last_assistant_message"), zug.get("themen", {})
            if isinstance(antwort, str) and (nochmal or not zug.get("ende")):
                for key, nr in themen.items():
                    themen[key] = e.eintragen(key, "Leitstand", antwort, bilder=True,
                                              an=nr if nochmal else None)
            e.privat_schreiben(e.spur(term), json.dumps({**zug, "ende": True, "themen": themen}))
        elif event == "SessionEnd":
            e.spur(term).unlink(missing_ok=True)
            eingabe.unlink(missing_ok=True)
    except Exception:
        pass


# --- Terminal-Geraet ----------------------------------------------------------

def _druckmodus(argv: list) -> bool:
    """True bei `-p`/`--print` als echtem argv-Element vor `--` (F003)."""
    for arg in argv[1:]:
        if arg == "--":
            return False
        if arg in ("-p", "--print") or arg.startswith("--print="):
            return True
    return False


def geraet_von(start: int, table: dict, argv_of) -> "str | None":
    """Geraet des naechsten Vorfahren `claude` (herdr_resume.find_claude); None ohne
    Terminal, bei `-p`/`--print` oder unlesbarem argv."""
    import herdr_resume
    gefunden = herdr_resume.find_claude(table, start)
    if not gefunden:
        return None
    pid, tty = gefunden
    try:
        argv = list(argv_of(pid))
    except Exception:
        return None
    if not argv or _druckmodus(argv):
        return None
    return f"/dev/{tty}"


def geraet() -> "str | None":
    import herdr_resume
    return geraet_von(os.getppid(), herdr_resume.process_table(), herdr_resume.process_argv)


def _schreibe(dev: str, data: bytes) -> None:
    fd = os.open(dev, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOCTTY", 0)
                 | getattr(os, "O_NONBLOCK", 0))
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


# --- Marke je Terminal ----------------------------------------------------------

def _marke_pfad(term: str, endung: str) -> Path:
    sicher = re.sub(r"[^A-Za-z0-9._-]", "_", term)
    return Path.home() / ".claude" / "openspec-needs-you" / f"{sicher}.{endung}"


@contextmanager
def _sperre(term: str):
    pfad = _marke_pfad(term, "lock")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with open(pfad, "a") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:
            pass
        yield


def _lies(term: str) -> dict:
    try:
        data = json.loads(_marke_pfad(term, "json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _setze(term: str, offen: bool, nurpo: bool = False) -> str:
    """Neue Marke schreiben (macht aeltere Nachsender ungueltig); liefert sie."""
    marke = uuid.uuid4().hex
    pfad = _marke_pfad(term, "json")
    tmp = pfad.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"marke": marke, "offen": offen, "nurpo": nurpo}), encoding="utf-8")
    os.replace(tmp, pfad)
    return marke


# --- Hook und Nachsender ---------------------------------------------------------

def _ziel() -> "tuple[str, str, str] | None":
    """(hc-Pfad, Terminal-ID, Geraet), wenn gemeldet wird; sonst None."""
    import herdr_bridge
    target = herdr_bridge._app_target()
    if target is None or framework_disabled():
        return None
    dev = geraet()
    return (target[0], target[1], dev) if dev else None


def _starte_nachsender(argv: list) -> None:
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "nachsenden", *argv],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def _label(binary: str, term: str, wert: str) -> None:
    """Signal `openspec.nurpo` am eigenen Terminal setzen ("1") oder leeren (""); fail-open."""
    try:
        subprocess.run([binary, "label", term, f"{NUR_PO_LABEL}={wert}"], capture_output=True,
                       timeout=PROMPT_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except Exception:
        pass


def _turn_claude(binary: str, term: str) -> None:
    """#1623: Neuer Zug beginnt -> `openspec.turn=claude`; ein `wartet` aus dem frueheren Zug
    liesse die Auslastungspruefung eine arbeitende Sitzung als frei zaehlen. Fail-open."""
    try:
        subprocess.run([binary, "label", term, "openspec.turn=claude"], capture_output=True,
                       timeout=PROMPT_TIMEOUT_S, stdin=subprocess.DEVNULL)
    except Exception:
        pass


def _offen_nach_prompt(binary: str, term: str, dev: str, offen: bool) -> bool:
    """F001: Prompt ohne Modell-Zug (z. B. Freigabe-Uebergabe) laesst `blocked` stehen;
    dann unter der Sperre (vom Aufrufer gehalten) raeumen. Sonst `offen` behalten."""
    if offen and hc_status(binary, term, timeout=PROMPT_TIMEOUT_S) == "blocked":
        _schreibe(dev, sequenz("clear"))
        return False
    return offen


def repo_ordner(cwd) -> str:
    """Echter Ordnername des Haupt-Repos (Teil vor /.claude/worktrees/), nicht normalisiert:
    `sitzung-starten.sh --ort` kennt nur diesen Namen (#1381 F001)."""
    cwd = (cwd if isinstance(cwd, str) else "").rstrip("/")
    wt = cwd.find("/.claude/worktrees/")
    return os.path.basename(cwd[:wt] if wt > 0 else cwd)


def selbststart(term: str, binary: str, msg, cwd) -> None:
    """#1381: wartende Sitzung, die selbst kein Leitstand ist: `leitstand_start.py
    sicherstellen` losgeloest aufrufen. Aus mit OPENSPEC_LEITSTAND_SELBSTSTART=0; wirft nie."""
    try:
        if not msg or os.environ.get("OPENSPEC_LEITSTAND_SELBSTSTART") == "0":
            return None
        if ist_leitstand(binary, term):
            return None
        projekt = repo_ordner(cwd)
        if not projekt:
            return None
        import socket
        subprocess.Popen([sys.executable, str(_HOOK_DIR / "leitstand_start.py"), "sicherstellen",
                          "--projekt", projekt, "--entprellen", "--auftrag-zusatz",
                          f"Wartende Sitzung: {socket.gethostname()}/{term}"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
    except Exception:
        pass
    return None


def handle(payload: dict) -> None:
    event = payload.get("hook_event_name") if isinstance(payload, dict) else None
    if event not in ("Stop", "UserPromptSubmit", "SessionEnd"):
        return
    ziel = _ziel()
    if ziel is None:
        return
    binary, term, dev = ziel
    thema_zug(event, payload, term, binary)
    if event == "UserPromptSubmit":
        _turn_claude(binary, term)
    msg = None
    if event == "Stop":  # #1378: eigene „❗ Du:“-Zeile zuerst, Standardsatz des Workflows als Rueckfall
        antwort = payload.get("last_assistant_message") or ""
        msg = kurztext(antwort) or workflow_wartet()
        selbststart(term, binary, msg, payload.get("cwd") or os.getcwd())
    if msg is not None:
        antwort_ablegen(term, antwort if isinstance(antwort, str) else "")
    else:
        antwort_weg(term)
    po = msg is not None and nur_po(antwort)  # F009: ungekuerzte Zeile entscheidet
    with _sperre(term):
        alt = _lies(term)
        offen = bool(alt.get("offen"))
        if event == "UserPromptSubmit":
            neu = _offen_nach_prompt(binary, term, dev, offen)
        else:
            neu = msg is not None
        marke = _setze(term, neu, po)
        if event == "SessionEnd" and offen:
            _schreibe(dev, sequenz("clear"))
    if po != bool(alt.get("nurpo")):
        _label(binary, term, "1" if po else "")
    if msg is not None:
        b64 = base64.b64encode(msg.encode("utf-8")).decode("ascii")
        _starte_nachsender([dev, term, marke, b64, binary])


def hc_status(binary: str, term: str, timeout: float = 3.0) -> "str | None":
    """Status des eigenen Terminals laut `hc get <t> --json` (status.state)."""
    try:
        out = subprocess.run([binary, "get", term, "--json"], capture_output=True,
                             text=True, timeout=timeout).stdout
        return (json.loads(out).get("status") or {}).get("state")
    except Exception:
        return None


def nachsenden(dev: str, term: str, marke: str, b64: str, binary: str,
               frist: float = FRIST_S, takt: float = TAKT_S) -> bool:
    """Nach Claudes done/idle `blocked` senden; nichts bei neuerer Marke oder Zeitablauf."""
    msg = base64.b64decode(b64).decode("utf-8")
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        if _lies(term).get("marke") != marke:
            return False
        if hc_status(binary, term) in _FERTIG:
            with _sperre(term):
                if _lies(term).get("marke") != marke:
                    return False
                _schreibe(dev, sequenz("blocked", msg))
                return True
        time.sleep(takt)
    return False


def main() -> None:
    try:
        if len(sys.argv) == 7 and sys.argv[1] == "nachsenden":
            nachsenden(*sys.argv[2:])
        else:
            handle(json.loads(sys.stdin.read() or "{}"))
    except BaseException:  # noqa: BLE001 — fail-open
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
