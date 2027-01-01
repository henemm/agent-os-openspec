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
_SHELLS = frozenset({"bash", "sh", "zsh", "ssh"})
_CODE_RE = re.compile(r"(?:python[0-9.]*|node|ruby|perl|php)")
_ASSIGN_RE = re.compile(r"[A-Za-z_]\w*=")
# Attributzugriff im Programmtext (`env=self.env`), keine Datei.
_ATTRIBUTE_RE = re.compile(r"(?<![/.$\w-])(?:self|cls|this|process|import\.meta)\.env\b")
# jq-Programm (`jq -r '…'`, `gh … --jq '…'`, `['jq', '…']`): darin ist `.key` ein Feld, keine Datei.
_ARG_SEP = r"(?:[\"']?,?(?:[ \t]|\\\n)+)"
_JQ_PROGRAM_RE = re.compile(
    rf"((?<![\w./-])(?:jq|--jq|gh[ \t][^|;&\n]{{0,300}}?[ \t]-q)(?:{_ARG_SEP}(?:--arg(?:json)?[ \t]+\S+[ \t]+\S+|[\"']?--?[\w-]+))*"
    rf"(?:{_ARG_SEP}|=))('[^']*'|\"(?:[^\"\\]|\\.)*\"|\\\"[^\"]*\\\"|[^\s'\"|;&<>\\]+)", re.S)
_JQ_FIELD_RE = re.compile(r"(?<![\w/.*}-])((?:[$.][\w.?\[\]]{0,200}?)?)\.key\b(?![/-])")
# `e.key` in Python/JavaScript ausserhalb von Strings; die Strings davor werden uebersprungen.
_KEY_ATTRIBUTE_RE = re.compile(
    r"('''.*?'''|\"\"\".*?\"\"\"|`[^`]*`|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\")|(?<=[\w)\]])\.key\b", re.S)
# `"$(cat <<'M' … M)"`: woertlicher Text, den die Shell nicht auswertet.
_TEXT_HEREDOC_RE = re.compile(r"\"\$\(cat <<-?[ \t]*(['\"])(\w+)\1\n(.*?)\n\s*\2\n\s*\)\"", re.S)

# Alles, womit ein Programm lesen oder einen Befehl starten kann (`json.loads` liest nur Text).
_READER = r"\w*(?:open|read|load(?!s\b)|file|input|dotenv|getline|copy|run|call|exec|spawn|system|output)\w*"
_PY_READ_RE = re.compile(rf"\b{_READER}\s*\(|\bsubprocess\b|env_file|RepositoryEnv\(|\bConfig\(", re.I)
# Ruby, Perl, PHP: Aufruf auch ohne Klammer; Node liest JSON per require/import.
_CODE_READ_RE = re.compile(rf"\b(?:{_READER}|require|import|foreach)\b|`", re.I)
# Lesen einer woertlich genannten Datei: `open("x.md")`, `Path("x.md").read_text()`, `p = Path("x.md")`.
_PY_LITERAL_READ_RE = re.compile(
    r"\bopen\(\s*[\"'][^\"'\n]+[\"']\s*(?:,[^()\n]*)?\)(?:\.read\w*\()?|\bPath\(\s*[\"'][^\"'\n]+[\"']\s*\)\.(?:read_text|read_bytes|open)\(")
_PY_PATH_NAME_RE = re.compile(r"(?:^|;)[ \t]*(\w+)[ \t]*=[ \t]*(?:pathlib\.)?Path\(\s*[\"'][^\"'\n]+[\"']\s*\)[ \t]*(?=;|$)", re.M)
_SCRIPT_TARGET_RE = re.compile(r"\.(?:sh|bash|zsh|command|py|js|mjs|cjs|ts|rb|pl|php)$")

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


