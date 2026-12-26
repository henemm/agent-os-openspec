#!/usr/bin/env python3
"""Plugin-Aufraeumer fuer die Macs (#1664).

Stuendlich per launchd (scripts/install_plugin_cleanup_service.sh). Entfernt
abgeloeste, unbenutzte Plugin-Fassungen und alte Eintraege in plugins/.trash.

Fassungen: die neuesten 3 bleiben immer; geloescht wird nur, wenn .orphaned_at
mindestens 24 h alt ist, kein .in_use-Eintrag auf einen lebenden Prozess zeigt
und die Fassung nicht in installed_plugins.json steht. Ist die Liste nicht
lesbar oder ohne Eintrag unter dem Cache-Ordner, wird keine Fassung geloescht.

.trash: Eintraege ab 24 h Aenderungszeit werden geloescht, ausser Git-Repos mit
ungepushten Commits, uncommitteten Aenderungen oder nicht pruefbarem Stand.

Pfade per Umgebung: PLUGIN_CLEANUP_CACHE, PLUGIN_CLEANUP_INSTALLED,
PLUGIN_CLEANUP_TRASH. Exit 0 bei Erfolg, 1 bei Fehlern.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

MAX_AGE_S = 24 * 3600
KEEP_NEWEST = 3
VERSION_RE = re.compile(r"^\d+(\.\d+)+$")

PLUGINS = Path.home() / ".claude" / "plugins"
DEFAULT_CACHE = PLUGINS / "cache" / "henemm-private" / "agent-os-openspec"
DEFAULT_INSTALLED = PLUGINS / "installed_plugins.json"
DEFAULT_TRASH = PLUGINS / ".trash"


def size_of(path: Path) -> int:
    """Belegter Platz in Bytes (Symlinks nicht verfolgt)."""
    try:
        if path.is_symlink() or not path.is_dir():
            return path.lstat().st_size
    except OSError:
        return 0
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


def remove(path: Path) -> int:
    """Loescht path und gibt die freigegebenen Bytes zurueck (OSError nach oben)."""
    size = size_of(path)
    if path.is_dir() and not path.is_symlink():
        for versuch in range(3):  # ENOTEMPTY: ein anderer Prozess schreibt noch hinein (Neustart)
            try:
                shutil.rmtree(path)
                break
            except OSError:
                if versuch == 2 or not path.exists():
                    if path.exists():
                        raise
                    break
                time.sleep(2)
    else:
        path.unlink()
    return size


def load_installed(installed: Path, cache: Path) -> set[Path] | None:
    """Eingetragene Fassungen unter dem Cache-Ordner, None wenn nicht verlaesslich."""
    try:
        data = json.loads(installed.read_text())
        plugins = data.get("plugins", {})
        paths = [Path(e["installPath"]).resolve()
                 for entries in plugins.values() for e in entries
                 if isinstance(e, dict) and e.get("installPath")]
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    root = cache.resolve()
    inside = {p for p in paths if root in p.parents}
    return inside or None


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OSError, OverflowError):
        return False
    return True


def live_holders(version: Path) -> list[str]:
    """PIDs aus .in_use/, die noch leben (nicht pruefbare Namen gelten als lebend)."""
    in_use = version / ".in_use"
    if not in_use.is_dir():
        return []
    holders = []
    for entry in in_use.iterdir():
        if not re.fullmatch(r"[0-9]+", entry.name) or pid_alive(int(entry.name)):
            holders.append(entry.name)
    return holders


def orphan_age_s(version: Path) -> float | None:
    """Alter seit .orphaned_at in Sekunden, None ohne gueltige Marke."""
    try:
        ms = int((version / ".orphaned_at").read_text().strip())
    except (OSError, ValueError):
        return None
    return time.time() - ms / 1000


def version_dirs(cache: Path) -> list[Path]:
    try:
        dirs = [d for d in cache.iterdir()
                if d.is_dir() and not d.is_symlink() and VERSION_RE.match(d.name)]
    except OSError:
        return []
    return sorted(dirs, key=lambda d: tuple(int(x) for x in d.name.split(".")))


def clean_versions(cache: Path, installed: set[Path]) -> tuple[int, bool]:
    """Raeumt abgeloeste Fassungen auf. Rueckgabe: (freigegebene Bytes, Fehler)."""
    freed, failed, held = 0, False, {}
    candidates = version_dirs(cache)[:-KEEP_NEWEST]
    for v in candidates:
        age = orphan_age_s(v)
        if age is None or age < MAX_AGE_S:
            continue
        holders = live_holders(v)
        if holders:
            held[v.name] = holders
            print(f"Behalten (lebender Prozess {', '.join(holders)}): Fassung {v.name}")
            continue
        if v.resolve() in installed:
            print(f"Behalten (eingetragen): Fassung {v.name}")
            continue
        try:
            freed += remove(v)
            print(f"Geloescht: Fassung {v.name}")
        except OSError as exc:
            failed = True
            print(f"Fehler beim Loeschen von Fassung {v.name}: {exc}")
    if held:
        pids = sorted({p for hs in held.values() for p in hs})
        print(f"Nur von lebenden Prozessen gehalten: {len(held)} Fassung(en), "
              f"PID(s) {', '.join(pids)}")
    return freed, failed


def git_risk(repo: Path) -> str | None:
    """Grund zum Behalten eines Git-Repos, None wenn sauber und gepusht."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, timeout=30, env=env)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())
        return r.stdout.strip()

    try:
        if not git("remote"):
            return "kein Remote, Stand nicht pruefbar"
        if git("status", "--porcelain"):
            return "uncommittete Aenderungen"
        if git("rev-list", "--count", "--branches", "--not", "--remotes") != "0":
            return "ungepushte Commits"
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return f"Stand nicht pruefbar ({exc})"
    return None


