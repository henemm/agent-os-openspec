"""Greift ein Bash-Befehl auf eine Geheimnisdatei zu oder nennt er sie nur? (#53, #1687)

Gemeinsame Pruefung fuer `bash_gate.py` und `secrets_guard.py`. Grundsatz: Nur was
nachweislich Text ist, zaehlt nicht als Datei — Nachrichten an andere Sitzungen,
`echo`-Text, Suchmuster von grep und der Inhalt eines Skripts, das die Datei nicht
oeffnet. Im Zweifel (nicht zerlegbar, unbekannter Schalter, Weiterleitung in ein
fremdes Programm) gilt die Erwaehnung als Zugriff. Leitplanke gegen Versehen, keine
Abwehr gegen absichtliche Umgehung (#734).
"""

import os
import re

from hook_utils import (
    SECRETS_FREETEXT_FLAGS, _HEREDOC_SAFE_CONSUMERS, _HeredocUnsure,
    _git_lex_robust, _heredoc_bodies, _is_git_redirect, _is_git_separator,
)

_NESTED_SHELL_RE = re.compile(r"\b(?:ba|z|da|k)?sh\s+-c\b|\beval\b")
# Lesen Dateinamen von stdin: dann kann jeder Text ein Dateiname sein.
_NAME_READERS_RE = re.compile(r"\b(?:xargs|parallel|read|mapfile|readarray)\b")
_SHELL_READ_RE = re.compile(r"\b(?:cat|head|tail|less|more|grep|rg|sed|awk)\b")
_SHELLS = frozenset({"bash", "sh", "zsh", "ssh"})
_CODE_RE = re.compile(r"(?:python[0-9.]*|node|ruby|perl|php)")
_ASSIGN_RE = re.compile(r"[A-Za-z_]\w*=")
# Attributzugriff im Programmtext (`env=self.env`), keine Datei.
_ATTRIBUTE_RE = re.compile(r"(?<![/.$\w-])(?:self|cls|this|process|import\.meta)\.env\b")
# `"$(cat <<'M' … M)"`: woertlicher Text, den die Shell nicht auswertet.
_TEXT_HEREDOC_RE = re.compile(r"\"\$\(cat <<-?[ \t]*(['\"])(\w+)\1\n(.*?)\n\s*\2\n\s*\)\"", re.S)

_LITERAL = r"[rbfu]*[\"']([^\"'\s]+)[\"']"
_OPENERS = (r"(?:open|Path|PurePath|File|readFile\w*|createReadStream|load_dotenv|"
            r"dotenv_values|join|resolve|file_get_contents|glob|read_text|read_bytes)")
_OPEN_LITERAL_RE = re.compile(rf"\b{_OPENERS}\([^()]*?{_LITERAL}|/\s*{_LITERAL}")
_RUNS_COMMAND_RE = re.compile(r"\b(?:subprocess|system|popen|check_output|exec\w*|spawn\w*)\b", re.I)
_BOUND_NAME_RE = re.compile(r"(?:^|[\s(;])(\w+)\s*(?::[^=\n]+)?=(?!=)|\bfor\s+(?:const\s+|let\s+)?(\w+)\s+(?:in|of)\b")

_GREP_FLAG_RE = re.compile(
    r"-[nriREFGPvHhoswxcqlLIazU]+|-[ABCm]\d+|--(?:include|exclude|exclude-dir|color|colour)=.*|"
    r"--(?:line-number|recursive|ignore-case|fixed-strings|extended-regexp|perl-regexp|"
    r"invert-match|with-filename|no-filename|only-matching|word-regexp|count|quiet|"
    r"files-with-matches|files-without-match|color|no-messages)")
_RG_FLAG_RE = re.compile(
    r"-[nivwxoFcqlHNISsuaUP]+|-[ABCm]\d+|--(?:hidden|no-ignore|line-number|ignore-case|"
    r"fixed-strings|no-heading|count|files-with-matches|only-matching)")
_PIPE_CONSUMERS = _HEREDOC_SAFE_CONSUMERS | {"sed", "awk", "less", "more", "rg", "nl"}


def _hit(text: str, patterns: list) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def _word_hit(text: str, patterns: list) -> bool:
    """Wie `_hit`, aber auch je Wort: `.pem$` muss am Wortende greifen."""
    return _hit(text, patterns) or any(_hit(w, patterns) for w in re.split(r"[\s\"'`;|&(),]+", text))


