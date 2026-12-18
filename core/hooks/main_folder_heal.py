#!/usr/bin/env python3
"""Hauptordner-Nachziehen: inhaltsgleiche unversionierte Dateien beiseitelegen (#1121).

`git merge --ff-only` scheitert, sobald am Zielpfad einer eingehenden Datei eine
unversionierte (auch ignorierte) Datei liegt, selbst wenn sie byteweise gleich ist.
`heal_untracked` prueft vor dem Merge genau diese Faelle:

- Alle gleich (regulaere Datei, gleiches Ausfuehrbit, gleiche Roh-Bytes): sie werden
  per `os.rename` nach `<git-dir>/agentos-reste/<UTC-Zeit>/<Pfad>` verschoben, nie
  geloescht. Scheitert der Merge endgueltig, holt `restore` sie zurueck, ohne je ein
  vorhandenes Ziel zu ueberschreiben.
- Mindestens eine abweichend (auch Symlink, Verzeichnis im Weg, Datei auf einem
  Elternpfad): nichts wird angefasst, der Grund nennt die Pfade.
- Jeder Fehler beim Pruefen: nichts tun; Git verweigert den Merge dann selbst.

Wirft nie.
"""
from __future__ import annotations

import os
import stat
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

_CHUNK = 200
_MAX_NAMED = 5
_REASON = ("Im Hauptordner liegen nicht versionierte Dateien, die vom neuen Stand abweichen "
           "und deshalb nicht angefasst wurden: ")
_MOVE_REASON = ("Nicht versionierte Dateien im Hauptordner ließen sich nicht beiseitelegen, "
                "deshalb wurde nicht nachgezogen")
_RESTE = "agentos-reste"


def _env() -> dict:
    return dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", SSH_ASKPASS="",
                SSH_ASKPASS_REQUIRE="never", GCM_INTERACTIVE="never")


def _run(args: "list[str]", folder: Path, deadline: float) -> bytes:
    """Rohe git-Ausgabe; Fehler oder Zeitueberschreitung als Ausnahme."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("Zeitbudget erschoepft")
    return subprocess.run(["git", *args], cwd=str(folder), stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, env=_env(),
                          timeout=left, check=True).stdout


def _split(out: bytes) -> "list[str]":
    return [os.fsdecode(p) for p in out.split(b"\0") if p]


def _chunks(items: "list[str]"):
    for i in range(0, len(items), _CHUNK):
        yield items[i:i + _CHUNK]


def _blocking_path(folder: Path, rel: str) -> "str | None":
    """Was am Zielpfad im Weg liegt: ein Elternteil als Datei/Symlink oder der Pfad selbst."""
    parts = rel.split("/")
    for i in range(1, len(parts)):
        parent = "/".join(parts[:i])
        p = folder / parent
        if os.path.islink(p) or (os.path.lexists(p) and not os.path.isdir(p)):
            return parent
        if not os.path.lexists(p):
            return None
    return rel if os.path.lexists(folder / rel) else None


def _untracked(folder: Path, paths: "list[str]", deadline: float) -> "set[str]":
    """Was Git selbst als unversioniert sieht, samt ignorierter Dateien."""
    found: "set[str]" = set()
    for chunk in _chunks(paths):
        found.update(_split(_run(["--literal-pathspecs", "ls-files", "--others", "-z", "--",
                                  *chunk], folder, deadline)))
    return found


def _tree(folder: Path, upstream: str, paths: "list[str]",
          deadline: float) -> "dict[str, tuple[str, str]]":
    """Pfad -> (Modus, Blob-ID) im eingehenden Stand."""
    out: "dict[str, tuple[str, str]]" = {}
    for chunk in _chunks(paths):
        raw = _run(["--literal-pathspecs", "ls-tree", "-r", "-z", upstream, "--", *chunk],
                   folder, deadline)
        for rec in raw.split(b"\0"):
            if rec:
                meta, _, path = rec.partition(b"\t")
                mode, _typ, oid = meta.decode().split(" ")
                out[os.fsdecode(path)] = (mode, oid)
    return out


def _hashes(folder: Path, paths: "list[str]", deadline: float) -> "dict[str, str]":
    """Pfad -> Blob-ID der Roh-Bytes (ohne Filter, also ohne Zeilenende-Umwandlung)."""
    out: "dict[str, str]" = {}
    for chunk in _chunks(paths):
        ids = _run(["hash-object", "--no-filters", "--", *chunk], folder, deadline).split()
        out.update(zip(chunk, (i.decode() for i in ids)))
    return out


def _same_kind(folder: Path, rel: str, mode: str) -> bool:
    """Regulaere Datei mit gleichem Ausfuehrbit wie der eingehende Modus."""
    st = os.lstat(folder / rel)
    if not stat.S_ISREG(st.st_mode) or mode not in ("100644", "100755"):
        return False
    return bool(st.st_mode & 0o100) == (mode == "100755")


def _classify(folder: Path, upstream: str, deadline: float) -> "tuple[list[str], list[str]]":
    """(gleiche, abweichende) unversionierte Dateien am Zielpfad eingehender Dateien."""
    added = _split(_run(["diff", "--name-only", "-z", "--no-renames", "--diff-filter=A",
                         "HEAD", upstream], folder, deadline))
    blockers = {rel: b for rel in added if (b := _blocking_path(folder, rel)) is not None}
    if not blockers:
        return [], []
    found = _untracked(folder, sorted(set(blockers.values())), deadline)
    hits = [rel for rel, b in blockers.items()
            if b in found or any(f.startswith(b + "/") for f in found)]
    plain = [rel for rel in hits if blockers[rel] == rel]
    tree = _tree(folder, upstream, plain, deadline) if plain else {}
    kind = [rel for rel in plain if rel in tree and _same_kind(folder, rel, tree[rel][0])]
    hashes = _hashes(folder, kind, deadline) if kind else {}
    same = [rel for rel in kind if hashes.get(rel) == tree[rel][1]]
    return same, sorted(rel for rel in hits if rel not in same)


def _reason(paths: "list[str]") -> str:
    rest = len(paths) - _MAX_NAMED
    return (_REASON + ", ".join(paths[:_MAX_NAMED])
            + (f" und {rest} weitere" if rest > 0 else ""))


def _stash_dir(gitdir: Path) -> Path:
    """Neuer, eindeutiger Zeitstempel-Ordner unter `<git-dir>/agentos-reste`."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for n in range(100):
        target = gitdir / _RESTE / (stamp if n == 0 else f"{stamp}-{n}")
        try:
            target.mkdir(parents=True)
            return target
        except FileExistsError:
            continue
    raise FileExistsError("kein eindeutiger Ordner unter agentos-reste")


