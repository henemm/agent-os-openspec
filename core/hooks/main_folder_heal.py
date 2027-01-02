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
from pathlib import Path, PurePosixPath

_CHUNK = 200
_MAX_NAMED = 5
_REASON = ("Im Hauptordner liegen nicht versionierte Dateien, die vom neuen Stand abweichen "
           "und deshalb nicht angefasst wurden: ")
_MOVE_REASON = ("Nicht versionierte Dateien im Hauptordner ließen sich nicht beiseitelegen, "
                "deshalb wurde nicht nachgezogen")
_RESTE = "agentos-reste"
_SETUP_REASON = ("Im Hauptordner gibt es ungespeicherte Änderungen an versionierten Dateien "
                 "außerhalb von .claude/: ")


def _env() -> dict:
    return dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", SSH_ASKPASS="",
                SSH_ASKPASS_REQUIRE="never", GCM_INTERACTIVE="never")


def _run(args: "list[str]", folder: Path, deadline: float, data: "bytes | None" = None) -> bytes:
    """Rohe git-Ausgabe; Fehler oder Zeitueberschreitung als Ausnahme."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("Zeitbudget erschoepft")
    stdin = {"input": data} if data is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run(["git", *args], cwd=str(folder), stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=_env(), timeout=left, check=True,
                          **stdin).stdout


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


def _stray_pyc(folder: Path, rel: str) -> bool:
    """Regulaere `__pycache__/*.pyc`: auch abweichend beiseitelegbar (#1141)."""
    parts = rel.split("/")
    return (len(parts) > 1 and parts[-2] == "__pycache__" and rel.endswith(".pyc")
            and stat.S_ISREG(os.lstat(folder / rel).st_mode))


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
    same += [rel for rel in plain if rel not in same and _stray_pyc(folder, rel)]
    return same, sorted(rel for rel in hits if rel not in same)


def _reason(paths: "list[str]", prefix: str = _REASON) -> str:
    rest = len(paths) - _MAX_NAMED
    return (prefix + ", ".join(paths[:_MAX_NAMED])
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
                   timeout: float,
                   differing_ok: bool = False) -> "tuple[str | None, list[tuple[Path, Path]]]":
    """(Grund, verschobene Dateien): Grund gesetzt heisst nicht nachziehen (abweichende
    Dateien oder Verschieben gescheitert); sonst darf der Merge laufen. Mit
    `differing_ok` werden auch abweichende Dateien beiseitegelegt (#1559). Wirft nie."""
    try:
        folder = Path(folder)
        deadline = time.monotonic() + timeout
        same, differ = _classify(folder, upstream, deadline)
        if differ and not differing_ok:
            return _reason(differ), []
        same = [*same, *differ]
        if not same:
            return None, []
        gitdir = Path(os.fsdecode(_run(["rev-parse", "--absolute-git-dir"], folder,
                                       deadline).strip()))
        moved = _move_aside(folder, same, gitdir)
        return (_MOVE_REASON, []) if moved is None else (None, moved)
    except Exception:
        return None, []


# --- #1141: Reste eines abgebrochenen Nachziehens (versionierte Dateien) ---------------

_UNSAVED = "Im Hauptordner gibt es ungespeicherte Änderungen an versionierten Dateien"
_REMNANT_REASON = _UNSAVED + ", die nicht als Rest eines abgebrochenen Nachziehens gelten: "
_REMNANT_MOVE_REASON = ("Reste eines abgebrochenen Nachziehens ließen sich nicht sichern, "
                        "deshalb wurde nicht nachgezogen")
_PAGE = 4096
_LOCK_AGE_S = 600


def _all_versions(folder: Path, upstream: str, paths: "list[str]", tree,
                  deadline: float) -> "dict[str, list[tuple[str, str]]]":
    """Pfad -> (Modus, Blob-ID) aller Fassungen in HEAD..upstream, Spitze zuerst; ein
    `git log --raw` je Block statt eines Prozesses je Commit (#1141)."""
    out = {rel: ([tree[rel]] if rel in tree else []) for rel in paths}
    for chunk in _chunks(paths):
        raw = _run(["--literal-pathspecs", "log", "--raw", "--no-abbrev", "--no-renames",
                    "-z", "--diff-merges=first-parent", "--format=", f"HEAD..{upstream}",
                    "--", *chunk], folder, deadline)
        fields = raw.split(b"\0")
        for i, field in enumerate(fields[:-1]):
            meta = field.strip()
            if not meta.startswith(b":"):
                continue
            _om, mode, _oo, oid, _st = meta[1:].decode().split(" ")
            entry, rel = (mode, oid), os.fsdecode(fields[i + 1])
            if rel in out and set(oid) != {"0"} and entry not in out[rel]:
                out[rel].append(entry)
    return out


def _blobs(folder: Path, oids: "list[str]", deadline: float) -> "dict[str, bytes]":
    """Blob-ID -> Inhalt, alle in einem `git cat-file --batch`."""
    if not oids:
        return {}
    raw = _run(["cat-file", "--batch"], folder, deadline,
               ("\n".join(oids) + "\n").encode())
    out: "dict[str, bytes]" = {}
    pos = 0
    for oid in oids:
        end = raw.index(b"\n", pos)
        head = raw[pos:end].split(b" ")
        if len(head) != 3 or head[1] != b"blob":
            raise ValueError("Blob fehlt")
        size = int(head[2])
        out[oid] = raw[end + 1:end + 1 + size]
        pos = end + 2 + size
    return out


def _fitting(folder: Path, rel: str, versions) -> "list[str] | None":
    """Blob-IDs der Fassungen mit passendem Dateityp; None, wenn ohne Vergleich klar."""
    if not versions or not os.path.lexists(folder / rel):
        return None
    oids = [oid for mode, oid in versions if _same_kind(folder, rel, mode)]
    if not oids or not (folder / rel).read_bytes():
        return None
    return oids


def _remnant_kind(folder: Path, rel: str, versions, blobs: "dict[str, bytes]") -> str:
    """voll | anfang | leer | abweichend: Arbeitskopie gegen alle Fassungen aus upstream."""
    if not versions:
        return "abweichend"
    if not os.path.lexists(folder / rel):
        return "leer"
    fitting = [v for v in versions if _same_kind(folder, rel, v[0])]
    if not fitting:
        return "abweichend"
    data = (folder / rel).read_bytes()
    if not data:
        return "leer"
    blobs = [blobs[oid] for _m, oid in fitting]
    if data in blobs:
        return "voll"
    if len(data) % _PAGE == 0 and any(b.startswith(data) for b in blobs):
        return "anfang"
    return "abweichend"


def _remnant_reason(paths: "list[str]") -> str:
    return _reason(paths, _REMNANT_REASON)


def _with_parents(paths: "set[str]") -> "set[str]":
    """Die Pfade samt aller Ordner darueber."""
    return paths | {str(p) for rel in paths for p in PurePosixPath(rel).parents if str(p) != "."}


def changes_overlap(folder, upstream: str, timeout: float) -> bool:
    """True, wenn eine geaenderte versionierte Datei (auch vorgemerkt) auch im eingehenden
    Stand geaendert ist (#1815). Ohne Ueberschneidung laesst `merge --ff-only` sie
    unberuehrt. Wirft nie; nicht messbar gilt als Ueberschneidung."""
    try:
        folder = Path(folder)
        deadline = time.monotonic() + timeout
        names = ["diff", "--name-only", "-z", "--no-renames"]
        local = {*_split(_run([*names, "HEAD"], folder, deadline)),
                 *_split(_run([*names, "--cached"], folder, deadline))}
        incoming = set(_split(_run([*names, "HEAD", upstream], folder, deadline)))
        # Auch Ordner gegen Datei: wird aus `d/` eine Datei `d`, loeschte git Vorgemerktes in `d/`.
        return bool(local & _with_parents(incoming) or incoming & _with_parents(local))
    except Exception:
        return True


def _is_pyc(rel: str) -> bool:
    return rel.endswith(".pyc") and "__pycache__" in rel.split("/")


def _classify_remnants(folder: Path, upstream: str, deadline: float,
                       pyc_ok: bool = False,
                       differing_ok: bool = False) -> "tuple[str | None, list[str]]":
    """(Grund, betroffene Pfade): Grund gesetzt heisst blockieren. `pyc_ok` (Zweigwechsel,
    #1550): geaenderte `__pycache__/*.pyc` gelten als Rest und werden mitgesichert."""
    if _run(["diff", "--cached", "--name-only", "-z"], folder, deadline):
        return _UNSAVED, []
    changed = sorted(_split(_run(["diff", "--name-only", "-z", "--no-renames"],
                                 folder, deadline)))
    candidates = set(_split(_run(["diff", "--name-only", "-z", "--no-renames", "HEAD",
                                  upstream], folder, deadline)))
    if not changed:
        return _UNSAVED, []
    if differing_ok:  # ausdrueckliche Option (#1550): alles Geaenderte wird gesichert
        return None, changed
    pyc = [rel for rel in changed if pyc_ok and _is_pyc(rel)]
    if pyc:
        reason, paths = _classify_remnants_rest(folder, upstream, deadline,
                                                [r for r in changed if r not in pyc],
                                                candidates)
        return reason, ([*paths, *pyc] if reason is None else [])
    return _classify_remnants_rest(folder, upstream, deadline, changed, candidates)


def _classify_remnants_rest(folder: Path, upstream: str, deadline: float,
                            changed: "list[str]",
                            candidates: "set[str]") -> "tuple[str | None, list[str]]":
    if not changed:
        return None, []
    outside = [rel for rel in changed if rel not in candidates]
    if outside:
        return _remnant_reason(outside), []
    tree = _tree(folder, upstream, changed, deadline)
    versions = _all_versions(folder, upstream, changed, tree, deadline)
    oids = {oid for rel in changed for oid in (_fitting(folder, rel, versions[rel]) or [])}
    blobs = _blobs(folder, sorted(oids), deadline)
    kinds = {rel: _remnant_kind(folder, rel, versions[rel], blobs) for rel in changed}
    differ = [rel for rel, k in kinds.items() if k == "abweichend"]
    if differ:
        return _remnant_reason(differ), []
    if "voll" not in kinds.values():
        return _remnant_reason(changed), []
    return None, changed


_REPLACED_REASON = _UNSAVED + "; ein Ordner und eine Datei (oder Verknüpfung) sind vertauscht: "


def _replaced(folder: Path, paths: "list[str]") -> "list[str]":
    """Pfade, an denen Datei und Ordner vertauscht sind oder ein Symlink im Elternpfad liegt:
    `checkout` loeschte dort Unversioniertes, Verschieben griffe aus dem Repo hinaus (#1815)."""
    def swapped(rel: str) -> bool:
        block = _blocking_path(folder, rel)
        p = folder / rel
        return block not in (None, rel) or (p.is_dir() and not p.is_symlink())
    return [rel for rel in paths if swapped(rel)]


def restore_remnants(moved: "list[tuple[Path, Path | None]]") -> None:
    """Gesicherte Reste zurueck, aber nur ueber das, was `checkout` dort hinlegte
    (Pfad fehlt oder gleich HEAD). Ziel None: die Datei war geloescht und wird es wieder
    (#1815). Wirft nie."""
    for src, dest in reversed(moved or []):
        try:
            if dest is None and not os.path.lexists(src):
                continue
            if os.path.lexists(src):
                subprocess.run(["git", "--literal-pathspecs", "diff", "--quiet", "HEAD", "--",
                                src.name], cwd=str(src.parent), env=_env(),
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=10, check=True)
            if dest is None:
                os.unlink(src)
                continue
            os.replace(dest, src)
            _prune(dest)
        except Exception:
            pass


def heal_remnants(folder, upstream: str, timeout: float,
                  pyc_ok: bool = False, differing_ok: bool = False) -> "tuple[str | None, list[tuple[Path, Path]]]":
    """(Grund, gesicherte Dateien) fuer geaenderte versionierte Dateien (#1141): sind alle
    nachweislich Reste (voll gleich oder Anfang des upstream-Blobs), werden sie nach
    `agentos-reste` verschoben und per `checkout HEAD` hergestellt. Lokal Geloeschtes
    steht mit Ziel None in der Liste (#1815). Wirft nie; jeder Fehler blockiert wie bisher."""
    moved: "list[tuple[Path, Path]]" = []
    try:
        folder = Path(folder)
        deadline = time.monotonic() + timeout
        reason, paths = _classify_remnants(folder, upstream, deadline, pyc_ok, differing_ok)
        if reason is not None:
            return reason, []
        if swapped := _replaced(folder, paths):
            return _reason(swapped, _REPLACED_REASON), []
        gitdir = Path(os.fsdecode(_run(["rev-parse", "--absolute-git-dir"], folder,
                                       deadline).strip()))
        present = [rel for rel in paths if os.path.lexists(folder / rel)]
        moved = _move_aside(folder, present, gitdir) if present else []
        if moved is None:
            return _REMNANT_MOVE_REASON, []
        moved += [(folder / rel, None) for rel in paths if rel not in present]
        _run(["--literal-pathspecs", "checkout", "HEAD", "--", *paths], folder, deadline)
        return None, moved
    except Exception:
        restore_remnants(moved)
        return (_REMNANT_MOVE_REASON if moved else _UNSAVED), []


def heal_setup_remnants(folder, timeout: float) -> "tuple[str | None, Path | None, list[str]]":
    """(Grund, Patch, Dateien) fuer versionierte Setup-Reste (#1627): liegen alle ungesicherten
    Aenderungen (auch gestagte, geloeschte) unter `.claude/`, wird `git diff --binary HEAD` als
    `setup-reste.patch` nach `agentos-reste` geschrieben und nur diese Pfade per `checkout HEAD`
    zurueckgesetzt. Nie loeschen. Wirft nie; jeder Fehler blockiert wie bisher."""
    try:
        folder = Path(folder)
        deadline = time.monotonic() + timeout
        changed = sorted(_split(_run(["diff", "--name-only", "-z", "--no-renames", "HEAD"],
                                     folder, deadline)))
        if not changed:
            return _UNSAVED, None, []
        outside = [rel for rel in changed if not rel.startswith(".claude/")]
        if outside:
            return _reason(outside, _SETUP_REASON), None, []
        if swapped := _replaced(folder, changed):
            return _reason(swapped, _REPLACED_REASON), None, []
        diff = _run(["diff", "--binary", "--no-renames", "HEAD", "--", *changed], folder, deadline)
        gitdir = Path(os.fsdecode(_run(["rev-parse", "--absolute-git-dir"], folder,
                                       deadline).strip()))
        patch = _stash_dir(gitdir) / "setup-reste.patch"
        patch.write_bytes(diff)
        if patch.stat().st_size != len(diff) or not diff:
            return _REMNANT_MOVE_REASON, None, []
        _run(["--literal-pathspecs", "checkout", "HEAD", "--", *changed], folder, deadline)
        return None, patch, changed
    except Exception:
        return _UNSAVED, None, []


def restore_setup(folder, patch: "Path | None") -> None:
    """Setup-Reste zurueckspielen (Merge gescheitert); der Patch bleibt liegen. Wirft nie."""
    if not patch:
        return
    try:
        subprocess.run(["git", "apply", "--binary", str(patch)], cwd=str(folder), env=_env(),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20, check=True)
    except Exception:
        pass


def heal_stale_lock(folder, timeout: float) -> "Path | None":
    """Verwaiste `index.lock` (aelter als 10 Minuten) nach `agentos-reste` verschieben;
    liefert das neue Ziel oder None. Nur fuer `sync-main`. Wirft nie."""
    try:
        folder = Path(folder)
        gitdir = Path(os.fsdecode(_run(["rev-parse", "--absolute-git-dir"], folder,
                                       time.monotonic() + timeout).strip()))
        lock = gitdir / "index.lock"
        st = os.lstat(lock)
        if not stat.S_ISREG(st.st_mode) or time.time() - st.st_mtime <= _LOCK_AGE_S:
            return None
        dest = _stash_dir(gitdir) / "index.lock"
        os.rename(lock, dest)
        return dest
    except Exception:
        return None
