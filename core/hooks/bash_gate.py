#!/usr/bin/env python3
"""
Bash Gate v3 — Consolidated PreToolUse Hook for Bash

Replaces 15 separate hooks with 1. Sequential logic:

1. Stop-Lock → BLOCK
2. Git commands → ALLOW (fast path)
3. Secrets: sensitive file + content output → BLOCK
4. Git Commit gate (configurable required staged files)
5. ALLOW

Project-specific gates (sim_enforcer, build_lock) belong in module hooks.

Exit Codes: 0 = allowed, 2 = blocked
"""

from hook_utils import (
    setup_path, find_project_root, get_tool_input, block, allow,
    get_active_workflow_name, strip_heredoc_bodies,
    SECRETS_SENSITIVE_PATTERNS, SECRETS_ALWAYS_BLOCKED, SECRETS_FREETEXT_FLAGS as _SHARED_FREETEXT_FLAGS,
    git_subcommands, git_head_subcommands, is_git_subcommand, is_pure_git_command,
    framework_disabled, _git_segments, git_runs_foreign_code,
    _is_git_redirect,
    is_stop_locked, stop_lock_state, _STDIN_PAYLOAD,
    SECRETS_STAGING_HINT, secrets_staging_active,
)
setup_path()

import os
import re
import shlex
import sys
from collections import Counter
from pathlib import Path

# --- Defaults (overridable via config.yaml) ---

# Geteilte Muster aus hook_utils (Issue #75): identisch mit secrets_guard.py.
# Die frueheren bash_gate-eigenen Breitmuster `_key`/`_secret` blockierten
# Befehle wegen blosser Dateinamen (tests/test_secret_egress_guard.py).
SENSITIVE_PATTERNS = list(SECRETS_SENSITIVE_PATTERNS)

ALWAYS_BLOCKED_SECRETS = list(SECRETS_ALWAYS_BLOCKED)

CONTENT_OUTPUT_COMMANDS = [
    r"\bcat\b", r"\bhead\b", r"\btail\b", r"\bless\b", r"\bmore\b",
    r"\bsed\b.*-n.*p", r"\bawk\b.*print",
]

# Flags, deren Argument Freitext ist (Commit-Message, PR-/Issue-Body, Feld-
# werte) — nie ein Datei-Pfad. Deren Wert wird bei Datei-Token-Analysen
# uebersprungen (Issue #53). Geteilte Quelle: hook_utils (kein Guard-Drift).
SECRETS_FREETEXT_FLAGS = _SHARED_FREETEXT_FLAGS


# Cloud-Startbaustein und Pin (#522): nur echte Schreibziele —
# Lesen und `python3 .claude/cloud_bootstrap.py --retry` bleiben frei. Ausweg: Override.
CLOUD_GATE_FILE_PATTERNS = [r"(?:^|/)\.claude/(?:cloud_bootstrap\.py|framework_version\.json)$"]


WHITELIST_COMMANDS = [
    "workflow.py", "qa_gate.py",
    "git add", "git commit", "git diff",
    "git status", "git log", "git push",
]

# Credential patterns to detect hardcoded secrets in bash commands
HARDCODED_CREDENTIAL_PATTERNS = [
    (r"sk-ant-[A-Za-z0-9_-]{20,}", "Anthropic API key"),
    (r"sk-[A-Za-z0-9]{20,}", "API key (sk- prefix)"),
    (r"ghp_[A-Za-z0-9]{36}", "GitHub Personal Access Token"),
    (r"xoxb-[A-Za-z0-9-]{20,}", "Slack Bot token"),
    # Strikt gross und mit Wortgrenzen: die Pruefung laeuft mit re.IGNORECASE (#712).
    (r"(?-i:\bAKIA[0-9A-Z]{16}\b)", "AWS Access Key ID"),
    (r"Bearer\s+(?!\$|\{|<)[A-Za-z0-9._~+/=-]{40,}", "hardcoded Bearer token"),
    (r"(?:password|passwd)\s*=\s*['\"][^'\"\$\{<]{8,}['\"]", "hardcoded password"),
    (r"(?:api_key|apikey|api-key)\s*=\s*['\"][^'\"\$\{<]{8,}['\"]", "hardcoded API key"),
]


# --- Config loading ---

def _load_config_values() -> dict:
    try:
        from config_loader import load_config
        return load_config()
    except Exception:
        return {}


# --- Helpers ---

_root = find_project_root()


def _measurement_root() -> Path:
    """Arbeitsbaum, in dem der Commit wirklich passiert — Ziel jedes `git diff`.

    `_root` loest einen Worktree bewusst auf das HAUPTREPO auf. Richtig fuer
    geteilten ZUSTAND (`.claude/workflows/*.json` liegen dort fuer alle
    Sitzungen), falsch fuer eine MESSUNG am Arbeitsbaum: der Commit passiert im
    Worktree, im Hauptrepo ist nichts vorgemerkt. Die Liste kommt leer zurueck,
    `required_staged_files` kann nie greifen — Issue #155, gleiche
    Fehlerklasse wie #96 und #144.

    Pro Aufruf aufgeloest, nicht beim Import: der Worktree-Kontext haengt am CWD.
    """
    try:
        from hook_utils import find_worktree_root
        worktree_root = find_worktree_root()
    except Exception:
        worktree_root = None
    return worktree_root if worktree_root is not None else _root


def _whitelist_matches(command: str, entry: str) -> bool:
    """Ein Whitelist-Eintrag greift nur bei echtem AUFRUF, nicht bei Erwaehnung.

    Zwei Eintragsformen, eine Semantik (Issue #1431):
      * "git <unterbefehl>" -> tokenbasierte git-Erkennung, deckt damit auch
        `git -C /pfad add`, `git -c k=v commit`, `git --no-pager push` ab.
      * alles andere ("workflow.py", "qa_gate.py", Projekt-Whitelist) ->
        Token-Folge im Kommando. Das erste Wort darf als Pfad auftreten
        (`python3 .claude/hooks/workflow.py` trifft "workflow.py"), Folgewoerter
        muessen exakt als eigene Token stehen.

    Unzerlegbares Kommando (kaputte Quotes) -> kein Treffer. Die Whitelist ist
    ein Freigabepfad und ueberspringt State-Integrity und Credential-Pruefung;
    im Zweifel gibt sie deshalb nichts frei (#711).
    """
    parts = entry.split()
    if not parts:
        return False
    if len(parts) == 2 and parts[0] == "git":
        # Bewusst die STRENGE Variante: ein Whitelist-Treffer ueberspringt
        # State-Integrity und Credential-Pruefung. Ueber-Erkennung ist hier die
        # gefaehrliche Richtung — die Zweifels-Regel von is_git_subcommand()
        # darf eine blosse Erwaehnung nicht zum Freifahrtschein machen
        # (`python3 -c "…"  # git commit`).
        return parts[1] in git_head_subcommands(command)
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        return False
    n = len(parts)
    for i in range(len(tokens) - n + 1):
        head = tokens[i]
        if head != parts[0] and not head.endswith("/" + parts[0]):
            continue
        if tokens[i + 1:i + n] == parts[1:]:
            return True
    return False


def _is_whitelisted(command: str) -> bool:
    """Whitelisted nur, wenn JEDES Segment einen Whitelist-Eintrag trifft (#299).

    `git status && sed -i … <state>` ist damit nicht mehr whitelisted. Nicht
    zerlegbare Kommandos (kaputte Quotes) sind nie whitelisted; die uebrigen
    Pruefungen laufen fuer sie normal weiter (#711).
    """
    entries = _whitelist_entries()
    segments = _git_segments(command)
    if segments is None:
        return False
    return bool(segments) and all(_segment_whitelisted(seg, entries) for seg in segments)


def _whitelist_entries() -> list:
    config = _load_config_values()
    return WHITELIST_COMMANDS + config.get("bash_gate", {}).get("whitelist", [])


def _segment_whitelisted(segment: list, entries: list) -> bool:
    return any(_whitelist_matches(shlex.join(segment), allowed) for allowed in entries)


