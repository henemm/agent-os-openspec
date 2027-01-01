#!/usr/bin/env python3
"""Sitzungen leeren ihren Kontext selbst (#1178), nur in der neuen Herdr-App.

Unterbefehle (Hook-Eingabe als JSON auf stdin, Exit immer 0, fail-open):
- `post`   PostToolUse (alle Werkzeuge ausser Bash, das misst `post_bash.py`): Kontext
           messen, ab der Schwelle einmal je Stufe Hinweis (`track_context`), unter einer
           Dateisperre je Sitzung; Aufrufe von Teilagenten (`agent_id`) zaehlen nicht.
- `stop`   Stop: ueber der Schwelle ohne gesicherten Stand einmal je Ueberschreitung
           `decision: block` mit der Aufforderung `herdr_kontext.py stand`; mit Stand
           startet der losgeloeste Helfer. Nichts, wenn die Sitzung auf den PO wartet, die
           Stop-Sperre gilt, sie uebergeben hat oder das Selbstschliessen (#1214) greift.
           Laufen Hintergrundaufgaben, startet statt des Helfers ein Warter (#1723).
- `prompt` UserPromptSubmit: neue Marke je Terminal (laufende Helfer brechen ab).
- `start`  SessionStart: bei `source=clear` Marke „geleert“ je Terminal.
- `stand`  Text auf stdin -> `~/.claude/openspec-kontext/<Terminal>.stand.md`, gueltig nur
           fuer die Sitzungs-ID aus `CLAUDE_CODE_SESSION_ID`.
- `helfer <terminal> <marke> <hc> <daten-base64>` wartet auf done/idle, liest die
           Eingabezeile (`hc attach --observe` im eigenen Pseudo-Terminal), tippt `/clear`,
           wartet auf `SessionStart` (source=clear) und sendet dann den Auftrag. Steht
           angefangener Text da, uebernimmt eine frische Sitzung, die alte bleibt offen.
           Haelt waehrenddessen `<Terminal>.tippen.lock`, damit `plugin_refresh.py` nicht
           zugleich tippt (#1723).
- `warter <terminal> <token> <hc> <daten-base64>` (#1723): ein Hintergrundbefehl, der nie
           endet, hielte das Leeren fuer immer auf. Wartet `OPENSPEC_KONTEXT_HINTERGRUND_FRIST`
           Sekunden (0 = aus) und wird dann zum Helfer; das naechste Zugende oder eine
           Eingabe entwertet ihn.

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

from herdr_needs_you import _ANSI_RE, _textzeilen, geraet, kurztext  # noqa: E402
from hook_utils import (auftrag_autark_open, context_bucket, context_budget_settings,  # noqa: E402
                        context_baseline_from_transcript, context_cut_note, context_stop_applies, context_tokens_from_transcript,
                        context_usage_dir, effective_context_threshold, find_project_root,
                        read_context_usage, record_context_usage, _de_thousands)

FRIST_S = 600.0
RUHE_S = 600.0  # so lange muss angefangener Text unveraendert stehen (Ersatzsitzung)
# #1723: so lange darf ein Hintergrundbefehl das Leeren aufhalten (gemessen: in 75 % der
# Faelle ist er nach 28 bis 34 Minuten fertig)
HINTERGRUND_FRIST_S = 1800.0
START_FRIST_S = 20.0
TAKT_S = 1.0
NACHLAUF_S = 15.0  # #1613: so lange nach fehlgeschlagenem `hc keys /clear` die Zeile lesen
LESE_S = 1.5
# Was `hc attach --observe` allein liefert, wenn es ablehnt; ein echter Bildschirm beginnt
# ebenfalls damit (Betriebsbefund 19.12.2026).
_ABFRAGEN = b"\x1b]10;?\x1b\\\x1b]11;?\x1b\\\x1b]12;?\x1b\\\x1b[16t\x1b[c"
_FERTIG = ("done", "idle")
_NUR_HINTERGRUND_RE = re.compile(r"\d+ .*\bstill running")
_SID_RE = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_KOPF = "<!-- openspec-kontext sitzung={} marke={} -->"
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
    """Pfad des Stands, wenn ihn die Sitzung `sid` seit der letzten Eingabe geschrieben hat
    und noch kein Versuch damit lief (beides setzt eine neue Marke)."""
    pfad = _pfad(term, "stand.md")
    kopf = (_lies(pfad) or "").split("\n", 1)[0]
    return pfad if sid and kopf == _KOPF.format(sid, _marke(term) or "-") else None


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
    # #1710: `framework: enabled: false` schaltet nur den Ablauf ab, nicht das Kontext-Leeren
    if target is None:
        return None
    if not (os.environ.get("OPENSPEC_KONTEXT_GERAET") or geraet()):
        return None
    return target


def _wartet(message: str) -> bool:
    """Wartet die Sitzung auf den PO? (❗-Du-Zeile, Frage am Ende)"""
    if kurztext(message) is not None:
        return True
    zeilen = [z.strip() for z in _textzeilen(message) if z.strip()]
    return bool(zeilen) and zeilen[-1].endswith("?")


def _schliesst_selbst(message: str) -> bool:
    try:
        import herdr_selbst_schliessen as hs
        if not hs.erledigt(message):
            return False
        nummern = hs.sitzungs_issues()
        return bool(nummern) and hs.issues_geschlossen(nummern)
    except Exception:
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
        start = None
        if read_context_usage(sid, root, fallback_newest=False) is None:
            start = context_baseline_from_transcript(transcript)
        usage = record_context_usage(sid, tokens, root, baseline_start=start) or {}
        last = usage.get("announced_bucket", 0)
        last = last if type(last) is int else 0
        schwelle = effective_context_threshold(settings, usage.get("baseline_tokens"))
        grund = kontext_grund(settings, tokens, usage.get("baseline_tokens"))
        stufe = context_bucket(tokens, schwelle)
        neu = ansagen and stufe > last
        if neu:
            record_context_usage(sid, tokens, root, announced_bucket=stufe)
    return tokens, schwelle, stufe, neu, grund


def kontext_grund(settings: dict, tokens, baseline) -> str:
    """Die EINE Entscheidung (#1745), ob der Kontext geschnitten werden soll: "schwelle"
    (>= wirksame Schwelle), "wachstum" (Wachstumsregel #739) oder "". `workflow.py context`
    (`CONTEXT_HANDOFF`) und der Stop-Hook fragen beide hier, damit `HANDOFF=on` immer zu einer
    Fortsetzung fuehrt. Wirft nie."""
    try:
        if not settings.get("enabled") or type(tokens) is not int:
            return ""
        if tokens >= effective_context_threshold(settings, baseline):
            return "schwelle"
        if type(baseline) is int:
            import workflow
            if workflow._handoff_growth_reached(tokens - baseline):
                return "wachstum"
    except Exception:
        pass
    return ""


def _kopf(tokens: int, schwelle: int) -> str:
    return (f"KONTEXT-SCHWELLE: Dieser Kontext hat ~{_de_thousands(tokens)} Token "
            f"(Schwelle {_de_thousands(schwelle)}). ")


def _stand_befehl() -> str:
    return f"python3 {Path(__file__).resolve()} stand"


def _hinweis(tokens: int, schwelle: int, root) -> str:
    if ziel() is not None:
        return _kopf(tokens, schwelle) + (
            "Diese Sitzung leert ihren Kontext selbst (Herdr-App): beende nur den "
            "angefangenen Schritt und beginne nichts Neues, "
            f"sichere dann den Stand mit `{_stand_befehl()}` (Text über stdin: Auftrag, "
            "Erledigtes, Entscheidungen, Offenes, nächster Schritt) und beende den Zug; das "
            "Leeren per `/clear` und die Fortsetzung kommen von selbst. "
            "Schreibe keine Wartepunkte oder offenen Fragen an den PO in den Stand.")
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
    note = track_context(payload, find_project_root())
    if note:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": note}}, ensure_ascii=False))


# --- Stop ---------------------------------------------------------------------

_OFFEN_HINWEIS = ("Eine Entscheidung des PO ist offen: nicht selbst entscheiden. Wiederhole die "
                  "Frage als letzte Zeile „❗ Du: …“ und warte auf die Antwort des PO.")


def _auftrag(stand: "Path | None", wf: "str | None", offen: bool = False,
             hintergrund: str = "", live: str = "") -> str:
    teile = []
    if stand is not None:
        teile.append(f"Der Kontext dieser Sitzung wurde geleert (#1178). Lies zuerst den "
                     f"gesicherten Stand in `{stand}` (Auftrag, Erledigtes, Entscheidungen, "
                     "Offenes, nächster Schritt) und arbeite dort weiter.")
        teile.append("Wartepunkte und offene Fragen an den PO anderer Sitzungen in der "
                     "Stand-Datei sind veraltet und werden nicht übernommen (#1466); es gilt "
                     "nur der Live-Zustand laut hc.")
    if hintergrund:
        teile.append("Beim Leeren liefen Hintergrundbefehle:\n" + hintergrund + "\nPrüfe, ob "
                     "sie noch laufen, und starte nur die fehlenden neu (nie doppelt).")
    if offen:
        teile.append(_OFFEN_HINWEIS)
    if live:
        teile.append(live)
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


def _kodiert(daten: dict) -> str:
    return base64.b64encode(json.dumps(daten).encode("utf-8")).decode("ascii")


def _losgeloest(befehl: str, *argv) -> None:
    """Unterbefehl `helfer`/`warter` losgeloest starten, mit SYNC=1 im Prozess."""
    if os.environ.get("OPENSPEC_KONTEXT_SYNC") == "1":
        {"helfer": helfer, "warter": warter}[befehl](*argv)
        return
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), befehl, *argv],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def starte(binary: str, term: str, sid: str, auftrag: str, offen: bool = False) -> None:
    """Neue Marke setzen und den Helfer starten."""
    daten = {"auftrag": auftrag, "flags": _startschalter(), "cwd": os.getcwd(), "sid": sid,
             "offen": offen}
    with _sperre(term):
        marke = _setze(term)
        _zustand_setze(term, sid, helfer=marke)
    _losgeloest("helfer", term, marke, binary, _kodiert(daten))


def _hintergrund_frist() -> float:
    return _zahl("OPENSPEC_KONTEXT_HINTERGRUND_FRIST", HINTERGRUND_FRIST_S)


def _warter_entwerten(term: str, sid: str) -> bool:
    """Neues Zugende: ein frueherer Warter gilt nicht mehr. True, wenn es einen gab."""
    with _sperre(term):
        if not _zustand(term, sid).get("warter"):
            return False
        _zustand_setze(term, sid, warter=None)
    return True


def _warter_starten(binary: str, term: str, sid: str, halten: list, hintergrund: str) -> None:
    """#1723: Warter bis zur Frist. Sie zaehlt ab dem ersten Zugende mit dem juengsten der
    aufhaltenden Eintraege, damit Zwischenmeldungen eines Dauerbefehls sie nicht verlaengern."""
    jetzt, token = time.time(), uuid.uuid4().hex
    with _sperre(term):
        alt = _zustand(term, sid).get("hintergrund_seit")
        alt = alt if isinstance(alt, dict) else {}
        seit = {k: alt.get(k, jetzt) for k in map(_kurz, halten)}
        _zustand_setze(term, sid, warter=token, hintergrund_seit=seit)
    daten = {"flags": _startschalter(), "cwd": os.getcwd(), "sid": sid, "offen": False,
             "hintergrund": hintergrund, "ende": max(seit.values()) + _hintergrund_frist()}
    _losgeloest("warter", term, token, binary, _kodiert(daten))


def _stand_anfordern(term: str, sid: str, stufe: int, tokens: int, schwelle: int,
                     offen: "str | None") -> None:
    """Einmal je Stufe und Marke (nach einer Eingabe oder einem Versuch neu)."""
    with _sperre(term):
        zustand, marke = _zustand(term, sid), _marke(term) or "-"
        if int(zustand.get("gefragt") or 0) >= stufe and zustand.get("gefragt_marke") == marke:
            return
        frage = {"text": offen, "marke": marke} if offen else zustand.get("frage")
        _zustand_setze(term, sid, gefragt=stufe, gefragt_marke=marke, frage=frage)
    print(json.dumps({"decision": "block", "reason": _kopf(tokens, schwelle) + (
        f"Sichere jetzt den Stand mit `{_stand_befehl()}` (Text über stdin: Auftrag, "
        "Erledigtes, Entscheidungen, Offenes, nächster Schritt) und beende dann den Zug; "
        "die Sitzung leert ihren Kontext danach selbst und arbeitet weiter. "
        "Schreibe keine Wartepunkte oder offenen Fragen an den PO in den Stand.")
        + (" " + _OFFEN_HINWEIS if offen else "")}, ensure_ascii=False))


def _info(binary: str, term: str) -> dict:
    """`hc get <t> --json` als dict ({} bei jedem Fehler)."""
    try:
        out = subprocess.run([binary, "get", term, "--json"], capture_output=True, text=True,
                             timeout=3, stdin=subprocess.DEVNULL).stdout
        data = json.loads(out)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


_LIVE_KOPF = "Wartepunkte laut hc (jetzt)"


def _haupt_repo(cwd) -> str:
    return str(cwd or "").split("/.claude/worktrees/")[0].rstrip("/")


def _live_wartepunkte(binary: str, term: str, cwd: str) -> str:
    """Wartende (`blocked`) andere Terminals desselben Projekts laut `hc ls --json` (#1466).
    Fail-open: jeder Fehler ergibt „nicht ermittelbar“."""
    try:
        res = subprocess.run([binary, "ls", "--json"], capture_output=True, text=True,
                             timeout=3, stdin=subprocess.DEVNULL)
        if res.returncode != 0:
            raise ValueError("exit")
        data = json.loads(res.stdout)
        terms = data.get("terminals") if isinstance(data, dict) else data
        if not isinstance(terms, list):
            raise ValueError("form")
        repo, zeilen = _haupt_repo(cwd), []
        for t in terms:
            if not isinstance(t, dict):
                continue
            status = t.get("status")
            status = status.get("state") if isinstance(status, dict) else status
            adr = t.get("address")
            if status != "blocked" or not adr or adr == term or _haupt_repo(t.get("cwd")) != repo:
                continue
            labels = _info(binary, adr).get("labels")
            fragen = [f"{k}={v}" for k, v in (labels.items() if isinstance(labels, dict) else ())
                      if str(k).startswith("openspec.frage.")]
            zeilen.append(f"- {adr}: {t.get('where') or ''}"
                          + (f" ({'; '.join(fragen)})" if fragen else ""))
    except Exception:
        return f"{_LIVE_KOPF}: nicht ermittelbar"
    if not zeilen:
        return f"{_LIVE_KOPF}: keine Wartepunkte laut hc"
    return f"{_LIVE_KOPF}:\n" + "\n".join(zeilen)


def _leitstand(info: dict) -> bool:
    labels = info.get("labels")
    return isinstance(labels, dict) and labels.get("openspec.rolle") == "leitstand"


def _ruhend(info: dict) -> bool:
    """done/idle; beim Leitstand auch `blocked` der App (❗ Du), nie ein Dialog von Claude.
    Zug zu Ende, nur Hintergrund laeuft (#1723): `hc` meldet dann `working` mit
    „1 shell still running“. Ob der Hintergrund aufhaelt, hat `stop` schon entschieden."""
    status = info.get("status") if isinstance(info.get("status"), dict) else {}
    state, app = status.get("state"), status.get("app")
    if state == "working" and app == "claude-code":
        return bool(_NUR_HINTERGRUND_RE.fullmatch(str(status.get("msg") or "").strip()))
    return state in _FERTIG or (state == "blocked" and app == "openspec" and _leitstand(info))


def _frage_anhaengen(stand: Path, text: str, info: dict) -> None:
    """Letzte Antwort an den PO woertlich und die Labels `openspec.frage.*` an den Stand."""
    labels = info.get("labels") if isinstance(info.get("labels"), dict) else {}
    fragen = [f"- {k}={v}" for k, v in sorted(labels.items()) if k.startswith("openspec.frage.")]
    with open(stand, "a", encoding="utf-8") as fh:
        fh.write("\n\n## Offene Entscheidung des PO (#1178)\n\nLetzte Antwort an den PO "
                 f"(wörtlich):\n\n{text}\n\nLabels am Terminal:\n"
                 + ("\n".join(fragen) or "- keine") + "\n")


def _nicht(term: str, sid: str, grund: str) -> None:
    """Protokollzeile, warum nicht geleert wird: einmal je Grund und Marke (kein Dauerrauschen)."""
    with _sperre(term):
        zustand, schluessel = _zustand(term, sid), f"{grund}|{_marke(term) or '-'}"
        if zustand.get("nicht") == schluessel:
            return
        _zustand_setze(term, sid, nicht=schluessel)
    _protokoll(f"{term}: nicht geleert, {grund}")


def _kurz(t) -> str:
    """`Art/Status/Kennung` eines Eintrags aus `background_tasks`; fehlende Werte als `-`."""
    t = t if isinstance(t, dict) else {}
    return "/".join(str(t.get(k) or "-") for k in ("type", "status", "id"))


def _hintergrund_text(tasks) -> str:
    """Zeilen fuer den Fortsetzungsauftrag, nie mit Kennung: der Auftrag steht danach im Protokoll
    des neuen Gespraechs und liesse ein Phantom sonst wieder aufhalten (#1178)."""
    zeilen = []
    for t in tasks if isinstance(tasks, list) else []:
        if isinstance(t, dict):
            was = t.get('command') or t.get('description') or t.get('type') or "Aufgabe"
            zeilen.append(f"- {was} ({t.get('type') or '-'}/{t.get('status') or '-'})")
    return "\n".join(zeilen[:20])


_START_ARTEN = ("shell", "subagent")  # Kennung zaehlt nur mit Startbeleg


def _protokoll_dateien(transcript) -> list:
    """Hauptprotokoll plus Teilagenten-Protokolle `<ohne .jsonl>/subagents/**/agent-*.jsonl`
    (startet ein Teilagent einen Hintergrundbefehl, steht er nur dort)."""
    haupt = Path(transcript)
    return [haupt] + sorted((haupt.with_suffix("") / "subagents").rglob("agent-*.jsonl"))


def _startbelege(zeilen) -> set:
    """Kennungen, deren Start das Protokoll strukturiert belegt: `toolUseResult` einer
    Tool-Ergebnis-Zeile mit `backgroundTaskId` (Bash im Hintergrund), `agentId` eines
    asynchronen Agent-Starts oder `resumedAgentId`/`revivedAgentId` (SendMessage setzt fort).
    Zitate in Text-, Nutzer-, Queue-Zeilen oder Befehlsausgaben zaehlen nicht; kaputte Zeilen
    werden uebersprungen."""
    belege = set()
    for zeile in zeilen:
        if '"toolUseResult"' not in zeile:
            continue
        try:
            d = json.loads(zeile)
        except ValueError:
            continue
        r = d.get("toolUseResult") if isinstance(d, dict) and d.get("type") == "user" else None
        if not isinstance(r, dict):
            continue
        kandidaten = [r.get("backgroundTaskId"), r.get("resumedAgentId"), r.get("revivedAgentId")]
        if r.get("isAsync") is True or r.get("status") == "async_launched":
            kandidaten.append(r.get("agentId"))
        belege.update(k for k in kandidaten if isinstance(k, str) and k)
    return belege


def _aufhaltend(tasks, transcript) -> list:
    """Eintraege, die das Leeren einer Bausitzung aufhalten (#1178): laufend (Status `running`
    oder keiner) und im aktuellen Gespraech gestartet (Haupt- und Teilagenten-Protokolle; Art
    shell/subagent nur mit Startbeleg, andere Arten bei jeder Erwaehnung). Fertige und solche
    aus dem Gespraech vor `/clear` halten nicht auf; ohne lesbare Protokolle oder ohne Kennung
    vorsichtshalber doch."""
    tasks = tasks if isinstance(tasks, list) else [tasks]
    laufend = [t for t in tasks if not isinstance(t, dict)
               or t.get("status") in (None, "", "running")]
    if not laufend:
        return []
    try:
        texte = [p.read_text(encoding="utf-8", errors="replace")
                 for p in _protokoll_dateien(transcript)]
    except Exception:
        return laufend
    belege = _startbelege(z for text in texte for z in text.splitlines())
    alles = "\n".join(texte)
    return [t for t in laufend if not isinstance(t, dict) or not t.get("id")
            or str(t["id"]) in (belege if t.get("type") in _START_ARTEN else alles)]


def _haelt_hintergrund(term: str, sid: str, info: dict, tasks, payload: dict) -> list:
    """Bausitzung: laufende Tests nicht verlieren, hoechstens bis zur Frist des Warters (#1723);
    Leitstand leert trotzdem (Auftrag listet sie)."""
    halten = [] if _leitstand(info) else _aufhaltend(tasks, payload.get("transcript_path"))
    if halten:
        _nicht(term, sid, "Hintergrundbefehle laufen ("
               + ", ".join(_kurz(t) for t in halten[:5]) + ")")
    return halten


def _uebergeben_aktiv(binary: str, term: str, sid: str, neu) -> bool:
    """`uebergeben` (Terminal-ID der Ersatzsitzung) gilt nur, solange sie lebt."""
    if not isinstance(neu, str):
        return False
    import herdr_app
    data = herdr_app.info(binary, neu)
    if data is None or data.get("state") == "live":
        return True
    with _sperre(term):
        _zustand_setze(term, sid, uebergeben=None, helfer=None)
    return False


def stop(payload: dict) -> None:
    z = ziel()
    if z is None:
        return
    binary, term = z
    sid = str(payload.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")
    gewartet = _warter_entwerten(term, sid)
    root = find_project_root()
    m = _messung(payload, root)
    if m is None:
        _protokoll(f"{term}: Stop, keine Messung, nichts zu tun")
        return
    if m[2] == 0:
        # #1745: dieselbe Entscheidung wie `workflow.py context`; die Wachstumsregel (20.000
        # Token) leert im Stop-Hook nicht von selbst, die Sitzung setzt dann per
        # `handoff --same --start` fort (sichert den Stand selbst).
        zusatz = (", Wachstumsregel erreicht (Fortsetzung nur per handoff --same --start)"
                  if m[4] == "wachstum" else "")
        _protokoll(f"{term}: Stop, unter Schwelle ({m[0]} < {m[1]}){zusatz}, nichts zu tun")
        return
    message = payload.get("last_assistant_message") or ""
    from hook_utils import is_stop_locked
    if is_stop_locked(root):
        _nicht(term, sid, "Stop-Sperre")
        return
    offen, info = None, {}
    hintergrund = payload.get("background_tasks") or None
    if hintergrund or _wartet(message):
        info = _info(binary, term)
    halten = _haelt_hintergrund(term, sid, info, hintergrund, payload) if hintergrund else []
    if halten and not _hintergrund_frist():
        return
    if _wartet(message):
        if not _leitstand(info):
            _nicht(term, sid, "Sitzung wartet auf den PO")
            return
        offen = message
    with _sperre(term):
        zustand, marke = _zustand(term, sid), _marke(term)
    neu = zustand.get("uebergeben")
    if _uebergeben_aktiv(binary, term, sid, neu):
        _nicht(term, sid, "Ersatzsitzung lebt")
        return
    if not isinstance(neu, str) and zustand.get("helfer") and zustand["helfer"] == marke:
        _nicht(term, sid, "Helfer läuft noch")  # auch der aus `leeren_starten` desselben Zugs
        return
    if _schliesst_selbst(message):
        _nicht(term, sid, "Sitzung schließt sich selbst")
        return
    if gewartet:
        with _sperre(term):  # seither lief ein Zug: der Stand von vorher kennt ihn nicht
            _setze(term)
    stand = _stand(term, sid)
    if stand is None:
        _protokoll(f"{term}: Stop, Grund {m[4] or 'schwelle'} ({m[0]} Token), Stand fehlt, angefordert")
        _stand_anfordern(term, sid, m[2], m[0], m[1], offen)
        return
    if halten:
        _protokoll(f"{term}: Stop, Stand da, Warter startet (Frist {_hintergrund_frist():.0f} s, #1723)")
        _warter_starten(binary, term, sid, halten, _hintergrund_text(hintergrund))
        return
    _protokoll(f"{term}: Stop, Grund {m[4] or 'schwelle'} ({m[0]} Token), Stand da, Fortsetzung startet")
    frage = zustand.get("frage") if isinstance(zustand.get("frage"), dict) else {}
    if offen is None and frage.get("text") and frage.get("marke") == (marke or "-"):
        offen, info = frage["text"], _info(binary, term)
    if offen:
        _frage_anhaengen(stand, offen, info)
    starte(binary, term, sid, _auftrag(stand, None, bool(offen),
                                       _hintergrund_text(hintergrund),
                                       _live_wartepunkte(binary, term, os.getcwd())), bool(offen))


def _selbst_sichern(term: str, sid: str) -> "Path | None":
    """#1745: `handoff --same --start` ohne gesicherten Stand sichert ihn selbst (Ordner,
    Zweig, offene Aenderungen), damit die Fortsetzung nicht liegen bleibt."""
    if not sid or not term:
        return None
    def git(*a):
        try:
            r = subprocess.run(["git", *a], capture_output=True, text=True, timeout=10)
            return r.stdout.strip()
        except Exception:
            return ""
    text = ("Automatisch gesichert (kein eigener Stand geschrieben, #1745).\n"
            f"Ordner: {os.getcwd()}\nZweig: {git('branch', '--show-current') or '?'}\n"
            f"Offene Änderungen:\n{git('status', '--short')[:2000] or 'keine'}\n"
            "Nächster Schritt: Auftrag aus dem Issue des Zweigs lesen (`gh issue view`), "
            "`git log -5` und den Stand der Arbeitskopie prüfen, dort weiterarbeiten.")
    pfad = _pfad(term, "stand.md")
    _schreibe(pfad, _KOPF.format(sid, _marke(term) or "-") + "\n" + text)
    _protokoll(f"{term}: Stand selbst gesichert (handoff --same --start)")
    return _stand(term, sid)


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
        stand = _selbst_sichern(term, sid)  # #1745: statt Abbruch selbst sichern
        if stand is None:
            return "no", f"kein gesicherter Stand (`{_stand_befehl()}`)"
    starte(binary, term, sid, _auftrag(stand, wf, live=_live_wartepunkte(binary, term,
                                                                         os.getcwd())))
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
    roh = _ANSI_RE.sub("", zeile).rstrip()
    s = roh.strip()
    einzug = len(roh) - len(roh.lstrip())
    if (einzug <= 1 and roh[:einzug] == " " * einzug and len(s) >= 20 and "❯" not in s
            and re.fullmatch(r"[^─\n]+… ─", s)):
        return True  # obere Linie mit gekürztem Sitzungstitel (#1358, #1372)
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

def _hc_lauf(binary: str, *args) -> "tuple[int, str]":
    """(Exit, Fehlertext) eines `hc`-Aufrufs; -1 bei Aufruffehler oder Zeitlimit."""
    try:
        res = subprocess.run([binary, *args], capture_output=True, text=True, timeout=10,
                             stdin=subprocess.DEVNULL)
        return res.returncode, " ".join((res.stderr or res.stdout or "").split())[:200]
    except Exception as exc:
        return -1, type(exc).__name__


def _hc(binary: str, *args) -> bool:
    return _hc_lauf(binary, *args)[0] == 0


def _beendet(binary: str, term: str) -> bool:
    """#1676: Terminal laut `hc get` beendet (`finished`) oder unbekannt (`not_found`). Jeder
    andere Ausgang (Aufruffehler, Zeitlimit, Antwort ohne Status) gilt als laufend."""
    try:
        res = subprocess.run([binary, "get", term, "--json"], capture_output=True, text=True,
                             timeout=3, stdin=subprocess.DEVNULL)
    except Exception:
        return False
    if res.returncode != 0:
        return "not_found" in (res.stdout or "") + (res.stderr or "")
    try:
        data = json.loads(res.stdout)
    except ValueError:
        return False
    status = data.get("status") if isinstance(data, dict) else None
    return isinstance(status, dict) and status.get("state") == "finished"


def _senden(binary: str, term: str, text: str) -> bool:
    """`hc send`; wiederholt nur bei Exit 9 (blocked, mit --force), sonst nie (koennte
    angekommen sein)."""
    code, fehler = _hc_lauf(binary, "send", term, text)
    if code == 9:
        _protokoll(f"{term}: hc send Exit 9 (blocked), wiederholt mit --force")
        code, fehler = _hc_lauf(binary, "send", "--force", term, text)
    if code != 0:
        _protokoll(f"{term}: hc send Exit {code}: {fehler}")
    return code == 0


def _warte_fertig(binary: str, term: str, marke: str) -> "str | None":
    """None, sobald done/idle; sonst Abbruchgrund."""
    ende = time.monotonic() + _zahl("OPENSPEC_KONTEXT_FRIST", FRIST_S)
    while True:
        if _abgeschaltet():
            return "abgeschaltet"
        if _marke(term) != marke:
            return "neue Marke (neue Eingabe)"
        info = _info(binary, term)
        if _ruhend(info):
            return None
        state = (info.get("status") or {}).get("state")
        if state == "blocked":
            return "Terminal meldet blocked"
        if (not info or state == "finished") and _beendet(binary, term):
            return "Terminal beendet, keine Ersatzsitzung (#1676)"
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


def _frisch(binary: str, term: str, daten: dict) -> "str | None":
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
    return neu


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


_OK, _ABBRUCH, _GESCHEITERT = "ok", "abbruch", "gescheitert"


def _ergebnis(term: str, marke: str) -> str:
    """Leeren gescheitert nur bei unveraenderter Marke, sonst Abbruch wegen neuer Eingabe."""
    with _sperre(term):
        return _GESCHEITERT if _marke(term) == marke else _ABBRUCH


def _nachlauf(binary: str, term: str) -> "str | None":
    """#1613: `hc keys` meldete Fehler, die Tasten koennen verspaetet ankommen: Zeile bis
    `OPENSPEC_KONTEXT_NACHLAUF` Sekunden lesen; zuletzt gelesener Inhalt."""
    ende = time.monotonic() + _zahl("OPENSPEC_KONTEXT_NACHLAUF", NACHLAUF_S)
    while True:
        getippt = _getippt(_bildschirm(binary, term))
        if getippt == "/clear" or time.monotonic() >= ende:
            return getippt
        time.sleep(_zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S))


def _clear_tippen(binary: str, term: str) -> "tuple[str | None, str]":
    """(`getippt` nach dem Tippen von `/clear`, Grund falls nicht genau `/clear`)."""
    code, fehler = _hc_lauf(binary, "keys", term, *"/clear")
    if code != 0:
        getippt = _nachlauf(binary, term)
        grund = f"hc keys /clear fehlgeschlagen (Exit {code}: {fehler})"
        if getippt != "/clear":
            return getippt, grund + ", Eingabezeile zeigt kein /clear, kein enter"
        _protokoll(f"{term}: {grund}, Eingabezeile zeigt doch /clear")
        return getippt, ""
    time.sleep(min(0.5, _zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S)))
    getippt = _getippt(_bildschirm(binary, term))
    if getippt != "/clear":
        return getippt, "Eingabezeile zeigt nicht genau /clear, kein enter"
    return getippt, ""


def _enter_wiederholen(binary: str, term: str, marke: str, vorher: "str | None") -> bool:
    """#1613: kein SessionStart, aber noch genau `/clear` und dieselbe Marke: enter einmal
    erneut und nochmals die Frist warten."""
    if _getippt(_bildschirm(binary, term)) != "/clear":
        return False
    with _sperre(term):
        if _marke(term) != marke:
            return False
        code, fehler = _hc_lauf(binary, "keys", term, "enter")
    _protokoll(f"{term}: kein SessionStart, /clear steht noch, enter wiederholt"
               + (f" (hc keys enter Exit {code}: {fehler})" if code else ""))
    return _warte_geleert(term, vorher)


def _leeren(binary: str, term: str, marke: str, auftrag: str) -> str:
    """`_OK`, `_ABBRUCH` (neue Marke/Eingabe, Senden gescheitert) oder `_GESCHEITERT`."""
    vorher = _lies(_pfad(term, "geleert"))
    getippt, grund = _clear_tippen(binary, term)
    if grund:
        _zuruecknehmen(binary, term, grund, getippt)
        return _ergebnis(term, marke)
    with _sperre(term):
        if _marke(term) != marke or not _ruhend(_info(binary, term)):
            _zuruecknehmen(binary, term, "vor enter abgebrochen (neue Marke oder "
                           "nicht mehr fertig)", getippt)
            return _ABBRUCH
        code, fehler = _hc_lauf(binary, "keys", term, "enter")
    if code != 0:  # kann trotzdem geleert haben (Betriebsbefund 19.12.2026, 16:04:52)
        _protokoll(f"{term}: hc keys enter Exit {code}: {fehler}; warte trotzdem auf "
                   "SessionStart")
    if not _warte_geleert(term, vorher) and not _enter_wiederholen(binary, term, marke, vorher):
        _zuruecknehmen(binary, term, "kein SessionStart (source=clear) in der Frist, "
                       "Auftrag nicht gesendet")
        return _ergebnis(term, marke)
    ok = _senden(binary, term, auftrag)
    _protokoll(f"{term}: geleert, Auftrag {'gesendet' if ok else 'nicht gesendet (hc send)'}")
    return _OK if ok else _ABBRUCH


def _leeren_oder_ersatz(binary: str, term: str, marke: str, daten: dict) -> bool:
    """Leeren; endgueltig gescheitert bei unveraenderter Marke: Rueckfall Ersatzsitzung (#1613)."""
    ergebnis = _leeren(binary, term, marke, daten.get("auftrag", ""))
    if ergebnis != _GESCHEITERT:
        return ergebnis == _OK
    _protokoll(f"{term}: Leeren gescheitert, Rückfall Ersatzsitzung (#1613)")
    return _uebernehmen(binary, term, daten)


_KEIN_SCHIRM = "\0kein Bildschirm"


def _eingabe_lesen(binary: str, term: str) -> "tuple[str, str | None]":
    """(Art, Inhalt) der Eingabezeile; fehlender Bildschirm zaehlt wie unlesbarer Text."""
    for _ in range(3):
        schirm = _bildschirm(binary, term)
        if schirm.replace(_ABFRAGEN, b"").strip():  # nicht leer und nicht nur Abfragen
            return eingabe_art(schirm), _getippt(schirm)
        time.sleep(min(0.5, _zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S)))
    return "text", _KEIN_SCHIRM


def _uebernehmen(binary: str, term: str, daten: dict) -> bool:
    """Text steht die Ruhezeit lang unveraendert: Ersatzsitzung, nie bei offener Entscheidung
    und nie aus einer Ersatzsitzung heraus."""
    if daten.get("offen"):
        _protokoll(f"{term}: abgebrochen, Text des PO steht und eine Entscheidung ist offen, "
                   "keine Ersatzsitzung")
        return False
    if _lies(_pfad(term, "ersatz")):
        _protokoll(f"{term}: abgebrochen, Ersatzsitzung startet keine weitere Ersatzsitzung")
        return False
    if _beendet(binary, term):
        _protokoll(f"{term}: abgebrochen, Terminal beendet, keine Ersatzsitzung (#1676)")
        return False
    neu = _frisch(binary, term, daten)
    if neu:
        with _sperre(term):
            _zustand_setze(term, str(daten.get("sid") or ""), uebergeben=neu)
    return neu is not None


def _beobachten(binary: str, term: str, marke: str, daten: dict) -> bool:
    """Eingabezeile beobachten: leer/Vorschlag -> leeren; Text -> keine Taste, weiter
    beobachten, Ersatzsitzung erst nach der Ruhezeit. Bildschirm ausserhalb der Sperre."""
    ruhe, inhalt, seit = _zahl("OPENSPEC_KONTEXT_RUHE", RUHE_S), None, time.monotonic()
    while True:
        if _abgeschaltet():
            _protokoll(f"{term}: abgebrochen, abgeschaltet")
            return False
        art, neu = _eingabe_lesen(binary, term)
        with _sperre(term):
            if _marke(term) != marke:
                _protokoll(f"{term}: abgebrochen, neue Marke")
                return False
        if art != "text":
            return _leeren_oder_ersatz(binary, term, marke, daten)
        if neu != inhalt:
            if neu == _KEIN_SCHIRM:
                _protokoll(f"{term}: kein Bildschirm von hc attach")
                if _beendet(binary, term):
                    _protokoll(f"{term}: abgebrochen, Terminal beendet, keine Ersatzsitzung "
                               "(#1676)")
                    return False
            inhalt, seit = neu, time.monotonic()
        if time.monotonic() - seit >= ruhe:
            return _uebernehmen(binary, term, daten)
        time.sleep(_zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S))


def _warter_gilt(term: str, token: str, sid: str) -> bool:
    return (not _abgeschaltet() and _zustand(term, sid).get("warter") == token
            and _stand(term, sid) is not None)


def warter(term: str, token: str, binary: str, b64: str) -> bool:
    """#1723: bis zur Frist warten, dann im selben Prozess zum Helfer werden (der Plugin-Ordner
    kann inzwischen ersetzt sein, daher `herdr_app` vorab laden). Endet still, sobald ein
    Zugende oder eine Eingabe ihn entwertet hat."""
    import herdr_app  # noqa: F401
    daten = json.loads(base64.b64decode(b64).decode("utf-8"))
    sid = str(daten.get("sid") or "")
    while _warter_gilt(term, token, sid) and time.time() < daten["ende"]:
        time.sleep(_zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S))
    schluss = time.monotonic() + _zahl("OPENSPEC_KONTEXT_FRIST", FRIST_S)
    while _warter_gilt(term, token, sid) and not _ruhend(_info(binary, term)):
        if time.monotonic() >= schluss or _beendet(binary, term):
            _protokoll(f"{term}: Warter beendet, Sitzung ruht nicht, nächstes Zugende entscheidet")
            return False
        time.sleep(_zahl("OPENSPEC_KONTEXT_TAKT", TAKT_S))
    if not _warter_gilt(term, token, sid):
        return False
    daten["auftrag"] = _auftrag(_stand(term, sid), None, False, daten.get("hintergrund", ""),
                                _live_wartepunkte(binary, term, daten["cwd"]))
    with _sperre(term):
        if not _warter_gilt(term, token, sid):
            return False
        marke = _setze(term)
        _zustand_setze(term, sid, helfer=marke, warter=None)
    _protokoll(f"{term}: Hintergrundbefehle laufen nach der Frist weiter, Leeren startet (#1723)")
    return helfer(term, marke, binary, _kodiert(daten))


def helfer(term: str, marke: str, binary: str, b64: str) -> bool:
    """Ein Helfer je Terminal; solange er laeuft, tippt `plugin_refresh.py` dort nicht (#1723)."""
    with _datei_sperre(_pfad(term, "tippen.lock")):
        return _helfer_lauf(term, marke, binary, b64)


def _helfer_lauf(term: str, marke: str, binary: str, b64: str) -> bool:
    """Einmaliger Helfer: warten, Eingabezeile beobachten, leeren oder frisch starten.
    Nach jedem Fehlschlag gilt der Versuch als beendet (naechstes Zugende: neuer Versuch)."""
    daten = json.loads(base64.b64decode(b64).decode("utf-8"))
    grund = _warte_fertig(binary, term, marke)
    if grund:
        _protokoll(f"{term}: abgebrochen, {grund}")
        ok = False
    else:
        ok = _beobachten(binary, term, marke, daten)
    if not ok:
        sid = str(daten.get("sid") or "")
        with _sperre(term):
            if _zustand(term, sid).get("helfer") == marke:
                _zustand_setze(term, sid, helfer=None)
    return ok


# --- Kleine Hooks und Einstieg -----------------------------------------------------------

def _terminal() -> "str | None":
    import herdr_env
    return herdr_env.hc_terminal()


_NICHT_ZUSTAENDIG = ("Hinweis aus Terminal {} (#1178): Der PO arbeitet dort in der alten "
                     "Sitzung weiter. Du bist für diesen Auftrag nicht mehr zuständig: arbeite "
                     "nicht weiter daran, melde deinen Stand (Erledigtes, Offenes) und warte.")


def _abgeben(term: str, neu: str) -> None:
    """Der Ersatzsitzung losgeloest melden, dass sie nicht mehr zustaendig ist."""
    import herdr_env
    binary = herdr_env.hc_binary()
    if not binary:
        return
    text = _NICHT_ZUSTAENDIG.format(term)
    _protokoll(f"{term}: Eingabe in der alten Sitzung, Ersatzsitzung {neu} wird abgemeldet")
    if os.environ.get("OPENSPEC_KONTEXT_SYNC") == "1":
        _senden(binary, neu, text)
        return
    b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "abgeben", neu, binary, b64],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