def _move_aside(folder: Path, same: "list[str]",
                gitdir: Path) -> "list[tuple[Path, Path]] | None":
    """Gleiche Dateien verschieben; scheitert es mittendrin, alles zurueck und None."""
    moved: "list[tuple[Path, Path]]" = []
    try:
        root = _stash_dir(gitdir)
        for rel in same:
            src, dest = folder / rel, root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.rename(src, dest)
            moved.append((src, dest))
    except Exception:
        restore(moved)
        return None
    return moved


def _put_back(src: Path, dest: Path) -> None:
    """Eine Datei zurueck an ihren Platz, nie ueber ein vorhandenes Ziel."""
    src.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(dest, src)  # scheitert, wenn src schon existiert
    except FileExistsError:
        return  # Ziel belegt: die Kopie bleibt in agentos-reste
    except OSError:
        if not os.path.lexists(src):
            os.rename(dest, src)
        return
    os.unlink(dest)


def _prune(dest: Path) -> None:
    """Leere Ordner unterhalb von agentos-reste entfernen."""
    p = dest.parent
    while p.name != _RESTE and p != p.parent:
        try:
            p.rmdir()
        except OSError:
            return
        p = p.parent


def restore(moved: "list[tuple[Path, Path]]") -> None:
    """Verschobene Dateien zurueckschieben, ohne ein vorhandenes Ziel zu ueberschreiben.
    Wirft nie."""
    for src, dest in reversed(moved or []):
        try:
            _put_back(src, dest)
            _prune(dest)
        except Exception:
            pass


def heal_untracked(folder, upstream: str,
                   timeout: float) -> "tuple[str | None, list[tuple[Path, Path]]]":
    """(Grund, verschobene Dateien): Grund gesetzt heisst nicht nachziehen (abweichende
    Dateien oder Verschieben gescheitert); sonst darf der Merge laufen. Wirft nie."""
    try:
        folder = Path(folder)
        deadline = time.monotonic() + timeout
        same, differ = _classify(folder, upstream, deadline)
        if differ:
            return _reason(differ), []
        if not same:
            return None, []
        gitdir = Path(os.fsdecode(_run(["rev-parse", "--absolute-git-dir"], folder,
                                       deadline).strip()))
        moved = _move_aside(folder, same, gitdir)
        return (_MOVE_REASON, []) if moved is None else (None, moved)
    except Exception:
        return None, []