def _split_redirects(seg: list) -> tuple:
    """Schreib-Umleitungsziele und Restsegment ohne Umleitungen (#418).

    `>`, `>>`, `>|`, `&>`, `>&`: Ziel ist das naechste Token, ausser fd-Ziffer,
    `-` und `/dev/null`. Eingabe-Umleitungen und die fd-Ziffer davor (`2>x`)
    fallen nur aus dem Rest, damit `cp a b 2>/dev/null` `b` als letztes behaelt.
    """
    targets, rest, i = [], [], 0
    while i < len(seg):
        tok = seg[i]
        if tok.isdigit() and i + 1 < len(seg) and _is_git_redirect(seg[i + 1]):
            i += 1
            continue
        if _is_git_redirect(tok):
            dest = seg[i + 1] if i + 1 < len(seg) else ""
            if ">" in tok and "<" not in tok and not (
                    dest.isdigit() or dest in ("-", "/dev/null")):
                targets.append(dest)
            i += 2
            continue
        rest.append(tok)
        i += 1
    return targets, rest


def _command_args(rest: list) -> tuple:
    """Kommandowort (ohne Pfad) und Argumente; Praefixe und Freitext raus (#418)."""
    i = 0
    while i < len(rest) and (rest[i] in ("sudo", "command", "env")
                             or re.match(r"^[A-Za-z_]\w*=", rest[i])):
        i += 1
    if i >= len(rest):
        return "", []
    args, skip = [], False
    for tok in rest[i + 1:]:
        if skip:
            skip = False
        elif tok in SECRETS_FREETEXT_FLAGS:
            skip = True
        else:
            args.append(tok)
    return os.path.basename(rest[i]), args


def _positional(args: list, value_flags: tuple = ()) -> list:
    """Nicht-Flag-Argumente; Werte von `value_flags` und Flags fallen weg, `--` beendet Flags."""
    out, skip, only_pos = [], False, False
    for tok in args:
        if skip:
            skip = False
        elif only_pos or not tok.startswith("-") or tok == "-":
            out.append(tok)
        elif tok == "--":
            only_pos = True
        elif tok in value_flags:
            skip = True
    return out


_SHORT_VALUE_LETTERS = {"cp": "St", "mv": "St", "ln": "St", "install": "gmoSt"}
_LONG_VALUE_OPTS = ("suffix", "mode", "owner", "group", "strip-program", "no-preserve", "sparse")


def _target_dir_split(cmd: str, args: list) -> tuple:
    """GNU-getopt fuer cp/mv/ln/install -> `(zielordner, positionale)` (#653).

    Kurzgruppen (`-vt D`, `-tD`, `-sft D`), `--t…[=]D` als Abkuerzung von
    `--target-directory`, Permutation, `--`; Werte anderer Wertoptionen fallen weg.
    """
    letters = _SHORT_VALUE_LETTERS.get(cmd, "St")
    dirs, pos, i, only_pos = [], [], 0, False
    while i < len(args):
        tok, nxt = args[i], (args[i + 1] if i + 1 < len(args) else None)
        i += 1
        if only_pos or not tok.startswith("-") or tok == "-":
            pos.append(tok)
        elif tok == "--":
            only_pos = True
        elif tok.startswith("--"):
            name, eq, val = tok[2:].partition("=")
            is_dir = "target-directory".startswith(name)
            if is_dir or name in _LONG_VALUE_OPTS:
                if not eq and nxt is not None:
                    val, i = nxt, i + 1
                if is_dir and (eq or nxt is not None):
                    dirs.append(val)
        else:
            for k, ch in enumerate(tok[1:], 1):
                if ch in letters:
                    val = tok[k + 1:]
                    if not val and nxt is not None:
                        val, i = nxt, i + 1
                    if ch == "t" and (val or nxt is not None):
                        dirs.append(val)
                    break
    return dirs, pos


def _copy_targets(args: list) -> list:
    """cp/install/ln: letztes Argument, bei `-t DIR` je Quelle `DIR/<basename>`."""
    target_dir = None
    for i, tok in enumerate(args):
        if tok == "-t" and i + 1 < len(args):
            target_dir = args[i + 1]
        elif tok.startswith("--target-directory="):
            target_dir = tok.split("=", 1)[1]
    pos = _positional(args, ("-t", "-m", "-o", "-g", "-S"))
    if target_dir is not None:
        return [os.path.join(target_dir, os.path.basename(p.rstrip("/"))) for p in pos]
    return pos[-1:]


def _target_dir_joined(cmd: str, args: list) -> list:
    """Je Zielordner jeder Schreibweise und Quelle `DIR/<basename>` (#653).

    Ergaenzt `_copy_targets` im Aufrufer, statt es zu aendern.
    """
    dirs, pos = _target_dir_split(cmd, args)
    return [os.path.join(d, os.path.basename(p.rstrip("/"))) for d in dirs for p in pos]


def _target_dir_values(args: list) -> list:
    """Zielordner jeder Schreibweise bis `--`: `-t D`, `-vt D`, `-tD`, `--t…[=]D` (#435 F001).

    Bewusst grob: jede Kurzflag-Gruppe mit `t` (auch `t` als `-S`-Wert) und jede
    Abkuerzung von `--target-directory` zaehlt — im Zweifel wird aufgeloest.
    Ein Flag ohne erkennbaren Wert liefert `""`.
    """
    out = []
    for i, tok in enumerate(args):
        if tok == "--":
            break
        nxt = args[i + 1] if i + 1 < len(args) else ""
        if tok.startswith("--t"):
            out.append(tok.split("=", 1)[1] if "=" in tok else nxt)
        elif re.match(r"-[^-]", tok) and "t" in tok:
            out.append(tok[tok.index("t") + 1:] or nxt)
    return out


def _mv_dir_targets(args: list) -> list:
    """mv: jeder Zielordner jeder Schreibweise als `DIR/<basename>` je Pfad (#435 F001).

    Ergaenzt `_CONFIG_WRITERS["mv"]`, das nur `-t D`/`--target-directory=D` kennt.
    """
    pos = _positional(args, ("-t", "-S"))
    return [os.path.join(d, os.path.basename(p.rstrip("/")))
            for d in _target_dir_values(args) if d for p in pos]


def _sed_targets(args: list) -> list:
    """sed nur In-Place (`-i`, `-ni`, `-i.bak`, `-i ''`, `--in-place[=SUF]`)."""
    inplace = explicit = skip = False
    pos = []
    for tok in args:
        if skip:
            skip = False
        elif tok.startswith("--in-place"):
            inplace = True
        elif tok in ("--expression", "--file"):
            explicit = skip = True
        elif tok.startswith(("--expression=", "--file=")):
            explicit = True
        elif tok.startswith("-") and not tok.startswith("--") and len(tok) > 1:
            for j, ch in enumerate(tok[1:]):
                if ch == "i":
                    inplace = True
                    break
                if ch in "ef":
                    explicit = True
                    skip = j == len(tok) - 2
                    break
        elif tok:
            pos.append(tok)
    if not inplace:
        return []
    return pos if explicit else pos[1:]


def _perl_targets(args: list) -> list:
    """perl nur mit `-i`-Cluster (`-pi`, `-i.bak`); `-e`-Skript wird uebersprungen."""
    inplace = has_e = skip = False
    pos = []
    for tok in args:
        if skip:
            skip = False
        elif tok.startswith("-") and not tok.startswith("--") and len(tok) > 1:
            for j, ch in enumerate(tok[1:]):
                if ch == "i":
                    inplace = True
                    break
                if ch in "eE":
                    has_e = True
                    skip = j == len(tok) - 2
                    break
                if ch in "IMmlx0FCdD":
                    break
        elif tok:
            pos.append(tok)
    if not inplace:
        return []
    return pos if has_e else pos[1:]