_AUTOMATISCH = ("<task-notification>", "<system-reminder>", "[SYSTEM NOTIFICATION",
                "<cross-session-message", "<hc from=", "<agent-message from=\"")


def _automatisch(payload: dict) -> bool:
    """Meldung des Systems (fertiger Hintergrundbefehl, Wartemeldung, andere Sitzung) statt
    Eingabe des PO: sie beginnt mit einem Marker (enthaelt sie ihn nur, tippte der PO)."""
    text = payload.get("prompt")
    return isinstance(text, str) and text.lstrip().startswith(_AUTOMATISCH)


def prompt(payload: dict) -> None:
    term = _terminal()
    if not term or _automatisch(payload):
        return
    sid = str(payload.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")
    with _sperre(term):
        _setze(term)
        neu = _zustand(term, sid).get("uebergeben") if sid else None
        if isinstance(neu, str):
            _zustand_setze(term, sid, uebergeben=None)
    if isinstance(neu, str):
        _abgeben(term, neu)


def start(payload: dict) -> None:
    term = _terminal()
    if term and payload.get("source") == "clear":
        try:  # #1723: der Warter der geleerten Sitzung darf die neue nicht leeren
            _warter_entwerten(term, json.loads(_lies(_pfad(term, "zustand.json")) or "{}").get("sid"))
        finally:
            _setze(term, "geleert")


def stand(text: str) -> None:
    term = _terminal()
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    if not term or not sid:
        print("STAND=no (kein Terminal der Herdr-App oder keine Sitzungs-ID)")
        return
    pfad = _pfad(term, "stand.md")
    _schreibe(pfad, _KOPF.format(sid, _marke(term) or "-") + "\n" + text)
    print(f"STAND={pfad}")


_HOOKS = {"post": post, "stop": stop, "prompt": prompt, "start": start}


def main() -> None:
    try:
        args = sys.argv[1:]
        if len(args) == 5 and args[0] == "helfer":
            helfer(*args[1:])
        elif len(args) == 5 and args[0] == "warter":
            warter(*args[1:])
        elif len(args) == 4 and args[0] == "abgeben":
            _senden(args[2], args[1], base64.b64decode(args[3]).decode("utf-8"))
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