def _argv(tokens: list) -> list:
    """Eigentlicher Befehl ohne Zuweisungen und `timeout N` davor."""
    i = 0
    while i < len(tokens):
        if _ASSIGN_RE.match(tokens[i]):
            i += 1
        elif tokens[i] == "timeout" and i + 1 < len(tokens) and re.fullmatch(r"[\d.]+[smh]?", tokens[i + 1]):
            i += 2
        else:
            break
    return tokens[i:]


# --- Skripttext in Heredocs ---------------------------------------------------

def _code_reads_secret(body: str, patterns: list) -> bool:
    """Oeffnet das Programm die Datei (direkt, ueber eine Variable oder per Unterprozess)?"""
    lines = [_ATTRIBUTE_RE.sub("", line) for line in body.splitlines()]
    names = set()
    for line in lines:
        if any(_hit(a or b, patterns) for a, b in _OPEN_LITERAL_RE.findall(line)):
            return True
        if _word_hit(line, patterns):
            if _RUNS_COMMAND_RE.search(line):
                return True
            names.update(a or b for a, b in _BOUND_NAME_RE.findall(line))
    if not names:
        return False
    name = rf"\b(?:{'|'.join(map(re.escape, names))})\b"
    used = re.compile(rf"\b{_OPENERS}\([^()]*{name}|{name}\s*\.\s*(?:read|open)|/\s*{name}")
    return any(used.search(line) or (_RUNS_COMMAND_RE.search(line) and re.search(name, line))
               for line in lines)


def _shell_line_reads_secret(body: str, patterns: list) -> bool:
    for part in re.split(r"[\n;|&]", body):
        m = _SHELL_READ_RE.search(part)
        if m and _word_hit(part[m.end():], patterns):
            return True
    return False


def _body_is_harmless(opener: str, body: str, patterns: list) -> bool:
    if opener.count("<<") != 1 or "$(" in opener:
        return False
    if not re.search(r"<<-?\s*['\"\\]", opener) and ("$(" in body or "`" in body):
        return False  # die Shell wertet den Text aus
    argv = _argv(re.split(r"\|\||&&|[;&|(]", opener.split("<<")[0])[-1].split())
    head = os.path.basename(argv[0]) if argv else ""
    if head in _SHELLS:
        return not (_SHELL_READ_RE.search(body) and references_secret_file(body, patterns))
    if _CODE_RE.fullmatch(head):
        return not _code_reads_secret(body, patterns)
    if head in ("cat", "tee") and not re.search(r"(?<!\|)\|(?!\|)|[<>]\(", opener):
        # landet in einer Datei, die spaeter laufen kann: Sprache unbekannt
        return not (_code_reads_secret(body, patterns) or _shell_line_reads_secret(body, patterns))
    return False


def _drop_harmless_bodies(command: str, patterns: list) -> str:
    """Heredoc-Inhalte entfernen, die die Datei nur nennen; im Zweifel unveraendert."""
    if "<<" not in command or "\r" in command:
        return command
    try:
        bodies = _heredoc_bodies(command)
    except _HeredocUnsure:
        return command
    outside, keep, pos = [], [], 0
    for start, end, _ok in bodies:
        outside.append(command[pos:start])
        keep.append(command[pos:start])
        opener = command[command.rfind("\n", 0, start - 1) + 1:start - 1]
        body = command[start:end]
        if not _body_is_harmless(opener, body, patterns):
            keep.append(body)
        pos = end
    outside.append(command[pos:])
    if _NAME_READERS_RE.search("".join(outside)):
        return command
    return "".join(keep) + command[pos:]


# --- Textargumente in Befehlen ------------------------------------------------

def _segments(tokens: list) -> "tuple[list[list[str]], bool]":
    """(Segmente, Ausgabe von echo bleibt Text?)."""
    segments, piped, plain = [[]], False, True
    for prev, tok in zip([""] + tokens, tokens):
        if _is_git_separator(tok):
            if "<(" in tok or ">(" in tok or ("(" in tok and prev.endswith("$")):
                plain = False  # Ausgabe wird Argument oder Datei eines anderen Befehls
            piped = (piped and not segments[-1]) or tok in ("|", "|&") or tok.startswith("|\n")
            if segments[-1]:
                segments.append([])
            continue
        if piped and not segments[-1] and os.path.basename(tok) not in _PIPE_CONSUMERS:
            plain = False
        segments[-1].append(tok)
        piped = False
    return segments, plain


