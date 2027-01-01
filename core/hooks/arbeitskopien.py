#!/usr/bin/env python3
"""Arbeitskopien fertiger Sitzungen entfernen (#1734).

Eine Kopie unter `<Hauptordner>/.claude/worktrees/` geht samt lokalem Zweig nur weg, wenn
ihr Stand ausgeliefert ist (im Standardzweig des Servers enthalten oder ueber einen dorthin
gemergten PR), nichts Ungesichertes darin liegt und niemand sie benutzt. Im Zweifel bleibt
sie, mit Grund. Aufrufe: `workflow.py close-self` und `herdr_selbst_schliessen` (eigene
Kopie, danach verwaiste im selben Projekt), `workflow.py aufraeumen [--dry-run]`.
Abschaltbar mit `worktree: aufraeumen: false` in openspec.yaml. Nur Standardbibliothek.
"""
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

WARTE_ENDE_S = 60.0      # so lange darf die eigene Sitzung zum Beenden brauchen
RUHE_S = 6 * 3600        # juengere Kopien anderer Sitzungen bleiben
TAKT_S = 3600            # verwaiste je Projekt hoechstens stuendlich suchen
REGISTER_S = 900         # wie _STALE_SECONDS in session_singleton_guard.py
_WEG = {".venv", "venv", "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache",
        ".ruff_cache", ".DS_Store"}
_WEG_IGNORIERT = _WEG | {"build", "dist", "DerivedData", ".build", ".next", ".turbo", ".vite",
                         ".svelte-kit", ".parcel-cache", ".wrangler", "coverage", ".coverage",
                         "htmlcov", ".tox", ".eggs"}
# Laufzeitdateien dieses Plugins und seiner Vorgaenger; alles andere in `.claude/` schuetzt.
_LAUFZEIT = re.compile(
    r"\.claude/(?:active_workflow|gate-events\.jsonl|herdr_\w+\.(?:log|json|lock)|issue_claim\.log"
    r"|(?:stop_lock|footer_gate_state|user_override_token|next_suggestion|auftrag)\.json"
    r"|issue_(?:titles|briefs)\.(?:json|json\.lock|log)|scheduled_tasks\.lock"
    r"|(?:context_usage|session-locks|claims|auftrag)/.+)")
_EINSTELLUNGEN = ".claude/settings.local.json"
_MITTENDRIN = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
               "BISECT_LOG", "modules")


class Bleibt(Exception):
    """Grund, warum eine Arbeitskopie stehen bleibt."""


def _git(cwd, *args, timeout=60) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    res = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(cwd), *args],
        capture_output=True, text=True, errors="surrogateescape", timeout=timeout, env=env,
        stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        raise Bleibt(f"git {args[0]}: {(res.stderr.strip().splitlines() or ['Fehler'])[0]}")
    return res.stdout


def _liste(main: Path) -> list:
    """[{worktree, HEAD, branch, locked}] aller Kopien direkt unter `.claude/worktrees/`."""
    ordner, out = main / ".claude" / "worktrees", []
    for block in _git(main, "worktree", "list", "--porcelain").split("\n\n"):
        felder = dict((z.split(" ", 1) + [""])[:2] for z in block.splitlines() if z)
        if felder and Path(felder["worktree"]).parent == ordner:
            out.append(felder)
    return out


def _eintrag(main: Path, kopie: str) -> dict:
    for felder in _liste(main):
        if felder["worktree"] == kopie:
            return felder
    raise Bleibt("keine Arbeitskopie dieses Projekts")


def _hauptordner(cwd) -> Path:
    return Path(_git(cwd, "worktree", "list", "--porcelain").splitlines()[0][len("worktree "):])


def _abgeschaltet(main: Path) -> bool:
    import config_loader
    datei = config_loader.find_config_file(main)
    return datei is not None and re.search(
        r"(?m)^worktree:(?:[ \t]*\{[^}\n]*?|[^\n]*\n(?:(?:[ \t][^\n]*|#[^\n]*)?\n)*?[ \t]+)\baufraeumen:\s*[\"']?(?:false|no|off)\b",
        datei.read_text(encoding="utf-8", errors="replace"), re.I) is not None


def _standardzweig(main: Path) -> str:
    """Name des Standardzweigs, frisch vom Server geholt; ohne Server bleibt alles."""
    if _abgeschaltet(main):
        raise Bleibt("Aufraeumen ist im Projekt abgeschaltet")
    zeile = _git(main, "ls-remote", "--symref", "origin", "HEAD", timeout=20).splitlines()
    treffer = re.match(r"ref: refs/heads/(\S+)\tHEAD", zeile[0] if zeile else "")
    if not treffer:
        raise Bleibt("Standardzweig des Servers unbekannt")
    name = treffer.group(1)
    _git(main, "fetch", "--quiet", "--no-tags", "origin",
         f"+refs/heads/{name}:refs/remotes/origin/{name}")
    return name


