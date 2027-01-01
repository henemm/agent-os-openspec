#!/usr/bin/env python3
"""
Phase Listener — UserPromptSubmit Hook (Rückbau #1712: keine Freigabe-Wörter mehr)

Listens for keywords in user messages:

- "stop"/"stopp" → stop-lock enable (nur wenn ein Teilsatz ein Halt ist, #754)
- "weiter"/"continue" → stop-lock disable (nur als Aufhebung in Zeile 1, #754)
- "override"/"ich genehmige" → override token (entsperrt die Schutzprüfungen eine Stunde)

Exit Codes: 0 always (never blocks, only updates state)
"""

from hook_utils import setup_path, find_project_root, get_user_message, framework_disabled
from hook_utils import read_state_json, atomic_write_json, UnsafeStateError
setup_path()

import json
import re
import sys
from datetime import datetime
from pathlib import Path

_root = find_project_root()

# --- Defaults (overridable via config.yaml) ---

STOP_PHRASES = ["stop", "stopp", "anhalten"]
CONTINUE_PHRASES = ["weiter", "continue", "weitermachen", "fortfahren", "resume"]
OVERRIDE_PHRASES = ["override", "ich genehmige", "genehmige", "ueberschreiben"]

# Marker die AUSSCHLIESSLICH in harness-injizierten Turns vorkommen
# (Task-Notifications von Background-Agenten, System-Reminder, Bash-Input etc.),
# nie in echten User-Eingaben. Enthält ein Prompt einen dieser Marker, wird die
# gesamte Keyword-Erkennung für diesen Turn übersprungen (Issue #46,
# sicherheitsrelevant). Verhindert, dass eine bloße Erwähnung einer Freigabe-
# Phrase im Ergebnistext eines Agenten die Freigabe setzt.
NOTIFICATION_MARKERS = [
    "<task-notification>",
    "[SYSTEM NOTIFICATION",
    "<system-reminder>",
    "<bash-input>",
    "<local-command-caveat>",
    # Issue #141: Subagent-Hand-back-Envelope (Agent-Tool). Beide Marker
    # stammen laut Rahmentext-Erklärung aus demselben harness-kontrollierten
    # Block wie die 5 bestehenden Marker und sind vom Subagenten-Inhalt nicht
    # fälschbar (Einrückung schützt gegen Frame-Fälschung, siehe Kontext-Doku).
    '<agent-message from="',
    "[Subagent hand-back]",
    # Issue #1058: Nachrichten anderer Sitzungen, zweite Absicherung neben
    # der Halt-Teilsatz-Regel (#754).
    "<cross-session-message",
    "<hc from=",
]

# Position innerhalb derer freigabe-relevante Phrasen (approval/GREEN/override)
# stehen müssen: erste Zeile UND erste 120 Zeichen.
LEADING_CHARS = 120

# Satzbau-Regel für freigabe-relevante Phrasen (Issue #170). Die reine Positions-
# Prüfung ("Wort steht irgendwo in den ersten 120 Zeichen") wertete eine Diskussion
# ÜBER das Wort ("die mischung aus go, approved ... ist unglücklich") als Freigabe.
# Eine Freigabe ist eine Willenserklärung: die Nachricht muss selbst eine sein.
FILLER_PREFIXES = ["ja", "ok", "okay", "yes", "klar", "danke", "super", "top"]
NEGATION_WORDS = [
    "nicht", "kein", "keine", "keinen", "not", "no", "aber", "but", "warte", "wait",
    # Einschränkungen (#175): "go, erst noch die Doku", "Freigabe fehlt noch"
    "erst", "später", "spaeter", "wenn", "noch", "war", "fehlt", "nein", "nie",
    "niemals", "nichts", "moment", "nö",
    # Bedingungs-/Zeitwörter (#311, F007): "go, falls Henning zustimmt"
    "falls", "sobald", "bevor", "solange", "sofern", "unless", "until", "once",
]
# Zusatzwörter im Kopfsatz nach der Phrase: 2 für approval/GREEN ("Go bitte
# umsetzen", "Passt für mich"), 0 für override — ein Override-Token entsperrt eine
# Stunde lang alle Gates, dafür muss die Phrase allein stehen.
MAX_EXTRA_WORDS = 2
OVERRIDE_EXTRA_WORDS = 0

