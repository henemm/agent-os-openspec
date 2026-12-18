#!/usr/bin/env python3
"""Sitzungs-Sperre (#1104): Sitzungen sehen nur Sitzungen des eigenen Projekts.

Kein eigener Hook: `bash_gate` ruft `pruefe()`, `phase_listener` ruft `vermerke()`.
Leitplanke gegen Versehen (Leitlinie #734), keine Abwehr gegen Umgehung: Ziel nicht
bestimmbar oder Fehler -> erlaubt. Name, Schalter und Meldung stehen hier an einer
Stelle, damit das Benennungs-Schema aus #1064 sie uebernehmen kann.
"""

import json
import os
import re
import subprocess
from pathlib import Path

from hook_utils import _STDIN_PAYLOAD, _git_segments, strip_heredoc_bodies

NAME = "Sitzungs-Sperre"
SCHALTER = "sitzungs_sperre.enabled"
ZEITLIMIT = 2.0
_PROGRAMME = ("herdr", "hc", "herdr-app")
_HERDR_ZIEL = {"pane": ("read", "send-text", "send-keys", "run", "close"),
               "agent": ("read", "prompt", "send-keys"),
               "workspace": ("close",), "tab": ("close",)}
_HC_ZIEL = ("read", "send", "keys", "interrupt", "kill")
# herdr-app do: Kommando -> Argument mit dem Ziel (`herdr-app commands`)
_APP_ZIEL = {"pane.close": "pane", "tab.close": "id", "space.close": "id",
             "terminal.kill": "terminal", "terminal.send_key": "terminal"}
_WERT_OPTIONEN = ("--lines", "-n", "--pane", "--terminal", "--keys", "--name", "--cwd",
                  "--folder", "--argv", "--task", "--focus", "--kind", "--label", "--text",
                  "--source", "--format", "--timeout", "--until", "--if", "--match",
                  "--regex", "--session", "--on", "--parent", "--id", "--tab")
_WORT = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._:-]*[A-Za-z0-9])?")
_ZIELFORM = re.compile(r"^(?=.*[A-Za-z])(?=.*[0-9-])[A-Za-z0-9._:-]{3,}$")
_ZUWEISUNG = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_DEVELOPER = re.compile(r"^/Users/[^/]+/Developer/[^/]+")


def _meldung(grund: str, befehl: str) -> str:
    return (f"BLOCKED: {NAME} (#1104): {grund}\n"
            f"  Richtig: `{befehl}` für das eigene Projekt, für geführte Vorhaben das Lagebild.\n"
            "  Ausnahme: der PO nennt Sitzung oder Projekt in einer Nachricht. "
            f"Projektübergreifende Sitzung: `{SCHALTER}: false` in config.yaml.")


def _vorschlag(prog: str, projekt: str) -> str:
    if prog == "herdr":
        return (f"herdr agent list | jq -r --arg p \"/{projekt or '<Projekt>'}\" '.result.agents[]"
                " | select((.cwd + \"/\") | contains($p + \"/\")) | .pane_id'")
    return f"{'hc ls --table' if prog == 'hc' else prog + ' ls'} | grep {projekt or '<Projekt>'}"


# --- Vermerk je session_id (genannte Ziele, selbst gestartete Untersitzungen) ---

def _vermerk_pfad(sid: str) -> Path:
    name = re.sub(r"[^A-Za-z0-9._-]", "_", sid)[:100]
    return Path.home() / ".openspec" / "sitzungs_sperre" / f"{name}.json"