def _drop_jq_fields(command: str) -> str:
    """`.key` als Feld im jq-Programm umbenennen; Dateiargumente von jq bleiben stehen."""
    def _rename(m: "re.Match") -> str:
        if "$(" in m.group(2) or "`" in m.group(2):
            return m.group(0)  # die Shell setzt hier etwas ein
        return m.group(1) + _JQ_FIELD_RE.sub(r"\1.feld", m.group(2))
    return _JQ_PROGRAM_RE.sub(_rename, command)


def _drop_key_attributes(code: str) -> str:
    return _KEY_ATTRIBUTE_RE.sub(lambda m: m.group(1) or ".feld", code)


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

def _code_reads_secret(body: str, patterns: list, python: bool, script: bool = False) -> bool:
    """Nennt das Programm die Datei und liest es irgendetwas, das nicht woertlich eine andere Datei ist?

    Lesewege werden nicht verfolgt: Name plus unklarer Leseaufruf gilt als Zugriff.
    `script`: JavaScript/TypeScript.
    """
    body = _ATTRIBUTE_RE.sub("", body)
    if python or script:
        body = _drop_key_attributes(body)
    if not _word_hit(body, patterns):
        return False
    if not python:
        return bool(_CODE_READ_RE.search(body))

    def _drop_other_file(m: "re.Match") -> str:
        return m.group(0) if _word_hit(m.group(0), patterns) else ""

    rest = _PY_LITERAL_READ_RE.sub(_drop_other_file, body)
    for m in list(_PY_PATH_NAME_RE.finditer(body))[:50]:
        name = re.escape(m.group(1))
        bound = len(re.findall(rf"\b{name}\s*=(?!=)|\b(?:for|as)\s+{name}\b", body))
        if bound == 1 and not _word_hit(m.group(0), patterns):
            rest = re.sub(rf"(?<![.\w]){name}\.(?:read_text|read_bytes|open)\(", "", rest)
    return bool(_PY_READ_RE.search(rest))