# Wortgrenze: die Phrase darf weder von Buchstabe, Ziffer, Unterstrich noch
# Bindestrich umgeben sein. Plain \b würde "stop" in "stop-lock" treffen.
_BOUNDARY_BEFORE = r"(?<![a-zA-Z0-9_\-])"
_BOUNDARY_AFTER = r"(?![a-zA-Z0-9_\-])"
_FILLER_RE = re.compile(
    r"^(?:" + "|".join(FILLER_PREFIXES) + r")" + _BOUNDARY_AFTER + r"[\s,;:.!\-—]*"
)
_NEGATION_RE = re.compile(
    _BOUNDARY_BEFORE + r"(?:" + "|".join(NEGATION_WORDS) + r")" + _BOUNDARY_AFTER
)
# Ende des Kopfsatzes: Satz-/Klauselzeichen oder Zeilenende.
_CLAUSE_RE = re.compile(r"[,.;:!?…]|\s-\s|\s—\s")


# --- Config loading ---

def _load_phrases() -> dict:
    """Load configurable phrase lists from config.yaml."""
    try:
        from config_loader import load_config
        config = load_config()
        return {
            "stop": config.get("stop_lock", {}).get("stop_keywords", STOP_PHRASES),
            "continue": config.get("stop_lock", {}).get("resume_keywords", CONTINUE_PHRASES),
            "override": config.get("override_token", {}).get("keywords", OVERRIDE_PHRASES),
        }
    except Exception:
        return {}


# --- Rückmeldekanal (#310) ---
# stderr erreicht bei UserPromptSubmit weder Nutzer noch Claude. Meldungen
# werden deshalb gesammelt und einmal als JSON-Objekt (systemMessage) auf
# stdout ausgegeben; stderr bleibt als Debug-Spiegel.
_NOTICES: list[str] = []


def _notify(text: str) -> None:
    print(text, file=sys.stderr)
    _NOTICES.append(text)


def _finish() -> None:
    """Einziger Ausgabeschritt an jedem Austrittspunkt von main()."""
    if _NOTICES:
        print(json.dumps({"systemMessage": "\n".join(_NOTICES)}, ensure_ascii=False))
    sys.exit(0)


# --- Helpers ---

def _is_notification_turn(message: str) -> bool:
    """True, wenn der Prompt einen harness-injizierten Notification-Marker enthält.

    Diese Marker kommen nur in vom Harness erzeugten Turns vor (Task-Notifications,
    System-Reminder, Bash-Input). In solchen Turns wird JEGLICHE Keyword-Erkennung
    übersprungen — eine zitierte Freigabe-Phrase im Agenten-Ergebnistext darf keine
    echte User-Freigabe auslösen (Issue #46).
    """
    lower = message.lower()
    return any(marker.lower() in lower for marker in NOTIFICATION_MARKERS)


def _phrase_pattern(phrase: str) -> str:
    return _BOUNDARY_BEFORE + re.escape(phrase.lower()) + _BOUNDARY_AFTER


def _extra_word_budget(phrases: list[str], max_extra_words: "int | None") -> int:
    """Erlaubte Zusatzwörter — override ist strenger als approval/GREEN."""
    if max_extra_words is not None:
        return max_extra_words
    lowered = {p.lower() for p in phrases}
    if lowered & {p.lower() for p in OVERRIDE_PHRASES}:
        return OVERRIDE_EXTRA_WORDS
    return MAX_EXTRA_WORDS


def _leading_line(message: str) -> str:
    """Erste Zeile (max. 120 Zeichen) ohne Klammer-Einschübe.

    Text in runden Klammern ist eine Nebenbemerkung und zählt für keine der
    Satzbau-Prüfungen — dort steht der Nachsatz des Realfalls aus #46
    ("approved (oder kann ich nicht einfach selbst weitermachen?)").
    Auch eine nicht geschlossene Klammer bis Zeilenende gilt als Einschub.
    """
    line = message.lower().strip().split("\n", 1)[0][:LEADING_CHARS]
    line = re.sub(r"\([^)]*\)", " ", line)
    return re.sub(r"\([^)]*$", " ", line).strip()


