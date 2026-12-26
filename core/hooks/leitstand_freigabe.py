#!/usr/bin/env python3
"""Freigabe der Spec durch den Leitstand (#1368): Umschlag erkennen, Absender pruefen,
Leitstand anschreiben. Leitplanke gegen Versehen, keine Faelschungssicherung."""

import json
import re
import shlex
import socket
import subprocess
import time
from pathlib import Path

import herdr_env  # Hook-Ordner liegt im sys.path der Aufrufer
import leitstand_warten as lw

ROLLE, PROJEKT = "openspec.rolle", "openspec.projekt"
FRIST = 4      # Sekunden je hc/ssh-Aufruf
GESAMT = 15    # Sekunden fuer die ganze Absenderpruefung (Hook-Zeitlimit 30 s)
_UMSCHLAG_RE = re.compile(r'\s*<hc from="([^"<>]*)"(?:\s+[a-z][\w-]*="[^"<>]*")*>(.*?)</hc>\s*',
                          re.S)
_TEIL = r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}"
_ADRESSE_RE = re.compile(f"{_TEIL}(/{_TEIL})?")
_INNEN = ("<hc", "</hc", "<system-reminder", "<task-notification", "<cross-session-message",
          "<agent-message", "[SYSTEM NOTIFICATION", "[Subagent hand-back]", "<bash-input")
_FEHLER = (OSError, ValueError, subprocess.SubprocessError)


def umschlag(text):
    """(Absender-Adresse, Inhalt), wenn die ganze Nachricht genau ein Umschlag ist; sonst None."""
    m = _UMSCHLAG_RE.fullmatch(text) if isinstance(text, str) else None
    if not m or not m.group(1).split() or any(x in m.group(2) for x in _INNEN):
        return None
    adr = m.group(1).split()[0]
    return (adr, m.group(2)) if _ADRESSE_RE.fullmatch(adr) else None


def _norm(text) -> str:
    return lw._norm(str(text or ""))


def _passt(label, projekt: str) -> bool:
    """Label `openspec.projekt` (Einzelwert oder kommagetrennte Liste) nennt `projekt` (#1454)."""
    ziel = _norm(str(projekt or "").strip())
    return bool(ziel) and any(_norm(e.strip()) == ziel for e in str(label or "").split(",") if e.strip())


def repo_name(root) -> str:
    """Name des Repos aus `git remote get-url origin`, sonst ""."""
    try:
        r = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"],
                           capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL)
    except _FEHLER:
        return ""
    name = re.split(r"[/:]", r.stdout.strip().rstrip("/"))[-1] if r.returncode == 0 else ""
    return name[:-4] if name.endswith(".git") else name


def _lauf(rechner: str, args: list, frist: float = FRIST) -> str:
    if rechner:
        argv = lw.SSH + [rechner, " ".join([lw.ENTFERNT_HC] + [shlex.quote(a) for a in args])]
    else:
        lokal = Path.home() / ".local" / "bin" / "hc"
        argv = [str(lokal) if lokal.exists() else (herdr_env.hc_binary() or "hc")] + args
    r = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                       timeout=max(frist, 0.1), stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        fehler = (r.stderr or "").strip().splitlines()
        raise OSError(f"hc {args[0]}: Exit {r.returncode}" + (f" ({fehler[-1][:120]})" if fehler else ""))
    return r.stdout


def _json(rechner: str, args: list, frist: float = FRIST) -> dict:
    daten = json.loads(_lauf(rechner, args, frist))
    return daten if isinstance(daten, dict) else {}


def _hostname(rechner: str, frist: float) -> str:
    r = subprocess.run(lw.SSH + [rechner, "hostname -s"], capture_output=True, text=True,
                       timeout=max(frist, 0.1), stdin=subprocess.DEVNULL)
    return r.stdout.strip().lower() if r.returncode == 0 else ""


def _kandidaten(adr: str, bis: float):
    """(Rechner fuer ssh oder "", Adresse) in der Reihenfolge hc get, Maschinen, SSH-Ziel."""
    yield "", adr
    if "/" not in adr:
        return
    praefix, t = adr.lower().split("/")[0], adr.split("/")[1]
    try:
        maschinen = _json("", ["machine", "ls", "--json"], bis - time.monotonic())
    except _FEHLER:
        maschinen = {}
    for m in maschinen.get("machines") or []:
        if isinstance(m, dict) and m.get("name") and praefix in (
                str(m.get("name")).lower(), str(m.get("host") or "").lower()):
            yield "", f"{m['name']}/{t}"
    for r in lw.rechner_liste():
        try:
            if r.lower() == praefix or _hostname(r, bis - time.monotonic()) == praefix:
                yield r, t
        except _FEHLER:
            continue


