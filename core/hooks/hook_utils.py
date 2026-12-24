#!/usr/bin/env python3
"""
OpenSpec Framework - Hook Utilities

Shared bootstrap module for all hooks. Handles:
- sys.path setup for same-directory imports
- Common input parsing (tool_input from env or stdin)
- Standardized exit helpers

Usage in any hook:
    from hook_utils import setup_path, get_tool_input, block, allow
    setup_path()
    from config_loader import load_config, find_project_root
"""

try:  # Mindestversion Python 3.10 (#785), vor allen anderen Importen
    import py_version_guard  # noqa: F401
except ImportError:  # Hooks-Ordner nicht im sys.path oder Guard nicht mitkopiert
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    try:
        import py_version_guard  # noqa: F401
    except ImportError:
        pass

import errno
import hashlib
import json
import os
import posixpath
import re
import time
import shlex
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


# --- git-Aufrufform-Erkennung (Issue #1431) --------------------------------
# Ersetzt die naive Teilstring-Pruefung `"git commit" in command`, die in
# BEIDE Richtungen falsch lag: jede Form mit etwas zwischen `git` und dem
# Unterbefehl (`git -C /pfad commit`, `git -c k=v commit`, `git --no-pager
# commit`) rutschte still durch, waehrend die blosse ERWAEHNUNG der Zeichen-
# folge (`grep -rn "git commit"`, `gh issue create --body "... git commit ..."`)
# faelschlich anschlug.
#
# GRUNDHALTUNG (PO-Richtungswechsel nach drei Adversary-Runden): NICHT
# "erkenne ich einen Aufruf? nein -> durchlassen", sondern "bin ich sicher,
# dass hier keiner drinsteckt? nur dann durchlassen". Eine Kommandozeile ist
# beliebig verschachtelbar (Backticks, `$( … )`, Schleifen-Schluesselwoerter,
# `eval`, Heredocs) — wer sie vollstaendig verstehen will, jagt endlos die
# naechste Variante. Drei Faelle:
#
#   1. Zerlegung findet den Aufruf                       -> pruefen
#   2. Zerlegung findet nichts, Kommando sauber zerlegbar -> durchlassen
#   3. Zerlegung findet nichts, Kommando NICHT sicher
#      zerlegbar, Zeichenfolge kommt vor                 -> im Zweifel pruefen
#
# Damit ist die alte Teilstring-Pruefung die Untergrenze: was sie fing, wird
# weiterhin geprueft — ausser das Kommando ist sauber zerlegbar und enthaelt
# nachweislich nur eine Erwaehnung (das behebt den `grep`-Fehlalarm).