def _follow_lines(message: str) -> str:
    """Alles nach Zeile 1, ohne Klammer-Einschübe, nicht gekappt (#311)."""
    parts = message.lower().strip().split("\n", 1)
    rest = parts[1] if len(parts) > 1 else ""
    rest = re.sub(r"\([^)]*\)", " ", rest)
    return re.sub(r"\([^)]*$", " ", rest).strip()


def _follow_restriction(message: str, budget: int) -> "str | None":
    """Einschränkung in einer Folgezeile: '?', Listenwort bzw. bei Override
    (Budget 0) jede nichtleere Folgezeile — sonst None (#311)."""
    rest = _follow_lines(message)
    if not rest:
        return None
    if "?" in rest:
        return "?"
    hit = _NEGATION_RE.search(rest)
    if hit:
        return hit.group(0)
    if budget < 1:
        return rest.split()[0]
    return None


def _phrase_at_start(text: str, phrases: list[str], pos: int = 0) -> "str | None":
    """Längste Phrase, die den Text (ab `pos`) eröffnet ("ich genehmige" vor "genehmige")."""
    best = None
    for phrase in phrases:
        candidate = phrase.lower()
        if not candidate or not text.startswith(candidate, pos):
            continue
        end = pos + len(candidate)
        if re.match(r"[a-zA-Z0-9_\-]", text[end:end + 1]):
            continue
        if best is None or len(candidate) > len(best):
            best = candidate
    return best


def _leading_approval_phrase(message: str, phrases: list[str],
                             max_extra_words: "int | None" = None) -> "str | None":
    """Die Phrase, wenn die Nachricht selbst eine Freigabe IST — sonst None (#170).

    Zeile 1 muss eine Freigabe sein, und keine Folgezeile darf sie einschränken
    (#311)."""
    budget = _extra_word_budget(phrases, max_extra_words)
    if _follow_restriction(message, budget):
        return None
    return _first_line_approval(message, phrases, budget)


def _first_line_approval(message: str, phrases: list[str],
                         budget: int) -> "str | None":
    """Satzbau-Prüfung nur auf Zeile 1 (#170)."""
    line = _leading_line(message)
    if "?" in line or _NEGATION_RE.search(line):
        return None
    # Vorspann: führende Nicht-Alphanumerik (Anführungszeichen, "*", ">", Emoji)
    # zählt nicht; eine führende Ziffer schon (Listenpunkte sind keine Freigabe).
    text = re.sub(r"^[^\w]+", "", line)
    phrase = _phrase_at_start(text, phrases)
    if phrase is None:
        filler = _FILLER_RE.match(text)
        if not filler:
            return None
        text = text[filler.end():]
        phrase = _phrase_at_start(text, phrases)
        if phrase is None:
            return None
    tail = text[len(phrase):]
    # Override braucht die Phrase allein, sonst zählt nur der Kopfsatz.
    rest = tail if budget < 1 else _CLAUSE_RE.split(tail, maxsplit=1)[0]
    return phrase if len(re.findall(r"\w+", rest)) <= budget else None


def _mentioned_phrase(message: str, phrases: list[str]) -> "str | None":
    """Phrase irgendwo in der ersten Zeile — die reine Positions-Regel vor #170."""
    line = message.lower().strip().split("\n", 1)[0][:LEADING_CHARS]
    for phrase in phrases:
        if re.search(_phrase_pattern(phrase), line):
            return phrase.lower()
    return None