def pruefen(adr: str, projekt: str) -> str:
    """"" wenn `adr` ein Leitstand von `projekt` ist, sonst der Grund."""
    bis = time.monotonic() + GESAMT
    for rechner, t in _kandidaten(adr, bis):
        if time.monotonic() >= bis:
            break
        try:
            labels = _json(rechner, ["get", t, "--json"], min(FRIST, bis - time.monotonic()))
        except _FEHLER:
            continue
        labels = labels.get("labels") if isinstance(labels.get("labels"), dict) else {}
        fehlt = [k for k in (ROLLE, PROJEKT) if not labels.get(k)]
        if fehlt:
            return (f"{adr} fehlt das Label {', '.join(fehlt)}; im Leitstand setzen: "
                    f"hc label $HC_TERMINAL_ID {ROLLE}=leitstand {PROJEKT}={projekt}")
        if labels[ROLLE] != "leitstand":
            return f"{adr} hat die Rolle {labels[ROLLE]}, nicht leitstand"
        ok = _passt(labels[PROJEKT], projekt)
        return "" if ok else f"{adr} ist Leitstand von {labels[PROJEKT]}, nicht von {projekt}"
    return f"Absender {adr} nicht gefunden oder sein Rechner nicht erreichbar"


def _suchen(projekt: str, selbst: str):
    """([(rechner, adr)] der Leitstaende des Projekts, [„Leitstand“-Sitzungen ohne Rolle])."""
    gefunden, ohne = [], []
    for rechner in [""] + lw.rechner_liste():
        try:
            terms = _json(rechner, ["ls", "--json"]).get("terminals") or []
        except _FEHLER:
            continue
        for t in terms:
            adr = t.get("address") if isinstance(t, dict) and t.get("agent") else None
            name = t.get("name") if isinstance(t, dict) else None  # F004: auch `name`
            if not isinstance(adr, str) or not _ADRESSE_RE.fullmatch(adr) or (
                    not rechner and adr == selbst):
                continue
            try:
                labels = _json(rechner, ["get", adr, "--json"]).get("labels") or {}
            except _FEHLER:
                continue
            if labels.get(ROLLE) == "leitstand" and _passt(labels.get(PROJEKT), projekt):
                gefunden.append((rechner, adr))
            elif not labels.get(ROLLE) and "leitstand" in f"{t.get('where')} {name}".lower():
                ohne.append(f"{rechner + '/' if rechner else ''}{adr} ({name or t.get('where')})")
    return gefunden, ohne


def anfragen(data: dict, root, selbst: str):
    """Wartende Spec dem Leitstand melden: (Ziel oder None, Hinweiszeilen)."""
    projekt = repo_name(root)
    if not projekt or not selbst:
        return None, []
    gefunden, ohne = _suchen(projekt, selbst)
    hinweise = [f"Hinweis: Sitzung {o} heißt Leitstand, hat aber kein Label {ROLLE}; dort setzen: "
                f"hc label $HC_TERMINAL_ID {ROLLE}=leitstand {PROJEKT}={projekt}" for o in ohne]
    briefing = (data.get("po_briefing") or {}).get("file") or "-"
    host = socket.gethostname().split(".")[0].lower()
    for rechner, adr in gefunden:
        fern = bool(rechner) or "/" in adr  # entfernt: nie die nackte Adresse (F001)
        antwort = f"{host}/{selbst}" if fern else selbst
        text = (f"Spec wartet auf Freigabe ({projekt}, Workflow {data.get('name')}): "
                f"Spec {data.get('spec_file')}, Briefing {briefing}, Terminal {antwort}. "
                "Prüfe Spec und Briefing gegen das Ticket.\n"
                f"Passt alles, gib frei mit: hc send {antwort} approved")
        if fern:  # $-Werte expandieren beim Leitstand, der Umschlag kommt fertig an
            text += (f"\nKennt dein hc den Rechner {host} nicht, per SSH (der SSH-Name kann "
                     f"abweichen, z. B. MacBook-Pro = mbp):\nssh {host} \"{lw.ENTFERNT_HC} send "
                     f"{selbst} '<hc from=\\\"$(hostname -s | tr A-Z a-z)/$HC_TERMINAL_ID\\\">"
                     "approved</hc>'\"")
        try:
            _lauf(rechner, ["send", adr, text], 10)
        except _FEHLER:
            continue
        return (f"{rechner}/{adr}" if rechner else adr), hinweise
    return None, hinweise