def _enthalten(main: Path, sha: str, ziel: str) -> bool:
    try:
        _git(main, "merge-base", "--is-ancestor", sha, ziel)
        return True
    except Bleibt:
        return False


def _pruefe_ausgeliefert(main: Path, sha: str, std: str) -> None:
    if _enthalten(main, sha, f"refs/remotes/origin/{std}"):
        return
    try:  # Squash: der Commit selbst steht nie im Standardzweig, aber im gemergten PR
        res = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/commits/{sha}/pulls"],
                             cwd=main, capture_output=True, text=True, timeout=20)
        prs = json.loads(res.stdout) if res.returncode == 0 else []
        if any(pr["merged_at"] and pr["base"]["ref"] == std
               and (pr["head"]["sha"] == sha or _enthalten(main, sha, pr["head"]["sha"]))
               for pr in prs):
            return
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    raise Bleibt("Stand ist nicht ausgeliefert")


def _gleich(a: Path, b: Path) -> bool:
    """Die Datei `a` liegt inhaltsgleich auch in `b`."""
    if a.is_symlink() or b.is_symlink():
        return a.is_symlink() and b.is_symlink() and os.readlink(a) == os.readlink(b)
    return a.is_file() and b.is_file() and filecmp.cmp(a, b, shallow=False)


def _nur_vom_plugin(datei: Path) -> bool:
    """Die lokalen Einstellungen enthalten nur, was Claude Code und das Plugin selbst eintragen."""
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
        daten.pop("enabledPlugins", None)
        daten.get("env", {}).pop("OPENSPEC_ACTIVE_WORKFLOW", None)
        return all(wert in ({}, []) for wert in daten.values())
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def _laufzeit(kopie: Path, name: str) -> bool:
    if (kopie / name).is_symlink():
        return False
    return bool(_LAUFZEIT.fullmatch(name)) or \
        name == _EINSTELLUNGEN and _nur_vom_plugin(kopie / name)


def _schuetzt(main: Path, kopie: Path, name: str) -> "str | None":
    """Erste Datei unter dem ignorierten `name`, die es nur hier gibt; None = entbehrlich."""
    pfad = kopie / name
    if pfad.name in _WEG or _laufzeit(kopie, name):
        return None
    if pfad.is_dir() and not pfad.is_symlink():
        innen = (_schuetzt(main, kopie, f"{name}/{x.name}") for x in sorted(pfad.iterdir()))
        return next(filter(None, innen), None)
    # Zeigt der Hauptordner per Symlink hierher, ist das kein zweites Exemplar.
    eigen = kopie.resolve() not in (main / name).resolve().parents
    return None if eigen and _gleich(pfad, main / name) else name


def _offen(main: Path, kopie: Path, art: str, name: str) -> "str | None":
    """Was an dieser Statuszeile ungesichert ist; None = entbehrlich."""
    teile = set(name.rstrip("/").split("/"))
    if art == "!!":
        if teile & _WEG_IGNORIERT or name.rstrip("/").endswith((".egg-info", ".pyc")):
            return None
        return _schuetzt(main, kopie, name.rstrip("/"))
    # Versionierte Dateien zaehlen immer, ausser frueher einmal eingecheckten Python-Zwischenstaenden.
    weg = _WEG - {"venv"} if art == "??" else {"__pycache__"}
    return None if teile & weg or art == "??" and _laufzeit(kopie, name) else name


def _pruefe_gesichert(main: Path, kopie: Path) -> None:
    gitdir = Path(_git(kopie, "rev-parse", "--absolute-git-dir").strip())
    if Path(_git(kopie, "rev-parse", "--show-toplevel").strip()) != kopie:
        raise Bleibt("Ordner ist keine eigene Arbeitskopie")
    for name in _MITTENDRIN:
        if (gitdir / name).exists():
            raise Bleibt(f"angefangener Git-Vorgang oder Untermodul ({name})")
    if re.search(r"(?m)^(?:[a-z]|S) ", _git(kopie, "ls-files", "-v")):
        raise Bleibt("Dateien sind von der Aenderungspruefung ausgenommen")
    for zeile in _git(kopie, "ls-files", "-s", "-z").split("\0"):  # status schweigt zu Inhalt darin
        name = zeile.partition("\t")[2]
        if zeile.startswith("160000 ") and (kopie / name).is_dir() and any((kopie / name).iterdir()):
            raise Bleibt(f"Untermodul mit Inhalt: {name}")
    status = _git(kopie, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
                  "--ignored=matching", "--ignore-submodules=none")
    for zeile in filter(None, status.split("\0")):
        offen = _offen(main, kopie, zeile[:2], zeile[3:])
        if offen:
            raise Bleibt(f"ungesichert: {offen}")