def _discard_notice(message: str, phrases: list[str],
                    max_extra_words: "int | None" = None) -> "str | None":
    """Hinweis, wenn die alte Regel getroffen hätte, die Satzbau-Regel aber nicht.

    Kein stilles Verwerfen (#90): der Nutzer erfährt, warum nichts passiert ist.
    Beispielphrase ist die erste konfigurierte Phrase des Sets (F005).
    """
    phrase = _mentioned_phrase(message, phrases)
    if not phrase or _leading_approval_phrase(message, phrases, max_extra_words):
        return None
    notice = (
        f"HINWEIS: Stichwort '{phrase}' erkannt, aber nicht als Freigabe gewertet — "
        "eine Freigabe ist eine kurze Nachricht ohne Einschränkung, die mit dem "
        f'Stichwort beginnt (z. B. "{phrases[0]}").'
    )
    budget = _extra_word_budget(phrases, max_extra_words)
    word = _NEGATION_RE.search(_leading_line(message))
    if word:  # #1348: das Wort nennen, das die Freigabe einschränkt
        notice += f" Einschränkendes Wort in der Zeile: '{word.group(0)}'."
    hit = _follow_restriction(message, budget)
    if hit and _first_line_approval(message, phrases, budget):
        notice += (
            f" Die Einschränkung steht in einer Folgezeile ('{hit}'); "
            f"'{phrase}' ohne Folgezeile wiederholen."
        )
    return notice


def _trigger(message: str) -> str:
    """Auslösender Nachrichtentext (erste 60 Zeichen) für wirkende Freigaben."""
    return "(durch: '" + " ".join(message.strip().splitlines())[:60] + "')"


# --- Stop-Lock: Halt-Teilsatz-Regel (#754) ---
# Der Not-Aus greift nur, wenn ein Teilsatz der Nachricht selbst ein Halt ist.
# Mitgebrachter Text (eingefügte Blöcke, Code, Zitate, Klammern) zählt nicht.
STOP_FILLERS = [
    "ja", "ok", "okay", "yes", "klar", "danke", "super", "top", "bitte", "nein",
    "no", "und", "aber", "dann", "also", "doch", "jetzt", "nun", "sofort", "mal",
    "hey", "claude",
]
RESUME_FILLERS = STOP_FILLERS + ["mach"]
STOP_NEGATIONS = ["nicht", "kein", "keine", "keinen", "not", "no", "nie", "niemals", "nichts"]
_STOP_NEGATION_RE = re.compile(
    _BOUNDARY_BEFORE + r"(?:" + "|".join(STOP_NEGATIONS) + r")" + _BOUNDARY_AFTER
)
# Reihenfolge zählt: erst Blöcke (nicht geschlossen = bis Nachrichtenende),
# dann Zitatzeilen, Anführungszeichen/Backticks, Apostroph-Paare, Klammern.
# Jede Innenklasse schließt auch das Öffnungszeichen aus: so prüft die Suche
# jedes Zeichen nur einmal, auch bei vielen offenen Zeichen (F003).
_CARRIED_TEXT_RES = [
    re.compile(r"<pasted_content\b.*?(?:</pasted_content>|\Z)", re.S),
    re.compile(r"```.*?(?:```|\Z)", re.S),
    re.compile(r"^[ \t]*>.*$", re.M),
    re.compile(r'"[^"\n]*"|“[^“”\n]*”|„[^„“”"\n]*[“”"]|«[^«»\n]*»|»[^»«\n]*«|`[^`\n]*`'),
    re.compile(r"(?<!\w)(?:'[^'\n]*'|‚[^‚‘’\n]*[‘’]|‘[^‘’\n]*’)(?!\w)"),
    # Klammern: _strip_parens() (F006, verschachtelt)
]
_STOP_CLAUSE_RE = re.compile(r"(?<![,.;:!?…])[,.;:!?…]+(?=\s|$)|\s[-–—]\s")
_WORD_AT_RE = re.compile(r"\w[\w\-]*")


def _own_lines(message: str) -> list[str]:
    """Nichtleere Zeilen ohne mitgebrachten Text, kleingeschrieben (#754)."""
    text = message.lower()
    for pattern in _CARRIED_TEXT_RES:
        text = pattern.sub(" ", text)
    lines = (_strip_parens(line) for line in text.split("\n"))
    return [line.strip() for line in lines if line.strip()]


def _strip_parens(line: str) -> str:
    """Klammer-Einschübe einer Zeile in einem Durchlauf entfernen (F006).

    Tiefenzähler: Verschachtelung zählt mit, nur eine nicht geschlossene "("
    reicht bis Zeilenende, eine einzelne ")" (":)", "a)") bleibt stehen.
    """
    out, depth = [], 0
    for char in line:
        if char == "(":
            if depth == 0:
                out.append(" ")
            depth += 1
        elif char == ")" and depth:
            depth -= 1
        elif depth == 0:
            out.append(char)
    return "".join(out)