def git_repos(entry: Path) -> list[Path]:
    """Alle Git-Repos in entry (.git als Ordner oder Datei), Symlinks nicht verfolgt."""
    if entry.is_symlink() or not entry.is_dir():
        return []
    repos = []
    for root, dirs, files in os.walk(entry):
        if ".git" in dirs or ".git" in files:
            repos.append(Path(root))
        dirs[:] = [d for d in dirs if d != ".git"]
    return repos


def trash_risk(entry: Path) -> str | None:
    """Grund zum Behalten eines .trash-Eintrags, None wenn alle Repos darin sicher."""
    for repo in git_repos(entry):
        reason = git_risk(repo)
        if reason:
            rel = repo.relative_to(entry)
            return reason if str(rel) == "." else f"{rel}: {reason}"
    return None


def clean_trash(trash: Path) -> tuple[int, bool]:
    """Raeumt alte .trash-Eintraege auf. Rueckgabe: (freigegebene Bytes, Fehler)."""
    freed, failed = 0, False
    try:
        entries = sorted(trash.iterdir())
    except FileNotFoundError:
        return 0, False
    except OSError as exc:
        print(f"Fehler beim Lesen von .trash: {exc}")
        return 0, True
    now = time.time()
    for entry in entries:
        try:
            if now - entry.lstat().st_mtime < MAX_AGE_S:
                continue
        except OSError:
            continue
        reason = trash_risk(entry)
        if reason:
            print(f"Behalten (.trash, {reason}): {entry.name}")
            continue
        try:
            freed += remove(entry)
            print(f"Geloescht: .trash/{entry.name}")
        except OSError as exc:
            failed = True
            print(f"Fehler beim Loeschen von .trash/{entry.name}: {exc}")
    return freed, failed


def main() -> int:
    cache = Path(os.environ.get("PLUGIN_CLEANUP_CACHE") or DEFAULT_CACHE)
    installed_file = Path(os.environ.get("PLUGIN_CLEANUP_INSTALLED") or DEFAULT_INSTALLED)
    trash = Path(os.environ.get("PLUGIN_CLEANUP_TRASH") or DEFAULT_TRASH)
    print(f"Plugin-Aufraeumer {time.strftime('%Y-%m-%d %H:%M:%S')}")
    installed = load_installed(installed_file, cache)
    freed, failed = 0, False
    if installed is None:
        failed = True
        print(f"Fehler: {installed_file} nicht lesbar oder ohne Eintrag unter "
              f"{cache}; keine Fassung geloescht")
    else:
        freed, failed = clean_versions(cache, installed)
    t_freed, t_failed = clean_trash(trash)
    freed += t_freed
    failed = failed or t_failed
    print(f"Freigegeben: {freed / 1_000_000:.1f} MB")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