def _git_write_targets(args: list) -> list:
    """git checkout/restore/rm/mv: alle Pfadargumente (Branchnamen loesen nie auf die Config auf).

    `-C <pfad>` (auch mehrfach, kumulativ) wird relativen Pfaden vorangestellt (#417).
    """
    pos = _positional(args, ("-C", "-c"))
    if not pos or pos[0] not in ("checkout", "restore", "rm", "mv"):
        return []
    sub = args.index(pos[0])
    cdir = ""
    for i, tok in enumerate(args[:sub]):
        if tok == "-C" and i + 1 < sub:
            cdir = os.path.join(cdir, args[i + 1])
    paths = _positional(args[sub + 1:], ("-s", "--source", "-b", "-B"))
    return [os.path.join(cdir, p) for p in paths] if cdir else paths


_CONFIG_WRITERS = {
    "cp": _copy_targets, "install": _copy_targets, "ln": _copy_targets,
    # mv: Quellen UND Ziel zaehlen; bei `-t DIR` zusaetzlich `DIR/<basename>` (#417).
    "mv": lambda a: list(dict.fromkeys(_positional(a, ("-t", "-S")) + _copy_targets(a))),
    "rm": _positional, "unlink": _positional, "tee": _positional,
    "truncate": lambda a: _positional(a, ("-s", "-r")),
    "touch": lambda a: _positional(a, ("-d", "-t", "-r")),
    "sed": _sed_targets, "perl": _perl_targets, "git": _git_write_targets,
    "dd": lambda a: [t[3:] for t in a if t.startswith("of=")],
    "yq": lambda a: _positional(a) if ("-i" in a or "--inplace" in a) else [],
}


def _config_write_targets(seg: list) -> list:
    """Nur die Tokens, die das Segment beschreibt, ersetzt, entfernt oder verlinkt (#418).

    Lese-Quellen zaehlen nie. Leere Tokens (`sed -i ''`) fallen weg, sonst
    traefe die Aufloesung die Basis selbst.
    """
    targets, rest = _split_redirects(seg)
    cmd, args = _command_args(rest)
    writer = _CONFIG_WRITERS.get(cmd)
    if writer is not None:
        targets += writer(args)
    if cmd == "mv":
        targets += [t for t in _mv_dir_targets(args) if t not in targets]
    if cmd in _SHORT_VALUE_LETTERS:
        targets += [t for t in _target_dir_joined(cmd, args) if t not in targets]
    return [t for t in targets if t]


def _cd_bases(seg: list, bases: list, cwd: Path) -> list:
    """Basis nach `cd`/`pushd` nachfuehren (#418).

    Nicht aufloesbar (`cd $X`, `cd -`, `cd` ohne Ziel, Glob, Backtick, `popd`):
    alte Basis UND cwd bleiben im Spiel — kein neuer Block-Grund.
    """
    args = [a for a in seg[1:] if not a.startswith("-")]
    target = args[0] if args else ""
    if seg[0] == "popd" or not target or any(ch in target for ch in "$`*?["):
        return list(dict.fromkeys(bases + [cwd]))
    return [(b / os.path.expanduser(target)).resolve() for b in bases]


def _segment_write_targets(segments: list, cwd: Path):
    """Je Schreib-Segment `(basen, ziele)`; Basis ueber `cd`/`pushd`/`popd` nachgefuehrt (#418, #417).

    Gemeinsame Zielerkennung fuer 1b (wirksame Config) und 1c (Haupt-Ordner).
    Segmente ohne Schreibziel fallen weg. Fehler in einem Segment beenden die
    Aufzaehlung (fail-open beim Aufrufer).
    """
    bases = [cwd]
    for seg in segments:
        if seg[0] in ("cd", "pushd", "popd"):
            bases = _cd_bases(seg, bases, cwd)
            continue
        targets = _config_write_targets(seg)
        if targets:
            yield bases, targets, seg


def _dir_removal_targets(cmd: str, args: list) -> list:
    """Pfade, die `rm`/`mv`/`git rm|mv|checkout|restore` samt Inhalt entfernt,
    wegbewegt oder ueberschreibt (#473 F002).

    Beim Verschieben nur die Quellen: `mv x .claude` legt etwas IN den Ordner,
    das ist kein Entfernen.
    """
    if cmd == "rm":
        return _positional(args)
    if cmd == "mv":
        dirs, pos = _target_dir_split("mv", args)
        return pos if dirs else pos[:-1]
    if cmd == "git":
        paths = _git_write_targets(args)
        sub = _positional(args, ("-C", "-c"))[:1]
        return paths[:-1] if sub == ["mv"] else paths
    return []


def _lexical_path(base: Path, token: str) -> str:
    """Absoluter Pfad, nur der Elternordner aufgeloest (#473 F002).

    Der letzte Bestandteil bleibt ungeloest: `rm link` entfernt nur den Link,
    nicht dessen Ziel-Ordner.
    """
    norm = os.path.normpath(os.path.abspath(base / os.path.expanduser(token)))
    return os.path.join(os.path.realpath(os.path.dirname(norm)), os.path.basename(norm))


def _removes_config_dir(seg: list, bases: list, protected: list, root: Path) -> bool:
    """`mv|rm|git … <ordner>`: liegt eine vorhandene geschuetzte Config IN dem Ordner? (#473 F002)

    Nur echte Vorfahren innerhalb der Projektwurzel, nie die Wurzel selbst:
    `rm -rf <projekt>` ist kein gezielter Kill-Switch-Umweg, sondern loescht
    Hooks und Repo gleich mit — und ein Block auf `.`/die Wurzel traefe
    alltaegliche Aufraeumbefehle (`git checkout .`, `git restore .`).
    """
    targets = _dir_removal_targets(*_command_args(_split_redirects(seg)[1]))
    if not targets:
        return False
    root_real = os.path.realpath(str(root))
    existing = [os.path.realpath(str(p)) for p in protected if Path(p).exists()]
    for b in bases:
        for t in targets:
            if any(ch in t for ch in "$`*?["):
                continue
            hit = _lexical_path(b, t)
            if hit == root_real or not hit.startswith(root_real + os.sep):
                continue
            if any(p.startswith(hit + os.sep) for p in existing):
                return True
    return False


def _writes_effective_config(segments: list, cwd: Path) -> bool:
    """Schreibt ein Segment auf die WIRKSAME Gate-Config (#410, #418) oder legt
    eine vorrangige an (#473)?

    Geschuetzt = `protected_config_paths(find_project_root())` (im Worktree der
    Hauptordner; ohne Inhalt, Shell-Inhalt ist nicht zuverlaessig lesbar).
    Verglichen werden nur echte Schreibziele, aufgeloest gegen die ueber
    `cd`/`pushd` nachgefuehrte Basis. Die Worktree-Kopie loest auf eine andere
    Datei auf und bleibt frei. `mv|rm|git` auf einen Ordner, der die wirksame
    Config enthaelt (`rm -rf .claude`), zaehlt ebenfalls (#473 F002). Fehler: fail-open.
    """
    protected = None
    try:
        for bases, targets, seg in _segment_write_targets(segments, cwd):
            if protected is None:
                from config_loader import (protected_config_paths, config_path_hit,
                                           user_settings_paths)
                root = find_project_root()
                # #481: persoenliche Claude-Einstellungen (Autonomie-Schalter) dazu
                protected = protected_config_paths(root) + user_settings_paths()
                if not protected:
                    return False
            if any(config_path_hit(b / os.path.expanduser(t), protected)
                   for b in bases for t in targets):
                return True
            if _removes_config_dir(seg, bases, protected, root):
                return True
    except Exception:
        return False
    return False


# #481: Zuweisung an den Autonomie-Schalter. Kommandos, hinter denen Zuweisungen
# stehen duerfen; deren Optionen (`-x`) werden uebersprungen.
_AUTONOMY_ASSIGN_RE = re.compile(r"^OPENSPEC_AUTONOMY\+?=")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
_ASSIGN_CMDS = ("export", "env", "declare", "set", "typeset", "readonly", "local")
_NESTED_SHELLS = ("bash", "sh", "zsh", "dash")