def _darin(pfad, kopie: Path) -> bool:
    return isinstance(pfad, str) and (pfad == str(kopie) or pfad.startswith(f"{kopie}/"))


def _lebt(pid) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


def _pruefe_unbenutzt(main: Path, kopie: Path, eigene_pid: int) -> None:
    """Niemand arbeitet darin: Sitzungen von Claude Code, Sitzungsregister, alle Prozesse."""
    for ordner in (Path.home() / ".claude" / "sessions", main / ".claude" / "session-locks"):
        for datei in ordner.glob("*.json"):
            try:
                daten = json.loads(datei.read_text(encoding="utf-8"))
                pid, gesehen = daten.get("pid"), daten.get("last_seen") or 0
                frisch = pid != eigene_pid and time.time() - gesehen < REGISTER_S
                if _darin(daten.get("cwd"), kopie) and (frisch or pid and _lebt(pid)):
                    raise Bleibt("wird benutzt (Sitzung)")
            except FileNotFoundError:
                continue
            except (OSError, ValueError, TypeError, AttributeError) as exc:
                raise Bleibt(f"Sitzungsdatei unlesbar ({datei.name})") from exc
    lsof = shutil.which("lsof") or "/usr/sbin/lsof"
    zeilen = subprocess.run([lsof, "-w", "-d", "cwd", "-Fpcn"], capture_output=True, text=True,
                            errors="replace", timeout=60).stdout.splitlines()
    if f"p{os.getpid()}" not in zeilen or not str(kopie).isascii():  # lsof verfremdet Umlaute
        raise Bleibt("laufende Programme nicht feststellbar")
    programm = ""
    for z in zeilen:
        if z[:1] in ("p", "c"):
            programm = z[1:]
        elif z[:1] == "n" and _darin(z[1:], kopie) and programm != "caffeinate":
            # caffeinate: Wachhalter von Claude Code, ueberlebt die Sitzung um Minuten
            raise Bleibt(f"wird benutzt (laufendes Programm {programm})")


def _ruht_seit(kopie: Path) -> float:
    gitdir = Path(_git(kopie, "rev-parse", "--absolute-git-dir").strip())
    dateien = [kopie, *(gitdir / n for n in ("HEAD", "index", "logs/HEAD", "gitdir"))]
    return time.time() - max(f.stat().st_mtime for f in dateien if f.exists())


def _pruefe_inhalt(main: Path, felder: dict, std: str) -> None:
    if not Path(felder["worktree"]).is_dir():
        raise Bleibt("Ordner fehlt")
    _pruefe_ausgeliefert(main, felder["HEAD"], std)
    _pruefe_gesichert(main, Path(felder["worktree"]))


def _sperre_verwaist(grund: str) -> bool:
    """Sperre von Claude Code, deren Sitzung nicht mehr laeuft (abgestuerzt, hart beendet)."""
    treffer = re.fullmatch(r"claude (?:session|agent) .*\(pid (\d+) start [^()]*\)", grund)
    return treffer is not None and not _lebt(int(treffer.group(1)))


def _entferne(main: Path, felder: dict, std: str, eigene_pid: int = 0, probe=False) -> None:
    """Alle Pruefungen, dann entfernen; wirft Bleibt. `eigene_pid`: die beendete Sitzung."""
    kopie = Path(felder["worktree"])
    sperre = felder.get("locked", "")
    eigene = eigene_pid and f"(pid {eigene_pid} " in sperre
    if "locked" in felder and not eigene and not _sperre_verwaist(sperre):
        raise Bleibt("gesperrt (Sitzung laeuft oder bewusst gehalten)")
    if not eigene_pid and kopie.is_dir() and _ruht_seit(kopie) < RUHE_S:
        raise Bleibt("vor weniger als 6 Stunden benutzt")
    _pruefe_unbenutzt(main, kopie, eigene_pid)
    _pruefe_inhalt(main, felder, std)  # zuletzt: kurz vor dem Loeschen
    if _eintrag(main, str(kopie)) != felder:
        raise Bleibt("hat sich gerade geaendert")
    if probe:
        return
    if "locked" in felder:
        _git(main, "worktree", "unlock", str(kopie))
    _git(main, "worktree", "remove", "--force", str(kopie), timeout=600)
    zweig = felder.get("branch", "")[len("refs/heads/"):]
    if zweig and zweig != std and \
            _git(main, "rev-parse", f"refs/heads/{zweig}").strip() == felder["HEAD"]:
        _git(main, "branch", "-D", "--", zweig)