def _search_pattern_index(argv: list) -> "set[int]":
    """Stellen in einem grep/rg-Aufruf, die Suchmuster und keine Datei sind."""
    i = 2 if argv[:2] == ["git", "grep"] else 1
    known = _RG_FLAG_RE if os.path.basename(argv[0]) == "rg" else _GREP_FLAG_RE
    found = set()
    while i < len(argv):
        tok = argv[i]
        if tok in ("-e", "--regexp"):
            found.add(i + 1)
            i += 2
        elif tok in ("-A", "-B", "-C", "-m") and argv[i + 1:i + 2] and argv[i + 1].isdigit():
            i += 2
        elif tok == "--":
            return found or {i + 1}
        elif known.fullmatch(tok):
            i += 1
        elif tok.startswith("-"):
            return found  # unbekannter Schalter: kann einen Wert nehmen
        else:
            return found or {i}
    return found


def _message_index(argv: list) -> "set[int]":
    """Nachrichtentexte an andere Sitzungen: nur Argumente mit Leerraum."""
    head = os.path.basename(argv[0])
    start = None
    if head == "herdr-app":
        return {i for i in range(1, len(argv)) if argv[i - 1] in ("--task", "--name")}
    if head == "claude":
        start = 1
    elif head == "hc" and argv[1:2] == ["send"]:
        start = 2
    elif head == "hc" and argv[1:2] == ["run"] and "claude" in argv:
        start = argv.index("claude") + 1
    else:
        for i, tok in enumerate(argv[:2]):
            if os.path.basename(tok) == "workflow.py" and argv[i + 1:i + 2] in (["melden"], ["handoff"]):
                start = i + 2
    if start is None:
        return set()
    return {i for i in range(start, len(argv)) if re.search(r"\s", argv[i])}


def _text_index(argv: list, plain: bool) -> "set[int]":
    head = os.path.basename(argv[0])
    if head in ("echo", "printf"):
        end = next((i for i, t in enumerate(argv) if _is_git_redirect(t)), len(argv))
        return set(range(1, end)) if plain else set()
    if head in ("grep", "egrep", "fgrep", "rg") or argv[:2] == ["git", "grep"]:
        return _search_pattern_index(argv)
    return _message_index(argv)


def _is_literal(token: str, command: str) -> bool:
    """Wertet die Shell im Token nichts aus (keine Ersetzung, oder einfach gequotet)?"""
    return ("$(" not in token and "`" not in token and "<(" not in token) or f"'{token}'" in command


def _may_end_early(marker: str, body: str) -> bool:
    """bash beendet `$(cat <<'M'` schon an `M)` oder (3.2) an einer ueberzaehligen `)` (#365)."""
    if any(line.lstrip().startswith(marker) for line in body.splitlines()):
        return True
    depth = 0
    for char in body:
        depth += (char == "(") - (char == ")")
        if depth < 0:
            return True
    return False


def references_secret_file(command: str, patterns: list) -> bool:
    """True, wenn eines der Muster auf eine Datei im Befehl passt, nicht nur auf Text."""
    command = _drop_harmless_bodies(command, patterns)
    if not _word_hit(command, patterns):
        return False
    texts = {}

    def _park(m: "re.Match") -> str:
        if _may_end_early(m.group(2), m.group(3)):
            return m.group(0)
        key = f"heredoc text {len(texts)}"
        texts[key] = m.group(0)
        return f'"{key}"'

    parked = _TEXT_HEREDOC_RE.sub(_park, command)
    tokens = _git_lex_robust(parked)
    if tokens is None:
        return _hit(command, patterns)
    segments, plain = _segments(tokens)
    plain = plain and not _NAME_READERS_RE.search(parked)
    rest = []
    for segment in segments:
        argv = _argv(segment)
        text = _text_index(argv, plain) if argv else set()
        rest += segment[:len(segment) - len(argv)]
        rest += [texts.get(t, t) for i, t in enumerate(argv)
                 if not (i in text and _is_literal(t, parked))]
    joined = " ".join(rest)
    if _NESTED_SHELL_RE.search(joined):  # Zugriff kann im gequoteten Code stecken
        return _word_hit(joined, patterns)
    return _any_file_token(rest, patterns)


def _any_file_token(tokens: list, patterns: list) -> bool:
    """Datei-Token ohne Schalter und ohne Werte der Freitext-Schalter (#53)."""
    skip_next = False
    for tok in tokens:
        if skip_next:
            skip_next = False
        elif tok in SECRETS_FREETEXT_FLAGS:
            skip_next = True
        elif not tok.startswith("-"):
            code = re.search(r"[\s(]", tok)
            if _hit(_ATTRIBUTE_RE.sub("", tok) if code else tok, patterns):
                return True
    return False
