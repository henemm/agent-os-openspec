#!/usr/bin/env python3
"""Lebt die Sitzung, die einen fremden Eintrag am Issue haelt? (Issue #1503)

Kein Hook (nicht in hooks.json), sondern ein Utility fuer `issue_claim` und
`workflow.py handoff`. Nur Standardbibliothek, wirft nie.

`terminals()` sammelt die Terminals aller erreichbaren Rechner: lokal per
`hc ls --json`, dazu je ssh-Alias aus `issue_claim.rechner` (Standard `mbp`,
`mba`, `imac`, `henemm`) per `ssh <alias> ~/.local/bin/hc ls --json`, parallel
und mit Zeitlimit. Ein Alias, den die ssh-Konfiguration nicht kennt
(`ssh -G` liefert den Alias selbst als `hostname`), wird uebersprungen.

`lage()` beurteilt einen fremden aktiven Eintrag: `lebt`, `unklar`, `tot`,
`ungeprueft` (kein „Herdr-App <ID>“) oder `eigen` (ID der eigenen Sitzung).
"""

import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import herdr_env

DEFAULT_RECHNER = ("mbp", "mba", "imac", "henemm")
REMOTE_LS = "~/.local/bin/hc ls --json"
LOCAL_NAME = "dieser Rechner"
TIMEOUT = 8.0
UNGEPRUEFT_STUNDEN = 12
LEBT, UNKLAR, TOT, UNGEPRUEFT, EIGEN = "lebt", "unklar", "tot", "ungeprueft", "eigen"

_REACH_RE = re.compile(r"Herdr-App\s+(.+?)\s*$")
_ALIAS_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_TS_FMT = "%Y-%m-%dT%H:%M:%SZ"


def _norm(value) -> str:
    """Wie `issue_claim._clean`: nur so verglichen, wie die ID im Kommentar steht."""
    text = re.sub(r"[^\w ,:()+\-–]", " ", str(value or ""))
    return " ".join(text.split())


def rechner() -> list:
    """ssh-Aliase aus `issue_claim.rechner`, sonst die Standardliste. Wirft nie."""
    try:
        import config_loader
        section = config_loader.load_config().get("issue_claim")
        value = section.get("rechner") if isinstance(section, dict) else None
        if isinstance(value, list):
            return [str(a) for a in value if _ALIAS_RE.fullmatch(str(a))]
    except Exception:
        pass
    return list(DEFAULT_RECHNER)


def _parse(text) -> "list | None":
    try:
        obj = json.loads(text or "")
    except ValueError:
        return None
    if isinstance(obj, dict):
        obj = obj.get("terminals")
    return [t for t in obj if isinstance(t, dict)] if isinstance(obj, list) else None


def _run(argv: list, timeout: float) -> "str | None":
    """stdout bei Exit 0, sonst None. Wirft nie."""
    try:
        res = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                             stdin=subprocess.DEVNULL)
    except Exception:
        return None
    return res.stdout if res.returncode == 0 else None


def _lokal(timeout: float) -> "list | None":
    hc = herdr_env.hc_binary()
    return _parse(_run([hc, "ls", "--json"], timeout)) if hc else None


def _bekannt(ssh: str, alias: str, timeout: float) -> bool:
    """True, wenn die ssh-Konfiguration einen eigenen `hostname` fuer den Alias kennt."""
    out = _run([ssh, "-G", alias], timeout) or ""
    for line in out.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].lower() == "hostname":
            return parts[1].strip() != alias
    return False