def _assigns_autonomy_env(segments: list, depth: int = 0) -> bool:
    """Setzt ein Segment `OPENSPEC_AUTONOMY` (#481)? Am Segmentanfang (auch hinter
    weiteren Zuweisungen) oder nach export/env/declare/set; `bash -c "…"` eine
    Ebene tief. Lesen (`echo $OPENSPEC_AUTONOMY`) zaehlt nicht. Fehler: fail-open.
    """
    try:
        for seg in segments:
            in_cmd = False
            for tok in seg:
                if _AUTONOMY_ASSIGN_RE.match(tok):
                    return True
                if _ASSIGN_RE.match(tok) or (in_cmd and tok.startswith("-")):
                    continue
                if tok in _ASSIGN_CMDS:
                    in_cmd = True
                    continue
                break
            if depth < 1 and seg and os.path.basename(seg[0]) in _NESTED_SHELLS \
                    and "-c" in seg[:-1]:
                inner = _git_segments(seg[seg.index("-c") + 1]) or []
                if _assigns_autonomy_env(inner, depth + 1):
                    return True
    except Exception:
        return False
    return False


# Bewusste Parallelkopie des Regex aus worktree_write_guard.py (kein geteilter Import).
_WORKTREE_CWD_RE = re.compile(r"^(?P<main>.*)/\.claude/worktrees/(?P<name>[^/]+)")


_ASSIGN_RE = re.compile(r"^[A-Za-z_]\w*=")
# Praefixe vor dem Kommandowort -> Flags, die einen Wert nehmen.
_PROOF_PREFIXES = {
    "sudo": ("-u", "-g", "-C", "-D", "-h", "-p", "-U", "-r", "-t"), "command": (),
    "env": ("-u", "-C", "-S"), "timeout": ("-s", "--signal", "-k", "--kill-after"),
    "nohup": (), "nice": ("-n", "--adjustment"), "stdbuf": ("-i", "-o", "-e"),
    "time": ("-f", "-o"), "exec": ("-a",),
    # #453 (F002, ADR-2): geschlossene Liste erweitert.
    "doas": ("-u", "-C"), "busybox": (), "flock": ("-w", "-E", "--timeout", "--conflict-exit-code"),
    "ionice": ("-c", "-n", "-p", "--class", "--classdata", "--pid"), "setsid": (), "taskset": (), "chronic": (), "builtin": (),
    "xargs": ("-a", "-d", "-E", "-I", "-L", "-n", "-P", "-s", "--arg-file", "--delimiter",
              "--eof", "--replace", "--max-lines", "--max-args", "--max-procs", "--max-chars"),
}


def _skip_prefixes(rest: list) -> tuple:
    """Praefixe (`sudo`, `env`, `timeout 5`, `nice -n 5`, `VAR=…`, …) bis zum Kommandowort.

    Liefert `(rest, zuweisungen)`; die Praefix-Zuweisungen bilden die Kindumgebung (#453 F005).
    `flock DATEI -c CMD` wird zu `sh -c CMD`, `taskset MASKE` und `flock DATEI` ueberspringen
    ein Positionsargument.
    """
    i, local = 0, {}
    while i < len(rest):
        word = os.path.basename(rest[i])
        if _ASSIGN_RE.match(rest[i]):
            name, value = rest[i].split("=", 1)
            local[name] = value
            i += 1
            continue
        if word not in _PROOF_PREFIXES:
            break
        i += 1
        while i < len(rest) and rest[i][:1] == "-" and rest[i] != "-":
            if word == "flock" and rest[i] in ("-c", "--command"):
                return ["sh", "-c"] + rest[i + 1:i + 2], local
            i += 2 if rest[i] in _PROOF_PREFIXES[word] else 1
        if word in ("timeout", "taskset", "flock") and i < len(rest):
            i += 1  # Dauer, CPU-Maske bzw. Lock-Datei
            if word == "flock" and i < len(rest) and rest[i] in ("-c", "--command"):
                return ["sh", "-c"] + rest[i + 1:i + 2], local
    return rest[i:], local


def _proof_path_hit_one(t: str, bases: list, patterns: list) -> bool:
    """Trifft das Ziel normalisiert ODER aufgeloest (Symlinks, ADR 2) ein Muster?"""
    paths = [t] + [str(b / os.path.expanduser(t)) for b in bases]
    if any(re.search(p, os.path.normpath(c).replace(os.sep, "/")) for c in paths for p in patterns):
        return True
    for b in bases:
        try:
            real = str((b / os.path.expanduser(t)).resolve()).replace(os.sep, "/")
        except (OSError, RuntimeError, ValueError):
            continue
        if any(re.search(p, real) for p in patterns):
            return True
    return False


def _writes_cloud_gate_file(segments: list, cwd: Path) -> bool:
    """Schreibt ein Segment Cloud-Baustein oder Pin (#522)? Fehler: fail-open wie 1b."""
    try:
        return any(_proof_path_hit_one(t, bases, CLOUD_GATE_FILE_PATTERNS)
                   for bases, targets, _seg in _segment_write_targets(segments, cwd)
                   for t in targets)
    except Exception:
        return False


# --- Suche ab Wurzel/Home (#462) -------------------------------------------
# Eine Suche ueber die ganze Platte laeuft Stunden und treibt die Maschine in
# Dauerlast (31 h `bfs -S dfs /`). Reine Mustererkennung ohne Modell; ein
# Unterordner (`find ./docs`) bleibt frei.
_SEARCH_BROAD = {"/", "~", "$HOME", "${HOME}", "/home", "/Users", "/root", "/Volumes", "/mnt"}
_FIND_FLAGS = {"-H", "-L", "-P", "-E", "-X", "-x", "-s", "-d"}
_FIND_VALUE_OPTS = {"-S", "-j", "-D", "-f"}
_FD_VALUE_OPTS = ("-e", "-E", "-t", "-d", "-x", "-X", "-j", "-S", "-c",
                  "--extension", "--exclude", "--type", "--max-depth")
_GREP_VALUE_OPTS = ("-e", "-f", "-m", "-A", "-B", "-C", "--include", "--exclude",
                    "--exclude-dir", "--file", "--regexp")
_RG_VALUE_OPTS = ("-e", "-f", "-g", "-t", "-T", "-m", "-A", "-B", "-C", "-j", "--glob",
                  "--type", "--max-count", "--regexp", "--file", "--iglob")


def _is_broad_root(path: str) -> bool:
    p = path.rstrip("/") or "/"
    home = os.path.expanduser("~").rstrip("/")
    return p in _SEARCH_BROAD or (bool(home) and p == home)


def _search_roots(cmd: str, args: list) -> list:
    """Suchwurzeln eines rekursiven Such-Aufrufs; leer, wenn `cmd` keiner ist."""
    if cmd in ("find", "bfs"):
        roots, skip = [], False
        for tok in args:
            if skip:
                skip = False
            elif tok in _FIND_VALUE_OPTS:
                skip = True
            elif tok in _FIND_FLAGS:
                continue
            elif tok.startswith(("-", "(", "!")) or tok == ",":
                break
            else:
                roots.append(tok)
        return roots
    if cmd in ("fd", "fdfind"):
        return _positional(args, _FD_VALUE_OPTS)[1:]
    if cmd in ("rg", "ag", "ack"):
        pos = _positional(args, _RG_VALUE_OPTS)
    elif cmd in ("grep", "egrep", "fgrep"):
        recursive = any(a in ("--recursive", "--dereference-recursive")
                        or (a.startswith("-") and not a.startswith("--") and re.search(r"[rR]", a))
                        for a in args)
        if not recursive:
            return []
        pos = _positional(args, _GREP_VALUE_OPTS)
    else:
        return []
    has_pattern = any(a in ("-e", "-f", "--regexp", "--file") for a in args)
    return pos if has_pattern else pos[1:]