def _own_clauses(line: str, fillers: set, keep: list) -> list[str]:
    """Teilsätze ohne führende Füllwörter; reine Füllwort-Teilsätze entfallen.

    Eine konfigurierte Phrase (`keep`) wird nie als Füllwort gestrichen.
    """
    clauses = []
    for part in _STOP_CLAUSE_RE.split(line):
        text, pos = part.strip(), 0
        while pos < len(text) and not _phrase_at_start(text, keep, pos):
            word = _WORD_AT_RE.match(text, pos)
            if word is None and not (text[pos].isalnum() or text[pos] == "_"):
                pos += 1  # führendes Sonderzeichen (F002: nur ohne Phrase)
            elif word is not None and word.group(0) in fillers:
                pos = word.end()
            else:
                break
        if text[pos:].strip():
            clauses.append(text[pos:].strip())
    return clauses


def _clause_phrase(clause: str, phrases: list, fillers: set, budget: int) -> "str | None":
    """Phrase, wenn der Teilsatz mit ihr beginnt, unverneint ist und das Budget hält."""
    phrase = _phrase_at_start(clause, phrases)
    if phrase is None or _STOP_NEGATION_RE.search(clause[len(phrase):]):
        return None
    extra = [w for w in re.findall(r"\w+", clause[len(phrase):]) if w not in fillers]
    return phrase if len(extra) <= budget else None


def _halt_phrase(message: str, stop: list, cont: list) -> "str | None":
    """Stop-Phrase, wenn ein Teilsatz der ersten oder letzten Zeile ein Halt ist."""
    lines = _own_lines(message)
    fillers = set(STOP_FILLERS)
    for index, line in enumerate(lines[:1] + lines[1:][-1:]):
        for pos, clause in enumerate(_own_clauses(line, fillers, list(stop) + list(cont))):
            budget = MAX_EXTRA_WORDS if index == 0 and pos == 0 else 0
            hit = _clause_phrase(clause, stop, fillers, budget)
            if hit:
                return hit
    return None


def _resume_phrase(message: str, stop: list, cont: list) -> "str | None":
    """Resume-Phrase, wenn ein Teilsatz der ersten Zeile eine Aufhebung ist."""
    lines = _own_lines(message)
    fillers = set(RESUME_FILLERS)
    clauses = _own_clauses(lines[0], fillers, list(stop) + list(cont)) if lines else []
    for pos, clause in enumerate(clauses):
        hit = _clause_phrase(clause, cont, fillers, MAX_EXTRA_WORDS if pos == 0 else 0)
        if hit:
            return hit
    return None


def _apply_stop_lock(message: str, stop: list, cont: list) -> bool:
    """Halt vor Aufhebung (#754); True, wenn der Lock gesetzt wurde."""
    halt = _halt_phrase(message, stop, cont)
    if halt:
        _set_stop_lock(True)
        resume = cont[0] if cont else CONTINUE_PHRASES[0]
        _notify(f"Stop-Lock gesetzt durch '{halt}'. Aufheben mit '{resume}'.")
        return True
    lines = _own_lines(message)
    for phrase in stop:
        if lines and re.search(_phrase_pattern(phrase), lines[0]):
            _notify(
                f"HINWEIS: Stop-Wort '{phrase.lower()}' erkannt, aber nicht als Halt "
                "gewertet — ein Halt ist ein kurzer Teilsatz, der mit dem Stop-Wort "
                f'beginnt (z. B. "{stop[0]}").'
            )
            break
    if _resume_phrase(message, stop, cont):
        _set_stop_lock(False)
    return False