def _versuch(main: Path, felder: dict, std: str, **kw) -> "str | None":
    """None = entfernt, sonst der Grund; protokolliert Entferntes und die eigene Kopie."""
    try:
        _entferne(main, felder, std, **kw)
        grund = None
    except Bleibt as exc:
        grund = str(exc)
    except Exception as exc:  # noqa: BLE001 — im Zweifel bleibt sie
        grund = f"{type(exc).__name__}: {exc}"
    if not kw.get("probe") and (grund is None or kw.get("eigene_pid")):
        _protokoll(f"{felder['worktree']} {felder['HEAD']} {grund or 'entfernt'}")
    return grund


def _protokoll(zeile: str) -> None:
    pfad = Path.home() / ".openspec" / "arbeitskopien.log"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with open(pfad, "a", encoding="utf-8", errors="replace") as fh:
        fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {zeile}\n")


def aufraeumen(main, probe: bool = False) -> list:
    """[(Pfad, None=entfernt | Grund)] fuer alle Kopien unter `.claude/worktrees/`."""
    main = Path(main)
    kopien = _liste(main)
    try:
        std = _standardzweig(main)
    except (Bleibt, OSError, subprocess.SubprocessError) as exc:
        return [(f["worktree"], str(exc)) for f in kopien]
    return [(f["worktree"], _versuch(main, f, std, probe=probe)) for f in kopien]


def vorschau(cwd) -> "str | None":
    """Zeile fuer close-self; None ausserhalb einer Arbeitskopie."""
    try:
        main = _hauptordner(cwd)
        kopie = _git(cwd, "rev-parse", "--show-toplevel").strip()
        if kopie == str(main):
            return None
        _pruefe_inhalt(main, _eintrag(main, kopie), _standardzweig(main))
        return "wird entfernt, sobald die Sitzung beendet ist"
    except Exception as exc:  # noqa: BLE001 — das Schliessen geht immer weiter
        return f"bleibt ({exc})"


def nach_befehl(cwd: str) -> str:
    """Shell-Befehl fuer das Aufraeumen nach dem Schliessen der eigenen Sitzung (als letzter)."""
    import shlex
    # exec: dash bliebe sonst als Elternprozess in der Kopie stehen und hielte sie.
    return "exec " + shlex.join([sys.executable, str(Path(__file__).resolve()), "nach", cwd,
                                 os.environ.get("CLAUDE_PID", "0")])


def nach_schliessen(cwd: str, pid: int) -> None:
    """Nach dem Ende der Sitzung `pid`: eigene Kopie, dann verwaiste desselben Projekts."""
    import fcntl
    main = _hauptordner(cwd)
    kopie = _git(cwd, "rev-parse", "--show-toplevel").strip()
    os.chdir(main)  # sonst haelt dieser Prozess die Kopie selbst
    ende = time.monotonic() + WARTE_ENDE_S
    while pid > 0 and _lebt(pid) and time.monotonic() < ende:
        time.sleep(0.5)
    if pid > 0 and _lebt(pid):
        _protokoll(f"{kopie} Sitzung laeuft noch, nichts entfernt")
        return
    if pid > 0 and kopie != str(main):
        _versuch(main, _eintrag(main, kopie), _standardzweig(main), eigene_pid=pid)
    marke = Path(_git(main, "rev-parse", "--absolute-git-dir").strip()) / "openspec-aufraeumen"
    alt = not marke.exists() or time.time() - marke.stat().st_mtime > TAKT_S
    with open(marke, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if alt:
            os.utime(marke)
            aufraeumen(main)


def main(args: list) -> int:
    """`aufraeumen [--dry-run]` bzw. intern `nach <Ordner> <PID>`."""
    if args[:1] == ["nach"]:
        nach_schliessen(args[1], int(args[2] or 0))
        return 0
    probe = "--dry-run" in args
    try:
        ergebnis = aufraeumen(_hauptordner(os.getcwd()), probe)
    except (Bleibt, OSError, subprocess.SubprocessError) as exc:
        print(f"aufraeumen: {exc}", file=sys.stderr)
        return 1
    for pfad, grund in ergebnis:
        print(f"BLEIBT {Path(pfad).name}: {grund}" if grund
              else f"{'WUERDE ENTFERNT' if probe else 'ENTFERNT'} {Path(pfad).name}")
    weg = sum(1 for _, grund in ergebnis if not grund)
    print(f"{'WUERDE_ENTFERNT' if probe else 'ENTFERNT'}={weg} BLEIBT={len(ergebnis) - weg}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