def _broad_search_hit(scan_cmd: str) -> "str | None":
    """Erstes Such-Kommando, das ab `/`, `~` oder $HOME sucht; sonst None (fail-open)."""
    try:
        for seg in _git_segments(scan_cmd) or []:
            rest, _ = _skip_prefixes(seg)
            if not rest:
                continue
            cmd = os.path.basename(rest[0])
            for root in _search_roots(cmd, rest[1:]):
                if _is_broad_root(root):
                    return f"{cmd} {root}"
    except Exception:
        return None
    return None


# Befehl -> (Kurzbuchstaben, Langformen, Kurz-Wertflags, Lang-Wertflags), bei
# denen der Befehl den Link SELBST ersetzt statt ihm zu folgen (#435).
_LINK_SELF_FLAGS = {
    "touch": ("h", ("--no-dereference",), "dtr", ("--date", "--reference")),
    "ln": ("nT", ("--no-dereference", "--no-target-directory"), "St",
           ("--suffix", "--target-directory")),
    "mv": ("T", ("--no-target-directory",), "St", ("--suffix", "--target-directory")),
}


def _has_flag(args: list, letters: str, longs: tuple, values: str, long_values: tuple) -> bool:
    """Flag gesetzt? Kurz auch in Gruppen (`-sfn`), Langform exakt, bis `--` (#435).

    Nach einem Wertflag in der Gruppe ist der Rest dessen Wert (`-dhello`).
    """
    skip = False
    for tok in args:
        if skip:
            skip = False
        elif tok == "--":
            return False
        elif tok in longs:
            return True
        elif tok in long_values:
            skip = True
        elif re.fullmatch(r"-[A-Za-z]+", tok):
            for j, ch in enumerate(tok[1:]):
                if ch in letters:
                    return True
                if ch in values:
                    skip = j == len(tok) - 2
                    break
    return False


def _link_acting_targets(seg: list) -> list:
    """Tokens, die den Link selbst entfernen, umbenennen oder ersetzen (#435).

    `rm`/`unlink` alle Pfade; Quellen von `mv` und `git rm|mv|checkout|restore`;
    `mv`-Ziel nur mit `-T`, `touch` nur mit `-h`, `ln`-Ziel nur mit `-n`/`-T`.
    Eine Quelle, die zugleich Ziel ist, folgt dem Link und faellt weg.
    `mv`/`ln` mit moeglichem Zielordner-Flag: keine Link-Rolle (F001).
    """
    cmd, args = _command_args(_split_redirects(seg)[1])
    flags = _LINK_SELF_FLAGS.get(cmd)
    on = flags is not None and _has_flag(args, *flags)
    if cmd in ("rm", "unlink"):
        return _positional(args)
    if cmd == "touch":
        return _CONFIG_WRITERS["touch"](args) if on else []
    pos = _positional(args, ("-t", "-S"))
    # Moeglicher Zielordner (`-vt`, `-tD`, `--target…`): keine Link-Rolle (#435 F001).
    to_dir = bool(_target_dir_values(args))
    if cmd == "ln":
        return pos[-1:] if on and len(pos) >= 2 and not to_dir else []
    if cmd not in ("mv", "git") or (cmd == "mv" and to_dir):
        return []
    src = _dir_removal_targets(cmd, args)
    every = _git_write_targets(args) if cmd == "git" else pos
    dest = every[-1:] if len(src) < len(every) else []
    if cmd == "mv" and on and dest:
        return src + dest
    return [s for s in src if s not in dest]


def _link_self_path(base: Path, token: str) -> "str | None":
    """Pfad des Links selbst: Elternordner aufgeloest, letzter Bestandteil roh (#435).

    `None`, wenn der letzte Bestandteil kein normaler Name ist (`L/`, `L/.`,
    `..`) oder ein `..` hinter einem Link steht (`link/../x`: normpath kuerzt
    lexikalisch, das Dateisystem folgt dem Link) — dann gilt `resolve()`.
    """
    plain = os.path.expanduser(token)
    if plain.endswith("/") or os.path.basename(plain) in ("", ".", ".."):
        return None
    hit = _lexical_path(base, token)
    parent = os.path.realpath(os.path.join(str(base), os.path.dirname(plain) or "."))
    return hit if os.path.dirname(hit) == parent else None


def _writes_main_repo(segments: list, cwd: Path) -> "str | None":
    """Schreibziel im Haupt-Ordner, aber ausserhalb des eigenen Worktrees (#417)?

    Nur aktiv, wenn `cwd` in einem Worktree liegt; sonst `None` (Haupt-Ordner-
    Sitzung unveraendert). Fremde Worktrees unter dem Haupt-Ordner bleiben
    gesperrt. Nicht aufloesbare Ziele (`$VAR`, Glob, Backtick) und Fehler:
    fail-open. Liefert das aufgeloeste Ziel oder `None`. Bearbeitet ein Befehl
    einen Link selbst (`rm L`, `mv L x`, `ln -sfn x L`) und ist das Token im
    Segment nicht zugleich folgendes Schreibziel (`rm L > L`), zaehlt der Link,
    nicht sein Ziel (#435; Vorkommen gezaehlt, nicht als Menge).
    """
    try:
        m = _WORKTREE_CWD_RE.match(str(cwd))
        if not m:
            return None
        main_dir = Path(m.group("main")).resolve()
        own = (Path(m.group("main")) / ".claude" / "worktrees" / m.group("name")).resolve()
        for bases, targets, seg in _segment_write_targets(segments, cwd):
            occ, link = Counter(targets), Counter(_link_acting_targets(seg))
            for t in targets:
                if any(ch in t for ch in "$`*?["):
                    continue
                for b in bases:
                    lex = _link_self_path(b, t) if link[t] >= occ[t] else None
                    hit = Path(lex) if lex else (b / os.path.expanduser(t)).resolve()
                    if hit.is_relative_to(main_dir) and not hit.is_relative_to(own):
                        return str(hit)
    except Exception:
        return None
    return None


def _norm_token(token: str) -> str:
    """#545: lexikalisch normalisiert (`//`, `./`, `..`, `~`), kein resolve(); Fehler → roh."""
    try:
        return os.path.normpath(os.path.expanduser(token)).replace(os.sep, "/")
    except (OSError, RuntimeError, ValueError):
        return token


def _is_sensitive(path: str, patterns: list, normalize: bool = False) -> bool:
    """`normalize` (#545): zusaetzlich die normalisierte Schreibweise pruefen, roh bleibt."""
    candidates = (path, _norm_token(path)) if normalize else (path,)
    return any(re.search(p, c, re.IGNORECASE) for p in patterns for c in candidates)


def _matches_file_token(command: str, patterns: list, normalize: bool = False) -> bool:
    """True, wenn eines der Muster auf ein echtes DATEI-Token des Befehls passt.

    Freitext-Argumente von -m/--body/--title/-F (Commit-Messages, PR-/Issue-
    Bodies, grep-Muster hinter diesen Flags) sind keine Datei-Token und werden
    ausgenommen — genau diese Freitexte erzeugten die False-Positives aus #53.

    Sicherheit: Bei verschachtelter Shell (`sh -c "…"`, `eval`) oder shlex-
    Parse-Fehler (kaputte Quotes) faellt die Pruefung auf den bisherigen Roh-
    Scan zurueck — sonst koennte ein Zugriff in quoted Code das Gate umgehen.
    Identisches Muster wie die gleichnamige Funktion in secrets_guard.py
    (kein Guard-Drift).
    """
    if re.search(r"\b(?:ba|z|da|k)?sh\s+-c\b|\beval\b", command):
        return _is_sensitive(command, patterns)
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        return _is_sensitive(command, patterns)
    skip_next = False
    for tok in tokens:
        if skip_next:
            skip_next = False
            continue
        if tok in SECRETS_FREETEXT_FLAGS:
            skip_next = True
            continue
        if tok.startswith("-"):
            continue  # Flag (auch --body=… Attached-Form) — kein Datei-Token
        if _is_sensitive(tok, patterns, normalize):
            return True
    return False


def _references_sensitive_file(command: str, patterns: list) -> bool:
    """Sensibles Muster auf echtem Datei-Token (Issue #53) — siehe _matches_file_token."""
    return _matches_file_token(command, patterns)