_GIT_SHELL_BINARY_RE = re.compile(r"^(?:ba|z|da|k)?sh$")
# Zeichen, die shlex als eigenstaendige Punktuations-Token liefern soll. Der
# Standardsatz von punctuation_chars=True ist "();<>|&"; "\n" und der Backtick
# kommen dazu (s. _git_lex bzw. Adversary-Befund F005).
_GIT_PUNCTUATION = "();<>|&\n`"
_GIT_PUNCTUATION_CHARS = frozenset(_GIT_PUNCTUATION)
# Zeichen, die ein Kommando-Segment BEENDEN. "<" und ">" allein tun das NICHT —
# ein Redirect gehoert zum selben Kommando (`git show x > y` ist EIN Aufruf).
# Prozess-Substitution "<(" beendet es dagegen sehr wohl; deshalb entscheidet
# nicht der ganze Token, sondern ob ein echtes Trenner-Zeichen darin vorkommt.
_GIT_SEPARATOR_CHARS = frozenset("&|;()\n`")
# Trenner-Woerter: Gruppierungszeichen, die shlex nur bei umgebendem
# Whitespace abtrennt.
#
# Bash-Schluesselwoerter (`do`, `then`, `fi`, …) standen hier zwischenzeitlich
# ebenfalls, als Antwort auf Adversary-Befund F006 (`for … do git commit …`).
# Sie sind wieder raus: die Positions-Suche (_git_subcommands_in_segment)
# erledigt denselben Fall allgemeiner, und KEINE Mutation der Schluesselwort-
# Liste konnte danach noch einen Test roten — unfalsifizierbarer Code, der nur
# neue Fehlerquellen mitbringt (ein Dateiname "do" haette Segmente zerrissen).
_GIT_SEPARATOR_WORDS = frozenset({"{", "}", "!"})
# Zeilenfortsetzung: "\" + Zeilenumbruch ist in der Shell schlicht NICHTS —
# sie wird ERSATZLOS entfernt, sie ist kein Trennzeichen. Ohne Normalisierung
# zerfaellt `git \<umbruch> commit` in zwei Segmente; mit einem Leerzeichen als
# Ersatz zerfaellt umgekehrt `gi\<umbruch>t` in zwei Woerter und es bleibt gar
# kein git-Token uebrig (Adversary-Befund F009). Beide Zeilenenden, weil
# `\`+CRLF sonst als maskiertes "\r" ueberlebt und als Unterbefehl gilt.
# Bewusst NICHT betroffen: "\" + Leerzeichen (maskiertes Leerzeichen in einem
# Dateinamen) und jeder andere Backslash. Entfernt wird nur ausserhalb von
# Quotes bzw. (LF) in "…" und nur hinter einem unmaskierten Backslash (#572,
# `_lex_prepare`); `_strip_shell_comments` kopiert Fortsetzungen unveraendert.
_GIT_LINE_CONTINUATIONS = ("\\\r\n", "\\\n")
# git-Vor-Optionen (vor dem Unterbefehl), deren WERT ein eigenes Token ist.
# `--exec-path` gehoert NICHT dazu: laut git(1) `--exec-path[=<path>]`, ein Wert
# nur mit `=` — sonst wuerde `git --exec-path commit` den Unterbefehl schlucken.
_GIT_OPTS_WITH_VALUE = {
    "-c", "-C", "--git-dir", "--work-tree", "--attr-source",
    "--namespace", "--super-prefix", "--config-env",
}
# Shell-Optionen vor `-c`, deren Wert ein eigenes Token ist (#298).
_SHELL_OPTS_WITH_VALUE = {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"}
# Wrapper, die vor `git` stehen duerfen, ohne die Bedeutung zu aendern.
_GIT_COMMAND_PREFIXES = {"sudo", "env", "nice", "command", "time", "nohup"}
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _looks_like_git(token: str) -> bool:
    return token == "git" or token.endswith("/git")


def _repo_aliases() -> "dict[str, str]":
    """Aliase aus der git-Konfiguration des Aufrufverzeichnisses (#281).

    Eine einzige Abfrage (`git config --get-regexp ^alias\\.`), je Prozess
    einmal. Fail-open: jeder Fehler (kein git, kein Repo, Timeout) ergibt {}.
    """
    global _REPO_ALIASES
    if _REPO_ALIASES is None:
        _REPO_ALIASES = {}
        try:
            out = subprocess.run(["git", "config", "--get-regexp", r"^alias\."],
                                 capture_output=True, text=True, timeout=5).stdout
            for line in out.splitlines():
                key, _, value = line.partition(" ")
                _REPO_ALIASES[key[len("alias."):].lower()] = value
        except (OSError, subprocess.SubprocessError):
            pass
    return _REPO_ALIASES


_REPO_ALIASES: "dict[str, str] | None" = None


def _inline_aliases(tokens: "list[str]", i: int) -> "dict[str, str]":
    """`-c alias.<name>=<wert>` zwischen `git` und Unterbefehl (#281)."""
    found: "dict[str, str]" = {}
    while i + 1 < len(tokens) and tokens[i].startswith("-"):
        if tokens[i] == "-c" and tokens[i + 1].lower().startswith("alias."):
            key, _, value = tokens[i + 1].partition("=")
            found[key[len("alias."):].lower()] = value
        i += 2 if tokens[i] in _GIT_OPTS_WITH_VALUE else 1
    return found


def _config_env_aliases(tokens: "list[str]", table: "dict[str, str]") -> "dict[str, str]":
    """`--config-env=alias.<name>=<VAR>` ab einem `git`-Token (#324).

    Wert aus der Zeilen-Tabelle, sonst aus `os.environ`; unauffindbar gilt
    `commit` — dann ist genau dieser Aliasname commit-verdaechtig.
    """
    found: "dict[str, str]" = {}
    after_git = False
    for i, tok in enumerate(tokens):
        after_git = after_git or _looks_like_git(tok)
        if not after_git:
            continue
        if tok.startswith("--config-env="):
            spec = tok[len("--config-env="):]
        elif tok == "--config-env" and i + 1 < len(tokens):
            spec = tokens[i + 1]
        else:
            continue
        key, sep, var = spec.rpartition("=")
        if sep and var and key.lower().startswith("alias."):
            found[key[len("alias."):].lower()] = table.get(var, os.environ.get(var, "commit"))
    return found


def _command_env_aliases(segments: "list[list[str]]") -> "dict[str, str]":
    """Aliase aus git-Umgebungsvariablen, command-weit ueber alle Segmente (#324).

    `GIT_CONFIG_COUNT`/`KEY_<n>`/`VALUE_<n>`, `GIT_CONFIG_PARAMETERS` und
    `--config-env`. Bewusst grosszuegig: jede `VAR=wert`-Zuweisung der Zeile
    zaehlt (Praefix, `env`, `export`, anderes Segment). Fail-open: kaputte
    Eintraege werden ignoriert, nie eine Exception.
    """
    table: "dict[str, str]" = {}
    for tok in (t for seg in segments for t in seg):
        if _ENV_ASSIGN_RE.match(tok):
            name, _, value = tok.partition("=")
            table[name] = value
    found: "dict[str, str]" = {}
    count = table.get("GIT_CONFIG_COUNT", "")
    numeric = count.isascii() and count.isdigit()  # "²" ist isdigit, aber kein int (F001)
    for n in range(min(int(count), len(table)) if numeric else 0):
        key, value = table.get(f"GIT_CONFIG_KEY_{n}"), table.get(f"GIT_CONFIG_VALUE_{n}")
        if key is not None and value is not None and key.lower().startswith("alias."):
            found[key[len("alias."):].lower()] = value
    try:
        params = shlex.split(table.get("GIT_CONFIG_PARAMETERS", ""))
    except ValueError:
        params = []
    for param in params:
        key, sep, value = param.partition("=")
        if sep and key.lower().startswith("alias."):
            found[key[len("alias."):].lower()] = value
    for seg in segments:
        found.update(_config_env_aliases(seg, table))
    return found


def _resolve_alias(sub: str, inline: "dict[str, str]",
                   env_aliases: "dict[str, str] | None" = None) -> str:
    """Alias-Kette zum echten Unterbefehl aufloesen (#281).

    Ergebnis ist das erste Wort des Alias-Werts; ein Shell-Alias (`!...`) bleibt
    als `!<rumpf>` stehen — der Aufrufer behandelt ihn als nicht-reines git und
    zerlegt den Rumpf als eigenes Kommando. Eingebaute Kommandos gewinnen in git
    immer gegen gleichnamige Aliase; `commit` ist daher nie ein Alias-Ziel.
    """
    aliases = {**_repo_aliases(), **(env_aliases or {}), **inline}  # Repo < Env < -c (#324)
    for _ in range(5):
        value = aliases.get(sub.lower()) if sub != "commit" else None
        if value is None:
            return sub
        if value.startswith("!"):
            return value
        try:
            words = shlex.split(value)
        except ValueError:
            return sub
        if not words:
            return sub
        sub = words[0]
    return sub


def _git_subcommand_after(tokens: "list[str]", i: int,
                          env_aliases: "dict[str, str] | None" = None) -> "str | None":
    """Erstes Nicht-Options-Token nach einem `git`-Token (= der Unterbefehl).

    Ein Alias wird zum echten Unterbefehl aufgeloest (#281).
    """
    start = i
    while i < len(tokens):
        tok = tokens[i]
        if _is_git_separator(tok):
            return None  # Kommando endet, bevor ein Unterbefehl kam
        if _is_git_redirect(tok):
            i += 2  # Umleitung + ihr Ziel (`>/dev/null`, `>& 1`) (#304)
            continue
        if tok.isdigit() and i + 1 < len(tokens) and _is_git_redirect(tokens[i + 1]):
            i += 1  # Ziffern-Praefix einer Umleitung (`2>&1` -> `2`, `>&`, `1`)
            continue
        if tok in _GIT_OPTS_WITH_VALUE:
            i += 2  # Vor-Option + ihr Wert (`-C /pfad`, `-c k=v`)
            continue
        if tok.startswith("-"):
            i += 1  # `--no-pager`, `--git-dir=...`, `-p`, ...
            continue
        return _resolve_alias(tok, _inline_aliases(tokens, start), env_aliases)
    return None


# Konfigurationsschluessel, die git beim Aufruf fremden Code ausfuehren lassen (#297).
_GIT_CODE_CONFIG_KEYS = (
    "core.pager", "core.editor", "core.sshcommand", "core.fsmonitor", "core.hookspath",
    "core.askpass", "sequence.editor", "diff.external", "credential.helper",
    "gpg.program", "pager.",
)
# Unterbefehle, die ein Kommando ausfuehren (#297).
_GIT_CODE_SUBCOMMANDS = {"difftool", "mergetool", "filter-branch"}
_GIT_CODE_SUBCOMMAND_PAIRS = {("bisect", "run"), ("submodule", "foreach")}


def _git_runs_foreign_code(tokens: "list[str]", i: int,
                           env_aliases: "dict[str, str] | None" = None) -> bool:
    """Fuehrt dieser git-Aufruf (Unterbefehl-Suche ab Token i) fremden Code aus? (#297)

    Gefaehrliche `-c`-Schluessel, Kommando-Unterbefehle, `rebase --exec` und
    Shell-Aliase. Dann gilt der Aufruf nicht als „reines git“ — Marker-Schutz
    und Secrets-Guard laufen wieder; zusaetzlich blockt dadurch nichts.
    """
    j = i
    while j + 1 < len(tokens) and tokens[j].startswith("-"):
        if tokens[j] == "-c" and tokens[j + 1].lower().startswith(_GIT_CODE_CONFIG_KEYS):
            return True
        j += 2 if tokens[j] in _GIT_OPTS_WITH_VALUE else 1
    sub = _git_subcommand_after(tokens, i, env_aliases)
    if sub is None:
        return False
    if sub.startswith("!") or sub in _GIT_CODE_SUBCOMMANDS:
        return True
    rest = [t for t in tokens[i:] if not _is_git_separator(t)]
    rest = rest[rest.index(sub) + 1:] if sub in rest else []
    if rest and (sub, rest[0]) in _GIT_CODE_SUBCOMMAND_PAIRS:
        return True
    return sub == "rebase" and any(t in ("-x", "--exec") or t.startswith("--exec=") for t in rest)


def git_runs_foreign_code(command: str) -> bool:
    """Fuehrt irgendein git-Aufruf im Kommando fremden Code aus? (#297)"""
    segments = _git_segments(command) or []
    env_aliases = _command_env_aliases(segments)
    return any(
        _git_runs_foreign_code(seg, i + 1, env_aliases)
        for seg in segments
        for i, tok in enumerate(seg) if _looks_like_git(tok)
    )


def _git_subcommand_of_segment(tokens: "list[str]",
                               env_aliases: "dict[str, str] | None" = None) -> "str | None":
    """Unterbefehl EINES Kommando-Segments, wenn `git` ganz vorn steht.

    Streng kopf-gebunden — das ist die Grundlage von `is_pure_git_command`.
    Fuer 'git steckt irgendwo drin' (`xargs … git commit`) dient
    `_git_subcommands_in_segment`.
    """
    i = 0
    while i < len(tokens) and (
        _ENV_ASSIGN_RE.match(tokens[i]) or tokens[i] in _GIT_COMMAND_PREFIXES
    ):
        i += 1
    if i >= len(tokens) or not _looks_like_git(tokens[i]):
        return None
    if _git_runs_foreign_code(tokens, i + 1, env_aliases):
        return None  # fremder Code: nicht „reines git“ (#297)
    return _git_subcommand_after(tokens, i + 1, env_aliases)


def _git_subcommands_in_segment(tokens: "list[str]",
                                env_aliases: "dict[str, str] | None" = None) -> "list[str]":
    """Unterbefehle zu JEDEM `git`-Token des Segments, nicht nur zum ersten.

    Faengt Wrapper, die wir nicht namentlich kennen (`xargs -I{} git commit`,
    `timeout 5 git commit`). Der Preis ist Ueber-Erkennung bei UNGEQUOTETER
    Erwaehnung (`echo the git commit is broken`) — die sichere Richtung: das
    Gate laeuft zusaetzlich, statt zu fehlen. Eine gequotete Erwaehnung
    (`grep -rn "git commit"`) ist EIN Token und wird hier nicht getroffen.
    """
    out: "list[str]" = []
    for i, tok in enumerate(tokens):
        if _looks_like_git(tok):
            sub = _git_subcommand_after(tokens, i + 1, env_aliases)
            if sub and sub.startswith("!"):
                out.extend(git_subcommands(sub[1:], 1))  # Shell-Alias: Rumpf zerlegen
            elif sub:
                out.append(sub)
    return out


def _shell_c_argument(segment: "list[str]", j: int) -> "str | None":
    """Kommando-Token hinter `-c` einer Shell, Optionen davor uebersprungen (#298, #318).

    `-c` darf in einem Buendel stecken (`-lc`, `-ec`). Werte von `-o`/`-O`/
    `--rcfile`/`--init-file` (auch am Ende eines Buendels: `-eo pipefail`) sind
    kein Kommando, Umleitungen (`2>&1`, `>/dev/null`) ebenfalls nicht. Wie in
    bash ist das Kommando das erste Nicht-Options-Token NACH `-c` (`-c -l "…"`).
    Ein Nicht-Options-Token ohne vorheriges `-c` ist eine Skriptdatei: dann
    gibt es kein `-c`.
    """
    seen_c = False
    while j < len(segment):
        tok = segment[j]
        if _is_git_redirect(tok):
            j += 2  # Umleitung + Ziel
        elif tok.isdigit() and j + 1 < len(segment) and _is_git_redirect(segment[j + 1]):
            j += 1  # Ziffern-Praefix (`2>&1`)
        elif tok in _SHELL_OPTS_WITH_VALUE:
            j += 2
        elif tok.startswith("--"):
            j += 1  # `--login`, `--noprofile`, `--norc`, `--posix`, …
        elif tok.startswith(("-", "+")) and len(tok) > 1:
            seen_c |= tok[0] == "-" and "c" in tok[1:]
            j += 2 if tok[-1] in "oO" and "c" not in tok else 1  # `-eo pipefail`
        else:
            return tok if seen_c else None
    return None


def _git_nested_subcommands(segment: "list[str]", depth: int) -> "list[str]":
    """Unterbefehle aus verschachtelten Shells (`sh -c "…"`, `eval "…"`)."""
    if depth >= 2:
        return []
    found: "list[str]" = []
    for i, tok in enumerate(segment):
        base = tok.rsplit("/", 1)[-1]
        if _GIT_SHELL_BINARY_RE.match(base):
            nested = _shell_c_argument(segment, i + 1)
            if nested is not None:
                found.extend(git_subcommands(nested, depth + 1))
        elif base == "eval":
            for nested in segment[i + 1:]:
                found.extend(git_subcommands(nested, depth + 1))
    return found


# Zeichen, nach denen ein `#` am Wortanfang steht (#319).
# `)` fehlt bewusst: nach `$(..)` beginnt kein neues Wort, `$(..)#x` ist Text.
_COMMENT_WORD_START = " \t\r\n;&|("


def _strip_shell_comments(command: str) -> str:
    """Shell-Kommentare entfernen, quote- und escape-bewusst (#319).

    Ein `#` beginnt nur dann einen Kommentar, wenn es ausserhalb von `'…'`,
    `"…"` und `$'…'` steht, nicht durch `\\` maskiert ist und am Wortanfang
    steht (Textanfang oder nach Leerraum/Zeilenumbruch/`; & | (`). Der
    Kommentar reicht bis zum Zeilenende, der Zeilenumbruch bleibt (er trennt
    Befehle). `a#b`, `$#`, `${#x}`, `--grep=#1431`, `-m "x # y"` bleiben.
    Endet der Scan in einem offenen Quote, kommt der Befehl UNVERAENDERT
    zurueck (fail-open, Verhalten wie vorher).
    """
    out: "list[str]" = []
    quote = None  # None, "'", '"' oder "$'"
    word_start = True
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if quote is not None:
            if quote != "'" and ch == "\\":
                out.append(command[i:i + 2])
                i += 2
                continue
            if ch == quote[-1]:
                quote = None
            out.append(ch)
            i += 1
            continue
        if ch == "#" and word_start:
            end = command.find("\n", i)
            i = n if end == -1 else end
            continue
        cont = next((c for c in _GIT_LINE_CONTINUATIONS if command.startswith(c, i)), "")
        if cont:  # Zeilenfortsetzung: aendert den Wortanfang nicht
            out.append(cont)
            i += len(cont)
            continue
        step = 2 if ch == "\\" or command.startswith("$'", i) else 1
        if step == 2 and ch == "$":
            quote = "$'"
        elif ch in "'\"":
            quote = ch
        word_start = step == 1 and ch in _COMMENT_WORD_START
        out.append(command[i:i + step])
        i += step
    return command if quote is not None else "".join(out)


# Sonderzeichen, die gequotet oder maskiert bloßer Wortinhalt sind (#572):
# Operatorzeichen plus Trennwort-Zeichen. Jedes bekommt vor shlex ein eigenes
# Platzhalterzeichen aus der Private Use Area, danach wird es zurueckgebildet.
# Standardblock ab U+E000; enthaelt die Eingabe eines seiner Zeichen, lehnt
# `_git_lex` ab (AC-7), `_git_lex_robust` weicht auf einen freien Block aus.
_LEX_SPECIALS = _GIT_PUNCTUATION + "".join(sorted(_GIT_SEPARATOR_WORDS))
_LEX_BASE = 0xE000


def _lex_maps(base: int) -> "tuple[dict[str, str], dict[str, str]]":
    """(Sonderzeichen -> Platzhalter, Platzhalter -> Sonderzeichen) ab `base`."""
    placeholder = {ch: chr(base + i) for i, ch in enumerate(_LEX_SPECIALS)}
    return placeholder, {ph: ch for ch, ph in placeholder.items()}


_LEX_PLACEHOLDER, _LEX_ORIGINAL = _lex_maps(_LEX_BASE)


def _lex_free_base(command: str) -> "int | None":
    """Ersten Platzhalterblock, dessen Zeichen in `command` nicht vorkommen (F001)."""
    used, size = set(command), len(_LEX_SPECIALS)
    if not used.intersection(_LEX_ORIGINAL):
        return _LEX_BASE
    for base in range(0xF0000, 0x10FFFE - size, size):  # Supplementary PUA
        if not any(chr(base + i) in used for i in range(size)):
            return base
    return None


class _QuotedWord(str):
    """Token mit gequotetem/maskiertem Sonderzeichen: nie Trenner, nie Umleitung (#572)."""


def _lex_prepare(command: str, base: int = _LEX_BASE) -> "str | None":
    """Befehl fuer shlex aufbereiten, quote- und escape-bewusst wie bash (#572).

    Ausserhalb von Quotes: `\\`+LF/CRLF faellt weg, `\\\\` bleibt ein Paar,
    `\\`+Sonderzeichen wird `\\`+Platzhalter. In `"…"`: `\\`+LF faellt weg, `\\X`
    bleibt ein Paar. In `'…'`/`$'…'` gibt es keine Fortsetzung. Gequotete
    Sonderzeichen werden Platzhalter. `$'` oeffnet nur ausserhalb von Quotes.
    None bei offenem Quote am Ende oder Zeichen des Blocks `base` in der Eingabe.
    """
    placeholder, original = _lex_maps(base)
    if any(ph in command for ph in original):
        return None
    out: "list[str]" = []
    quote = None  # None, "'", '"' oder "$'"
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if ch == "\\" and quote != "'":
            conts = {None: _GIT_LINE_CONTINUATIONS, '"': ("\\\n",)}.get(quote, ())
            cont = next((c for c in conts if command.startswith(c, i)), "")
            if cont:
                i += len(cont)
                continue
            nxt = command[i + 1:i + 2]
            out.append(ch + placeholder.get(nxt, nxt))
            i += 2
            continue
        if quote is None:
            if command.startswith("$'", i):
                quote, ch = "$'", "$'"
            elif ch in "'\"":
                quote = ch
        elif ch == quote[-1]:
            quote = None
        else:
            ch = placeholder.get(ch, ch)
        out.append(ch)
        i += len(ch)
    return None if quote is not None else "".join(out)


def _restore_lex_token(tok: str, original: "dict[str, str] | None" = None) -> str:
    """Platzhalter zurueckbilden; betroffene Token werden `_QuotedWord` (#572)."""
    original = _LEX_ORIGINAL if original is None else original
    if not any(ch in original for ch in tok):
        return tok
    return _QuotedWord("".join(original.get(ch, ch) for ch in tok))


def _lex_tokens(command: str, base: int) -> "list[str] | None":
    """Zerlegen mit Platzhalterblock `base`; Kern von `_git_lex`/`_git_lex_robust`."""
    # Erst Kommentare (enden am Zeilenende, auch nach `\`), dann Fortsetzungen
    # und Platzhalter fuer gequotete/maskierte Sonderzeichen (#572).
    prepared = _lex_prepare(_strip_shell_comments(command), base)
    if prepared is None:
        return None
    lexer = shlex.shlex(prepared, posix=True, punctuation_chars=_GIT_PUNCTUATION)
    lexer.whitespace_split = True
    lexer.whitespace = " \t\r"
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    original = _lex_maps(base)[1]
    return [_restore_lex_token(tok, original) for tok in tokens]


def _git_lex_robust(command: str) -> "list[str] | None":
    """Wie `_git_lex`, aber Platzhalterzeichen in der Eingabe sind Wortinhalt (F001).

    Fuer die Schreib-/Umleitungspruefungen: ein (auch gequotetes) Zeichen aus
    dem Standardblock darf sie nicht abschalten. Offene Quotes bleiben None.
    """
    base = _lex_free_base(command)
    return None if base is None else _lex_tokens(command, base)


def _git_lex(command: str) -> "list[str] | None":
    """Tokenisieren, mit Shell-Trennern als EIGENE Token; None bei kaputten Quotes.

    `shlex.split()` genuegt hier nicht (Adversary-Befunde F001/F002 zu #1431):

      * `cd /tmp&&git commit -m x` — ohne Leerzeichen um den Trenner verklebt
        split() `/tmp&&git` zu EINEM Token; die Verkettung wird unsichtbar.
        Das war eine Verschlechterung gegenueber der alten Teilstring-Pruefung,
        die diesen Fall noch fing.
      * `git status\\ntouch <marker>` — den Zeilenumbruch verschluckt split()
        als gewoehnlichen Whitespace; das angehaengte Kommando verschwand.

    `punctuation_chars` loest beides mit Bordmitteln: shlex liefert
    "&& || ; | & ( )" als eigene Token, unabhaengig von Leerzeichen, und laesst
    Quoting unberuehrt — `-m "a && b"` und mehrzeilige Commit-Messages bleiben
    EIN Token. Der Zeilenumbruch wird zusaetzlich aus dem Whitespace-Satz
    genommen, sonst greift die Whitespace-Regel vor der Punktuations-Regel.
    `commenters` wird geleert, damit `#` wie bei `shlex.split()` normaler Text
    bleibt (sonst wuerde `git log --grep=#1431` abgeschnitten).

    Strikt: ein Zeichen aus dem Standard-Platzhalterblock in der Eingabe gibt
    None (AC-7, Fall 3 in `is_git_subcommand`); `_git_lex_robust` weicht aus.
    """
    return _lex_tokens(command, _LEX_BASE)


def _is_git_redirect(token: str) -> bool:
    """Umleitungs-Token: nur aus `<>&`, mit mindestens einem `<` oder `>`.

    Deckt `>`, `>>`, `<`, `>&`, `&>`, `&>>` und `>|` (#318). Ein einzelnes `&`
    (Hintergrund), `&&`, `|&` und `<(`/`>(` sind KEINE Umleitung.
    """
    if isinstance(token, _QuotedWord):
        return False  # gequotet/maskiert: Wortinhalt (#572)
    return (bool(token) and all(ch in "<>&|" for ch in token)
            and ("<" in token or ">" in token))


def _is_git_separator(token: str) -> bool:
    """Ist das Token ein Kommando-Trenner (und kein Argument)?

    Zwei Sorten:
      * Trenner-WOERTER — Bash-Schluesselwoerter (`do`, `then`, `fi`, …) und
        Gruppierungszeichen. Nur als eigenstaendiges Token, eine gequotete
        Erwaehnung ("do") ist Teil eines groesseren Tokens und faellt nicht auf.
      * Trenner-ZEICHEN — shlex fasst aufeinanderfolgende Punktuationszeichen
        zu einem Token zusammen ("&&", ";\\n", "\\n\\n", "|&", "<("), deshalb
        Zeichen-Pruefung statt Gleichheit. Ein Token muss ausschliesslich aus
        Punktuationszeichen bestehen UND mindestens ein echtes Trenner-Zeichen
        enthalten: ">" / ">>" / "<" sind Redirects und trennen NICHT, "<(" und
        ">(" (Prozess-Substitution) dagegen schon.
    """
    if not token or isinstance(token, _QuotedWord):
        return False  # gequotet/maskiert: Wortinhalt, kein Trenner (#572)
    if token in _GIT_SEPARATOR_WORDS:
        return True
    if _is_git_redirect(token):
        return False  # `>&`, `&>`, `&>>` sind Umleitungen, keine Trenner (#304)
    if not all(ch in _GIT_PUNCTUATION_CHARS for ch in token):
        return False
    return any(ch in _GIT_SEPARATOR_CHARS for ch in token)


def _is_confidently_decomposed(command: str) -> bool:
    """Traut sich die Zerlegung eine vollstaendige Aussage zu?

    Nein, wenn der Lexer scheitert — kaputte oder absichtlich unbalancierte
    Quotes. Genau dieser Fall loest 'im Zweifel pruefen' aus.

    Heredocs (`<<EOF`) standen hier zwischenzeitlich als zweiter Grund. Sie
    sind wieder raus: ihr Rumpf wird mit-tokenisiert, ein `git commit` darin
    findet die Positions-Suche ohnehin (Fall 1), und ein Rumpf mit ungeraden
    Anfuehrungszeichen laesst den Lexer scheitern (Fall 3). Eine Mutation der
    Heredoc-Sonderregel konnte keinen Test roten — sie war wirkungslos.
    """
    return _git_lex(command) is not None


def _git_segments(command: str) -> "list[list[str]] | None":
    """Kommando in Segmente zerlegen; None, wenn nicht verlaesslich zerlegbar.

    Platzhalterzeichen in der Eingabe schalten die Zerlegung nicht ab (F001):
    sonst saehen die Schreibpruefungen in bash_gate kein Segment.
    """
    tokens = _git_lex_robust(command)
    if tokens is None:
        return None
    segments: "list[list[str]]" = [[]]
    for tok in tokens:
        if _is_git_separator(tok):
            segments.append([])
        else:
            segments[-1].append(tok)
    return [s for s in segments if s]


def git_subcommands(command: str, depth: int = 0) -> "list[str]":
    """Alle git-Unterbefehle, die in `command` tatsaechlich AUFGERUFEN werden.

    Erkennt: direkte Form, `-c k=v`, `-C /pfad`, `--no-pager`,
    `--git-dir=… --work-tree=…`, Verkettungen (`x && git commit …`),
    absolute Pfade (`/usr/bin/git commit`) und verschachtelte Shells
    (`bash -c "git commit"`).

    Erkennt NICHT (korrekt so): blosse Erwaehnung in `grep`/`echo`, in
    `--body`/`-m`-Freitext oder in `git log --grep="commit"`.

    Fail-open: ein nicht zerlegbares Kommando (kaputte Quotes) liefert eine
    leere Liste — ein Gate darf daran weder blockieren noch abstuerzen.
    """
    segments = _git_segments(command)
    if segments is None:
        return []
    env_aliases = _command_env_aliases(segments)
    found: "list[str]" = []
    for segment in segments:
        found.extend(_git_subcommands_in_segment(segment, env_aliases))
        found.extend(_git_nested_subcommands(segment, depth))
    return found


def git_head_subcommands(command: str) -> "list[str]":
    """Nur Unterbefehle, bei denen `git` am ANFANG eines Segments steht.

    Strenge Variante ohne Zweifels-Regel — fuer Entscheidungen, bei denen
    Ueber-Erkennung die GEFAEHRLICHE Richtung ist (Whitelist: ein Treffer
    ueberspringt Schutzpruefungen). Unter-Erkennung heisst dort nur, dass
    zusaetzlich geprueft wird.
    """
    segments = _git_segments(command)
    if segments is None:
        return []
    env_aliases = _command_env_aliases(segments)
    return [s for s in (_git_subcommand_of_segment(seg, env_aliases) for seg in segments) if s]


def is_git_subcommand(command: str, subcommand: str) -> bool:
    """Muss dieses Kommando als `git <subcommand>` behandelt werden?

    Nicht "erkenne ich einen Aufruf?", sondern "bin ich sicher, dass keiner
    drinsteckt?" — die drei Faelle stehen oben im Modul-Kommentar. Fall 3 ist
    die Untergrenze: was die alte Teilstring-Pruefung fing, wird weiterhin
    geprueft, sobald die Zerlegung sich keine vollstaendige Aussage zutraut.
    """
    if subcommand in git_subcommands(command):
        return True  # Fall 1
    if _is_confidently_decomposed(command):
        return False  # Fall 2 — behebt den grep-/echo-Fehlalarm
    return f"git {subcommand}" in command  # Fall 3 — im Zweifel pruefen


def is_pure_git_command(command: str) -> bool:
    """True, wenn JEDES Segment des Kommandos ein reiner git-Aufruf ist.

    Fuer Ausnahmen, die 'das ist nur git' voraussetzen: `git commit -m "…"`
    bleibt ausgenommen, `git status && touch <freigabe-marker>` NICHT. Im
    Zweifel (nicht sicher zerlegbar) wird die Ausnahme NICHT gewaehrt.
    """
    if not _is_confidently_decomposed(command):
        return False
    segments = _git_segments(command)
    if not segments:
        return False
    return all(_git_subcommand_of_segment(s) is not None for s in segments)


# AC-Bullet-Start: unindentierte '- ...AC-N...:'-Zeile. Deckt fuenf
# Label-Varianten ab:
#   '- **AC-1:** ...'            (Doppelpunkt innerhalb Bold)
#   '- **AC-1**: ...'            (Doppelpunkt ausserhalb Bold)
#   '- **AC-8 (praezisiert):** ' (Klammer-Zusatz + Doppelpunkt in Bold)
#   '- AC-1: ...'                (ganz ohne Bold)
#   '- **AC-S6-1:** ...'         (Scheiben-Label zwischen 'AC-' und der Zahl,
#                                 z.B. gregor_zwanzig Epic #1703 Scheiben-
#                                 Nummerierung AC-S<Scheibe>-<N>)
# Das optionale '([A-Za-z0-9]+-)?' vor der Zahl deckt den Scheiben-Praefix ab,
# ohne Bestandsformate ('AC-1', 'AC-8 (...)') zu beruehren -- ein Praefix
# erfordert einen eigenen Bindestrich vor der Zahl, ein reines 'AC-12' bleibt
# unveraendert eine einzelne Zahl (Backtracking macht den Praefix optional).
# Optionales Ankreuzkaestchen nach '- ' ('- [ ] **AC-1:** ...', '[x]', '[X]',
# #758) wird erkannt, gehoert aber nicht zu raw (nur Label und Text).
_AC_BULLET_RE = re.compile(r"^-\s+(?:\[[ xX]\]\s+)?\*{0,2}AC-(?:[A-Za-z0-9]+-)?\d+[^:*]*\*{0,2}\s*:")
# Split-Variante: trennt Label (inkl. Klammer-Zusatz) vom Beschreibungstext.
# Konsumiert Bold-Marker auf beiden Seiten des Doppelpunkts.
_AC_SPLIT_RE = re.compile(
    r"^-\s+(?:\[[ xX]\]\s+)?\*{0,2}(AC-(?:[A-Za-z0-9]+-)?\d+[^:*]*?)\*{0,2}\s*:\s*\*{0,2}\s*(.*)$"
)


def extract_ac_entries(content: str) -> "list[tuple[str, str, str]]":
    """Section-gebunden AC-N-Bullets aus '## Acceptance Criteria' extrahieren.

    Liefert (label, description, raw) je Bullet, z.B.
    ("AC-1", "Given ... Then ...", "**AC-1:** Given ... Then ...").
    raw = Original-Bulletzeile (inkl. Soft-Wrap-Fortsetzungen) OHNE fuehrendes
    "- ", damit Konsumenten den unveraenderten Quelltext erhalten koennen.
    Soft-Wrap-Fortsetzungszeilen werden angehaengt, eingerueckte Sub-Bullets
    (z.B. '- Test:') verworfen. Nur Bullets INNERHALB der Section zaehlen --
    weder Fliesstext-Querverweise noch Tabellenzellen noch Vorkommen in
    anderen Sections.

    Section-gebundene State-Machine, 1:1 aus der bisherigen Inline-Logik in
    adversary_dialog.parse_spec_expected_behavior uebernommen; einziger
    Unterschied: Label, Beschreibungstext UND der Original-Rohtext werden
    getrennt zurueckgegeben statt als ein rekonstruierter String.
    """
    lines = content.splitlines()
    in_section = False
    ac_active = False
    entries: "list[list[str]]" = []  # [label, description, raw], mutable fuer Soft-Wrap

    for line in lines:
        stripped = line.strip()
        indented = line[:1].isspace()

        # Section-State pflegen (case-insensitive)
        if re.match(r"^##\s+Expected Behavior", stripped, re.IGNORECASE):
            in_section = False
            ac_active = False
            continue
        if re.match(r"^##\s+Acceptance Criteria", stripped, re.IGNORECASE):
            in_section = True
            ac_active = False
            continue
        # Jede andere H2-Section beendet die aktuelle Section
        if re.match(r"^##\s+", stripped):
            in_section = False
            ac_active = False
            continue

        if not in_section:
            continue

        # AC-Bullet nur INNERHALB der Acceptance-Criteria-Section (unindentiert)
        if not indented and _AC_BULLET_RE.match(stripped):
            raw = re.sub(r"^-\s+(?:\[[ xX]\]\s+)?", "", stripped)  # ohne "- " und Kaestchen
            m = _AC_SPLIT_RE.match(stripped)
            if m:
                label = m.group(1).strip()
                desc = m.group(2).strip()
            else:  # Defensive: sollte nie eintreten (Split ist Superset)
                label = ""
                desc = raw
            entries.append([label, desc, raw])
            ac_active = True
            continue
        # Innerhalb eines offenen AC-Blocks: Sub-Bullet vs. Fortsetzung
        if ac_active and indented:
            if stripped.startswith("-"):
                # Eingerueckter Sub-Bullet (z.B. '- Test:') -> verwerfen
                continue
            if stripped:
                # Fortsetzungszeile (Soft-Wrap) -> an desc UND raw anhaengen
                entries[-1][1] = (entries[-1][1] + " " + stripped).strip()
                entries[-1][2] = (entries[-1][2] + " " + stripped).strip()
            continue
        # Unindentierte Nicht-AC-Zeile beendet einen offenen AC-Block
        if not indented and stripped:
            ac_active = False

    return [(label, desc, raw) for label, desc, raw in entries]


_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Entfernt ANSI-Steuercodes (Farben, Cursor) aus einer Testausgabe (#275).

    Einzige ANSI-Entfernung im Framework: Gates wenden ihre Textmuster erst
    auf den bereinigten Text an, sonst verdeckt z.B. '\\x1b[31mFAIL' das Wort.
    """
    return _ANSI_RE.sub("", text)


# --- Spec-Freeze: Abschnitts-Zerleger und Teil-Hash (#439) ------------------
# Eingefroren ist alles, was NICHT auf dieser Allowlist steht (fail-closed).
# Schluessel = normalisierte H2-Ueberschrift (klein, ab "(" weg, Whitespace
# kollabiert). Exakter Abgleich, kein Praefix: "Known Limitation" bleibt fest.
SPEC_MOVABLE_SECTIONS = frozenset({
    "known limitations", "bekannte einschränkungen",
    "implementation details", "implementierungsdetails",
    "changelog", "test plan", "testplan", "approval", "freigabe",
    "klarstellungen", "clarifications",
})
_SPEC_AC_SECTION = "acceptance criteria"
_SPEC_H2_RE = re.compile(r"^ {0,3}##[ \t](.*)$")
_SPEC_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_SPEC_TEST_LINE_RE = re.compile(r"^[ \t]+- Test:")


def normalize_spec_heading(title: str) -> str:
    """H2-Titel → Schluessel der Alias-Tabelle (#439)."""
    return " ".join(title.lower().split("(", 1)[0].split())


def _spec_fence_flags(lines: "list[str]") -> "list[bool]":
    """Je Zeile: liegt sie in (oder auf der Grenze) einer Code-Fence?

    CommonMark: 0–3 Leerzeichen, >= 3 Backticks/Tilden; geschlossen nur vom
    selben Zeichen mit mindestens derselben Laenge. Eine offene Fence macht
    den Rest der Datei zum Fence-Inhalt.
    """
    flags, open_char, open_len = [], "", 0
    for line in lines:
        m = _SPEC_FENCE_RE.match(line)
        if open_char:
            flags.append(True)
            if m and m.group(1)[0] == open_char and len(m.group(1)) >= open_len \
                    and not m.group(2).strip():
                open_char, open_len = "", 0
            continue
        if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            open_char, open_len = m.group(1)[0], len(m.group(1))
            flags.append(True)
            continue
        flags.append(False)
    return flags


def _spec_frontmatter_end(lines: "list[str]") -> int:
    """Zeilenzahl des Frontmatters (inkl. beider '---'), sonst 0."""
    if not lines or lines[0].rstrip() != "---":
        return 0
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            return i + 1
    return 0


def split_spec_sections(content: str) -> "list[dict]":
    """Zerlegt eine Spec in Abschnitte (#439).

    Liefert Dicts mit `title` (Ueberschriftentext bzw. "(Frontmatter)" /
    "(Kopf)"), `heading` (Ueberschriftenzeile oder ""), `kind`
    ("frontmatter" | "preamble" | "movable" | "frozen" | "ac"), `start`
    (Index der ersten Zeile) und `lines` als Liste (zeile, in_fence).
    Zeilenenden: \\r\\n und einzelnes \\r gelten als \\n (CommonMark).
    """
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    fm_end = _spec_frontmatter_end(lines)
    fences = [False] * fm_end + _spec_fence_flags(lines[fm_end:])
    sections = []
    if fm_end:
        sections.append({"title": "(Frontmatter)", "heading": "", "kind": "frontmatter",
                         "start": 0, "lines": [(l, False) for l in lines[:fm_end]]})
    current = {"title": "(Kopf)", "heading": "", "kind": "preamble",
               "start": fm_end, "lines": []}
    sections.append(current)
    for idx in range(fm_end, len(lines)):
        line, in_fence = lines[idx], fences[idx]
        m = None if in_fence else _SPEC_H2_RE.match(line)
        if m:
            key = normalize_spec_heading(m.group(1))
            kind = ("movable" if key in SPEC_MOVABLE_SECTIONS
                    else "ac" if key == _SPEC_AC_SECTION else "frozen")
            current = {"title": m.group(1).strip(), "heading": line.rstrip(),
                       "kind": kind, "start": idx, "lines": []}
            sections.append(current)
            continue
        current["lines"].append((line, in_fence))
    return sections


def _spec_ac_frozen_lines(lines: "list[tuple[str, bool]]") -> "list[str]":
    """AC-Abschnitt ohne die eingerueckten `- Test:`-Zeilen (#439, #440).

    Beweglich ist ausschliesslich die `- Test:`-Zeile selbst (ausserhalb
    einer Fence). Jede andere Zeile bleibt eingefroren — auch tiefer
    eingerueckte Folgezeilen: keine Fortsetzungslogik, keine Woerterliste
    (fail-closed, #440).
    """
    return [line for line, in_fence in lines
            if in_fence or not _SPEC_TEST_LINE_RE.match(line)]


def frozen_spec_sha256(content: str) -> str:
    """SHA-256 nur ueber den freigegebenen (eingefrorenen) Teil der Spec (#439).

    Bewegliche Abschnitte und Frontmatter fallen heraus, im AC-Abschnitt die
    `- Test:`-Zeilen. Jeder eingefrorene Abschnitt geht als
    [Ueberschriftenzeile, Body ohne Trailing-Whitespace] in eine JSON-Liste
    ein — Abschnittsgrenzen sind damit Teil des Hashes (Verschieben und
    Zerteilen aendern ihn). Der Legacy-Gesamt-Hash `workflow.spec_sha256`
    bleibt davon unberuehrt.
    """
    parts = []
    for sec in split_spec_sections(content):
        if sec["kind"] in ("frontmatter", "movable"):
            continue
        if sec["kind"] == "ac":
            body_lines = _spec_ac_frozen_lines(sec["lines"])
        else:
            body_lines = [line for line, _ in sec["lines"]]
        parts.append([sec["heading"], "\n".join(body_lines).rstrip()])
    encoded = json.dumps(parts, ensure_ascii=False)
    # surrogatepass: ein einzelnes Surrogat (JSON "\ud800") darf den Hash
    # nicht zum Absturz bringen — sonst Exit 1 im Gate = fail-open (#439 F001).
    return hashlib.sha256(encoded.encode("utf-8", "surrogatepass")).hexdigest()


def spec_sections_at(content: str, needle: str) -> "list[str]":
    """Titel der Abschnitte, in denen `needle` in `content` vorkommt (#439 Spur)."""
    norm = content.replace("\r\n", "\n").replace("\r", "\n")
    needle = needle.replace("\r\n", "\n").replace("\r", "\n")
    if not needle:
        return []
    sections = split_spec_sections(norm)
    found, pos = [], norm.find(needle)
    while pos >= 0:
        line_no = norm.count("\n", 0, pos)
        title = sections[0]["title"]
        for sec in sections:
            if sec["start"] <= line_no:
                title = sec["title"]
        if title not in found:
            found.append(title)
        pos = norm.find(needle, pos + 1)
    return found


def setup_path():
    """Add the hooks directory to sys.path for same-directory imports.
    Call this BEFORE importing config_loader or other hook modules."""
    hooks_dir = str(Path(__file__).parent)
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)


# Zuletzt ueber stdin gelieferte Hook-Eingabe (tool_name, tool_input). Claude Code uebergibt sie
# per stdin, nicht per Umgebungsvariable; ohne diesen Zwischenspeicher kennt block() sie nicht und
# das Gate-Event-Log bleibt ohne Ausschnitt (#328).
_STDIN_PAYLOAD: dict = {}


def adopt_payload_cwd(data) -> None:
    """In das Verzeichnis aus dem Eingabefeld `cwd` wechseln (#384).

    Alle Worktree-Aufloesungen (`_find_worktree_root`, aktiver Workflow,
    Stop-Lock, Gate-Event-Log) entscheiden ueber `Path.cwd()`. In
    Worktree-Sitzungen der Desktop-App liegt der Prozess-cwd des Hooks aber
    nicht im Worktree; laut Claude-Code-Doku folgt nur das Eingabefeld `cwd`
    dem Worktree. Fehlt es oder existiert das Verzeichnis nicht, bleibt alles,
    wie es war.
    """
    if not isinstance(data, dict):
        return
    cwd = data.get("cwd")
    if not isinstance(cwd, str) or not cwd.strip():
        return
    try:
        if os.path.isdir(cwd):
            os.chdir(cwd)
    except OSError:
        pass


def get_tool_input() -> dict:
    """Parse tool input from CLAUDE_TOOL_INPUT env var or stdin.
    Returns parsed dict; empty dict on failure or if it is not a dict (#440)."""
    tool_input = os.environ.get("CLAUDE_TOOL_INPUT", "")

    if not tool_input:
        try:
            data = json.load(sys.stdin)
            if isinstance(data, dict):
                _STDIN_PAYLOAD.clear()
                _STDIN_PAYLOAD.update(data)
            adopt_payload_cwd(data)
            result = data.get("tool_input", {}) if isinstance(data, dict) else {}
            return result if isinstance(result, dict) else {}
        except (json.JSONDecodeError, Exception):
            return {}

    try:
        result = json.loads(tool_input) if isinstance(tool_input, str) else tool_input
    except json.JSONDecodeError:
        return {}
    return result if isinstance(result, dict) else {}


def get_user_message() -> str:
    """Parse user message from stdin (for UserPromptSubmit hooks).

    Claude Code sendet den Prompt-Text im Feld "prompt" (offizielle Hook-API).
    "user_message" wird als Fallback fuer aeltere Versionen/Wrapper beibehalten.
    Vor diesem Fix las der Hook ausschliesslich "user_message" und bekam daher
    IMMER einen leeren String — der gesamte phase_listener (override, go/approval,
    stop-lock, GREEN) war dadurch funktionslos.
    """
    try:
        data = json.load(sys.stdin)
        if isinstance(data, dict):  # #740: session_id fuer die status_note-Entprellung
            _STDIN_PAYLOAD.clear()
            _STDIN_PAYLOAD.update(data)
        adopt_payload_cwd(data)
        return data.get("prompt") or data.get("user_message", "")
    except (json.JSONDecodeError, Exception):
        return ""


def get_tool_result() -> dict:
    """Parse tool result from stdin (for PostToolUse hooks)."""
    try:
        data = json.load(sys.stdin)
        adopt_payload_cwd(data)
        return data
    except (json.JSONDecodeError, Exception):
        return {}


def block(message: str, *, hook: "str | None" = None, tool: "str | None" = None,
          command_excerpt: "str | None" = None):
    """Block the operation with an error message and exit.

    Also logs a gate event (Issue #181) before exiting — best effort, never
    raises, never changes the exit code. Existing callers need no changes:
    `hook` defaults to the calling script's filename, `tool`/`command_excerpt`
    default to the CLAUDE_TOOL_NAME/CLAUDE_TOOL_INPUT env vars that every hook
    already receives. Pass them explicitly only when a hook has better
    information at hand (e.g. a file_path it already extracted) or, as in
    secret_egress_guard.py, to deliberately withhold a command_excerpt that
    would otherwise carry the very secret the block is preventing from leaking.
    """
    try:
        _log_gate_event_for_block(message, hook, tool, command_excerpt)
    except Exception:
        pass
    print(message, file=sys.stderr)
    sys.exit(2)


# --- Gate-Event-Log (Issue #181) --------------------------------------------
# Bisher waren Blockaden nur im Transcript sichtbar — kein Zaehler, kein Weg
# von einem Fehlalarm zum Regressionstest. Diese Funktion beobachtet nur: sie
# schreibt eine JSON-Zeile pro Blockade nach .claude/gate-events.jsonl und
# entscheidet nichts. Keine Rotation, keine Auswertung hier — das ist bewusst
# ausgeklammert, bis genug Daten vorliegen, um zu wissen, was gebraucht wird.
#
# Sicherheitsregel: log_gate_event() darf NIE eine Ausnahme nach aussen
# durchlassen und NIE den Exit-Code eines Gates veraendern. Ein Logger, der
# ein Gate zum Absturz bringt, waere der teuerste Fehler, den dieses Ticket
# machen koennte — schlimmer als gar kein Log.
GATE_EVENTS_RELATIVE_PATH = Path(".claude") / "gate-events.jsonl"

_EXCERPT_LIMIT = 200

# Findet die erste Stelle, an der ein bekanntes Geheimnis-Schluesselwort direkt
# von einem Zuweisungs-/Trenner-Zeichen gefolgt wird ("API_KEY=", "password:",
# "Authorization:"). Ab dort wird der GESAMTE Rest des Ausschnitts verworfen —
# nicht nur das naechste Token — weil Formen wie "Authorization: Bearer <tok>"
# sonst nur das Wort "Bearer" maskieren wuerden und das eigentliche Token
# dahinter stehen liesse. Bewusst grosszuegig statt praezise: ein zu kurzer
# Ausschnitt ist ein akzeptabler Verlust, ein geleaktes Geheimnis nicht.
# Erkennt keine geheimnisartigen Werte OHNE Schluesselwort-Kontext (z.B. ein
# nackt eingefuegtes Token) — das ist eine bekannte Grenze, kein Versprechen:
# dieses Log beobachtet bereits blockierte Vorgaenge, es ist keine zweite
# Verteidigungslinie fuer Secrets. Die Guards selbst bleiben das.
_SECRET_KEYWORD_RE = re.compile(
    r"(?i)\b(?:api[_-]?key|access[_-]?key|secret|password|passwd|pwd|token"
    r"|authorization|bearer|private[_.]?key)\w*\s*[:=]"
)


def mask_and_truncate_excerpt(text: "str | None") -> str:
    """Best-effort Maskierung + Laengenbegrenzung fuer command_excerpt.

    Oeffentlich (nicht nur intern), weil aufrufende Hooks damit auch eigene
    Roh-Werte vor der Uebergabe pruefen koennen, statt der Funktion blind zu
    vertrauen.
    """
    if not text:
        return ""
    text = str(text)
    match = _SECRET_KEYWORD_RE.search(text)
    if match:
        text = text[:match.end()] + "***"
    if len(text) > _EXCERPT_LIMIT:
        text = text[:_EXCERPT_LIMIT] + "…"
    return text


_FRAMEWORK_VERSION_CACHE: "list[str]" = []


def _framework_version() -> str:
    """Version aus .claude-plugin/plugin.json neben dem Hook-Ordner; leer, wenn nicht ermittelbar
    (z. B. Copy-Modus). Damit koennen Auswertungen Fixes ueber die Zeit einer Version zuordnen (#328)."""
    if not _FRAMEWORK_VERSION_CACHE:
        version = ""
        try:
            manifest = Path(__file__).resolve().parent.parent.parent / ".claude-plugin" / "plugin.json"
            version = str(json.loads(manifest.read_text(encoding="utf-8")).get("version", ""))
        except Exception:
            version = ""
        _FRAMEWORK_VERSION_CACHE.append(version)
    return _FRAMEWORK_VERSION_CACHE[0]


def _gate_events_root() -> Path:
    """Wurzel fuer das Gate-Event-Log: der eigene Worktree (#280) — aber nur,
    wenn er zum Projekt gehoert (#295).

    Laeuft ein Hook mit `CLAUDE_PROJECT_DIR` auf ein fremdes Projekt (jeder
    Test mit tmp_path-Projekt), waehrend die CWD in einem Worktree dieses
    Repositories steht, gewann bisher der Worktree: Testlaeufe schrieben
    Blockaden ins echte Log und verfaelschten die Auswertung (gate_audit).
    """
    return _gate_events_roots()[0]


def _gate_events_roots() -> "list[Path]":
    """Alle Ziel-Wurzeln fuer das Gate-Event-Log (#741).

    Im eigenen Worktree: Worktree UND Haupt-Ordner, damit die Messdaten das
    Entfernen des Worktrees ueberleben. Sonst nur das Projekt (#295).
    """
    project = find_project_root()
    worktree = find_worktree_root()
    if worktree is not None:
        try:
            main = find_main_repo_from_worktree(worktree)
            if main is not None:
                main_r, project_r = main.resolve(), project.resolve()
                # Projekt = Haupt-Repo oder ein Unterordner davon
                if project_r == main_r or main_r in project_r.parents:
                    if main_r != worktree.resolve():
                        return [worktree, main]
                    return [worktree]
        except OSError:
            pass
    return [project]


def log_gate_event(hook: str, tool: str, reason: str, command_excerpt: str = "") -> None:
    """Eine Blockade als JSON-Zeile anhaengen. Schlaegt niemals sichtbar fehl.

    Schema pro Zeile: ts (UTC ISO8601), hook, tool, reason (erste Zeile,
    gekappt), command_excerpt (maskiert + gekappt), session_id (leer wenn
    nicht ermittelbar), framework_version (leer wenn nicht ermittelbar).
    """
    try:
        roots = _gate_events_roots()
        reason_line = (reason or "").strip().splitlines()[0] if reason else ""
        event = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "hook": hook or "",
            "tool": tool or "",
            "reason": reason_line[:300],
            "command_excerpt": mask_and_truncate_excerpt(command_excerpt),
            "session_id": os.environ.get("CLAUDE_CODE_SESSION_ID", ""),
            "framework_version": _framework_version(),
        }
        line = json.dumps(event, ensure_ascii=False) + "\n"
        for root in roots:
            try:
                path = root / GATE_EVENTS_RELATIVE_PATH
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(line)
            except Exception:
                pass
    except Exception:
        pass


def _log_gate_event_for_block(message: str, hook: "str | None", tool: "str | None",
                              command_excerpt: "str | None") -> None:
    """Fehlende hook/tool/command_excerpt aus Umgebung/Aufrufkontext ableiten.

    Laesst bestehende block()-Aufrufer unveraendert: sie liefern nur die
    Nachricht, die drei Zusatzfelder werden hier best-effort ergaenzt.
    """
    if hook is None:
        try:
            hook = Path(sys.argv[0]).stem
        except Exception:
            hook = ""
    if tool is None:
        tool = (os.environ.get("CLAUDE_TOOL_NAME", "") or os.environ.get("CLAUDE_TOOL", "")
                or str(_STDIN_PAYLOAD.get("tool_name") or ""))
    if command_excerpt is None:
        command_excerpt = ""
        ti_raw = os.environ.get("CLAUDE_TOOL_INPUT", "")
        try:
            ti = json.loads(ti_raw) if ti_raw else _STDIN_PAYLOAD.get("tool_input")
            if isinstance(ti, dict):
                command_excerpt = (
                    ti.get("command") or ti.get("file_path") or ti.get("content", "")
                )
        except Exception:
            command_excerpt = ""
    log_gate_event(hook, tool, message, command_excerpt)


def allow():
    """Allow the operation and exit."""
    sys.exit(0)


# --- Geteilte Secrets-Muster (Issue #75) ---
# EINE Quelle fuer bash_gate.py UND secrets_guard.py. Vorher fuehrte bash_gate
# die aelteren Breitmuster `_key`/`_secret` (Substring ohne Anker), waehrend
# secrets_guard bereits die geschaerften Formen hatte — der Drift blockierte
# Befehle wegen blosser Dateinamen (tests/test_secret_egress_guard.py).
SECRETS_SENSITIVE_PATTERNS = [
    # `\b` nach `env`: trifft `.env`, `.env.local`, `.envrc`, `config/.env`,
    # aber NICHT SwiftUI-Modifier wie `.environment(...)`/`.environmentObject(...)`,
    # die in jeder SwiftUI-Datei stehen und grep/sed darauf sonst blockieren.
    r"\.env(rc)?\b",
    r"credentials\.json",
    r"service[_-]?account.*\.json",
    r"private[_.]key",
    r"[_.]secret\.",
    r"\.pem$",
    r"\.key$",
]

SECRETS_ALWAYS_BLOCKED = [
    r"credentials\.json",
    r"service[_-]?account.*\.json",
    r"private[_.]key",
    r"[_.]secret\.",
    r"\.pem$",
    r"\.key$",
]

# Flags, deren Argument Freitext ist (Commit-Message, PR-/Issue-Body) — nie
# ein Datei-Pfad. Wird bei Datei-Token-Analysen uebersprungen (Issue #53).
SECRETS_FREETEXT_FLAGS = {"-m", "--message", "--body", "--title", "-F"}

# Issue #864: nur Wege nennen, die aus einer laufenden Sitzung wirken.
SECRETS_STAGING_HINT = (
    "Staging nur nach Freigabe des PO: touch .claude/staging im Arbeitsordner der "
    "Sitzung (im Worktree im Worktree-Ordner). OPENSPEC_ENV=staging wirkt nur, wenn "
    "es vor dem Start der Sitzung gesetzt war."
)


def _staging_marker_roots() -> list:
    """Wurzeln, deren `.claude/staging` den Staging-Modus schaltet (#864)."""
    roots = [find_project_root()]
    wt = find_worktree_root()
    if wt is not None:
        roots.append(wt)
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_dir and find_main_repo_from_worktree(Path(env_dir)) is not None:
        current = Path(env_dir)
        while current != current.parent:
            if (current / ".git").is_file():
                roots.append(current)
                break
            current = current.parent
    return roots


def secrets_staging_active() -> bool:
    """Staging fuer den Secrets-Schutz aktiv? Marker `.claude/staging` im
    Haupt-Ordner, im Arbeitsbaum der Sitzung oder im Worktree aus
    CLAUDE_PROJECT_DIR, sonst OPENSPEC_ENV. Wirft nie (Fehler -> False)."""
    try:
        for root in _staging_marker_roots():
            if (root / ".claude" / "staging").exists():
                return True
    except Exception:
        pass
    return os.environ.get("OPENSPEC_ENV", "").lower() in ("staging", "development", "dev")


# Heredoc-Body-Stripping (Issues #64/#75, gehaertet in #357): shlex kennt keine
# Heredoc-Syntax, darum landeten Body-Woerter (Doku-Freitext, Commit-Messages)
# als normale Tokens in den Datei-/Kommando-Scans. Ein Heredoc-Body ist DATEN,
# kein Kommando — aber NUR, wenn das eindeutig feststeht.
#
# Sicherheitsmodell (#357; Differenztest gegen bash als Orakel):
# 1. Ein zusammenhaengender Scan des GANZEN Befehls (Quotes ueber Zeilen,
#    Kommentare nur am Wortanfang, $(...) vs. Subshell) muss jeden Oeffner
#    zweifelsfrei finden. Bei jeder Unsicherheit — Backtick, Arithmetik,
#    ${...}, $'...', [[ ]], case, Zeilenfortsetzung, CR, offenes Heredoc,
#    offene Quotes, unbekannte Endwort-Form, Body ueber Verschachtelungs-
#    ebenen hinweg, Body-Zeile, die mit dem Endwort beginnt — bleibt der
#    Befehl UNVERAENDERT (fail-closed).
# 2. POSITIVLISTE statt Negativliste: Entfernt wird ein Body nur, wenn das
#    Kommando, das ihn liest, ein reiner Daten-Konsument ist
#    (_HEREDOC_SAFE_CONSUMERS), und nur ausserhalb von Subshell und $(...):
#    bash 3.2 beendet eine Ersetzung schon an einer ")" im Body (#365).
#    Jede Pipe im uebrigen Befehl muss ebenfalls in einen solchen Konsumenten
#    fuehren. Eine Liste "gefaehrlicher" Programme ist nie vollstaendig
#    ($SHELL, sed e, s\h ...).
# 3. Zusaetzlich (Verteidigung in der Tiefe): Interpreter-Namen, ./ und
#    chmod im uebrigen Befehl, Umdefinitionen gelisteter Konsumenten
#    (Funktion, Alias, git -c), ungequotetes Endwort mit $ oder ` im Body.
# Bekannte Grenze: Schreibt ein Heredoc eine Datei, die ein spaeterer Befehl
# ausfuehrt (make, Git-Hook, Testlauf), sieht der Guard den Inhalt nicht. Das
# geht ebenso in zwei getrennten Aufrufen und ist fuer keinen Text-Guard
# erkennbar; das Schreibziel selbst bleibt auf der Oeffner-Zeile sichtbar.
_HEREDOC_MARKER_RE = re.compile(
    r"<<(-?)[ \t]*(?:'([A-Za-z_][A-Za-z0-9_]*)'|\"([A-Za-z_][A-Za-z0-9_]*)\"|"
    r"\\([A-Za-z_][A-Za-z0-9_]*)|([A-Za-z_][A-Za-z0-9_]*))(?=$|[\s;&|)<>])"
)
_HEREDOC_INTERPRETER_RE = re.compile(
    r"\b(python[0-9.]*|node|nodejs|deno|bun|perl|ruby|php|lua|tclsh|"
    r"(?:ba|z|da|k|c|tc|fi|mk|a)?sh|busybox|source|eval|exec|xargs|ssh|su|sudo|"
    r"osascript|powershell|pwsh|chmod)\b|(?:^|[;&|({\s])\.\.?/|(?:^|[;&|({\s])\.\s"
)
# Kommandos, die einen Heredoc nur als Daten lesen (kein Ausfuehren).
_HEREDOC_SAFE_CONSUMERS = frozenset({
    "cat", "tee", "git", "gh", "wc", "grep", "head", "tail", "sort", "uniq",
    "tr", "cut", "column", "diff", "cmp", "base64", "md5sum", "sha256sum",
    "shasum", "jq",
})
# Umdefinitionen und Konfiguration, die einen gelisteten Konsumenten in einen
# Ausfuehrer verwandeln (Funktion `cat(){ bash; }`, Alias, `git -c alias.x=!sh`).
_HEREDOC_REDEFINE_RE = re.compile(
    r"\b[A-Za-z_][\w.-]*\s*\(\s*\)|\b(?:function|alias|shopt|enable|hash)\b|"
    r"\bgit\b[^\n;&|]*\s(?:-c\b|--config-env\b|--exec-path\b)"
)


class _HeredocUnsure(Exception):
    """Der Befehl laesst sich nicht zweifelsfrei zerlegen — nichts entfernen."""


def _segment_command_word(text: str) -> "str | None":
    """Erstes Wort des letzten einfachen Kommandos in `text` (ohne Zuweisungen).

    None bei leerem Segment, Redirect/Variable/Quote/Escape im Befehlswort.
    """
    seg = re.split(r"\|\||&&|[;&|(\n]", text)[-1]
    for tok in seg.split():
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            continue  # Zuweisung vor dem Befehl
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", tok):
            return None  # $SHELL, "bash", s\h, >f, ./x ...
        return tok
    return None


def _heredoc_bodies(command: str) -> "list[tuple[int, int, bool]]":
    """(start, end, strippable) je Heredoc-Body; wirft _HeredocUnsure.

    start/end umfassen Body UND Terminator-Zeile (inkl. Zeilenumbruch).
    """
    n = len(command)
    stack = ["code"]          # "code" | "sub" (Subshell) | "subst" ($(...)) | "dq"
    pending: "list[tuple[str, bool, bool, bool, int]]" = []  # marker, dash, quoted, ok, depth
    bodies: "list[tuple[int, int, bool]]" = []
    word_start = True
    i = 0
    while i < n:
        c = command[i]
        top = stack[-1]
        if c == "\n":
            if pending:
                if top == "dq" or any(d != len(stack) for *_, d in pending):
                    raise _HeredocUnsure  # Body-Beginn in Quotes/anderer Ebene
                i += 1
                for marker, dash, quoted, ok, _d in pending:
                    start = i
                    while True:
                        if i >= n:
                            raise _HeredocUnsure  # nie geschlossen
                        j = command.find("\n", i)
                        j = n if j < 0 else j
                        line = command[i:j]
                        i = j + 1 if j < n else n
                        cand = line.lstrip("\t") if dash else line
                        if cand == marker:
                            break
                        if cand.startswith(marker):
                            raise _HeredocUnsure  # z.B. "E)" in $(...) (bash 5.2)
                    body = command[start:i]
                    if not quoted and ("$" in body or "`" in body):
                        ok = False  # ungequotet: die Shell expandiert den Body
                    bodies.append((start, i, ok))
                pending = []
                word_start = True
                continue
            i += 1
            word_start = True
            continue
        if c == "`":
            raise _HeredocUnsure
        if c == "\\":
            if i + 1 < n and command[i + 1] == "\n":
                raise _HeredocUnsure  # Zeilenfortsetzung
            i += 2
            word_start = False
            continue
        if c == "$" and i + 1 < n:
            nxt = command[i + 1]
            if nxt == "(":
                if command.startswith("$((", i):
                    raise _HeredocUnsure  # Arithmetik
                # Heredoc-Bodies in $(...) werden nie entfernt (#365): bash 3.2
                # beendet die Ersetzung an einer unausgeglichenen ")" im Body
                # und fuehrt die Folgezeilen als Befehle aus.
                stack.append("subst")
                i += 2
                word_start = True
                continue
            if nxt in "{['":
                raise _HeredocUnsure
            i += 1
            word_start = False
            continue
        if top == "dq":
            if c == '"':
                stack.pop()
            i += 1
            word_start = False
            continue
        # --- Code-Kontext (Ebene, Subshell oder $(...)) ---
        if c in " \t":
            i += 1
            word_start = True
            continue
        if c == "'":
            j = command.find("'", i + 1)
            if j < 0 or (pending and "\n" in command[i:j]):
                raise _HeredocUnsure
            i = j + 1
            word_start = False
            continue
        if c == '"':
            stack.append("dq")
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = command.find("\n", i)
            i = n if j < 0 else j
            continue
        if word_start and re.match(r"(case|esac|coproc|select)\b", command[i:i + 7]):
            raise _HeredocUnsure
        if c == "(":
            if command.startswith("((", i):
                raise _HeredocUnsure
            stack.append("sub")
            i += 1
            word_start = True
            continue
        if c == ")":
            if len(stack) > 1:
                closed = stack.pop()
                word_start = closed == "sub"  # nach $(...) geht das Wort weiter
            else:
                word_start = True
            i += 1
            continue
        if c == "[" and command.startswith("[[", i):
            raise _HeredocUnsure
        if command.startswith("<<<", i):
            i += 3
            word_start = True
            continue
        if command.startswith("<<", i):
            m = _HEREDOC_MARKER_RE.match(command, i)
            if not m:
                raise _HeredocUnsure
            name = m.group(2) or m.group(3) or m.group(4) or m.group(5)
            quoted = m.group(5) is None
            line_head = command[command.rfind("\n", 0, i) + 1:i]
            consumer = _segment_command_word(line_head)
            # Nur auf oberster Ebene: hier ist "dq" nie oben, also heisst
            # len(stack) > 1, dass eine Subshell oder $(...) offen ist.
            ok = len(stack) == 1 and consumer in _HEREDOC_SAFE_CONSUMERS
            pending.append((name, m.group(1) == "-", quoted, ok, len(stack)))
            i = m.end()
            word_start = True
            continue
        word_start = c in ";&|<>"
        i += 1
    if pending or stack != ["code"]:
        raise _HeredocUnsure
    return bodies


def _residual_pipes_safe(residual: str) -> bool:
    """Jede Pipe im uebrigen Befehl muss in einen reinen Daten-Konsumenten fuehren."""
    if ">(" in residual or "<(" in residual:
        return False
    for m in re.finditer(r"(?<!\|)\|(?!\|)&?", residual):
        rest = residual[m.end():].split(None, 1)
        if not rest or rest[0] not in _HEREDOC_SAFE_CONSUMERS:
            return False  # Ziel fehlt, ist $VAR, "bash", s\h, sed ...
    return True


def strip_heredoc_bodies(command: str) -> str:
    """Entfernt Heredoc-BODIES, die zweifelsfrei reine Daten sind (#64/#75/#357).

    Oeffner-Zeilen bleiben stehen: Schreibziele (Redirects, tee-Argumente)
    bleiben fuer die Gates sichtbar. Fail-closed: im Zweifel kommt der Befehl
    unveraendert zurueck — ein falsch erkannter Oeffner darf nie echte Befehle
    aus dem Scan entfernen.
    """
    if "<<" not in command or "\r" in command:
        return command
    try:
        bodies = _heredoc_bodies(command)
    except _HeredocUnsure:
        return command
    keep, pos = [], 0
    for start, end, ok in bodies:
        if ok:
            keep.append(command[pos:start])
            pos = end
    keep.append(command[pos:])
    residual = "".join(keep)
    if residual == command:
        return command
    # Ausfuehrende Konsumenten irgendwo im uebrigen Befehl (Pipe auf der
    # Folgezeile, eval $(...), source /dev/stdin, ./skript ...).
    if (_HEREDOC_INTERPRETER_RE.search(residual) or _HEREDOC_REDEFINE_RE.search(residual)
            or not _residual_pipes_safe(residual)):
        return command
    return residual


def get_file_path(tool_input: dict = None) -> str:
    """Extract file_path from tool input."""
    if tool_input is None:
        tool_input = get_tool_input()
    return tool_input.get("file_path", "")


def get_command(tool_input: dict = None) -> str:
    """Extract command from tool input (for Bash hooks)."""
    if tool_input is None:
        tool_input = get_tool_input()
    return tool_input.get("command", "")


def is_code_file(file_path: str) -> bool:
    """Check if a file is a code file based on extension."""
    code_extensions = [
        ".py", ".js", ".ts", ".tsx", ".jsx",
        ".swift", ".kt", ".java",
        ".go", ".rs", ".cpp", ".c", ".h",
        ".rb", ".php", ".cs",
    ]
    return any(file_path.endswith(ext) for ext in code_extensions)


# --- Code-Klassifikation: TDD-Gate (edit_gate.py) und Nachweis-Gate (#259) ---
# Eine Definition fuer beide Gates; per config.yaml → strict_code_gate
# ueberschreibbar. edit_gate.py importiert die drei Listen unter denselben Namen.
CODE_EXTENSIONS = {
    ".swift", ".kt", ".java", ".py", ".js", ".ts", ".tsx", ".jsx",
    ".go", ".rs", ".cpp", ".c", ".h", ".hpp", ".rb", ".php", ".cs",
}

ALWAYS_ALLOWED_DIRS = [
    "Tests/", "UITests/", "Test/", "test/", "__tests__/", "tests/",
    "spec/", "docs/", ".claude/commands/", "scripts/", "tools/",
]

ALWAYS_ALLOWED_PATTERNS = [
    r"\.md$", r"\.txt$", r"\.json$", r"\.yaml$", r"\.yml$",
    r"\.toml$", r"\.gitignore$", r"README", r"CHANGELOG", r"LICENSE",
]


# Testdateien NEBEN dem Code (#335): Go legt `foo_test.go` ins selbe Package,
# JS/TS kennen `*.test.*`/`*.spec.*`. Test-ORDNER deckt ALWAYS_ALLOWED_DIRS.
# Bewusst eng und case-sensitiv, nur Konventionen, die der Name verlaesslich
# traegt: Go baut `*_test.go` nie ins Programm. Python-Namen (`test_*.py`,
# `*_test.py`) gelten seit #1519 auch, AUSSER in Ordnern namens `hooks`:
# dort ist `test_lock_guard.py` ein echter Hook. `test_helpers.go`
# bleibt Produktivcode. Gilt zusaetzlich zu always_allowed_patterns.
PY_TEST_FILE_PATTERNS = [
    r"(^|/)test_[^/]+\.py$",
    r"(^|/)[^/]+_test\.py$",
]
TEST_FILE_PATTERNS = [
    r"(^|/)[^/]+_test\.go$",
    r"(^|/)[^/]+\.(test|spec)\.[cm]?[jt]sx?$",
] + PY_TEST_FILE_PATTERNS


def is_colocated_test_file(file_path: str) -> bool:
    """Testdatei nach Dateinamen-Konvention (TEST_FILE_PATTERNS)?

    Python-Muster gelten nicht in Ordnern namens `hooks` (#1519)."""
    path = str(file_path).replace("\\", "/")
    in_hooks_dir = "hooks" in path.split("/")[:-1]
    return any(re.search(p, path) for p in TEST_FILE_PATTERNS
               if not (in_hooks_dir and p in PY_TEST_FILE_PATTERNS))


def is_gated_code_path(file_path: str, config: "dict | None" = None) -> bool:
    """Ist das eine Code-Datei nach der TDD-Gate-Definition (edit_gate.py 2/2b/3)?

    Freigestellter Ordner (komponentenweise) oder Muster → nein; sonst zaehlt die
    kleingeschriebene Endung. Ohne `config` wird config.yaml geladen. Ob der Pfad
    im Projekt liegt, entscheidet diese Funktion bewusst nicht (#259 §1).
    """
    if config is None:
        try:
            from config_loader import load_config
            config = load_config()
        except Exception:
            config = {}
    section = config.get("strict_code_gate") if isinstance(config, dict) else None
    section = section if isinstance(section, dict) else {}
    code_ext = set(section.get("code_extensions", list(CODE_EXTENSIONS)))
    allowed_dirs = section.get("always_allowed_dirs", ALWAYS_ALLOWED_DIRS)
    allowed_patterns = section.get("always_allowed_patterns", ALWAYS_ALLOWED_PATTERNS)
    parts = set(Path(file_path).parts)
    if any(d.rstrip("/") in parts for d in allowed_dirs):
        return False
    if any(re.search(p, file_path, re.IGNORECASE) for p in allowed_patterns):
        return False
    if is_colocated_test_file(file_path):
        return False
    return Path(file_path).suffix.lower() in code_ext


def find_main_repo_from_worktree(start: Path) -> "Path | None":
    """If start is inside a git worktree, return the linked main repo root.

    Git worktrees place a .git FILE (not directory) pointing at the main repo:
      gitdir: <main>/.git/worktrees/<name>
    Returns None if start is not in a worktree.
    """
    current = start
    while current != current.parent:
        git_marker = current / ".git"
        if git_marker.is_file():
            try:
                content = git_marker.read_text(errors="ignore").strip()
            except OSError:
                return None
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("gitdir:"):
                    gitdir = Path(line[len("gitdir:"):].strip())
                    if not gitdir.is_absolute():
                        gitdir = (current / gitdir).resolve()
                    # Walk up until we find the .git directory itself
                    walker = gitdir
                    while walker.name != ".git" and walker != walker.parent:
                        walker = walker.parent
                    if walker.name == ".git":
                        return walker.parent
            return None
        if git_marker.is_dir():
            return None
        current = current.parent
    return None


def find_project_root() -> Path:
    """Find project root. Resolves git worktrees to the main repo root.

    Priority:
    1. CLAUDE_PROJECT_DIR env var (set by Claude Code) — resolved through worktree if needed
    2. Walk up from CWD looking for .git, resolving worktrees transparently
    """
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_dir:
        p = Path(env_dir)
        main = find_main_repo_from_worktree(p)
        return main if main is not None else p
    cwd = Path.cwd()
    main = find_main_repo_from_worktree(cwd)
    if main is not None:
        return main
    for parent in [cwd] + list(cwd.parents):
        if (parent / ".git").is_dir():
            return parent
    return cwd


# --- Workflow-State an der Quelle pruefen (#416) ----------------------------
# Ein harter Verweis (st_nlink > 1) oder ein Symlink in der Kette ab `.claude`
# macht den State faelschbar. Gelesen wird per dir_fd-Walk mit O_NOFOLLOW und
# fstat auf demselben Deskriptor — zwischen Pruefung und Lesen kann nichts
# getauscht werden (kein TOCTOU).

class UnsafeStateError(Exception):
    """Workflow-State nicht vertrauenswuerdig (Verweis/keine normale Datei).

    Erbt bewusst NICHT von OSError/ValueError: Leser, die diese fangen und als
    "kein Workflow" werten (fail-open), duerfen einen Fund nicht verschlucken.
    """

    def __init__(self, path, reason: str):
        self.path = str(path)
        self.reason = reason
        if f"{os.sep}workflows{os.sep}" in self.path:
            msg = (f"Workflow-State {path} wird nicht gelesen: {reason}. Ein "
                   f"Verweis auf den State kann gefälscht sein — Verweis bzw. "
                   f"State-Datei entfernen und den Workflow frisch starten "
                   f"(workflow.py start). Nicht kopieren.")
        else:  # #422: uebrige Zustandsdateien
            msg = (f"Zustandsdatei {path} wird nicht verwendet: {reason}. Ein "
                   f"Verweis kann gefälscht sein — den Verweis entfernen, dann "
                   f"ist der Fund gelöst. Nicht kopieren.")
        super().__init__(msg)


_UNSAFE_LINK_ERRNOS = (errno.ELOOP, errno.ENOTDIR, errno.EMLINK)


def _state_walk_start(path, root) -> "tuple[str, list[str]]":
    """(vertrauenswuerdiger Startordner, zu pruefende Glieder) fuer `path`.

    Liegt `path` unter der Wurzel (unaufgeloest oder per realpath), wird ab
    der Wurzel jedes Glied geprueft; sonst nur das letzte Glied. Das ist in
    Produktion nicht erreichbar: alle Aufrufer bauen den Pfad aus ihrer
    eigenen Wurzel.
    """
    p = os.path.abspath(str(path))
    for base in (os.path.abspath(str(root)), os.path.realpath(str(root))):
        prefix = base.rstrip(os.sep) + os.sep
        if p.startswith(prefix) and len(p) > len(prefix):
            return os.path.realpath(base), p[len(prefix):].split(os.sep)
    return os.path.dirname(p), [os.path.basename(p)]


def _raise_if_link(exc: OSError, path, dir_fd: int, part: str) -> None:
    """ELOOP/ENOTDIR/EMLINK an einem Glied → UnsafeStateError; sonst nichts."""
    if exc.errno not in _UNSAFE_LINK_ERRNOS:
        return
    try:
        is_link = stat.S_ISLNK(os.lstat(part, dir_fd=dir_fd).st_mode)
    except OSError:
        is_link = False
    kind = "symbolischer Verweis" if is_link else "kein Ordner/keine Datei"
    raise UnsafeStateError(path, f"{kind} in der Pfadkette ({part})") from None


def _open_dir_part(path, dir_fd: int, part: str, create: bool) -> int:
    """Ein Ordnerglied ohne Verweis oeffnen; fehlend + `create` → anlegen."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    for attempt in (0, 1):
        try:
            return os.open(part, flags, dir_fd=dir_fd)
        except FileNotFoundError:
            if not create or attempt:
                raise
            try:
                os.mkdir(part, dir_fd=dir_fd)
            except FileExistsError:
                pass
        except OSError as exc:
            _raise_if_link(exc, path, dir_fd, part)
            raise
    raise FileNotFoundError(path)  # nicht erreichbar


def _walk_state_dirs(path, root, create: bool = False) -> "tuple[int, str]":
    """Ordnerkette ab der Wurzel ohne Verweis oeffnen → (Ordner-fd, Name)."""
    base, parts = _state_walk_start(path, root)
    dir_fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            nxt = _open_dir_part(path, dir_fd, part, create)
            os.close(dir_fd)
            dir_fd = nxt
    except BaseException:
        os.close(dir_fd)
        raise
    return dir_fd, parts[-1]


def _open_state_fd(path, root) -> int:
    """Oeffnet die State-Datei ohne einem Verweis in der Kette zu folgen."""
    dir_fd, name = _walk_state_dirs(path, root)
    try:
        try:
            return os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                           dir_fd=dir_fd)
        except OSError as exc:
            _raise_if_link(exc, path, dir_fd, name)
            raise
    finally:
        os.close(dir_fd)


def _read_checked_fd(fd: int, path) -> bytes:
    """Prueft den offenen fd und liest alle Bytes; schliesst fd selbst (#425)."""
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise UnsafeStateError(path, "keine normale Datei")
        # nlink 0 = nach dem Oeffnen ersetzt/geloescht, kein Verweis (#425)
        if st.st_nlink > 1:
            raise UnsafeStateError(
                path, f"harter Verweis, Linkzahl {st.st_nlink}")
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)
    return b"".join(chunks)


def _read_state_bytes(path, root) -> bytes:
    """Leserkern (#416/#422): Bytes nur aus echter eigener Datei."""
    return _read_checked_fd(_open_state_fd(path, root), path)


def read_state_json(path, root=None) -> object:
    """Liest einen Workflow-State nur aus echter eigener Datei (#416).

    Fehlende Datei → FileNotFoundError, kaputtes JSON → json.JSONDecodeError
    (wie bisher). Verweis in der Kette, harter Verweis oder keine normale
    Datei → UnsafeStateError. Es wird nichts geschrieben oder kopiert.
    """
    if root is None:
        root = find_project_root()
    return json.loads(_read_state_bytes(path, root).decode("utf-8"))


def read_state_text(path, root=None) -> str:
    """Wie `read_state_json`, liefert aber den Text (#422)."""
    if root is None:
        root = find_project_root()
    return _read_state_bytes(path, root).decode("utf-8")


_ACL_XATTR = "system.posix_acl_access"


def _read_acl(target):
    """Linux-POSIX-ACL der Datei (Pfad oder fd) lesen; None ohne Unterstuetzung (#1575)."""
    try:
        if isinstance(target, int):
            return os.getxattr(target, _ACL_XATTR)
        return os.getxattr(target, _ACL_XATTR, follow_symlinks=False)
    except (OSError, AttributeError):
        return None


def _perms_of_path(path):
    """(Modus, ACL) einer bestehenden regulaeren Datei, sonst None (#1575)."""
    try:
        st = os.lstat(str(path))
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return None
    return stat.S_IMODE(st.st_mode), _read_acl(str(path))


def _perms_at(dir_fd, name):
    """Wie `_perms_of_path`, aber relativ zum geprueften Ordner-fd (#1575)."""
    try:
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return None
    acl = None
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    except OSError:
        fd = None
    if fd is not None:
        try:
            acl = _read_acl(fd)
        finally:
            os.close(fd)
    return stat.S_IMODE(st.st_mode), acl


def _apply_perms(fd, perms) -> None:
    """Modus, danach ACL auf die Temp-Datei uebertragen; ACL-Fehler schlucken (#1575)."""
    if perms is None:
        return
    mode, acl = perms
    os.fchmod(fd, mode)
    if acl:
        try:
            os.setxattr(fd, _ACL_XATTR, acl)
        except (OSError, AttributeError):
            pass


def _atomic_write_legacy(path, payload: bytes, keep_perms: bool = False) -> None:
    """Altes Verhalten ohne Wurzel: tempfile im Elternordner + os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    perms = _perms_of_path(path) if keep_perms else None
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
            _apply_perms(f.fileno(), perms)
        os.replace(tmp, str(path))
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _atomic_write_at(path, payload: bytes, root, keep_perms: bool = False) -> None:
    """Mit Wurzel (#422): Ordnerkette per dir_fd pruefen, tempfile im
    geprueften Ordner-fd, os.replace dort. Verweis in der Kette →
    UnsafeStateError, nichts geschrieben."""
    dir_fd, name = _walk_state_dirs(path, root, create=True)
    tmp = f".{os.urandom(8).hex()}.tmp"  # zielunabhaengig, NAME_MAX (#425)
    try:
        perms = _perms_at(dir_fd, name) if keep_perms else None
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=dir_fd)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(payload)
                _apply_perms(f.fileno(), perms)
            os.replace(tmp, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        except BaseException:
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except OSError:
                pass
            raise
    finally:
        os.close(dir_fd)


def atomic_write_text(path, text: str, root=None, keep_perms: bool = False) -> None:
    """Text atomar schreiben; mit `root` ohne einem Verweis zu folgen (#422).

    `keep_perms=True`: Modus und Linux-ACL einer bestehenden Datei bleiben (#1575);
    sonst und bei Neuanlage 0600.
    """
    payload = text.encode("utf-8")
    if root is None:
        _atomic_write_legacy(path, payload, keep_perms)
    else:
        _atomic_write_at(path, payload, root, keep_perms)


def atomic_write_json(path, data, root=None, keep_perms: bool = False) -> None:
    """JSON atomar schreiben: tempfile im selben Ordner + os.replace.

    Neuer Inode: bricht harte Verweise und ersetzt einen Symlink an der
    Zielstelle durch eine normale Datei. Mit `root` wird die Ordnerkette
    wie beim Lesen geprueft (#422); ohne `root` altes Verhalten.
    """
    atomic_write_text(path, json.dumps(data, indent=2), root=root, keep_perms=keep_perms)


def _stop_lock_location(root=None) -> "tuple[Path, Path]":
    """(Stop-Lock-Pfad, Wurzel fuer den Walk): Worktree, sonst Projekt."""
    try:
        base = _find_worktree_root()
    except Exception:
        base = None
    if base is None:
        base = root if root is not None else find_project_root()
    return Path(base) / ".claude" / "stop_lock.json", Path(base)


def stop_lock_state(root=None) -> "tuple[bool, str]":
    """(gesperrt, Fund-Meldung). Verweis = gesperrt (#422); fehlend/kaputt = frei."""
    path, base = _stop_lock_location(root)
    try:
        data = read_state_json(path, base)
    except UnsafeStateError as exc:
        if not os.path.lexists(path):  # fehlt hinter dem Ordner-Verweis: frei
            return False, ""
        return True, (f"{exc} Der Stop-Lock gilt als aktiv, solange der "
                      f"Verweis besteht; Entfernen des Verweises löst ihn.")
    except (OSError, ValueError):
        return False, ""
    return bool(isinstance(data, dict) and data.get("enabled", False)), ""


def is_stop_locked(root=None) -> bool:
    """Gemeinsame Stop-Lock-Pruefung fuer edit_gate und bash_gate (#422)."""
    return stop_lock_state(root)[0]


def pending_validation_lock_path(project_root: Path, wf_name: str) -> Path:
    """Lock-Datei des post_implementation_gate fuer einen Workflow (#134)."""
    return project_root / ".claude" / f"pending_validation_{wf_name}.json"


def read_pending_validation_lock(lock_path: Path, root=None) -> "dict | None":
    """Lock lesen; fehlend oder kaputt → None.

    Nur aus echter eigener Datei (#422): Verweis → UnsafeStateError, der
    Aufrufer entscheidet (Gate blockt, phase_listener schreibt keinen Vermerk).
    """
    try:
        data = read_state_json(lock_path, root)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def approval_marker_path(project_root: Path, wf_name: str) -> Path:
    """Freigabe-Marker; Inhalt = `created`-Wert des Locks bei Freigabe (#134)."""
    return project_root / ".claude" / f"user_approved_validation_{wf_name}"


def _workflow_file_exists(root: Path, name: str) -> bool:
    """Return True if workflows/<name>.json exists under the project root."""
    try:
        return (root / ".claude" / "workflows" / f"{name}.json").exists()
    except OSError:
        return False


def _read_active_file(base: Path) -> str:
    """active_workflow nur aus eigener normaler Datei (#422).

    Fehlt/unlesbar → "". Verweis → "" (wie nicht vorhanden) mit Log, der
    Aufrufer faellt auf settings.local.json zurueck.
    """
    path = Path(base) / ".claude" / "active_workflow"
    try:
        return read_state_text(path, base).strip()
    except UnsafeStateError as exc:
        if os.path.lexists(path):
            print(f"WARNUNG: active_workflow: {exc}", file=sys.stderr)
        return ""
    except (OSError, ValueError):
        return ""


def resolve_active_workflow() -> "tuple[str, str]":
    """Return (name, source). source ∈ {'file', 'settings', 'env', 'none'}.

    Single source of truth for active-workflow name resolution. Both
    workflow._read_active() and workflow.read_active_workflow_fast() delegate here
    instead of duplicating the priority chain — keep this function authoritative
    and change resolution behaviour ONLY here.

    Worktree-aware priority — prevents cross-session contamination:

    In a worktree session:
      1. Worktree-local active_workflow file ({worktree_root}/.claude/active_workflow)
         Written by workflow.py start/switch within THIS worktree. Never shared.
      2. Worktree-local settings.local.json env section (written live by workflow.py
         start/switch — not frozen, reflects the latest call in this session).
         Validated: skipped if workflows/<name>.json does not exist.
      (The frozen OPENSPEC_ACTIVE_WORKFLOW env var is NOT a source here — see below.)
      (Shared {project_root}/.claude/active_workflow is SKIPPED — it might belong to
      a parallel session and would contaminate this session's context.)

      The env var (frozen at session start by Claude Code) is deliberately NOT used
      as a positive source inside a worktree (Issue #58). All workflow JSONs live in
      the SHARED {main_repo}/.claude/workflows/ dir, so a frozen value pointing at a
      parallel session's workflow would pass a mere "file exists" check and hijack
      this session's identity (false-block, symmetric false-pass risk). The documented
      flow (workflow.py start) always writes an active workflow worktree-locally
      (priorities 1 and 2), so dropping the env fallback loses nothing legitimate: if
      both worktree-local sources are empty, this worktree has no active workflow.

    In a main repo session (not a worktree):
      1. Shared active_workflow file ({project_root}/.claude/active_workflow)
      2. {project_root}/.claude/settings.local.json env section
      3. OPENSPEC_ACTIVE_WORKFLOW env var (frozen at session start)
      With a session key (#1031) first the own pointer `.claude/active_workflows/<key>.json`
      (or same CLAUDE_PID after /clear), then the predecessor's pointer after
      `handoff --same --start`; chain candidates owned by another live session are skipped.
    """
    root = find_project_root()
    worktree_root = _find_worktree_root()

    if worktree_root is not None:
        # 1. Worktree-local active_workflow file (written by workflow.py start/switch)
        name = _read_active_file(worktree_root)
        if name:
            return name, "file"
        # 2. Worktree-local settings.local.json (updated live, not frozen like env)
        try:
            settings_path = worktree_root / ".claude" / "settings.local.json"
            if settings_path.exists():
                settings = json.loads(settings_path.read_text())
                name = (settings.get("env") or {}).get("OPENSPEC_ACTIVE_WORKFLOW", "").strip()
                if name and _workflow_file_exists(root, name):
                    return name, "settings"
        except (OSError, json.JSONDecodeError, KeyError):
            pass
        # No worktree-local source → no active workflow for THIS worktree.
        # The frozen env var is intentionally NOT consulted here (Issue #58): it may
        # carry a parallel session's workflow name, which would pass a shared-dir
        # "file exists" check and hijack this session.
        return "", "none"

    # Main repo session (#1031): own pointer, handed-over pointer, then the
    # shared chain with owner check; without a session key the chain as before.
    key = auftrag_owner_key()
    pointers = wf_pointers(root) if key else []
    if key:
        name = _own_pointer_name(root, key, pointers) or _handed_over_name(root, pointers)
        if name:
            return name, "file"
    for name, source in _main_chain(root):
        if not key or not _foreign_owned(root, key, name, pointers):
            return name, source
    return "", "none"


ACTIVE_WORKFLOWS_DIRNAME = "active_workflows"


def wf_pointers(root: Path) -> "list[tuple[str, dict]]":
    """Zeiger je Sitzung im Haupt-Ordner (#1031) als (Kennung, Inhalt); kaputte fallen weg."""
    folder = root / ".claude" / ACTIVE_WORKFLOWS_DIRNAME
    out = []
    if not folder.is_dir():
        return out
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(read_state_text(path, root))
        except Exception:
            continue
        if isinstance(data, dict) and isinstance(data.get("name"), str) and data["name"].strip():
            out.append((path.stem, data))
    return out


def _pointer_owner(data: dict) -> dict:
    owner = data.get("owner")
    return owner if isinstance(owner, dict) else {}


def _own_pointer_name(root: Path, key: str, pointers: list) -> str:
    """Eigener Zeiger (#1031): gleiche Kennung, sonst gleicher `CLAUDE_PID` (`/clear`)."""
    for stem, data in pointers:
        if stem == key and _workflow_file_exists(root, data["name"].strip()):
            return data["name"].strip()
    for _stem, data in pointers:
        if same_claude_process(_pointer_owner(data)) \
                and _workflow_file_exists(root, data["name"].strip()):
            return data["name"].strip()
    return ""


def same_claude_process(owner: dict) -> bool:
    """Gehoert der Vermerk zum eigenen Claude-Prozess (gleicher `CLAUDE_PID`, Boot-Id)?"""
    pid, boot = (os.environ.get("CLAUDE_PID") or "").strip(), _boot_id()
    theirs = str(owner.get("boot") or "")
    return bool(pid) and str(owner.get("pid") or "") == pid and (
        not boot or not theirs or theirs == boot)


def _handed_over_name(root: Path, pointers: list) -> str:
    """Zeiger der Vorgaengerin (#1031): `OPENSPEC_HANDOFF_PREV_PANE` gleich `pane` im
    Zeiger und die Pane steht als Weitergabe-Vermerk in `handed_over_panes`."""
    prev = (os.environ.get("OPENSPEC_HANDOFF_PREV_PANE") or "").strip()
    if not prev:
        return ""
    for _stem, data in pointers:
        if data.get("pane") != prev:
            continue
        name = data["name"].strip()
        try:
            state = json.loads(read_state_text(
                root / ".claude" / "workflows" / f"{name}.json", root))
        except Exception:
            continue
        state = state if isinstance(state, dict) else {}
        panes, pend = state.get("handed_over_panes"), state.get("handover_pending")
        if isinstance(panes, list) and prev in panes:
            return name
        try:  # vorlaeufiger Vermerk waehrend des Starts; verfaellt (Abbruch, SIGKILL)
            if pend.get("pane") == prev and time.time() - float(pend["at"]) < HANDOVER_PENDING_TTL:
                return name
        except Exception:
            pass
    return ""


HANDOVER_PENDING_TTL = 600  # Sekunden


def _main_chain(root: Path):
    """Bisherige Kette im Haupt-Ordner: Datei, settings.local.json, Env."""
    name = _read_active_file(root)
    if name:
        yield name, "file"
    name = ""
    try:
        settings_path = root / ".claude" / "settings.local.json"
        if settings_path.exists():
            settings = json.loads(settings_path.read_text())
            name = (settings.get("env") or {}).get("OPENSPEC_ACTIVE_WORKFLOW", "").strip()
    except (OSError, json.JSONDecodeError, KeyError, AttributeError):
        name = ""
    if name:
        yield name, "settings"
    name = os.environ.get("OPENSPEC_ACTIVE_WORKFLOW", "").strip()
    if name:
        yield name, "env"


def _foreign_owned(root: Path, key: str, name: str, pointers: list) -> bool:
    """Gehoert `name` einer anderen Sitzung (#1031)? Ohne Besitzer nein (Altbestand);
    lebt ein fremder Besitzer ja; sind alle tot, nur bei anderer lebender Sitzung."""
    owners = [_pointer_owner(data) for stem, data in pointers
              if stem != key and data["name"].strip() == name]
    if not owners:
        return False
    if any(_owner_process_alive(owner) for owner in owners):
        return True
    return _other_live_session(root)


def find_worktree_root() -> "Path | None":
    """Root of the working tree the session actually works in, or None.

    Counterpart to find_project_root(): that one resolves worktrees to the MAIN
    repo (correct for shared state — workflow JSONs, artifact registry, all of
    which must live in one place regardless of worktree). This one deliberately
    does NOT resolve, and is the right root for MEASUREMENTS against the working
    tree (`git diff`, `git status`, LoC, scope).

    Mixing the two is a silent failure mode: measuring the main repo from inside
    a worktree reports the delta of a different, usually clean tree — the limit
    then never triggers (Issue #96, fail-open) and, in the other direction,
    attributes a foreign delta to the session's own work (false alarm).

    Returns None when the session runs in the main repo; callers should fall
    back to find_project_root() then.
    """
    return _find_worktree_root()


def _find_worktree_root() -> "Path | None":
    """If CWD is inside a git worktree, return the worktree root (dir with .git FILE).

    Returns None if in the main repo (where .git is a directory, not a file).
    Mirrors workflow._worktree_root_if_any() — kept local to avoid circular imports.

    Implementation behind find_worktree_root(); kept as the patch point that
    existing tests inject (tests/test_workflow_resolution_consolidation.py et al.).
    """
    current = Path.cwd()
    while current != current.parent:
        git_marker = current / ".git"
        if git_marker.is_file():
            return current
        if git_marker.is_dir():
            return None
        current = current.parent
    return None


# --- Worktree-Grenze fuer Artefakt-Pfade (#516) --------------------------------
# Eine Stelle fuer "Worktree vor Hauptrepo" und die Grenzregel: erlaubt ist der
# eigene Worktree und das Hauptrepo OHNE fremde Worktrees darunter. Defaults
# werden zur Aufrufzeit gelesen (`_find_worktree_root`, `find_project_root`),
# damit Test-Patches wirken. `_UNSET` trennt "Default" von explizitem `wt=None`
# (Hauptrepo-Sitzung: jeder Worktree ist fremd).
_UNSET = object()


def _default_roots(wt, main) -> "tuple[Path | None, Path]":
    if wt is _UNSET:
        wt = _find_worktree_root()
    if main is None:
        main = find_project_root()
    return wt, main


def resolve_worktree_first(rel: str, wt=_UNSET, main: "Path | None" = None) -> Path:
    """Wurzel fuer einen relativen Pfad: eigener Worktree, wenn `rel` dort
    existiert, sonst das Hauptrepo (#509/#1478/#259, vereinheitlicht in #516)."""
    wt, main = _default_roots(wt, main)
    if wt is not None and (Path(wt) / rel).exists():
        return Path(wt)
    return Path(main)


def _is_linked_worktree_dir(directory: Path, main_git: Path) -> bool:
    """Traegt `directory` eine `.git`-DATEI mit `gitdir:` nach `<main>/.git/worktrees/`?
    Submodule (`.git/modules/`) und `.git`-Ordner zaehlen nicht."""
    marker = directory / ".git"
    try:
        if not marker.is_file():
            return False
        with open(marker, "r", errors="ignore") as fh:
            text = fh.read(4096)
        line = next((l for l in text.splitlines() if l.startswith("gitdir:")), "")
        if not line:
            return False
        gitdir = Path(line.split(":", 1)[1].strip())
        if not gitdir.is_absolute():
            gitdir = directory / gitdir
        gitdir = gitdir.resolve()
        base = main_git / "worktrees"
        return gitdir != base and gitdir.is_relative_to(base)
    except (OSError, ValueError, RuntimeError):
        return False


def is_foreign_worktree_path(resolved: Path, wt: "Path | None", main: Path) -> bool:
    """Liegt der (aufgeloeste) Pfad unter `main` in einem FREMDEN Worktree? (#516)

    Variante B: ein Vorfahre unterhalb von `main` (nicht `main`, nicht `wt`) ist
    ein verknuepfter Worktree (`.git`-Datei nach `<main>/.git/worktrees/`).
    Variante A: Pfad unter `<main>/.claude/worktrees/<x>/` mit `<x>` nicht der
    eigene Worktree — greift auch fuer nicht existierende Pfade.
    """
    main_r = Path(main).resolve()
    wt_r = Path(wt).resolve() if wt is not None else None
    resolved = Path(resolved)
    if resolved == main_r or not resolved.is_relative_to(main_r):
        return False
    main_git = (main_r / ".git").resolve()
    for anc in [resolved, *resolved.parents]:
        if anc == main_r or not anc.is_relative_to(main_r):
            break
        if anc != wt_r and _is_linked_worktree_dir(anc, main_git):
            return True
    parts = resolved.relative_to(main_r).parts
    if len(parts) >= 3 and parts[0] == ".claude" and parts[1] == "worktrees":
        own = (wt_r is not None and wt_r.parent == main_r / ".claude" / "worktrees"
               and wt_r.name == parts[2])
        return not own
    return False


def inside_own_roots(path: Path, wt=_UNSET, main: "Path | None" = None) -> bool:
    """Grenzregel (#516): nach `resolve()` unter dem eigenen Worktree, oder unter
    dem Hauptrepo und nicht in einem fremden Worktree. Fehler → False."""
    try:
        wt, main = _default_roots(wt, main)
        resolved = Path(path).resolve()
        if wt is not None and resolved.is_relative_to(Path(wt).resolve()):
            return True
        main_r = Path(main).resolve()
        return (resolved.is_relative_to(main_r)
                and not is_foreign_worktree_path(resolved, wt, main_r))
    except (OSError, ValueError, RuntimeError):
        return False


# Freigabe-Liste von tdd_enforcement und post_implementation_gate (#409).
# Laeuft auf dem Pfad RELATIV zur Worktree-/Projektwurzel: `.claude/` ist am
# Wurzelanfang verankert, `docs/`/`specs/` komponentenweise. Inhaltlich bewusst
# nicht an edit_gate angeglichen.
_HOOK_ALWAYS_ALLOWED = re.compile(
    r"(^\.claude/|(^|/)docs/|(^|/)specs/|\.md$|(^|/)\.gitignore$|\.txt$)"
)
_WORKTREE_PREFIX_RE = re.compile(r"^\.claude/worktrees/[^/]+/")


def _hook_candidate_roots() -> "list[Path]":
    """Worktree- und Projektwurzel, aufgeloest, laengste zuerst. Fehler → ausgelassen."""
    roots = []
    for finder in (_find_worktree_root, find_project_root):
        try:
            root = finder()
            if root is not None:
                roots.append(Path(root).resolve())
        except Exception:
            continue
    return sorted(set(roots), key=lambda r: len(r.parts), reverse=True)


def _resolve_relative_in_roots(raw: str) -> "str | None":
    """Relativen Pfad gegen cwd aufloesen (Symlinks, #437) und relativ zur
    laengsten passenden Wurzel liefern. None = ausserhalb aller Wurzeln,
    keine Wurzel oder Aufloesung fehlgeschlagen (lexikalisches Ergebnis gilt).
    """
    try:
        target = (Path.cwd() / raw).resolve()
        root = next((r for r in _hook_candidate_roots()
                     if target.is_relative_to(r)), None)
        if root is None:
            return None
        return posixpath.normpath(target.relative_to(root).as_posix())
    except (OSError, RuntimeError, ValueError):
        return None


def _relative_for_allowlist(file_path: str) -> "str | None":
    """Pfad relativ zur Wurzel (POSIX-Trenner); None = ausserhalb Projekt/Worktree.

    Relative Pfade werden nach der lexikalischen Pruefung gegen cwd aufgeloest
    und, wenn sie in einer Wurzel liegen, wie absolute relativiert (Symlinks,
    #437); sonst bleibt das lexikalische Ergebnis. Absolute Pfade werden gegen die laengste
    passende Wurzel relativiert (`is_relative_to`, nicht `startswith` — sonst
    passt `/proj` auf `/proj2/...`). Danach wird `..`/`.` normalisiert und jedes
    fuehrende `.claude/worktrees/<n>/` abgeschnitten (#409, #411).
    `""` = nicht frei (NUL-Byte, Ausbruch nach oben): kein Muster passt darauf.
    """
    raw = str(file_path or "")
    if "\x00" in raw:
        return ""  # NUL-Byte: resolve() wuerde ValueError werfen (#411)
    path = Path(raw)
    if not path.is_absolute():
        rel = raw.replace("\\", "/")
    else:
        try:
            path = path.resolve()
        except (OSError, RuntimeError):
            pass
        except ValueError:
            return ""
        roots = _hook_candidate_roots()
        if not roots:
            # Keine Wurzel ermittelbar: fail-safe nur den Dateinamen bewerten
            # (Endungen), damit kein Vorfahren-`docs/` freigibt.
            return path.name
        root = next((r for r in roots if path.is_relative_to(r)), None)
        if root is None:
            return None
        rel = path.relative_to(root).as_posix()
    # Erst normalisieren, dann Praefix abschneiden (#411): so faellt
    # `.claude/worktrees/a/../../../src/x.py` als Ausbruch auf.
    rel = posixpath.normpath(rel)
    if rel == ".." or rel.startswith("../") or posixpath.isabs(rel):
        return ""
    if not path.is_absolute():
        rel = _resolve_relative_in_roots(raw) or rel
    while True:
        stripped = _WORKTREE_PREFIX_RE.sub("", rel, count=1)
        if stripped == rel:
            return rel
        rel = stripped


def is_hook_always_allowed(file_path: str) -> bool:
    """True, wenn tdd_enforcement/post_implementation_gate den Pfad nicht pruefen.

    Frei sind `.claude/...` am Wurzelanfang, `docs/`, `specs/`, `.md`, `.txt`,
    Dateien namens `.gitignore` (#437) sowie Pfade ausserhalb von Projekt und Worktree (wie edit_gate #80).
    Relative Pfade ueber Symlinks werden wie absolute beurteilt (#437).
    """
    rel = _relative_for_allowlist(file_path)
    if rel is None:
        return True
    return bool(_HOOK_ALWAYS_ALLOWED.search(rel))


def get_active_workflow_name() -> str:
    """Unverändertes Verhalten — delegiert an resolve_active_workflow()."""
    return resolve_active_workflow()[0]


def gate_diagnostics(workflow: "dict | None" = None, **extra) -> str:
    """Bracketed diagnostics for block messages.

    Beispiel: '[wf=feature-login (env) | token=keins | phase=phase6_implement]'
    Fail-safe: jede Teilinfo, die nicht ermittelbar ist, wird zu '?' —
    der Builder wirft nie.
    """
    try:
        name, source = resolve_active_workflow()
    except Exception:
        name, source = "?", "?"
    parts = [f"wf={name or '—'} ({source})"]
    try:
        from override_token import has_valid_token
        parts.append("token=gültig" if has_valid_token(name or None) else "token=keins")
    except Exception:
        parts.append("token=?")
    try:
        if workflow:
            parts.append(f"phase={workflow.get('current_phase', '?')}")
    except Exception:
        parts.append("phase=?")
    try:
        for key, value in extra.items():
            parts.append(f"{key}={value}")
    except Exception:
        pass
    return "[" + " | ".join(parts) + "]"


def find_plugin_root() -> Path:
    """Plugin-Root: wo die Hook-Skripte liegen."""
    env = os.environ.get("CLAUDE_PLUGIN_ROOT", "").strip()
    if env:
        return Path(env)
    # Fallback: hook_utils.py liegt in plugin_root/core/hooks/
    candidate = Path(__file__).parent.parent.parent
    if (candidate / ".claude-plugin" / "plugin.json").exists():
        return candidate
    return candidate


def is_module_enabled(module_id: str) -> bool:
    """Check if a plugin module is enabled via OPENSPEC_ENABLED_MODULES env var."""
    enabled = os.environ.get("OPENSPEC_ENABLED_MODULES", "")
    return module_id in [m.strip() for m in enabled.split(",") if m.strip()]


# Werte, die "aus" bedeuten. Alles andere laesst das Framework an.
_FRAMEWORK_OFF_VALUES = {"off", "0", "false", "no", "disabled"}


def framework_disabled() -> bool:
    """True, wenn dieses Projekt den Workflow-Zwang abgeschaltet hat (#132).

    Zwei Wege, beide absichtlich:

        OPENSPEC_FRAMEWORK=off          eine Sitzung, ohne etwas zu committen
        framework:                      in der Projekt-Konfiguration
          enabled: false                (openspec.yaml / config.yaml / .claude/)

    Der Konfigurations-Weg ist der eigentliche, weil er das kann, was Claude
    Codes `enabledPlugins: false` nicht kann: einen git-Worktree ueberleben.
    Jene Datei wird pro VERZEICHNIS gelesen, ein Worktree bekommt eine leere —
    also feuerten dort alle Gates wieder, obwohl das Haupt-Checkout sie aus
    hatte. `find_project_root()` loest einen Worktree auf das Hauptrepo auf,
    eine Datei dort wird deshalb aus jedem Worktree gefunden; und weil sie im
    Repo liegt, ueberlebt sie auch einen frischen Klon und ein Plugin-Update.

    Abgeschaltet wird die Ceremony — Phasen, Spec-Pflicht, TDD-Gate,
    Freigabe-Gate, Stop-Lock. NICHT die Schutz-Guards: Secrets, Credentials,
    CLAUDE.md-Schutz und der Worktree-Schutz laufen weiter. Ein Schalter, der
    beides mitnimmt, entfernt still Schutz, den niemand abwaehlen wollte.

    Nur ein ausdrueckliches `enabled: false` schaltet ab. Fehlender Schluessel,
    leerer Abschnitt, Tippfehler: Gates bleiben an — ein Projekt darf seinen
    Schutz nicht durch eine Zeile verlieren, die niemand gelesen hat. Dieselbe
    Regel wie beim ADR-Gate in workflow.py.

    Wirft nie. Laesst sich die Konfiguration nicht lesen, ist die Antwort
    "nicht abgeschaltet" — eine kaputte YAML-Datei darf das Framework nicht
    stillschweigend ausknipsen.
    """
    if os.environ.get("OPENSPEC_FRAMEWORK", "").strip().lower() in _FRAMEWORK_OFF_VALUES:
        return True
    try:
        from config_loader import load_config
        section = load_config().get("framework", {})
    except Exception:
        return False
    return isinstance(section, dict) and section.get("enabled") is False


def worktree_required(cwd) -> bool:
    """False nur, wenn das Projekt die Worktree-Pflicht abgeschaltet hat (#1048).

        worktree:
          required: false               in der Projekt-Konfigurationsdatei

    Gelesen wird bewusst NUR die wirksame Projekt-Datei (`find_config_file`)
    per `yaml.safe_load`, nicht `load_config()`: dort wird
    `settings.local.json` darueber gemischt — die Datei liegt nicht im Repo,
    eine Sitzung koennte den Schutz sonst lokal selbst abschalten.

    Zusaetzlich muss die Git-Wurzel von `cwd` (erster Ordner mit `.git`)
    die Projekt-Wurzel sein; sonst gaebe `false` auch fremde Repositories,
    Untermodule oder eine Worktree-Kopie frei. Keine Umgebungsvariable.

    Wirft nie. Jeder Fehler und jeder andere Wert als `False` -> True.
    """
    try:
        import yaml
        import config_loader

        root = find_project_root().resolve()
        config_file = config_loader.find_config_file(root)
        if config_file is None:
            return True
        with open(config_file, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return True
        section = data.get("worktree")
        if not isinstance(section, dict) or section.get("required") is not False:
            return True
        start = Path(cwd).resolve()
        git_root = next((p for p in (start, *start.parents) if (p / ".git").exists()), None)
        return git_root is None or git_root != root
    except Exception:
        return True


def is_test_file(file_path: str) -> bool:
    """Check if a file is a test file."""
    test_patterns = [
        "test_", "_test.", ".test.", "tests/", "spec/", "_spec.",
        "Test.", "Tests/", "UITests/",
    ]
    return any(pattern in file_path for pattern in test_patterns)


# --- Issue-Nummer eines Workflows (Issue #513) ------------------------------
# Eine Regel fuer workflow.py und session_singleton_guard.py. Die fruehere
# "erste Ziffernfolge" machte aus i18n-a2-e2e-2681 die 18.

_ISSUE_DIGITS_RE = re.compile(r"[0-9]+")
_ISSUE_NAME_PREFIXES = frozenset({"fix", "feat", "feature", "bug", "issue", "gh"})


def issue_number_from_name(name) -> "str | None":
    """Issue-Nummer aus dem Workflow-Namen, nur an eindeutiger Stelle. Wirft nie.

    Teile an `-`/`_`; Zahl = Teil nur aus ASCII-Ziffern. Erster Teil Zahl
    (`513-foo`), Praefix fix/feat/feature/bug/issue/gh + Zahl (`fix-1761-xyz`),
    letzter Teil Zahl mit Nicht-Zahl davor (`i18n-a2-e2e-2681`); sonst None.
    """
    try:
        if not isinstance(name, str) or not name:
            return None
        parts = [p for p in re.split(r"[-_]", name) if p]
        if not parts:
            return None

        def is_num(part: str) -> bool:
            return bool(_ISSUE_DIGITS_RE.fullmatch(part))

        if is_num(parts[0]):
            return parts[0]
        if len(parts) >= 2 and parts[0].lower() in _ISSUE_NAME_PREFIXES and is_num(parts[1]):
            return parts[1]
        if is_num(parts[-1]) and (len(parts) < 2 or not is_num(parts[-2])):
            return parts[-1]
        return None
    except Exception:
        return None


def workflow_issue_number(data) -> "str | None":
    """Issue-Nummer eines Workflow-States: Feld `issue_number` vor Namensregel. Wirft nie."""
    try:
        if not isinstance(data, dict):
            return None
        value = data.get("issue_number")
        if isinstance(value, bool):
            value = None
        if isinstance(value, int) and value > 0:
            return str(value)
        if isinstance(value, str):
            digits = value[1:] if value.startswith("#") else value
            if _ISSUE_DIGITS_RE.fullmatch(digits) and int(digits) > 0:
                return str(int(digits))  # #514 F001: "0" ungueltig, "007" -> "7"
        return issue_number_from_name(data.get("name"))
    except Exception:
        return None


# --- Beobachtbare Oberflaeche (Issue #260) ---------------------------------
# Zwei Musterlisten als Modul-Konstanten, per Config ueberschreibbar (Vorbild
# bash_gate.E2E_*_PATTERNS), geprueft per re.search gegen den Pfad, wie git ihn
# liefert: repo-relativ, Forward-Slashes. `is_code_file()` prueft die falsche
# Achse und passt NICHT: ein .swift-Service ist Code ohne Oberflaeche, eine
# .strings-Datei ist kein Code, hat aber eine.

# Die ersten vier Muster setzen PO-Entscheidung E1 um: Befehlstexte, die der PO
# beim Tippen eines Slash-Befehls liest, sind Oberflaeche — nicht Doku.
OBSERVABLE_SURFACE_PATTERNS = [
    r"(^|/)core/commands/.*\.md$",
    r"(^|/)\.claude/commands/.*\.md$",
    r"(^|/)skills/[^/]+/SKILL\.md$",
    r"(^|/)CLAUDE\.md$",
    r"(^|/)lovelace/.*\.ya?ml$",
    r"\.(strings|xcstrings)$",
    r"\.xcassets/",
]

# Bewusst NICHT enthalten: kein pauschales \.md$, kein pauschales ^\.claude/,
# keine generische YAML-Regel. Was keine der beiden Listen trifft, gilt als
# "unbekannt" und damit als streng (Schritt 9) — diese Regel traegt die
# Sicherheit des ganzen Verfahrens.
OBSERVABLE_NON_SURFACE_PATTERNS = [
    r"^docs/",
    r"^tests?/",
    r"(^|/)test_[^/]+\.py$",
    r"(^|/)[^/]+_test\.(py|go|js|ts)$",
    r"(^|/)[^/]+Tests?\.swift$",
    r"^core/hooks/",
    r"^scripts/",
    r"^\.github/",
    r"(^|/)(CHANGELOG|README|CONTRIBUTING)\.md$",
    r"(^|/)\.gitignore$",
    r"(^|/)\.editorconfig$",
]


def _observable_str_list(value) -> bool:
    """Form-Pruefung (Schritt 1): Liste aus Strings?"""
    return isinstance(value, list) and all(isinstance(i, str) for i in value)


def _observable_compile(patterns: "list[str]") -> "list | None":
    """Muster vorab uebersetzen; None, wenn eines kaputt ist. Eines davon
    stillschweigend zu ueberspringen waere fail-open."""
    compiled = []
    for pattern in patterns:
        try:
            compiled.append(re.compile(pattern))
        except re.error:
            return None
    return compiled


def _observable_matches(path: str, compiled: "list") -> bool:
    return any(rx.search(path) for rx in compiled)


def _observable_git(args: "list[str]", cwd: Path) -> "tuple[int, str]":
    """`git <args>` in `cwd` → (rc, stdout). Wirft nie. `subprocess` bewusst
    lokal importiert: das Modul zieht es auf oberster Ebene nicht herein."""
    import subprocess
    try:
        proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                              text=True, timeout=30)
        return proc.returncode, proc.stdout or ""
    except Exception:
        return 1, ""


def _observable_base(cwd: Path, base_branch: str) -> "tuple[str | None, str]":
    """Merge-Base gegen den Basis-Stand → (merge_base, fehlergrund). KEIN
    literaler Rueckfallwert wie "origin/main": ohne Config-Wert und ohne
    `origin/HEAD` ist die Antwort "no-base" (streng), kein geratener Zweig."""
    base = base_branch.strip()
    if not base:
        rc, out = _observable_git(
            ["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], cwd)
        if rc != 0 or not out.strip():
            return None, "no-base"
        base = out.strip()
    rc, out = _observable_git(["merge-base", base, "HEAD"], cwd)
    if rc != 0:
        return None, "git-error"
    if not out.strip():
        return None, "no-base"
    return out.strip(), ""


DEFAULT_BASE_REF = "origin/main"
_BASE_REF_RE = re.compile(r"^origin/[A-Za-z0-9][A-Za-z0-9._/-]*$")


def workflow_base_ref(wf: "dict | None") -> str:
    """Basiszweig des Workflows (#875); fehlt das Feld (alter State): origin/main.
    Liest nur, migriert den State nicht."""
    value = (wf or {}).get("base_branch")
    return value if isinstance(value, str) and value else DEFAULT_BASE_REF


def normalize_base_ref(name: str) -> str:
    """Eingabe → `origin/<zweig>` (#875); ungueltig → ValueError mit Grund.

    Erlaubt `^origin/[A-Za-z0-9][A-Za-z0-9._/-]*$`, kein `..`, `//`, `@{`, kein
    Ende auf `/`, `.` oder `.lock`, hoechstens 200 Zeichen; zusaetzlich muss
    `git check-ref-format --branch` den Zweignamen annehmen."""
    raw = name if isinstance(name, str) else ""
    ref = raw if raw.startswith("origin/") else f"origin/{raw}"
    if (len(ref) > 200 or not _BASE_REF_RE.match(ref)
            or any(bad in ref for bad in ("..", "//", "@{"))
            or ref.endswith(("/", ".", ".lock"))):
        raise ValueError(f"ungueltiger Basiszweig: {raw[:60]!r} "
                         "(erlaubt: origin/<zweig> aus A-Z a-z 0-9 . _ / -)")
    try:
        proc = subprocess.run(["git", "check-ref-format", "--branch", ref[len("origin/"):]],
                              capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"git check-ref-format nicht ausfuehrbar: {exc}") from exc
    if proc.returncode != 0:
        raise ValueError(f"ungueltiger Basiszweig: {raw[:60]!r} (git check-ref-format)")
    return ref


def _observable_files(cwd: Path, merge_base: str) -> "tuple[list[str] | None, str]":
    """Vereinigung aus vier git-Quellen → (sortierte Pfade, fehlergrund). Je
    nach Stand der Phase 7 ist alles, nichts oder nur ein Teil eingecheckt;
    Quelle 4 (`ls-files --others`) ist Pflicht, sonst erschiene eine neu
    angelegte, noch nicht hinzugefuegte Datei als "keine Aenderung"."""
    sources = (
        ["diff", "--name-only", "--no-renames", f"{merge_base}...HEAD"],
        ["diff", "--name-only", "--no-renames", "--cached"],
        ["diff", "--name-only", "--no-renames"],
        ["ls-files", "--others", "--exclude-standard"],
    )
    found = set()
    for args in sources:
        rc, out = _observable_git(args, cwd)
        if rc != 0:
            return None, "git-error"
        found.update(line.strip() for line in out.splitlines() if line.strip())
    return sorted(found), ""


def observable_surface_report() -> dict:
    """Zaehlende Variante: {'surface', 'reason', 'files', 'root'}. Die
    CLI-Auskunft braucht neben Urteil und Begruendung auch Dateianzahl und
    Messwurzel. Die neun Vertragsschritte stehen ausschliesslich hier."""
    try:
        root = find_worktree_root() or find_project_root()
    except Exception:
        root = Path.cwd()
    root_str = str(root)

    def result(surface: bool, reason: str, files: int = 0) -> dict:
        return {"surface": surface, "reason": reason, "files": files, "root": root_str}

    # Schritt 1: Form des Config-Blocks. Ein FEHLENDER Block ist NICHT
    # ungueltig — dann gelten die Modul-Konstanten und enabled=true.
    try:
        from config_loader import load_config
        raw = load_config().get("observable_surface", {})
    except Exception:
        raw = {}
    if not isinstance(raw, dict):
        return result(True, "config-invalid")
    surface_patterns = raw.get("surface_patterns", OBSERVABLE_SURFACE_PATTERNS)
    non_surface_patterns = raw.get("non_surface_patterns",
                                   OBSERVABLE_NON_SURFACE_PATTERNS)
    base_branch = raw.get("base_branch")
    if not _observable_str_list(surface_patterns):
        return result(True, "config-invalid")
    if not _observable_str_list(non_surface_patterns):
        return result(True, "config-invalid")
    if base_branch is not None and not isinstance(base_branch, str):
        return result(True, "config-invalid")
    surface_rx = _observable_compile(surface_patterns)
    non_surface_rx = _observable_compile(non_surface_patterns)
    if surface_rx is None or non_surface_rx is None:
        return result(True, "config-invalid")

    # Schritt 2: abgeschaltet ist streng.
    if not raw.get("enabled", True):
        return result(True, "disabled")

    # Schritt 3/4/5: Messwurzel (oben), Basis-Stand, git-Fehler.
    merge_base, error = _observable_base(root, base_branch or "")
    if merge_base is None:
        return result(True, error)
    paths, error = _observable_files(root, merge_base)
    if paths is None:
        return result(True, error)

    # Schritt 6: leere Liste VOR Schritt 7/8 — `all([])` ist True, eine leere
    # Liste wuerde sonst faelschlich als "keine Oberflaeche" durchgehen.
    count = len(paths)
    if count == 0:
        return result(True, "empty-list")

    # Schritt 7: ein einziger Surface-Treffer genuegt.
    for path in paths:
        if _observable_matches(path, surface_rx):
            return result(True, f"{path} trifft surface", count)

    # Schritt 8: der EINZIGE Weg zu "keine Oberflaeche".
    if all(_observable_matches(path, non_surface_rx) for path in paths):
        return result(False, f"alle {count} Dateien ohne Oberfläche", count)

    # Schritt 9: unbekannte Datei → streng.
    for path in paths:
        if not _observable_matches(path, non_surface_rx):
            return result(True, f"{path} unbekannt", count)
    return result(True, "unbekannt", count)


# --- Gegenpruefung nach Risiko (#342) ---------------------------------------
# Startwerte; identisch zum Block `adversary_risk` in config.yaml und dessen
# Rueckfall, wenn der Block fehlt. Das Risiko kommt NUR aus der Dateiliste,
# nie aus Selbsteinstufung oder Zeilenzahl. Was keine Liste trifft, ist hoch.
ADVERSARY_HIGH_RISK_PATTERNS = [
    r"^core/hooks/",
    r"^hooks/",
    r"^core/agents/",
    r"^scripts/",
    r"^modules/",
    r"^setup\.py$",
    r"^config\.yaml$",
    r"^\.github/",
    r"^\.claude-plugin/",
    r"(^|/)\.env",
    r"secret",
]
ADVERSARY_LOW_RISK_PATTERNS = [
    r"^docs/",
    r"^tests?/",
    r"(^|/)test_[^/]+\.py$",
    r"^core/commands/[^/]+\.md$",
    r"^skills/[^/]+/SKILL\.md$",
    r"(^|/)(CHANGELOG|README|CONTRIBUTING)\.md$",
    r"(^|/)CLAUDE\.md$",
    r"(^|/)\.gitignore$",
]
ADVERSARY_LOW_RISK_MIN_ROUNDS = 1
ADVERSARY_HIGH_MIN_ROUNDS = 2


def adversary_risk_report() -> dict:
    """Schwester von `observable_surface_report`: {'risk', 'reason', 'files',
    'root', 'min_rounds'}. `risk` ist "hoch" oder "niedrig"; `files` die Anzahl.
    Fail-closed: jeder Fehler, jede Unsicherheit, jede unbekannte Datei ergibt
    "hoch" mit 2 Runden. Liest nur, schreibt nichts, blockt nichts. Auch ein
    unerwarteter Fehler ergibt "hoch" (aeusserer Fangschirm)."""
    try:
        root = find_worktree_root() or find_project_root()
    except Exception:
        root = Path.cwd()
    root_str = str(root)

    def result(risk: str, reason: str, files: int = 0, rounds: int = 2) -> dict:
        return {"risk": risk, "reason": reason, "files": files, "root": root_str,
                "min_rounds": rounds}

    try:
        # Schritt 1: Form des Config-Blocks. Fehlender Block = Modul-Konstanten.
        try:
            from config_loader import load_config
            raw = load_config().get("adversary_risk", {})
        except Exception:
            raw = {}
        if not isinstance(raw, dict):
            return result("hoch", "config-invalid")
        high_patterns = raw.get("high_risk_patterns", ADVERSARY_HIGH_RISK_PATTERNS)
        low_patterns = raw.get("low_risk_patterns", ADVERSARY_LOW_RISK_PATTERNS)
        base_branch = raw.get("base_branch")
        if not _observable_str_list(high_patterns) or not _observable_str_list(low_patterns):
            return result("hoch", "config-invalid")
        if base_branch is not None and not isinstance(base_branch, str):
            return result("hoch", "config-invalid")
        high_rx = _observable_compile(high_patterns)
        low_rx = _observable_compile(low_patterns)
        if high_rx is None or low_rx is None:
            return result("hoch", "config-invalid")

        # Schritt 2: nur ein ausdrueckliches `true` (bzw. fehlender Schluessel)
        # laesst die Staffelung zu; alles andere ist streng.
        if raw.get("enabled", True) is not True:
            return result("hoch", "disabled")

        # Schritt 3-5: Basis-Stand, Dateiliste, git-Fehler.
        merge_base, error = _observable_base(root, base_branch or "")
        if merge_base is None:
            return result("hoch", error)
        paths, error = _observable_files(root, merge_base)
        if paths is None:
            return result("hoch", error)

        # Schritt 6: leere Liste VOR `all(...)` (all([]) ist True).
        count = len(paths)
        if count == 0:
            return result("hoch", "empty-list")

        # Schritt 7: ein Hochrisiko-Treffer genuegt.
        for path in paths:
            if _observable_matches(path, high_rx):
                return result("hoch", f"{path} trifft hoch", count)

        # Schritt 8: unbekannte Datei -> hoch.
        for path in paths:
            if not _observable_matches(path, low_rx):
                return result("hoch", f"{path} unbekannt", count)

        # Schritt 9: der EINZIGE Weg zu "niedrig". Der Rundenwert gilt nur,
        # wenn er ein echter int 1..2 ist (bool/Text/Float/0/negativ -> 2).
        value = raw.get("low_risk_min_rounds", ADVERSARY_LOW_RISK_MIN_ROUNDS)
        rounds = value if (type(value) is int and 1 <= value <= 2) else 2
        return result("niedrig", f"alle {count} Dateien nur Text, Doku, Tests", count, rounds)
    except Exception:
        return result("hoch", "error")


def has_observable_surface() -> "tuple[bool, str]":
    """Hat der Arbeitsstand eine fuer den PO beobachtbare Oberflaeche?

    `(True, grund)`: hat oder koennte eine haben → die Schlussfrage in
    `/60-validate` bleibt. `(False, grund)`: sicher keine → sie entfaellt.
    Fail-CLOSED — nur der positive Nachweis, dass JEDE geaenderte Datei
    nachweislich keine Oberflaeche beruehrt, fuehrt zu False; jede Unsicherheit
    (kaputte oder abgeschaltete Config, kein Basis-Stand, git-Fehler, leere
    Dateiliste, unbekannte Endung) liefert True. Die Reihenfolge der neun
    Pruefungen ist Vertragsbestandteil (siehe `observable_surface_report()`).
    Liest nur, schreibt nichts, blockt nichts: sie unterdrueckt eine
    Rueckfrage, sie erlaubt nichts.
    """
    report = observable_surface_report()
    return bool(report["surface"]), str(report["reason"])


# --- Kontext-Haushalt: Kontextgroesse messen, Schnitt empfehlen ------------------
# Ein Schritt mit 200k Token Kontext kostet etwa das Fuenffache eines Schritts mit
# 40k; 70-75 % des Wiederlesens entstehen oberhalb von 100k. Die Hooks lesen die
# Kontextgroesse aus dem Transcript (letzte assistant-Zeile: input + cache_create +
# cache_read = Prompt-Groesse der letzten Anfrage) und merken sie je Sitzung unter
# `.claude/context_usage/<session_id>.json`. `workflow.py context` liest den Wert
# und meldet `CONTEXT_CUT=on`, sobald die wirksame Schwelle erreicht ist:
# `max(clear_threshold_tokens, baseline_tokens + growth_tokens)` (#557). Die
# Baseline ist der erste Messwert der Sitzung (Grundkontext; in Cloud-Sitzungen
# ~100k) und wird bei einem Abfall um mehr als 30 % (`/clear`, `/compact`) neu
# gesetzt. Alles fail-open: ein Fehler bei der Messung aendert nie eine
# Gate-Entscheidung.
CONTEXT_BUDGET_DEFAULT_THRESHOLD = 100_000
CONTEXT_BUDGET_DEFAULT_GROWTH = 75_000     # Wachstumsbudget ueber dem Grundkontext (#557)
CONTEXT_BUDGET_REPEAT_EVERY = 50_000       # Hinweis erneut je 50k ueber der Schwelle
CONTEXT_USAGE_DIRNAME = "context_usage"
CONTEXT_USAGE_MAX_AGE_S = 12 * 3600        # aeltere Messungen gelten als fremd/veraltet
_TRANSCRIPT_TAIL_BYTES = 512 * 1024


def context_budget_settings(config: "dict | None" = None) -> dict:
    """`{"enabled": bool, "threshold": int, "growth": int}` aus `context_budget`.

    Nur das Literal `false` schaltet ab; Schwelle (`clear_threshold_tokens`) und
    Wachstumsbudget (`growth_tokens`, #557) muessen ein int >= 1000 sein, sonst
    gilt der Default. Fail-open: jeder Fehler ergibt Default-Werte.
    """
    enabled, threshold = True, CONTEXT_BUDGET_DEFAULT_THRESHOLD
    growth = CONTEXT_BUDGET_DEFAULT_GROWTH
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        section = config.get("context_budget") if isinstance(config, dict) else None
        if isinstance(section, dict):
            if section.get("enabled") is False:
                enabled = False
            value = section.get("clear_threshold_tokens")
            if type(value) is int and value >= 1000:
                threshold = value
            value = section.get("growth_tokens")
            if type(value) is int and value >= 1000:
                growth = value
    except Exception:
        pass
    return {"enabled": enabled, "threshold": threshold, "growth": growth}


def effective_context_threshold(settings: dict, baseline) -> int:
    """Wirksame Schwelle (#557): `max(threshold, baseline + growth)`.

    Ohne brauchbare Baseline (None, kein int, alte Messdatei) gilt nur `threshold`.
    """
    threshold = settings.get("threshold", CONTEXT_BUDGET_DEFAULT_THRESHOLD)
    growth = settings.get("growth", CONTEXT_BUDGET_DEFAULT_GROWTH)
    if type(baseline) is not int:
        return threshold
    return max(threshold, baseline + growth)


def context_tokens_from_transcript(path) -> "int | None":
    """Kontextgroesse der letzten Hauptsitzungs-Antwort im Transcript (Tokens).

    Liest nur die letzten `_TRANSCRIPT_TAIL_BYTES`, von hinten: erste
    `assistant`-Zeile ohne `isSidechain` mit `message.usage`. Wert = input +
    cache_creation + cache_read. None, wenn nichts Brauchbares gefunden wurde.
    """
    try:
        p = Path(path)
        size = p.stat().st_size
        with open(p, "rb") as fh:
            if size > _TRANSCRIPT_TAIL_BYTES:
                fh.seek(size - _TRANSCRIPT_TAIL_BYTES)
                fh.readline()  # angeschnittene Zeile verwerfen
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except (OSError, ValueError):
        return None
    for line in reversed(lines):
        if '"assistant"' not in line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict) or row.get("type") != "assistant" or row.get("isSidechain"):
            continue
        msg = row.get("message")
        usage = msg.get("usage") if isinstance(msg, dict) else None
        if not isinstance(usage, dict):
            continue
        total = 0
        for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"):
            value = usage.get(key)
            if type(value) is int and value > 0:
                total += value
        if total > 0:
            return total
    return None


def session_transcript_path(session_id=None) -> "Path | None":
    """Transcript der Sitzung finden (#675): `<CLAUDE_CONFIG_DIR oder ~/.claude>/
    projects/*/<sid>.jsonl`, bei mehreren das juengste nach mtime.

    Sitzungs-Id aus dem Argument, sonst `CLAUDE_CODE_SESSION_ID`; ungueltige Id
    (nicht `[A-Za-z0-9_.-]{1,128}`, `.`/`..`) oder kein Treffer ergibt None. Wirft nie.
    """
    try:
        sid = str(session_id or os.environ.get("CLAUDE_CODE_SESSION_ID", "") or "")
        if sid in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", sid):
            return None
        config = os.environ.get("CLAUDE_CONFIG_DIR", "")
        base = Path(config) if config else Path.home() / ".claude"
        candidates = [p for p in (base / "projects").glob(f"*/{sid}.jsonl") if p.is_file()]
        if not candidates:
            return None
        return max(candidates, key=lambda p: p.stat().st_mtime)
    except Exception:
        return None


def context_usage_dir(root=None) -> Path:
    base = Path(root) if root is not None else find_project_root()
    return base / ".claude" / CONTEXT_USAGE_DIRNAME


def _context_usage_file(session_id: str, root=None) -> "Path | None":
    sid = str(session_id or "").strip()
    if not sid or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", sid):
        return None
    return context_usage_dir(root) / f"{sid}.json"


def record_context_usage(session_id: str, tokens: int, root=None,
                         announced_bucket: "int | None" = None) -> "dict | None":
    """Messung je Sitzung speichern; `announced_bucket` nur ueberschreiben, wenn gegeben.

    `baseline_tokens` (#557): fehlt sie in der vorigen Messung, ist der aktuelle
    Wert die Baseline. Liegt der Wert mehr als 30 % unter dem vorigen (`/clear`,
    `/compact`), wird die Baseline neu gesetzt und `announced_bucket` auf 0
    zurueckgesetzt (ein ausdruecklich gegebener `announced_bucket` gewinnt).
    """
    path = _context_usage_file(session_id, root)
    if path is None or type(tokens) is not int:
        return None
    previous = read_context_usage(session_id, root, fallback_newest=False) or {}
    baseline, bucket = previous.get("baseline_tokens"), previous.get("announced_bucket", 0)
    prev_tokens = previous.get("tokens")
    if type(baseline) is not int:
        baseline = tokens
    elif type(prev_tokens) is int and tokens * 10 < prev_tokens * 7:
        baseline, bucket = tokens, 0
    data = {
        "session_id": str(session_id),
        "tokens": tokens,
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "announced_bucket": announced_bucket if announced_bucket is not None else bucket,
        "baseline_tokens": baseline,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(path, data, path.parent)
    except Exception:
        return None
    return data


def read_context_usage(session_id: "str | None" = None, root=None,
                       fallback_newest: bool = True) -> "dict | None":
    """Messung lesen: per Sitzungs-Id, sonst `CLAUDE_CODE_SESSION_ID`, sonst (nur mit
    `fallback_newest`) die juengste Datei, hoechstens `CONTEXT_USAGE_MAX_AGE_S` alt.
    None, wenn nichts da ist."""
    try:
        sid = session_id or os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        path = _context_usage_file(sid, root) if sid else None
        if path is None or not path.is_file():
            if not fallback_newest:
                return None
            directory = context_usage_dir(root)
            if not directory.is_dir():
                return None
            candidates = [p for p in directory.glob("*.json") if p.is_file()]
            if not candidates:
                return None
            path = max(candidates, key=lambda p: p.stat().st_mtime)
            if time.time() - path.stat().st_mtime > CONTEXT_USAGE_MAX_AGE_S:
                return None
        data = read_state_json(path, path.parent)
        if not isinstance(data, dict) or type(data.get("tokens")) is not int:
            return None
        return data
    except Exception:
        return None


def context_bucket(tokens: int, threshold: int) -> int:
    """0 unter der Schwelle; ab der Schwelle 1, danach +1 je `CONTEXT_BUDGET_REPEAT_EVERY`."""
    if type(tokens) is not int or tokens < threshold:
        return 0
    return 1 + (tokens - threshold) // CONTEXT_BUDGET_REPEAT_EVERY


def _de_thousands(n: int) -> str:
    return f"{n:,}".replace(",", ".")


_CONTEXT_SAVING_HINT = (
    "Nachschlagen (\"Wo wird X benutzt?\") an einen Explore-Teilagenten abgeben, "
    "Dateien nur mit Zeilenbereich lesen, Befehle buendeln (`workflow.py batch`, "
    "`ship.py`)."
)


def context_stop_applies(root=None) -> bool:
    """Haelt die Phasenkette beim Kontext-Schnitt fuer `/clear` an? (#658, #662)

    True genau dann, wenn der Autonomie-Modus nicht `auto` ist (dort tippt der
    PO ohnehin `/clear` und den Folgebefehl). Im Auto-Modus kaeme `/clear` von
    niemandem (das Herdr-Auto-/clear ist mit #663 entfernt): False, die Kette laeuft
    weiter. Import lazy (workflow.py importiert diese Datei). Wirft der Aufruf,
    liefert der Helfer True (Halt wie vor #658). `root` ist fuer kuenftige
    Aufrufer reserviert; die Quelle bestimmt das Projekt selbst.
    """
    try:
        import workflow
        return workflow.autonomy_mode() != "auto"
    except Exception:
        return True


def context_cut_note(tokens: int, threshold: int, autark: bool = False,
                     stop: bool = True) -> str:
    """Hinweistext fuer Claude, wenn der Kontext die Schwelle erreicht hat.

    `autark=True` (#551): ein autarker Auftrag laeuft — kein Halt fuer `/clear`,
    stattdessen die automatische Komprimierung von Claude Code.
    `stop=False` (#658/#662, Auto-Modus, siehe `context_stop_applies`):
    niemand fuehrt `/clear` aus — weiterarbeiten, Nachschlagen an Teilagenten,
    Claude Code komprimiert automatisch. `stop=True` (Default): Halt-Wortlaut,
    Signal ist `workflow.py context` -> `CONTEXT_STOP=on`.
    """
    head = (
        f"KONTEXT-SCHWELLE: Dieser Kontext hat ~{_de_thousands(tokens)} Token "
        f"(Schwelle {_de_thousands(threshold)}). Jeder weitere Schritt zahlt das "
        "Wiederlesen des gesamten Kontexts. "
    )
    if autark:
        return head + (
            "Ein autarker Auftrag läuft (.claude/auftrag.json): die Kette wird für "
            "`/clear` nicht angehalten, arbeite weiter; Claude Code komprimiert den "
            "Kontext automatisch (`/compact`). Sichere den Stand laufend auf der "
            "Platte (Workflow-State, Commit oder Issue-Kommentar). Sparen: "
        ) + _CONTEXT_SAVING_HINT
    if not stop:
        return head + (
            "Auto-Modus: niemand führt `/clear` aus, die Kette wird nicht "
            "angehalten, weiterarbeiten; Claude Code komprimiert den "
            "Kontext automatisch (`/compact`). Sichere den Stand laufend auf der "
            "Platte (Workflow-State, Commit oder Issue-Kommentar). Sparen: "
        ) + _CONTEXT_SAVING_HINT
    return head + (
        "Bring den laufenden Block zu Ende (Spec "
        "fertig, PR angelegt, Phasenwechsel), sichere den Stand auf der Platte "
        "(Workflow-State, Commit oder Issue-Kommentar) und beende den Turn mit "
        "Checkpoint-Block und Du-Zeile, damit `/clear` gefahrlos ist; die "
        "Übergabe-Datei (`.claude/workflows/_handoff/<workflow>.md`) trägt den Stand "
        "in die nächste Sitzung. Den "
        "naechsten Skill NICHT selbst aufrufen (`workflow.py context` -> "
        "CONTEXT_STOP=on). Bis dahin: "
    ) + _CONTEXT_SAVING_HINT


# --- Auftragsliste auf der Platte (Issue #551, je Sitzung #613) -------------
# Ein Mehr-Issue-Auftrag des PO als Datei im Haupt-Repo: ueberlebt `/clear` und
# Worktree-Wechsel. Seit #613 gehoert er der Sitzung, die ihn anlegt
# (`auftrag_owner_key`): `.claude/auftrag/<key>.json`; nur ohne jede Kennung gilt
# wie bisher `.claude/auftrag.json` je Projekt. Eine besitzerlose
# `.claude/auftrag.json` (Altbestand) sehen Sitzungen mit Kennung nur ueber
# `legacy_auftrag` und uebernehmen sie ausdruecklich (`queue claim`). Lesen nur
# aus echter eigener Datei (#416/#422), Schreiben atomar. Alles fail-open;
# Kill-Switch `auftrag.enabled: false`.

AUFTRAG_FILENAME = "auftrag.json"
AUFTRAG_DIRNAME = "auftrag"
_OWNER_KEY_RE = re.compile(r"[^A-Za-z0-9_.-]")


def auftrag_owner_key() -> str:
    """Sitzungskennung fuer den Auftrag (#613); "" ohne Kennung.

    `session-<CLAUDE_CODE_SESSION_ID>` (#1386: der Workspace des alten herdr zaehlt
    nicht mehr). Fremde Zeichen werden `_`.
    """
    value = (os.environ.get("CLAUDE_CODE_SESSION_ID") or "").strip()
    if value:
        return f"session-{_OWNER_KEY_RE.sub('_', value)}"[:80]
    return ""


def _boot_id() -> str:
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return ""


def _auftrag_owner_record(key: str) -> dict:
    """Besitzer-Vermerk in der Datei (#613): Schluessel, Claude-Prozess, Boot-Id."""
    return {"key": key, "pid": (os.environ.get("CLAUDE_PID") or "").strip(),
            "boot": _boot_id()}


def auftrag_settings(config: "dict | None" = None) -> dict:
    """`{"enabled": bool}` aus `auftrag` der Config; nur das Literal `false` schaltet ab."""
    enabled = True
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        section = config.get("auftrag") if isinstance(config, dict) else None
        if isinstance(section, dict) and section.get("enabled") is False:
            enabled = False
    except Exception:
        pass
    return {"enabled": enabled}


def auftrag_path(root=None, owner: "str | None" = None) -> Path:
    """Datei des Auftrags; ohne `root` das Haupt-Repo (`find_project_root`).

    `owner=None` heisst Kennung der laufenden Sitzung (#613): mit Kennung
    `<root>/.claude/auftrag/<key>.json`, ohne (bzw. `owner=""`) die projektweite
    `<root>/.claude/auftrag.json`.
    """
    base = Path(root) if root is not None else find_project_root()
    key = auftrag_owner_key() if owner is None else owner
    if not key:
        return base / ".claude" / AUFTRAG_FILENAME
    return base / ".claude" / AUFTRAG_DIRNAME / f"{key}.json"


def _session_files(base: Path, key: str) -> "list[tuple[Path, dict]]":
    """Andere Auftragskopien im Auftragsordner als (Pfad, Besitzer-Vermerk).

    Alle `*.json` (#763): neben `session-*` auch `herdr-<Arbeitsbereich>`, denn
    nach einer Uebergabe in einen neuen Arbeitsbereich wechselt die herdr-Kennung;
    ob eine Kopie verwaist ist, entscheidet `_owner_process_alive`. Kaputte fallen weg.
    """
    folder = base / ".claude" / AUFTRAG_DIRNAME
    out = []
    if not folder.is_dir():
        return out
    for path in sorted(folder.glob("*.json")):
        if path.name == f"{key}.json":
            continue
        try:
            owner = json.loads(read_state_text(path, base)).get("owner")
        except Exception:
            continue
        out.append((path, owner if isinstance(owner, dict) else {}))
    return out


def _owner_process_alive(owner: dict) -> bool:
    """Lebt der Claude-Prozess des Besitzers noch (gleicher Boot, PID lebt)?

    Unbekannte PID (ohne `CLAUDE_PID` geschrieben) zaehlt als lebend: ohne Beleg,
    dass die Sitzung endete, wird ihr Auftrag nie verwaist (Adversary F001).
    """
    theirs, boot = str(owner.get("boot") or ""), _boot_id()
    if theirs and boot and theirs != boot:
        return False
    try:
        pid = int(str(owner.get("pid") or ""))
    except ValueError:
        return True
    if pid <= 0:
        return True
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except Exception:
        return False


def _auftrag_predecessor(base: Path, key: str) -> "Path | None":
    """Auftrag derselben Sitzung vor `/clear` (#613) oder None.

    `/clear` vergibt eine neue `CLAUDE_CODE_SESSION_ID`, der Claude-Prozess
    (`CLAUDE_PID`) bleibt: eine andere `session-*`-Datei mit gleichem `owner.pid`
    (und passender Boot-Id, falls beide eine kennen) gehoert dieser Sitzung.
    herdr-Kennungen brauchen das nicht.
    """
    pid = (os.environ.get("CLAUDE_PID") or "").strip()
    if not key.startswith("session-") or not pid:
        return None
    boot = _boot_id()
    for path, owner in _session_files(base, key):
        if not path.name.startswith("session-"):
            continue
        theirs = str(owner.get("boot") or "")
        if str(owner.get("pid") or "") == pid and (not boot or not theirs or theirs == boot):
            return path
    return None


def _auftrag_orphans(base: Path, key: str) -> "list[Path]":
    """Verwaiste Auftraege (#613): besitzerloser Altbestand `.claude/auftrag.json`
    und Kopien (`session-*`, `herdr-*`, #763), deren Claude-Prozess nicht mehr
    laeuft; neueste zuerst."""
    found = [path for path, owner in _session_files(base, key)
             if not _owner_process_alive(owner)]
    legacy = auftrag_path(base, "")
    if os.path.lexists(legacy):
        found.append(legacy)

    def mtime(path: Path) -> float:
        try:
            return path.lstat().st_mtime
        except OSError:
            return 0.0
    return sorted(found, key=mtime, reverse=True)


def _other_live_session(base: Path) -> bool:
    """Steht im Session-Register eine andere lebende Claude-Sitzung? Im Zweifel True.

    Andere Sitzung = weder eigene `CLAUDE_CODE_SESSION_ID` noch eigener `CLAUDE_PID`
    (der Eintrag vor `/clear` gehoert zum selben Prozess).
    """
    try:
        import session_singleton_guard as guard
        own_sid = (os.environ.get("CLAUDE_CODE_SESSION_ID") or "").strip()
        own_pid = (os.environ.get("CLAUDE_PID") or "").strip()
        locks = base / ".claude" / "session-locks"
        if not locks.is_dir():
            return False
        now = time.time()
        for path in locks.glob("*.json"):
            try:
                entry = json.loads(read_state_text(path, base))
            except Exception:
                continue
            if not isinstance(entry, dict) or not entry.get("session_id"):
                continue
            if entry["session_id"] == own_sid or (own_pid and str(entry.get("pid")) == own_pid):
                continue
            if guard._is_alive(entry, now):
                return True
        return False
    except Exception:
        return True


def _auftrag_adopt_source(base: Path, key: str) -> "Path | None":
    """Fremde Datei, die die Sitzung ohne eigene Datei als ihren Auftrag liest (#613).

    1. Vorgaenger vor `/clear` (gleicher Claude-Prozess).
    2. Laeuft sonst keine Sitzung im Projekt: der neueste verwaiste Auftrag
       (Altbestand oder Sitzung, deren Prozess endete) — die einzige Sitzung
       arbeitet wie bisher weiter. Mit anderen Sitzungen nie (nur `queue claim`).
    """
    if not key:
        return None
    predecessor = _auftrag_predecessor(base, key)
    if predecessor is not None:
        return predecessor
    orphans = _auftrag_orphans(base, key)
    if orphans and not _other_live_session(base):
        return orphans[0]
    return None


def _auftrag_source(base: Path) -> Path:
    """Datei, aus der die laufende Sitzung ihren Auftrag liest (#613)."""
    key = auftrag_owner_key()
    own = auftrag_path(base, key)
    if key and not os.path.lexists(own):
        return _auftrag_adopt_source(base, key) or own
    return own


def auftrag_clear(root=None) -> None:
    """Eigenen Auftrag loeschen (samt uebernommener Quelle); fremde bleiben. Wirft nie."""
    try:
        base = Path(root) if root is not None else find_project_root()
        key = auftrag_owner_key()
        own = auftrag_path(base, key)
        paths = [own]
        if key and not os.path.lexists(own):
            paths.append(_auftrag_adopt_source(base, key))
        for path in paths:
            if path is not None:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
    except Exception:
        pass


SPUR_MAX_LEN = 40


def normalize_spur(value) -> "str | None":
    """Spurname nach der Namensregel (#591): `[a-z0-9-]`, ohne Rand-/Doppel-`-`, max. 40.

    Ein fuehrendes `spur:` wird abgeschnitten. Kein String oder leeres Ergebnis -> None.
    Das GitHub-Label dazu heisst immer `spur:<name>`.
    """
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if text.startswith("spur:"):
        text = text[len("spur:"):]
    text = re.sub(r"[\s_]+", "-", text.strip())
    text = re.sub(r"[^a-z0-9-]", "", text)
    text = re.sub(r"-{2,}", "-", text).strip("-")
    text = text[:SPUR_MAX_LEN].strip("-")
    return text or None


def _normalize_auftrag(raw) -> "dict | None":
    """Rohdaten in die feste Form bringen, sonst None. Doppelte Nummern fallen weg."""
    if not isinstance(raw, dict) or not isinstance(raw.get("issues"), list):
        return None
    issues, seen = [], set()
    for entry in raw["issues"]:
        n = entry.get("n") if isinstance(entry, dict) else None
        if type(n) is not int or n <= 0 or n in seen:
            continue
        seen.add(n)
        issues.append({"n": n, "status": "done" if entry.get("status") == "done" else "open"})
    note = raw.get("note")
    result = {"issues": issues, "autark": raw.get("autark") is True,
              "note": note if isinstance(note, str) else "",
              "spur": normalize_spur(raw.get("spur")) or "",
              "created": str(raw.get("created") or ""), "updated": str(raw.get("updated") or "")}
    handoff = _normalize_handoff(raw.get("handoff"))
    if handoff is not None:
        result["handoff"] = handoff
    dirigent = _normalize_dirigent(raw.get("dirigent"))
    if dirigent is not None:
        result["dirigent"] = dirigent
    return result


def _normalize_dirigent(raw) -> "dict | None":
    """Dirigenten-Zustand (#881): `{"epic", "repo", "plaetze", "gestartet_um"}` oder None."""
    if not isinstance(raw, dict) or type(raw.get("epic")) is not int or raw["epic"] <= 0:
        return None
    plaetze, gestartet = raw.get("plaetze"), raw.get("gestartet_um")
    return {"epic": raw["epic"], "repo": str(raw.get("repo") or ""),
            "plaetze": {str(k): v for k, v in plaetze.items() if type(v) is int and v >= 0}
            if isinstance(plaetze, dict) else {},
            "gestartet_um": gestartet if isinstance(gestartet, dict) else {}}


def dirigent_uebernehmen(root, repo: str, epic: int, plaetze: dict) -> bool:
    """Sitzung wird Dirigent von `epic` (#881); False, wenn eine andere lebende Sitzung
    das Epic schon haelt. Gleiche Kennung bzw. ohne herdr derselbe Claude-Prozess
    (`_auftrag_predecessor`, nach `/clear`) darf erneut uebernehmen."""
    base = Path(root) if root is not None else find_project_root()
    if root is None and not (base / ".git").exists() \
            and (base / ".claude-plugin" / "plugin.json").is_file():
        return False  # #891: Plugin-Cache, nie dorthin schreiben
    key = auftrag_owner_key()
    selbst = _auftrag_predecessor(base, key)
    for path, owner in _session_files(base, key):
        if path == selbst or not _owner_process_alive(owner):
            continue
        try:
            fremd = json.loads(read_state_text(path, base)).get("dirigent")
        except Exception:
            continue
        if isinstance(fremd, dict) and fremd.get("epic") == epic:
            return False
    data = read_auftrag(base) or {"issues": []}
    alt = data.get("dirigent") or {}
    gestartet = alt.get("gestartet_um") if alt.get("epic") == epic else None
    data["dirigent"] = {"epic": epic, "repo": repo, "plaetze": dict(plaetze),
                        "gestartet_um": gestartet or {}}
    write_auftrag(base, data)
    return True


HANDOFF_MODES = ("cloud", "herdr")


def _normalize_handoff(raw) -> "dict | None":
    """Vermerk einer Uebergabe (#667): `{"issue": int>0, "mode": cloud|herdr, "at": str}`.

    Ungueltige Nummer (kein int, bool, <= 0) oder ungueltiger Weg -> None (Feld faellt weg).
    """
    if not isinstance(raw, dict):
        return None
    issue, mode, at = raw.get("issue"), raw.get("mode"), raw.get("at")
    if type(issue) is not int or issue <= 0 or mode not in HANDOFF_MODES:
        return None
    out = {"issue": issue, "mode": mode, "at": at if isinstance(at, str) else ""}
    pane = raw.get("pane")
    if isinstance(pane, str) and pane.strip():  # #716: Pane der Absenderin (optional)
        out["pane"] = pane.strip()
    return out


def read_auftrag(root=None, config: "dict | None" = None) -> "dict | None":
    """Normalisierter Auftrag oder None (fehlt, kaputt, Verweis, Kill-Switch). Wirft nie."""
    try:
        if not auftrag_settings(config)["enabled"]:
            return None
        base = Path(root) if root is not None else find_project_root()
        return _normalize_auftrag(json.loads(read_state_text(_auftrag_source(base), base)))
    except Exception:
        return None


def write_auftrag(root, auftrag: dict) -> None:
    """Auftrag atomar schreiben (`atomic_write_text` mit Wurzel, #422); setzt Zeitstempel.

    Mit Sitzungskennung (#613) in die eigene Datei samt Besitzer-Vermerk; der
    Ordner bekommt eine `.gitignore` (`*`). Las die Sitzung bisher eine fremde
    Datei (Vorgaenger vor `/clear`, verwaister Auftrag), wird diese entfernt.
    """
    base = Path(root) if root is not None else find_project_root()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    key = auftrag_owner_key()
    data = dict(auftrag)
    data["created"] = data.get("created") or now
    data["updated"] = now
    adopted = None
    if key:
        data["owner"] = _auftrag_owner_record(key)
        ignore = base / ".claude" / AUFTRAG_DIRNAME / ".gitignore"
        if not os.path.lexists(ignore):
            atomic_write_text(ignore, "*\n", root=base)
        if not os.path.lexists(auftrag_path(base, key)):
            adopted = _auftrag_adopt_source(base, key)
    else:
        data.pop("owner", None)
    atomic_write_text(auftrag_path(base, key), json.dumps(data, indent=2, ensure_ascii=False),
                      root=base)
    if adopted is not None:
        try:
            adopted.unlink()
        except FileNotFoundError:
            pass


def _orphan_sources(base: Path, key: str) -> "list[Path]":
    """Verwaiste Auftraege, die die Sitzung NICHT schon als eigenen liest."""
    if not key:
        return []
    reading = _auftrag_source(base)
    return [p for p in _auftrag_orphans(base, key) if p != reading]


def orphan_auftrag(root=None) -> "dict | None":
    """Verwaiste Auftraege (#613) fuer eine Sitzung MIT Kennung, zu einem zusammengefasst.

    Gemeint sind besitzerloser Altbestand `.claude/auftrag.json` und Auftraege von
    Sitzungen, deren Claude-Prozess endete — sofern die Sitzung sie nicht schon
    selbst liest. None ohne Kennung, ohne Funde oder mit Kill-Switch. Wirft nie.
    """
    try:
        if not auftrag_settings()["enabled"]:
            return None
        base = Path(root) if root is not None else find_project_root()
        merged = None
        for path in _orphan_sources(base, auftrag_owner_key()):
            try:
                found = _normalize_auftrag(json.loads(read_state_text(path, base)))
            except Exception:
                continue
            if found is not None:
                merged = _merge_auftrag(merged, found)
        return merged
    except Exception:
        return None


def _merge_auftrag(own, other: dict) -> dict:
    """`other` hinten an `own` anhaengen; `autark`/`note`/`spur` nur, wo `own` leer ist."""
    own = own or {"issues": [], "autark": False, "note": "", "spur": "",
                  "created": "", "updated": ""}
    known = {e["n"] for e in own["issues"]}
    own["issues"] += [e for e in other["issues"] if e["n"] not in known]
    own["autark"] = own["autark"] or other["autark"]
    for field in ("note", "spur"):
        own[field] = own[field] or other[field]
    return own


def auftrag_claim_orphans(root=None) -> bool:
    """Verwaiste Auftraege in den eigenen uebernehmen und loeschen (#613, `queue claim`).

    False ohne Kennung oder ohne verwaisten Auftrag.
    """
    base = Path(root) if root is not None else find_project_root()
    key = auftrag_owner_key()
    sources = _orphan_sources(base, key)
    found = orphan_auftrag(base)
    if found is None:
        return False
    write_auftrag(base, _merge_auftrag(read_auftrag(base), found))
    for path in sources:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    return True


def auftrag_open_issues(auftrag) -> "list[int]":
    """Offene Nummern in Listenreihenfolge; [] ohne Auftrag."""
    if not isinstance(auftrag, dict):
        return []
    return [e["n"] for e in auftrag.get("issues") or []
            if isinstance(e, dict) and e.get("status") == "open"]


def auftrag_add_open_issue(root, n) -> bool:
    """#n als offenes Issue anhaengen, nur wenn es fehlt (#867); True = geschrieben.

    Liest den eigenen Auftrag (sonst leer), laesst vorhandene Eintraege und Felder
    unveraendert. Sperre haelt der Aufrufer; Schreibfehler werden geworfen.
    """
    data = read_auftrag(root) or {"issues": [], "autark": False, "note": "", "spur": "",
                                  "created": "", "updated": ""}
    if any(e.get("n") == n for e in data["issues"]):
        return False
    data["issues"] = data["issues"] + [{"n": n, "status": "open"}]
    write_auftrag(root, data)
    return True


def auftrag_autark_open(root=None) -> bool:
    """True, wenn ein Auftrag lesbar, `autark` und mindestens ein Issue offen ist."""
    try:
        auftrag = read_auftrag(root)
        return bool(auftrag and auftrag["autark"] and auftrag_open_issues(auftrag))
    except Exception:
        return False


def auftrag_mark_done(root, n) -> bool:
    """Nummer `n` abhaken: eigene Kopie wie bisher, danach alle weiteren Kopien (#756).

    True, wenn die Nummer in mindestens einer Kopie abgehakt wurde. Wirft nie.
    """
    try:
        num = int(str(n).lstrip("#"))
    except Exception:
        return False
    done = False
    try:
        auftrag = read_auftrag(root)
        hits = [e for e in (auftrag or {}).get("issues", []) if e["n"] == num]
        if hits:
            hits[0]["status"] = "done"
            write_auftrag(root, auftrag)
            done = True
    except Exception:
        pass
    try:
        if _auftrag_mark_done_copies(root, num):
            done = True
    except Exception:
        pass
    return done


def _auftrag_mark_done_copies(root, num: int) -> bool:
    """`num` in allen weiteren Auftragskopien abhaken (#756), nur das Statusfeld.

    Kopien: `.claude/auftrag/*.json` und `.claude/auftrag.json`, ausser der eigenen.
    Symlinks, unlesbare, kaputte und fremdformatige Dateien werden uebersprungen.
    Mit `auftrag: enabled: false` False ohne jede Schreibung (#764). Treffer zaehlt nur,
    wenn die Kopie die Nummer schon als `done` fuehrt oder das Schreiben gelungen ist.
    Keine Sperre zwischen Lesen und Schreiben einer fremden Kopie, bewusst akzeptiert
    (#764, Leitlinie #734): kleines Zeitfenster, nur das Statusfeld, ein verlorenes
    Abhaken wird beim naechsten Abhaken nachgeholt.
    """
    if not auftrag_settings()["enabled"]:
        return False
    base = Path(root) if root is not None else find_project_root()
    own = auftrag_path(base)
    folder = base / ".claude" / AUFTRAG_DIRNAME
    paths = sorted(folder.glob("*.json")) if folder.is_dir() else []
    paths.append(base / ".claude" / AUFTRAG_FILENAME)
    found = False
    for path in paths:
        try:
            if path == own or path.is_symlink() or not path.is_file():
                continue
            text = read_state_text(path, base)
            data = json.loads(text)
            if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
                continue
            hits = [e for e in data["issues"]
                    if isinstance(e, dict) and type(e.get("n")) is int and e["n"] == num]
            if not hits:
                continue
            if hits[0].get("status") == "done":
                found = True
                continue
            hits[0]["status"] = "done"
            out = json.dumps(data, indent=2, ensure_ascii=False)
            if text.endswith("\n"):
                out += "\n"
            atomic_write_text(path, out, root=base)
            found = True
        except Exception:
            continue
    return found


def auftrag_set_spur(root, name) -> "dict | None":
    """Spur setzen (`name` normalisiert) bzw. mit leerem `name` leeren und schreiben.

    Fehlt ein Auftrag, wird einer mit leerer Liste angelegt. Liefert den geschriebenen
    Auftrag; None bei ungueltigem Namen (dann wird nichts geschrieben).
    """
    spur = ""
    if name:
        spur = normalize_spur(name)
        if spur is None:
            return None
    auftrag = read_auftrag(root) or {"issues": [], "autark": False, "note": "",
                                     "spur": "", "created": "", "updated": ""}
    auftrag["spur"] = spur
    write_auftrag(root, auftrag)
    return auftrag


def auftrag_note_text(auftrag) -> str:
    """Ein Satz zum offenen Auftrag fuer Statushinweis und Banner; "" ohne offenes Issue."""
    open_issues = auftrag_open_issues(auftrag)
    if not open_issues:
        return ""
    first = open_issues[0]
    text = (f"Offener Auftrag (.claude/{AUFTRAG_FILENAME}): offen "
            f"{', '.join(f'#{n}' for n in open_issues)}; nächstes Issue #{first} "
            f"per /00-intake #{first}")
    if auftrag.get("autark"):
        text += "; autark: kein Halt für /clear, Kette selbst fortsetzen"
    text += "."
    note = " ".join(str(auftrag.get("note") or "").split())
    if note:
        text += f" Wortlaut: „{note}“."
    return text
