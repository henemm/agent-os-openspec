"""Test-Simulatoren nach Ticket-Abschluss loeschen (#939).

Beim Wechsel auf phase8_complete werden eigene, nicht gebootete Simulator-Geraete
des Workflows geloescht (AC-1), dazu verwaiste benannte Geraete, die laenger als
3 Tage nicht benutzt wurden (AC-3). Standardgeraete und gebootete Geraete bleiben
immer (AC-2). Ohne `xcrun` oder bei Fehlern passiert nichts (AC-4).
Mit der Umgebungsvariable OPENSPEC_SIM_CLEANUP=0 ist das Aufraeumen abgeschaltet
(die Test-Suite setzt sie, damit Tests nie echte Geraete loeschen).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

_TIMEOUT = 30


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _issue_number(name: str) -> "str | None":
    m = re.search(r"(\d+)$", name or "")
    return m.group(1) if m else None


def _is_standard(device: dict) -> bool:
    """Name entspricht dem Geraetetyp (z. B. "iPhone 18 Pro").

    Praefix-Vergleich, weil Kennungen Zusaetze tragen koennen, die im Namen fehlen
    (`iPad-Pro-11-inch-M5-12GB` vs. "iPad Pro 11-inch (M5)"); im Zweifel behalten.
    """
    tail = (device.get("deviceTypeIdentifier") or "").rsplit(".", 1)[-1]
    return bool(tail) and _norm(tail).startswith(_norm(device.get("name", "")))


def _belongs(device_name: str, wf_name: str, issue: "str | None") -> bool:
    low = (device_name or "").lower()
    if wf_name and re.search(re.escape(wf_name.lower()) + r"(?!\d)", low):
        return True
    if issue:
        return re.search(rf"(?:issue|feat){issue}(?!\d)", low) is not None
    return False


def _parse_ts(value: "str | None") -> "datetime | None":
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def select_deletions(devices, workflow_name, other_active, now, max_age_days=3):
    """Liste der zu loeschenden udids (reine Funktion)."""
    own_issue = _issue_number(workflow_name)
    cutoff = now - timedelta(days=max_age_days)
    result = []
    for dev in devices:
        udid, name = dev.get("udid"), dev.get("name", "")
        if not udid or dev.get("state") != "Shutdown" or _is_standard(dev):
            continue
        if any(_belongs(name, n, i) for n, i in other_active):
            continue
        last = _parse_ts(dev.get("lastUsedAt"))
        if _belongs(name, workflow_name, own_issue) or (last is not None and last < cutoff):
            result.append(udid)
    return result


def _other_active(workflow_name: str, workflow_dir: Path) -> list:
    out = []
    for path in sorted(Path(workflow_dir).glob("*.json")):
        if path.stem == workflow_name:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("current_phase") != "phase8_complete":
            out.append((path.stem, _issue_number(path.stem)))
    return out


def _list_devices() -> list:
    proc = subprocess.run(["xcrun", "simctl", "list", "devices", "-j"],
                          capture_output=True, text=True, timeout=_TIMEOUT)
    if proc.returncode != 0:
        return []
    runtimes = json.loads(proc.stdout or "{}").get("devices") or {}
    return [d for devs in runtimes.values() for d in (devs or []) if isinstance(d, dict)]


def cleanup(workflow_name: str, workflow_dir, now=None) -> str:
    """Raeumt Simulatoren auf; gibt eine Hinweiszeile oder "" zurueck. Wirft nie."""
    try:
        if os.environ.get("OPENSPEC_SIM_CLEANUP") == "0" or not shutil.which("xcrun"):
            return ""
        now = now or datetime.now(timezone.utc)
        others = _other_active(workflow_name, Path(workflow_dir))
        deleted = 0
        for udid in select_deletions(_list_devices(), workflow_name, others, now):
            proc = subprocess.run(["xcrun", "simctl", "delete", udid],
                                  capture_output=True, text=True, timeout=_TIMEOUT)
            deleted += proc.returncode == 0
        return f"Hinweis: {deleted} Test-Simulator(en) geloescht (#939)." if deleted else ""
    except Exception:
        return ""