def _outputs_content(command: str) -> bool:
    return any(re.search(p, command) for p in CONTENT_OUTPUT_COMMANDS)


def _contains_hardcoded_credentials(command: str, config: dict) -> str | None:
    """Return credential type if command contains a hardcoded secret, else None."""
    # Leere oder fehlende Liste = eingebaute Muster (wie config.yaml es zusagt, #712).
    patterns = (config.get("credentials_guard") or {}).get("patterns") or HARDCODED_CREDENTIAL_PATTERNS
    for pattern, cred_type in patterns:
        if re.search(pattern, command, re.IGNORECASE):
            return cred_type
    return None


def _creates_commit(command: str) -> bool:
    """Erzeugt der Befehl einen Commit, der durch die Commit-Gates muss?

    `git commit` und der Abschluss eines Merges per `git merge --continue` (#355):
    der eine fuehrt intern genau den anderen aus. Ueber-Erkennung (`--continue`
    gehoert zu einem anderen Segment) heisst nur, dass zusaetzlich geprueft wird.
    """
    if is_git_subcommand(command, "commit"):
        return True
    # git akzeptiert eindeutige Praefixe langer Optionen: `--con` == `--continue`
    # (`--co` ist mehrdeutig, `--commit`).
    return (is_git_subcommand(command, "merge")
            and re.search(r"(?<![^\s\"'])--con(?:t(?:i(?:n(?:u(?:e)?)?)?)?)?(?![^\s;&|)\"'])", command) is not None)


# --- Abhaengigkeits-Ordner (Issue #293) ---

DEFAULT_DEPENDENCY_DIRS = [
    "node_modules", ".venv", "venv", "vendor", "bower_components", ".pnpm-store",
]
_DELETE_COMMANDS = frozenset({"rm", "rmdir", "unlink", "rimraf", "trash", "trash-put"})
_PKG_RUNNERS = frozenset({"npx", "pnpx", "bunx"})
_CMD_PREFIXES = frozenset({"sudo", "command", "nice", "nohup", "time", "env", "exec"})


def _dependency_dirs(config: dict) -> "list[str] | None":
    """Konfigurierte Ordnernamen, None wenn der Guard abgeschaltet ist."""
    block_cfg = (config or {}).get("dependency_dir_guard") or {}
    if not isinstance(block_cfg, dict):
        block_cfg = {}
    if block_cfg.get("enabled") is False:
        return None
    dirs = block_cfg.get("dirs", DEFAULT_DEPENDENCY_DIRS)
    return [str(d) for d in dirs] if isinstance(dirs, list) else DEFAULT_DEPENDENCY_DIRS


def _dep_target(arg: str, dirs: "list[str]") -> "str | None":
    """Der Ordner selbst oder sein gesamter Inhalt (`x/`, `x/*`, `x/.`) — nicht tiefer.

    `rm -rf node_modules/.cache` bleibt erlaubt: ein Cache-Reset trifft nicht
    die Abhaengigkeiten. Symlink-Aufloesung ist bewusst NICHT Voraussetzung.
    """
    path = arg.strip("'\"")
    for suffix in ("/*", "/.", "/"):
        while path.endswith(suffix) and len(path) > len(suffix):
            path = path[: -len(suffix)]
    base = path.rsplit("/", 1)[-1]
    return base if base in dirs else None


def _segment_dep_hit(seg: "list[str]", dirs: "list[str]") -> "str | None":
    i = 0
    while i < len(seg) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", seg[i])
                            or seg[i] in _CMD_PREFIXES):
        i += 1
    if i >= len(seg):
        return None
    head = seg[i].rsplit("/", 1)[-1]
    args = seg[i + 1:]
    if head in _PKG_RUNNERS:
        rest = [a for a in args if not a.startswith("-")]
        if rest and rest[0].rsplit("/", 1)[-1].split("@")[0] in ("rimraf", "del-cli", "trash-cli"):
            args = args[args.index(rest[0]) + 1:]
            head = "rimraf"
        else:
            return None
    if head in _DELETE_COMMANDS:
        targets = [a for a in args if not a.startswith("-")]
    elif head == "mv":
        plain = [a for a in args if not a.startswith("-")]
        targets = plain[:-1]  # letzte Angabe ist das Ziel
    elif head == "find" and any(a in ("-delete", "-exec", "-execdir") for a in args):
        targets = []
        for a in args:
            if a.startswith("-") or a in ("(", "!"):
                break
            targets.append(a)
        # `find . -name node_modules -exec rm -rf {} +` / `-delete`
        for k, a in enumerate(args[:-1]):
            if a in ("-name", "-iname", "-path") and _dep_target(args[k + 1], dirs):
                targets.append(args[k + 1])
    else:
        return None
    for t in targets:
        hit = _dep_target(t, dirs)
        if hit:
            return hit
    return None


def _deletes_dependency_dir(command: str, config: dict) -> "str | None":
    """Name des Abhaengigkeits-Ordners, den das Kommando loescht/verschiebt, sonst None."""
    dirs = _dependency_dirs(config)
    if not dirs or not any(d in command for d in dirs):
        return None
    nested = re.search(r"\b(?:ba|z|da|k)?sh\s+-c\b|\beval\b|\bxargs\b", command)
    segments = None if nested else _git_segments(command)
    if segments is None:
        # Verschachtelte Shell / nicht zerlegbar: konservativer Roh-Scan.
        names = "|".join(re.escape(d) for d in dirs)
        m = re.search(
            rf"\b(?:rm|rmdir|unlink|rimraf|trash|mv)\b[^;&|\n]*?(?<![\w.-])({names})(?:/\*?|/\.)?"
            r"(?=$|[\s'\";&|)])",
            command,
        )
        return m.group(1) if m else None
    for seg in segments:
        hit = _segment_dep_hit(seg, dirs)
        if hit:
            return hit
    return None


def _any_override_token() -> bool:
    try:
        from override_token import has_valid_token
        name = get_active_workflow_name()
        return has_valid_token(name) if name else has_valid_token()
    except Exception:
        return False


# --- Main ---

def _starts_session(segments) -> bool:
    """Ruft ein Segment `workflow.py handoff|model-switch … --start` oder `workflow.py chain`
    auf? (#756, #782)"""
    for seg in segments:
        for i, tok in enumerate(seg):
            if not str(tok).endswith("workflow.py"):
                continue
            rest = [str(t) for t in seg[i + 1:]]
            if rest and (rest[0] == "chain" or (rest[0] in ("handoff", "model-switch")
                                                and "--start" in rest)):
                return True
    return False


def _drives_workflow(segments) -> bool:
    """Ruft ein Segment `workflow.py chain`, `handoff … --start` oder `phase` auf? (#774)"""
    if _starts_session(segments):
        return True
    for seg in segments:
        for i, tok in enumerate(seg):
            if str(tok).endswith("workflow.py") and [str(t) for t in seg[i + 1:i + 2]] == ["phase"]:
                return True
    return False


def _handed_over_halt(scan_cmd: str) -> "str | None":
    """Halt-Meldung fuer eine uebergebene Pane (#774), sonst None. Fehler -> None."""
    try:
        if not _drives_workflow(_git_segments(scan_cmd) or []):
            return None
        import workflow  # noqa: PLC0415
        if workflow.own_pane_handed_over():
            return workflow.HANDED_OVER_HALT
    except BaseException:
        pass
    return None


_HERDR_BLOCK = (
    "BLOCKED: Keine zweite Herdr-App auf dem Mac (Geräteregel des PO, #1514).\n"
    "  Kein Testfenster: nicht `HERDR_APP_HOME=… herdr-app up|open|run`, nicht `open -a Herdr`,\n"
    "  nicht `…/Herdr.app/Contents/MacOS/Herdr`.\n"
    "  Erlaubt: `herdr-app check` und `herdr-app shot` vom laufenden Fenster.\n"
    "  Zeigt das Fenster die falsche Ansicht: Beleg „ausstehend“, der Leitstand nennt es dem PO.\n"
    "  Override hebt diese Regel nicht auf."
)