def _fern(ssh: str, alias: str, timeout: float) -> "tuple[str, list | None] | None":
    """(Alias, Terminals oder None bei Fehler); None, wenn der Alias unbekannt ist."""
    if not _bekannt(ssh, alias, timeout):
        return None
    out = _run([ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", alias, REMOTE_LS], timeout)
    terms = _parse(out) if out is not None else None
    for t in terms or []:
        t.setdefault("rechner", alias)
    return alias, terms


def terminals(timeout: float = TIMEOUT) -> "tuple[list, list]":
    """(Terminals aller erreichbaren Rechner, Namen der nicht erreichbaren). Wirft nie."""
    liste, weg = [], []
    try:
        lokal = _lokal(timeout)
        if lokal is None:
            weg.append(LOCAL_NAME)
        liste.extend(lokal or [])
        aliase = rechner()
        ssh = shutil.which("ssh")
        if not ssh:
            return liste, weg + aliase
        if aliase:
            with ThreadPoolExecutor(max_workers=len(aliase)) as pool:
                for hit in pool.map(lambda a: _fern(ssh, a, timeout), aliase):
                    if hit is None:
                        continue
                    if hit[1] is None:
                        weg.append(hit[0])
                    else:
                        liste.extend(hit[1])
    except Exception:
        weg.append(LOCAL_NAME)
    return liste, weg


def inhaber_id(eintrag: dict) -> "str | None":
    """ID aus „Herdr-App <ID>“ im Feld Erreichbar oder None."""
    reach = ((eintrag or {}).get("fields") or {}).get("reach")
    m = _REACH_RE.search(str(reach or ""))
    return _norm(m.group(1)) or None if m else None


def _laeuft(tid: str, terms: list) -> bool:
    for t in terms or []:
        if not isinstance(t, dict):
            continue
        ended = "ended" in (str(t.get("state") or ""), str(t.get("status") or ""))
        ids = {_norm(str(t.get(k) or "").rsplit("/", 1)[-1]) for k in ("address", "id")}
        ids |= {_norm(t.get(k)) for k in ("address", "id")}
        if tid in ids and not ended:
            return True
    return False


def lage(eintrag: dict, terms: list, unerreichbar: list) -> str:
    """lebt | unklar | tot | ungeprueft | eigen fuer einen fremden aktiven Eintrag. Wirft nie."""
    try:
        tid = inhaber_id(eintrag)
        if not tid:
            return UNGEPRUEFT
        own = herdr_env.hc_terminal()
        if own and _norm(own) == tid:
            return EIGEN
        if _laeuft(tid, terms):
            return LEBT
        return UNKLAR if unerreichbar else TOT
    except Exception:
        return UNKLAR


def stunden(eintrag: dict, now: "datetime | None" = None) -> "float | None":
    """Stunden seit der letzten Aktualisierung (sonst seit Anlage) oder None."""
    for key in ("updated_at", "created_at"):
        try:
            ts = datetime.strptime(str(eintrag.get(key)), _TS_FMT).replace(tzinfo=timezone.utc)
        except Exception:
            continue
        return max(0.0, ((now or datetime.now(timezone.utc)) - ts).total_seconds() / 3600)
    return None


def alter_text(eintrag: dict) -> str:
    """„vor 1 Stunde aktualisiert“, „vor 5 Minuten aktualisiert“ o. ae."""
    h = stunden(eintrag)
    if h is None:
        return "Zeitpunkt der letzten Aktualisierung unbekannt"
    if h < 1:
        m = int(h * 60)
        return f"vor {m} Minute{'' if m == 1 else 'n'} aktualisiert"
    n = int(h)
    return f"vor {n} Stunde{'' if n == 1 else 'n'} aktualisiert"


def sperre(eintrag: dict, terms: list, unerreichbar: list) -> "dict | None":
    """None, wenn der fremde Eintrag uebernommen werden darf, sonst Grund (AC-3)."""
    art = lage(eintrag, terms, unerreichbar)
    if art in (TOT, EIGEN):
        return None
    if art == UNGEPRUEFT:
        h = stunden(eintrag)
        if h is not None and h >= UNGEPRUEFT_STUNDEN:
            return None
    return {"lage": art, "id": inhaber_id(eintrag), "unerreichbar": list(unerreichbar),
            "alter": alter_text(eintrag)}


def braucht_terminals(entries: list) -> bool:
    """Nur fragen, wenn ein Eintrag eine pruefbare fremde ID traegt."""
    own = _norm(herdr_env.hc_terminal() or "")
    return any((inhaber_id(e) or own) != own for e in entries)


def sperren(entries: list) -> list:
    """[(Eintrag, Sperre oder None)] fuer fremde aktive Eintraege. Wirft nie."""
    try:
        terms, weg = terminals() if braucht_terminals(entries) else ([], [])
        return [(e, sperre(e, terms, weg)) for e in entries]
    except Exception:
        return [(e, {"lage": UNKLAR, "id": None, "unerreichbar": [], "alter": ""})
                for e in entries]


def grund_text(s: dict) -> str:
    """Klartext, warum nicht uebernommen wird (ohne erneutes Angebot)."""
    tid = s.get("id") or "unbekannt"
    if s.get("lage") == LEBT:
        return f"Die Sitzung {tid} läuft noch, deshalb wird nicht übernommen."
    if s.get("lage") == UNKLAR:
        weg = ", ".join(s.get("unerreichbar") or []) or "unbekannt"
        return (f"Nicht erreichbar: {weg}. Ob die Sitzung {tid} noch läuft, ist unklar, "
                "deshalb wird nicht übernommen.")
    return (f"Der Eintrag wurde {s.get('alter') or 'kürzlich'}. Sitzungen ohne prüfbares "
            f"Terminal (Cloud, Terminal) werden erst nach {UNGEPRUEFT_STUNDEN} Stunden ohne "
            "Aktualisierung übernommen, deshalb wird nicht übernommen.")