def _written_text_is_harmless(opener: str, body: str, patterns: list) -> bool:
    """Text landet in einer Datei, die spaeter laufen kann: nach ihrer Endung beurteilen."""
    if re.search(r"(?<!\|)\|(?!\|)|[<>]\(", opener):
        return False
    before, after = opener.split("<<", 1)
    own = re.split(r"[;&|(]", before)[-1] + " " + re.split(r"[;&|]|\s#", after)[0]
    targets = re.findall(r">\s*([^\s<>]+)", own)
    for names in re.findall(r"\btee\s+([^<>]+)", own):
        targets += [n for n in names.split() if not n.startswith("-")]
    ends = {os.path.splitext(t.strip("\"'"))[1] for t in targets}
    if ends in ({".md"}, {".jq"}):  # keine Shell fuehrt sie aus; in jq-Filtern ist `.key` ein Feld
        return True
    if ends == {".py"}:
        return not _code_reads_secret(body, patterns, True)
    if len(ends) == 1 and ends <= {".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".php"}:
        return not _code_reads_secret(body, patterns, False, ends <= {".js", ".mjs", ".cjs", ".ts"})
    return not references_secret_file(body, patterns)


def _body_is_harmless(opener: str, body: str, patterns: list) -> bool:
    if opener.count("<<") != 1 or "$(" in opener:
        return False
    if not re.search(r"<<-?\s*['\"\\]", opener) and ("$(" in body or "`" in body):
        return False  # die Shell wertet den Text aus
    argv = _argv(re.split(r"\|\||&&|[;&|(]", opener.split("<<")[0])[-1].split())
    head = os.path.basename(argv[0]) if argv else ""
    if head in _SHELLS:
        return not references_secret_file(body, patterns)
    if _CODE_RE.fullmatch(head):
        return not _code_reads_secret(body, patterns, head.startswith("python"), head == "node")
    return head in ("cat", "tee") and _written_text_is_harmless(opener, body, patterns)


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
        elif found or {"-e", "--regexp", "-f"} & set(argv[i:]):
            return found  # das Muster steht hinter -e, hier beginnen die Dateien
        else:
            return {i}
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
        # Treffer koennen Dateinamen sein: `cat $(ls -a | grep …)`
        return _search_pattern_index(argv) if plain else set()
    return _message_index(argv)


def _writes_script(tokens: list) -> bool:
    """Geht eine Ausgabe in eine Skriptdatei, die spaeter laufen kann?"""
    tee = False
    for prev, tok in zip([""] + tokens, tokens):
        tee = os.path.basename(tok) == "tee" or (tee and not _is_git_separator(tok))
        if (tee or (_is_git_redirect(prev) and ">" in prev)) and _SCRIPT_TARGET_RE.search(tok):
            return True
    return False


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


def _takes_data(argv: list) -> bool:
    """Fuehrt das Programm seine Argumente nicht aus (jq, grep, cat …)? Im Zweifel nein."""
    return (bool(argv) and os.path.basename(argv[0]) in _PIPE_CONSUMERS
            and not any("$(" in t or "`" in t for t in argv)
            and not _NESTED_SHELL_RE.search(" ".join(argv)))


def _is_data_variable(token: str, segments: list, command: str) -> bool:
    """Geht der Wert von `NAME=Wert` nur als ganzes Argument an solche Programme, nie an eine Shell?"""
    name, _, value = token.partition("=")
    if not _ASSIGN_RE.match(token) or "$(" in value or "`" in value:
        return False
    use = re.compile(rf"\$\{{?[!#]?{name}\b")
    if re.search(rf"(?<!\"){use.pattern}", command):
        return False  # ohne `"` davor zerfaellt der Wert in mehrere Dateinamen

    def _uses(parts: list) -> list:
        """Je Fundstelle: kommt der Wert dort nur als Argument an?"""
        found = []
        for segment in parts:
            argv = _argv(segment)
            for i, tok in enumerate(segment):
                if not use.search(tok):
                    continue
                inner = _git_lex_robust(tok) if "$(" in tok else None
                if inner and inner != [tok]:  # `n="$(… | jq "$Q")"`
                    found += _uses(_segments(inner)[0])
                else:
                    found.append(i >= len(segment) - len(argv) and _takes_data(argv))
        return found

    uses = _uses(segments)
    return bool(uses) and all(uses)


def references_secret_file(command: str, patterns: list) -> bool:
    """True, wenn eines der Muster auf eine Datei im Befehl passt, nicht nur auf Text."""
    command = _drop_harmless_bodies(_drop_jq_fields(command), patterns)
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
    plain = (plain and not _NAME_READERS_RE.search(parked) and not _writes_script(tokens)
             # Schleife, in der `grep -q` entscheidet, welche Datei gelesen wird
             and not ("for" in tokens and re.search(r"grep\s+-\w*q", parked))
             and "`" not in re.sub(r"'[^']*'", "", parked))
    code, data = [], []  # kann ausgefuehrt werden / kommt nur als Argument an
    for segment in segments:
        argv = _argv(segment)
        text = _text_index(argv, plain) if argv else set()
        for tok in segment[:len(segment) - len(argv)]:
            if not _is_data_variable(tok, segments, parked):
                code.append(tok)
            elif "|" not in tok:  # mit `|` ist es ein Filter oder Muster, kein Dateiname
                data.append(tok)
        if argv[1:2] in (["-c"], ["-e"]) and re.fullmatch(r"python[0-9.]*|node", os.path.basename(argv[0])):
            argv = argv[:2] + [_drop_key_attributes(t) for t in argv[2:3]] + argv[3:]
        kept = [texts.get(t, t) for i, t in enumerate(argv)
                if not (i in text and _is_literal(t, parked))]
        (data if _takes_data(argv) else code).extend(kept)
    if _NESTED_SHELL_RE.search(" ".join(code)):  # Zugriff kann im gequoteten Code stecken
        return _word_hit(" ".join(code), patterns) or _any_file_token(data, patterns)
    return _any_file_token(code, patterns) or _any_file_token(data, patterns)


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