def _vermerk(sid: str) -> dict:
    try:
        daten = json.loads(_vermerk_pfad(sid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return daten if isinstance(daten, dict) else {}


def _ergaenzen(sid: str, schluessel: str, werte) -> None:
    if not sid or not werte:
        return
    daten = _vermerk(sid)
    alt = daten.get(schluessel) if isinstance(daten.get(schluessel), list) else []
    daten[schluessel] = list(dict.fromkeys([str(w) for w in alt] + list(werte)))[-2000:]
    pfad = _vermerk_pfad(sid)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(f".{pfad.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, pfad)


def vermerke(message: str, sid: str) -> None:
    """Woerter einer echten Nutzernachricht merken (phase_listener). Wirft nie."""
    try:
        _ergaenzen(sid, "genannt", _WORT.findall(message or ""))
    except Exception:
        pass


# --- Projekte ---

def _zuordnung() -> dict:
    try:
        import dirigent_rechner as dr
        return dr.arbeitsordner_zuordnung().get(dr.systemname()) or {}
    except Exception:
        return {}


def _git_wurzel(pfad: str) -> str:
    if not os.path.isdir(pfad):
        return ""
    try:
        proc = subprocess.run(["git", "-C", pfad, "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True, timeout=ZEITLIMIT)
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except Exception:
        return ""


def _projekt(pfad, zuordnung: dict) -> str:
    """Projekt eines Ordners: ~/Developer/<name>, sonst Git-Wurzel; "" = nicht bestimmbar."""
    import lage_uebersicht
    text = str(pfad or "").rstrip("/")
    if not text:
        return ""
    if os.path.basename(text) in zuordnung:
        return zuordnung[os.path.basename(text)]
    if not _DEVELOPER.match(text):
        text = _git_wurzel(text)
    repo = lage_uebersicht.repo_from_path(text) if text else ""
    return zuordnung.get(repo, repo)


def _gefuehrt(bereich: str) -> set:
    if not bereich:
        return set()
    import dirigent_dienst as dd
    liste = dd._lesen("auftraege.json", [])
    return {str(a.get("repo")) for a in (liste if isinstance(liste, list) else [])
            if isinstance(a, dict) and a.get("bereich") == bereich and a.get("repo")}


def _kontext() -> dict:
    sid = str(_STDIN_PAYLOAD.get("session_id") or "")
    zuordnung = _zuordnung()
    eigenes = _projekt(os.getcwd(), zuordnung)
    bereich = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    vermerk = _vermerk(sid) if sid else {}
    return {"sid": sid, "zuordnung": zuordnung, "eigenes": eigenes, "bereich": bereich,
            "eigen": ({eigenes} - {""}) | _gefuehrt(bereich),
            "genannt": set(vermerk.get("genannt") or []),
            "gestartet": set(vermerk.get("gestartet") or [])}


# --- Befehle ---

def _erstes(args: list) -> str:
    """Erstes Positionsargument (Optionen mit Wert werden uebersprungen)."""
    weiter = False
    for a in args:
        if weiter:
            weiter = False
        elif a in _WERT_OPTIONEN:
            weiter = True
        elif not a.startswith("-"):
            return a
    return ""


def _opt(args: list, name: str) -> str:
    """Wert von `--name x`, `--name=x` oder aus einem JSON-Objekt `{"name": x}`."""
    for i, a in enumerate(args):
        if a == "--" + name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(f"--{name}="):
            return a.split("=", 1)[1]
        if a.startswith("{"):
            try:
                wert = json.loads(a).get(name)
            except Exception:
                wert = None
            if wert is not None:
                return str(wert)
    return ""


def _liste(prog: str, liste: list, rest: list, ctx: dict) -> "str | None":
    """Liste nur mit Filter: jq (herdr: eine JSON-Zeile), grep bei Tabelle bzw. herdr-app."""
    if not ctx["eigenes"]:
        return None
    progs = {os.path.basename(s[0]) for s in rest if s}
    grep_ok = prog == "herdr-app" or (prog == "hc" and "--table" in liste)
    if "jq" in progs or (grep_ok and "grep" in progs):
        toks = [t for s in rest for t in s[1:]]
        marken = ctx["eigen"] | ctx["gestartet"] | {ctx["bereich"], "HERDR_WORKSPACE_ID"}
        if any(m and m in t for m in marken for t in toks):
            return None
        if {w for t in toks for w in _WORT.findall(t) if _ZIELFORM.match(w)} & ctx["genannt"]:
            return None
    name = " ".join([prog] + liste[:2 if prog == "herdr" else 1])
    return _meldung(f"die ungefilterte Liste `{name}` zeigt Sitzungen aller Projekte.",
                    _vorschlag(prog, ctx["eigenes"]))


def _abfrage(cmd: list):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=ZEITLIMIT,
                              stdin=subprocess.DEVNULL)
        return json.loads(proc.stdout) if proc.returncode == 0 else None
    except Exception:
        return None


def _app_ids(space: dict) -> set:
    tabs = [t for t in space.get("tabs") or [] if isinstance(t, dict)]
    terms = [x for t in tabs for x in t.get("terminals") or [] if isinstance(x, dict)]
    return {space.get("id")} | {t.get("id") for t in tabs} | {x.get("pane") for x in terms}


def _aufloesen(binary: str, art: str, ziel: str) -> "dict | None":
    """Angaben zum Ziel (Ordner, ID, Name) per `get`/`ls`; None, wenn nicht bestimmbar."""
    if art == "hc":
        info = _abfrage([binary, "get", ziel])
    elif art in ("pane", "agent"):
        info = ((_abfrage([binary, art, "get", ziel]) or {}).get("result") or {}).get(art)
    elif art == "app":  # herdr-app: Space, Tab oder Pane -> Space mit Ordner
        info = next(({"id": s.get("id"), "name": s.get("name"), "cwd": s.get("folder")}
                     for s in (_abfrage([binary, "ls"]) or {}).get("spaces") or []
                     if isinstance(s, dict) and ziel in _app_ids(s)), None)
    else:  # herdr workspace/tab close: erster Pane dieses Bereichs bzw. Tabs
        panes = ((_abfrage([binary, "pane", "list"]) or {}).get("result") or {}).get("panes")
        info = next((p for p in panes or [] if isinstance(p, dict)
                     and ziel in (p.get("workspace_id"), p.get("tab_id"))), None)
    return info if isinstance(info, dict) else None


def _ziel(binary: str, art: str, ziel: str, ctx: dict) -> "str | None":
    frei = ctx["gestartet"] | ctx["genannt"]
    if not ziel or "$" in ziel or "`" in ziel or ziel in frei or not ctx["eigenes"]:
        return None
    info = _aufloesen(binary, art, ziel)
    if not info or {str(info.get(k) or "") for k in ("pane_id", "id", "name", "address")} & frei:
        return None
    vorn = info.get("foreground") if isinstance(info.get("foreground"), dict) else {}
    pfad = vorn.get("cwd") or info.get("cwd") or info.get("foreground_cwd")
    projekt = _projekt(pfad, ctx["zuordnung"]) if pfad else ""
    if not projekt or projekt in ctx["eigen"] or projekt in ctx["genannt"]:
        return None
    return _meldung(f"`{ziel}` gehört zu Projekt {projekt}, nicht zum eigenen Projekt.",
                    _vorschlag("herdr" if art in ("pane", "agent", "herdr") else "hc",
                               ctx["eigenes"]))


def _herdr(seg: list, args: list, rest: list, ctx: dict) -> "str | None":
    art, sub = (args + ["", ""])[:2]
    if sub == "list" and art in ("agent", "pane", "workspace"):
        return _liste("herdr", args, rest, ctx)
    if (art, sub) == ("agent", "start"):
        _ergaenzen(ctx["sid"], "gestartet", [n for n in (_erstes(args[2:]),
                                                       _opt(args, "pane")) if n])
    elif sub in _HERDR_ZIEL.get(art, ()):
        return _ziel(seg[0], art if art in ("pane", "agent") else "herdr",
                     _erstes(args[2:]), ctx)
    return None


def _segment(seg: list, rest: list, ctx: dict) -> "str | None":
    prog, args = os.path.basename(seg[0]), seg[1:]
    if any(a in ("--help", "-h") or a.split("=")[0] == "--machine" for a in args):
        return None
    if prog == "herdr":
        return _herdr(seg, args, rest, ctx)
    sub, cmd = (args + ["", ""])[:2]
    if sub == "ls":
        return _liste(prog, args, rest, ctx)
    if (prog, sub) == ("hc", "run") or (prog, sub, cmd) == ("herdr-app", "do", "space.new"):
        _ergaenzen(ctx["sid"], "gestartet", [n for n in [_opt(args, "name")] if n])
    elif prog == "hc" and sub in _HC_ZIEL:
        return _ziel(seg[0], "hc", _erstes(args[1:]), ctx)
    elif prog == "herdr-app" and sub == "do" and cmd in _APP_ZIEL:
        feld = _APP_ZIEL[cmd]
        binary, art = ("hc", "hc") if feld == "terminal" else (seg[0], "app")
        return _ziel(binary, art, _opt(args[2:], feld), ctx)
    return None


def _befehl(seg: list) -> list:
    """Vorspann abstreifen: Zuweisungen, do/then/else, `timeout [-s SIG] N`."""
    seg = [str(t) for t in seg]
    while seg and (_ZUWEISUNG.match(seg[0]) or seg[0] in ("do", "then", "else", "timeout")):
        if seg.pop(0) == "timeout":
            while seg and seg[0].startswith("-"):
                del seg[:1 + (seg[0] in ("-s", "-k", "--signal", "--kill-after"))]
            del seg[:1]
    return seg


def pruefe(command: str, config: "dict | None" = None) -> "str | None":
    """Ablehnungs-Meldung fuer einen Bash-Befehl, sonst None."""
    cfg = (config or {}).get("sitzungs_sperre")
    if (isinstance(cfg, dict) and cfg.get("enabled") is False) \
            or not re.search(r"\b(?:herdr|hc)\b", command):
        return None
    ctx = None
    segs = [_befehl(s) for s in _git_segments(strip_heredoc_bodies(command)) or []]
    for i, seg in enumerate(segs):
        if not seg or os.path.basename(seg[0]) not in _PROGRAMME:
            continue
        ctx = ctx or _kontext()
        meldung = _segment(seg, segs[i + 1:], ctx)
        if meldung:
            return meldung
    return None