def _opens_herdr(args: list) -> bool:
    """`open -a Herdr` (auch `-na`, `-n -a`, `-a Herdr.app`)?"""
    for i, arg in enumerate(args[:-1]):
        if arg.startswith("-") and not arg.startswith("--") and "a" in arg[1:]:
            name = os.path.basename(args[i + 1].rstrip("/"))
            if name.removesuffix(".app").lower() == "herdr":
                return True
    return False


def _starts_second_herdr(segments) -> bool:
    """Startet ein Segment eine weitere Herdr-App auf dem Mac (#1514)?

    Nur das Kommandowort zaehlt (hinter `env`/`VAR=`-Praefixen); Erwaehnungen in
    Argumenten (`echo`, `grep`, `git commit -m`) bleiben frei. Abseits von macOS nie.
    """
    if (os.environ.get("OPENSPEC_PLATFORM") or sys.platform) != "darwin":
        return False
    for seg in segments:
        rest, local = _skip_prefixes([str(t) for t in seg])
        if not rest:
            continue
        word, args = os.path.basename(rest[0]), rest[1:]
        if word == "herdr-app" and "HERDR_APP_HOME" in local \
                and args[:1] and args[0] in ("up", "open", "run"):
            return True
        if word == "open" and _opens_herdr(args):
            return True
        if rest[0].endswith("Herdr.app/Contents/MacOS/Herdr"):
            return True
    return False


_HC_RUN_BLOCK = (
    "BLOCKED: `hc run --bg … claude` ohne Label `herdr.space` (#1536): die Sitzung fehlt\n"
    "  sonst in der Seitenleiste „Klassisch“. Beide Labels setzen:\n"
    "  `hc run --bg --no-parent --keep --label herdr.space=sp<neu> "
    "--label where=\"<Name> / 1\" --cwd <Pfad> claude \"<Auftrag>\"`"
)


def _hc_run_bg_ohne_label(segments, depth: int = 0) -> bool:
    """Startet ein Segment `hc run --bg … claude` ohne `herdr.space=`-Label (#1536)?

    Nur das Kommandowort zaehlt (hinter `env`/`VAR=`-Praefixen); Erwaehnungen in
    Argumenten (`echo`, `git commit -m`, `gh`) bleiben frei. Hinter `ssh <rechner>`
    wird jedes Argument mit Leerzeichen als eigener Befehl geprueft.
    """
    for seg in segments:
        rest, _ = _skip_prefixes([str(t) for t in seg])
        if not rest:
            continue
        word, args = os.path.basename(rest[0]), rest[1:]
        if word == "hc" and args[:1] == ["run"] and "--bg" in args \
                and any(os.path.basename(a) == "claude" for a in args) \
                and not any("herdr.space=" in a for a in args):
            return True
        if word == "ssh" and depth < 3:
            for arg in args:
                if " " in arg and _hc_run_bg_ohne_label(_git_segments(arg) or [], depth + 1):
                    return True
    return False


_SELBST_LEEREN_BLOCK = (
    "BLOCKED: `hc kill` des eigenen Terminals, während das Selbst-Leeren aussteht (#1676).\n"
    "  SCHLIESSEN=nichts: dieselbe Sitzung setzt im selben Terminal fort; weder `hc kill` "
    "noch einen Bereich schließen (#1312).\n"
    "  Der Helfer leert die Sitzung und sendet den Auftrag; das Terminal bleibt offen."
)


def _kills_own_terminal(segments, own: str) -> bool:
    """`hc kill` mit `$HC_TERMINAL_ID` oder der eigenen Terminal-ID als Ziel (#1676)?"""
    eigen = ("$HC_TERMINAL_ID", "${HC_TERMINAL_ID}", own)
    for seg in segments:
        rest, _ = _skip_prefixes([str(t) for t in seg])
        if rest and os.path.basename(rest[0]) == "hc" and rest[1:2] == ["kill"] \
                and any(a in eigen for a in rest[2:] if not a.startswith("-")):
            return True
    return False


def _selbst_leeren_aussteht(segments) -> bool:
    """#1676: das Selbst-Leeren (Helfer-Marke des laufenden Versuchs) dieser Sitzung steht
    fuer das eigene Terminal aus und der Befehl beendet dieses Terminal. Fail-open."""
    try:
        import herdr_env
        own = herdr_env.hc_terminal()
        if not own or not _kills_own_terminal(segments, own):
            return False
        import herdr_kontext
        sid = str(_STDIN_PAYLOAD.get("session_id")
                  or os.environ.get("CLAUDE_CODE_SESSION_ID") or "").strip()
        helfer = herdr_kontext._zustand(own, sid).get("helfer") if sid else None
        return bool(helfer) and helfer == herdr_kontext._marke(own)
    except BaseException:
        return False