def _matches(message: str, phrases: list[str], leading_only: bool = False,
             max_extra_words: "int | None" = None) -> bool:
    """Prüft, ob eine der Phrasen im Prompt vorkommt (mit Wortgrenzen).

    leading_only=True (für freigabe-relevante Sets approval/GREEN/override):
    Die Nachricht muss selbst eine Freigabe SEIN (Issue #170) — Phrase führt die
    erste Zeile (höchstens ein Füllwort davor), kurzer Kopfsatz, kein Fragezeichen,
    keine Negation/Einschränkung. Stop-Lock-Phrasen prüft seit #754 eine eigene
    Satzbau-Regel (`_halt_phrase()`/`_resume_phrase()`), nicht diese Funktion.
    """
    if leading_only:
        return _leading_approval_phrase(message, phrases, max_extra_words) is not None
    msg = message.lower().strip()
    for phrase in phrases:
        if re.search(_phrase_pattern(phrase), msg):
            return True
    return False


def _create_override_token(workflow_name: str) -> bool:
    """True nur, wenn das Token geschrieben wurde; sonst Warnung (#425)."""
    try:
        from override_token import create_token
    except ImportError:
        create_token = None
    if create_token is not None:
        try:
            create_token(workflow_name)
        except UnsafeStateError as exc:
            _notify(f"WARNUNG: Override-Token nicht geschrieben: {exc}")
            return False
        return True
    # Fallback: inline token creation (#422: nur echte eigene Datei)
    token_file = _root / ".claude" / "user_override_token.json"
    tokens = {}
    try:
        raw = read_state_json(token_file, _root)
        tokens = raw.get("tokens", {}) if raw.get("version") == 2 else {}
    except (ValueError, OSError, AttributeError, UnsafeStateError):
        pass
    tokens[workflow_name] = {
        "created": datetime.now().isoformat(),
        "granted_by": "user_prompt",
    }
    try:
        atomic_write_json(token_file, {"version": 2, "tokens": tokens},
                          root=_root)
    except UnsafeStateError as exc:
        _notify(f"WARNUNG: Override-Token nicht geschrieben: {exc}")
        return False
    return True


def _stop_lock_path() -> Path:
    """Worktree-lokaler oder gemeinsamer Stop-Lock-Pfad."""
    try:
        from hook_utils import _find_worktree_root
        wt = _find_worktree_root()
        if wt is not None:
            return wt / ".claude" / "stop_lock.json"
    except Exception:
        pass
    return _root / ".claude" / "stop_lock.json"


def _set_stop_lock(enabled: bool) -> None:
    lock_file = _stop_lock_path()
    try:  # #422: atomar, Ordnerkette ab Worktree/Projekt geprueft
        atomic_write_json(lock_file, {"enabled": enabled},
                          root=lock_file.parent.parent)
    except UnsafeStateError as exc:
        _notify(f"WARNUNG: Stop-Lock nicht geschrieben: {exc}")


# --- Main ---

def main():
    # get_user_message uebernimmt das Payload-`cwd` (adopt_payload_cwd)
    message = get_user_message()

    if not message:
        sys.exit(0)

    # Verteidigung 1 (Issue #46): harness-injizierte Notification-Turns komplett
    # überspringen — bevor irgendeine Keyword-Verarbeitung stattfindet.
    if _is_notification_turn(message):
        _finish()

    phrases = _load_phrases()
    stop = phrases.get("stop", STOP_PHRASES)
    cont = phrases.get("continue", CONTINUE_PHRASES)
    override = phrases.get("override", OVERRIDE_PHRASES)

    # Override token (works even without workflow)
    override_discarded = None
    if _matches(message, override, leading_only=True, max_extra_words=OVERRIDE_EXTRA_WORDS):
        wf_name = "__global__"  # ohne Workflow (#1712, Teil 4h)
        if _create_override_token(wf_name):  # #425: keine falsche Erfolgsmeldung
            _notify(f"Override token created for workflow: {wf_name} {_trigger(message)}")
    else:
        override_discarded = _discard_notice(message, override, OVERRIDE_EXTRA_WORDS)

    # Stop-lock (#754: Halt-Teilsatz-Regel, Halt gewinnt über Aufhebung).
    # Framework abgeschaltet (#132): kein Stop-Lock. Der Override gilt trotzdem,
    # weil auch die Schutzsperren, die ihn als Ausweg nennen, weiterlaufen (#1762).
    if not framework_disabled():
        _apply_stop_lock(message, stop, cont)
    if override_discarded:
        _notify(override_discarded)
    _finish()


if __name__ == "__main__":
    main()