def main():
    tool_input = get_tool_input()
    command = tool_input.get("command", "")
    if not command:
        allow()

    config = _load_config_values()

    # Heredoc-Bodies sind stdin-DATEN, kein Kommandotext (Issues #64/#75):
    # fuer die Muster-Scans (Secrets-Token, Schreibziele) werden sie entfernt.
    # Konservativ: Bodies, die ein Interpreter auf der
    # Oeffner-Zeile ausfuehrt (python/sh/node/...), bleiben im Scan-Text.
    # Der Credentials-Scan (4b) laeuft bewusst weiter auf dem VOLLEN Text —
    # ein hartkodiertes Secret in einem Heredoc (z.B. .env-Schreiben) muss
    # weiterhin auffallen.
    scan_cmd = strip_heredoc_bodies(command)

    # Dieses Gate ist das einzige gemischte: Schritte 1 und 5a sind
    # Workflow-Zwang, Schritte 1a bis 1e, 2, 4, 4b und 4c sind Schutz. Der
    # Projekt-Schalter (#132) nimmt deshalb nur die erste Haelfte raus — ein
    # Schalter, der auch den Secret-Schutz mitnimmt, entfernt still Schutz, den
    # niemand abwaehlen wollte.
    workflow_enforced = not framework_disabled()

    # 1. Stop-lock
    if workflow_enforced and is_stop_locked(_root):
        block(f"BLOCKED: Stop-lock active. {stop_lock_state(_root)[1]}".rstrip())

    # 1a. Uebergabe nur aus der Hauptsitzung (#756): ein Teilagent (`agent_id` in der
    #     Hook-Eingabe) startet keine Sitzung. Gilt ohne Workflow, ohne Override-Ausweg.
    if str(_STDIN_PAYLOAD.get("agent_id") or "").strip() \
            and _starts_session(_git_segments(scan_cmd) or []):
        block("BLOCKED: Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen.")
    # 1a'. Uebergebene Sitzung haelt an (#774): keine Kette, keine Uebergabe mit Start,
    #      kein Phasenwechsel mehr aus einer Pane, die schon uebergeben hat (fail-open).
    _halt = _handed_over_halt(scan_cmd)
    if _halt:
        block(_halt)
    # 1a''. Keine zweite Herdr-App auf dem Mac (#1514): Geraeteregel, ohne Workflow und
    #       ohne Override-Ausweg.
    if _starts_second_herdr(_git_segments(scan_cmd) or []):
        block(_HERDR_BLOCK)
    # 1a'''. Start ohne Fenster nur mit Label herdr.space (#1536): ohne Workflow.
    if _hc_run_bg_ohne_label(_git_segments(scan_cmd) or []):
        block(_HC_RUN_BLOCK)
    # 1a''''. Eigenes Terminal nicht beenden, solange das Selbst-Leeren aussteht (#1676).
    if _selbst_leeren_aussteht(_git_segments(scan_cmd) or []):
        block(_SELBST_LEEREN_BLOCK)

    # 1b. Wirksame Gate-Config (#410): Schutz, kein Workflow-Zwang — gilt ohne
    #     Workflow und vor jedem Schnellweg; Ausweg nur der Override-Token.
    if _writes_effective_config(_git_segments(scan_cmd) or [], Path.cwd()) \
            and not _any_override_token():
        block(
            "BLOCKED: Schreibzugriff auf die wirksame Gate-Config (Kill-Switches) "
            "oder Anlegen einer vorrangigen Config, oder auf die persoenlichen "
            "Claude-Einstellungen (~/.claude/settings*.json, #481).\n"
            "  Aenderungen gehoeren in die Worktree-Kopie und wirken nach dem Merge.\n"
            "  Bewusst gewollt? User tippt 'override'."
        )
    # 1b'. Autonomie-Schalter (#481): Claude gibt sich die Autonomie nicht selbst.
    if _assigns_autonomy_env(_git_segments(scan_cmd) or []) and not _any_override_token():
        block(
            "BLOCKED: Zuweisung an OPENSPEC_AUTONOMY (Autonomie-Schalter, #481).\n"
            "  Den Schalter setzt der User in ~/.claude/settings.json unter env.\n"
            "  Bewusst gewollt? User tippt 'override'."
        )

    # 1b''. Cloud-Baustein und Pin (#522): Schutz, kein Workflow-Zwang.
    if _writes_cloud_gate_file(_git_segments(scan_cmd) or [], Path.cwd()) \
            and not _any_override_token():
        block(
            "BLOCKED: Schreibzugriff auf .claude/cloud_bootstrap.py oder "
            ".claude/framework_version.json (Cloud-Gates, #522).\n"
            "  Pin und Baustein aendert nur `setup.py <projekt> --cloud-gates|--update`.\n"
            "  Bewusst gewollt? User tippt 'override'."
        )

    # 1c. Haupt-Ordner aus einer Worktree-Sitzung (#417): Schutz vor Split-Brain,
    #     kein Workflow-Zwang — gilt wie 1b ohne Workflow und bei framework_disabled().
    main_hit = _writes_main_repo(_git_segments(scan_cmd) or [], Path.cwd())
    if main_hit and not _any_override_token():
        block(
            "BLOCKED: Schreibzugriff aus dem Worktree in den Haupt-Ordner (Worktree-Pflicht).\n"
            f"  Ziel: {main_hit}\n"
            "  Aenderungen gehoeren in den eigenen Worktree und kommen per Merge an.\n"
            "  Bewusst gewollt? User tippt 'override'."
        )

    # 1e. Suche ab Wurzel/Home (#462): Schutz vor Dauerlast, kein Workflow-Zwang.
    search_hit = _broad_search_hit(scan_cmd)
    if search_hit and not _any_override_token():
        block(
            f"BLOCKED: Suche ueber die ganze Platte ({search_hit}) — Dauerlast-Schutz (#462).\n"
            "  Suche im Projekt (`find ./docs ...`) oder nutze den bekannten Pfad.\n"
            "  Plugin-Skripte (workflow.py, ...) liegen unter\n"
            "  ${CLAUDE_PLUGIN_ROOT}/core/hooks/ bzw. $_H aus dem Setup-Block — nie suchen.\n"
            "  Bewusst gewollt? User tippt 'override'."
        )

    # 2. Git commands fast path
    # Tokenbasiert (Issue #1431). Die alte Form
    #   command.lstrip().startswith("git ") and "git commit" not in command
    # war doppelt zu weit: `git -C /pfad commit` erfuellte BEIDE Bedingungen und
    # beendete den Hook VOR Secrets-Guard, Credential-Pruefung und Commit-Gate.
    # Der Fast Path greift jetzt nur, wenn JEDES Segment ein git-Aufruf ist.
    git_only = is_pure_git_command(command)
    if (
        not git_only
        and not git_subcommands(command)          # nicht zerlegbar (kaputte Quotes)
        and command.lstrip().startswith("git ")
        and "git commit" not in command
        and not git_runs_foreign_code(command)    # Shell-Alias, `-c core.pager=…` (#297)
    ):
        git_only = True  # fail-open: exakt das bisherige Verhalten
    if git_only and not _creates_commit(command):
        allow()

    # 4. Secrets guard
    sensitive_patterns = config.get("secrets_guard", {}).get("sensitive_patterns", SENSITIVE_PATTERNS)
    always_blocked = config.get("secrets_guard", {}).get("always_blocked", ALWAYS_BLOCKED_SECRETS)
    try:
        from config_loader import secrets_guard_patterns  # Zweig-Muster mit Untergrenze (#292)
        sensitive_patterns, always_blocked = secrets_guard_patterns(config)
    except Exception:
        pass

    def _secrets_check(sensitive: list, always: list) -> None:
        if _references_sensitive_file(scan_cmd, sensitive) and _outputs_content(scan_cmd):
            if _references_sensitive_file(scan_cmd, always):
                block("BLOCKED: Secrets guard — sensitive credentials/keys.")
            if not secrets_staging_active():  # Worktree-Marker, OPENSPEC_ENV (#864)
                block(f"BLOCKED: Secrets guard — .env file. {SECRETS_STAGING_HINT}")

    # #292: wirken Zweig-Muster, entscheiden zuerst die Grundmuster allein.
    try:
        from config_loader import secrets_guard_floor
        floor = secrets_guard_floor()
    except Exception:
        floor = None
    if floor is not None:
        _secrets_check(*floor)
    try:
        _secrets_check(sensitive_patterns, always_blocked)
    except Exception as exc:  # fehlerhaftes Muster: blockieren statt Exit 1 (fail-closed)
        block(f"BLOCKED: Secrets guard — Muster nicht auswertbar ({type(exc).__name__}); "
              "secrets_guard-Abschnitt der Config pruefen.")

    # 4b. Hardcoded credentials in command
    if not _is_whitelisted(command):
        cred_type = _contains_hardcoded_credentials(command, config)
        if cred_type:
            block(f"BLOCKED: Hardcoded {cred_type} detected. Use env vars or secrets.env instead.")

    # 4c. Abhaengigkeits-Ordner (#293): Schutz, kein Workflow-Zwang — gilt
    #     auch ohne Workflow. In Worktrees ist node_modules oft ein Symlink auf
    #     den geteilten Ordner; ein `rm -rf` trifft dann alle Sitzungen.
    dep_hit = _deletes_dependency_dir(scan_cmd, config)
    if dep_hit and not _any_override_token():
        block(
            f"BLOCKED: Abhaengigkeits-Ordner '{dep_hit}' wird geloescht oder verschoben.\n"
            "  In Worktrees ist er oft ein Symlink auf den GETEILTEN Ordner im Haupt-Repo —\n"
            "  das Loeschen traefe alle Worktrees und Sitzungen.\n"
            "  Stattdessen in place neu installieren: `npm ci` / `npm install`,\n"
            "  `pnpm install --force`, `pip install --force-reinstall -r requirements.txt`,\n"
            "  `composer install`. Bewusst gewollt? User tippt 'override'.\n"
            "  Ordnerliste: config.yaml -> dependency_dir_guard.dirs (Kill-Switch: enabled: false)."
        )

    # 5. Git commit gate (tokenbasiert, Issue #1431 — Erwaehnung ist kein Aufruf)
    if workflow_enforced and _creates_commit(command):
        import subprocess

        # Gemessen wird im Arbeitsbaum, nicht im Hauptrepo (Issue #155).
        measure_root = _measurement_root()

        # Get staged files
        staged = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=measure_root, capture_output=True, text=True
        )
        staged_list = staged.stdout.strip().splitlines()

        # 5a. Configurable required staged files
        required_files = config.get("pre_commit", {}).get("required_staged_files", [])
        for req_file in required_files:
            if req_file not in staged_list:
                diff = subprocess.run(
                    ["git", "diff", "--name-only", "--", req_file],
                    cwd=measure_root, capture_output=True, text=True
                )
                if diff.stdout.strip():
                    block(f"BLOCKED: {req_file} has unstaged changes. Stage it first.")

    # 6. Allow
    allow()


if __name__ == "__main__":
    main()
