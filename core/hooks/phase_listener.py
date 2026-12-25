#!/usr/bin/env python3
"""
Phase Listener v3 — Consolidated UserPromptSubmit Hook

Replaces 6 separate hooks with 1. Listens for keywords in user messages:

- "approved"/"freigabe"/"lgtm" → spec_approved = true
- "stop"/"stopp" → stop-lock enable (nur wenn ein Teilsatz ein Halt ist, #754)
- "weiter"/"continue" → stop-lock disable (nur als Aufhebung in Zeile 1, #754)
- "override"/"ich genehmige" → override token
- "neues ui" → is_new_ui = true
- "go"/"green ok"/"tests ok" → green_approved = true

Exit Codes: 0 always (never blocks, only updates state)
"""

from hook_utils import setup_path, find_project_root, get_user_message, get_active_workflow_name, gate_diagnostics, resolve_active_workflow, framework_disabled
from hook_utils import pending_validation_lock_path, read_pending_validation_lock, approval_marker_path
from hook_utils import read_state_json, atomic_write_json, atomic_write_text, UnsafeStateError
setup_path()

import json
import re
import sys
from datetime import datetime
from pathlib import Path

_root = find_project_root()

# --- Defaults (overridable via config.yaml) ---

APPROVAL_PHRASES = [
    "approved", "freigabe", "lgtm", "spec ok", "genehmigt",
    "abgenommen", "passt", "sieht gut aus",
]

STOP_PHRASES = ["stop", "stopp", "anhalten"]
CONTINUE_PHRASES = ["weiter", "continue", "weitermachen", "fortfahren", "resume"]
OVERRIDE_PHRASES = ["override", "ich genehmige", "genehmige", "ueberschreiben"]
GREEN_PHRASES = ["go", "green ok", "tests ok", "gruen ok"]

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
            "approval": config.get("workflow", {}).get("approval_phrases", APPROVAL_PHRASES),
            "stop": config.get("stop_lock", {}).get("stop_keywords", STOP_PHRASES),
            "continue": config.get("stop_lock", {}).get("resume_keywords", CONTINUE_PHRASES),
            "override": config.get("override_token", {}).get("keywords", OVERRIDE_PHRASES),
            # GREEN war als einziges Set nicht konfigurierbar (Nebenbefund Issue #90):
            # ein Projekt konnte sein Spec-Freigabewort anpassen, das GREEN-Wort nicht.
            "green": config.get("workflow", {}).get("green_phrases", GREEN_PHRASES),
        }
    except Exception:
        return {}


def format_phrases(phrases: list[str]) -> str:
    """Phrasen für Meldungen: 'go' bzw. 'go', 'green ok', … (#268)."""
    return ", ".join(f"'{p}'" for p in phrases)


def green_phrases_text() -> str:
    """Die in phase6 wirksamen GREEN-Phrasen als Meldungstext (#268).

    Vorbild `workflow._not_approved_msg()` (#90): eine Sperrmeldung nennt nur
    Wörter, die tatsächlich wirken — auch bei abweichender Projekt-Config.
    """
    phrases = _load_phrases().get("green", GREEN_PHRASES)
    if not isinstance(phrases, list) or not phrases:
        phrases = GREEN_PHRASES  # nie "tippt ." melden
    return format_phrases(phrases)


# --- Rückmeldekanal (#310) ---
# stderr erreicht bei UserPromptSubmit weder Nutzer noch Claude. Meldungen
# werden deshalb gesammelt und einmal als JSON-Objekt (systemMessage) auf
# stdout ausgegeben; stderr bleibt als Debug-Spiegel.
_NOTICES: list[str] = []


def _notify(text: str) -> None:
    print(text, file=sys.stderr)
    _NOTICES.append(text)


def _finish(note: "str | None" = None, block_reason: "str | None" = None) -> None:
    """Einziger Ausgabeschritt an jedem Austrittspunkt von main().

    `block_reason` (#835): Nachricht nicht an die Sitzung geben (`decision: block`).
    """
    if block_reason:
        out = {"decision": "block", "reason": block_reason}
        if _NOTICES:
            out["systemMessage"] = "\n".join(_NOTICES)
        print(json.dumps(out, ensure_ascii=False))
        sys.exit(0)
    if _NOTICES:
        out: dict = {"systemMessage": "\n".join(_NOTICES)}
        if note:
            out["hookSpecificOutput"] = {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": note,
            }
        print(json.dumps(out, ensure_ascii=False))
    elif note:
        print(note)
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


def _read_active_workflow() -> tuple[dict | None, Path | None]:
    """Read active workflow. Returns (data, file_path).

    Resolution is env/settings only (via get_active_workflow_name), which is
    session-scoped and prevents cross-session collisions when multiple Claude
    Code instances run in parallel. No symlink fallback is used (single source
    of truth, matching workflow.py).
    """
    env_name = get_active_workflow_name()
    if not env_name:
        return None, None
    wf_file = _root / ".claude" / "workflows" / f"{env_name}.json"
    # Verweis auf den State (#416): UnsafeStateError laeuft bewusst durch —
    # main() behandelt den Fund getrennt von "kein Workflow".
    try:
        return read_state_json(wf_file, _root), wf_file
    except (OSError, ValueError):
        return None, None


def _save_workflow(data: dict, path: Path) -> None:
    data["last_updated"] = datetime.now().isoformat()
    # Atomar (#416): neuer Inode, nie durch einen Verweis hindurch schreiben.
    atomic_write_json(path, data)
    try:  # #466: Herdr-Sidebar (display-only, fail-open, nie stdout)
        import herdr_bridge
        herdr_bridge.report_workflow(data)
    except Exception:
        pass
    try:  # #739: Uebergabe-Datei nachziehen (fail-open, Warnung auf stderr)
        import handoff_file
        handoff_file.write_handoff(data)
    except BaseException as exc:  # noqa: BLE001 - die Freigabe scheitert nie daran
        print(f"WARNUNG: Übergabe-Datei nicht geschrieben ({type(exc).__name__}).",
              file=sys.stderr)


def _finish_unsafe(exc: Exception, message: str, stop: list, cont: list) -> None:
    """Unsicherer State (#416): fail-open mit Warnung, keine Freigabe, kein Schreiben.

    Nur der Not-Aus (Stop-Lock) wirkt weiter — er schraenkt ein und haengt
    nicht am Workflow-State.
    """
    _apply_stop_lock(message, stop, cont)
    _notify(f"WARNUNG: {exc} Freigaben und Phasenwechsel bleiben aus.")
    _finish()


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


def _emit_status_note() -> "str | None":
    """Statusvermerk zum aktiven Workflow (3.25.0) — zurückgeben, nicht drucken.

    Bei UserPromptSubmit wird stdout dem Kontext hinzugefuegt — stderr sieht
    Claude nicht. Ausgegeben wird der Vermerk von `_finish()`: ohne Meldungen
    als reiner Text, mit Meldungen als `additionalContext` im JSON-Objekt (#310).

    Still bei: kein Workflow, phase8_complete, defektem/unlesbarem State.
    Fehler werden hier bewusst geschluckt — ein Statusvermerk darf niemals
    eine Eingabe blockieren (AC-5).
    """
    try:
        wf_data, wf_path = _read_active_workflow()
        if not wf_data:
            return None
        from hook_utils import _STDIN_PAYLOAD
        from workflow import remember_status_note, status_note
        session_id = _STDIN_PAYLOAD.get("session_id")  # #740: Entprellung je Sitzung
        note = status_note(wf_data, session_id) or None
        if note and wf_path is not None and remember_status_note(wf_data, session_id):
            try:  # Marker festhalten, ohne last_updated/Seitenleiste anzufassen
                atomic_write_json(wf_path, wf_data)
            except Exception:
                pass
        return note
    except Exception:
        return None


def _set_stop_lock(enabled: bool) -> None:
    lock_file = _stop_lock_path()
    try:  # #422: atomar, Ordnerkette ab Worktree/Projekt geprueft
        atomic_write_json(lock_file, {"enabled": enabled},
                          root=lock_file.parent.parent)
    except UnsafeStateError as exc:
        _notify(f"WARNUNG: Stop-Lock nicht geschrieben: {exc}")


# --- Freigabe-Uebergabe ohne Modell-Turn (#835) ---

HANDOFF_BLOCK_REASON = "Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter."


def _is_bare_phrase(message: str, phrases: list) -> bool:
    """True, wenn die Nachricht nur aus einer Freigabe-Phrase besteht (plus Satzzeichen)."""
    text = re.sub(r"[\s.!,;:]+$", "", message.strip()).strip().lower()
    return bool(text) and any(text == str(p).strip().lower() for p in phrases)


def _approval_handoff(message: str, phrases: list) -> "str | None":
    """Startet bei `CONTEXT_HANDOFF=on` die frische Sitzung; Block-Grund bei Erfolg.

    Fail-open: jeder Fehler und jeder unklare Ausgang ergibt None (Nachricht geht
    wie heute an die laufende Sitzung, `chain` uebernimmt).
    """
    try:
        if not _is_bare_phrase(message, phrases):
            return None
        import os
        import workflow as _wf
        from hook_utils import _STDIN_PAYLOAD
        sid = (_STDIN_PAYLOAD or {}).get("session_id")
        added = bool(sid) and not os.environ.get("CLAUDE_CODE_SESSION_ID")
        if added:
            os.environ["CLAUDE_CODE_SESSION_ID"] = str(sid)
        try:
            ctx = _wf._captured(_wf.cmd_context, [])
        finally:
            if added:
                os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        if "CONTEXT_HANDOFF=on" not in [line.strip() for line in ctx]:
            return None
        lines = [line.strip() for line in _wf._captured(_wf._cmd_handoff_same, True)]
        if "STARTED=yes" in lines or "STARTED=already" in lines:
            return HANDOFF_BLOCK_REASON
    except Exception:
        return None
    return None


def _leitstand_message(message: str):
    """#1368: (Absender, Inhalt) eines geprüften Leitstand-Umschlags mit Spec-Freigabe, sonst
    None (Nachricht gilt wie bisher als fremd). Abgelehnt oder `override`: Meldung, Ende."""
    try:
        import leitstand_freigabe as lf
        adr, inner = lf.umschlag(message)
    except Exception:
        return None  # kein reiner Umschlag (umschlag() gibt None) oder Modul fehlt
    phrases = _load_phrases()
    if _matches(inner, phrases.get("override", OVERRIDE_PHRASES), leading_only=True,
                max_extra_words=OVERRIDE_EXTRA_WORDS):
        _notify(f"Override von {adr} ohne Wirkung: override gibt nur der PO.")
        _finish(_emit_status_note())
    if not _matches(inner, phrases.get("approval", APPROVAL_PHRASES), leading_only=True):
        return None
    try:
        wf_data, _ = _read_active_workflow()
    except UnsafeStateError:
        return None
    if not wf_data or wf_data.get("current_phase") != "phase3_spec" \
            or wf_data.get("spec_approved"):
        return None
    projekt = lf.repo_name(_root)
    grund = lf.pruefen(adr, projekt) if projekt else "Repo-Name nicht ermittelbar"
    if grund:
        _notify(f"Freigabe von {adr} ohne Wirkung: {grund}.")
        _finish(_emit_status_note())
    return adr, inner


def _session_project_root() -> Path:
    """#1498: Projekt-Root des Sitzungs-`cwd` (nach adopt_payload_cwd), ohne CLAUDE_PROJECT_DIR."""
    from hook_utils import find_main_repo_from_worktree
    cwd = Path.cwd()
    main = find_main_repo_from_worktree(cwd)
    if main is not None:
        return main
    for parent in [cwd] + list(cwd.parents):
        if (parent / ".git").is_dir():
            return parent
    return cwd


def _fremdes_projekt() -> bool:
    """#1498: True, wenn der Hook-Projektordner (_root) nicht zum Ordner der Sitzung gehört."""
    try:
        return _session_project_root().resolve() != Path(_root).resolve()
    except OSError:
        return False


# --- Main ---

def main():
    # Kein Phasen-Zustand heisst auch: kein Zuhoeren auf Freigabe-Woerter
    # (#132). Sonst setzt ein beilaeufiges "go" oder "passt" in einem Projekt
    # ohne Workflow Zustand, den niemand angelegt hat.
    if framework_disabled():
        sys.exit(0)

    # get_user_message uebernimmt das Payload-`cwd` (adopt_payload_cwd)
    message = get_user_message()

    if not message:
        sys.exit(0)

    leitstand = _leitstand_message(message)  # #1368: geprüft, nur Spec-Freigabe
    # Verteidigung 1 (Issue #46): harness-injizierte Notification-Turns komplett
    # überspringen — bevor irgendeine Keyword-Verarbeitung stattfindet.
    if not leitstand and _is_notification_turn(message):
        # Keine Keyword-Verarbeitung (Issue #46) — der Statusvermerk liest die
        # Nachricht aber gar nicht und traegt das Risiko nicht. Er MUSS hier
        # raus: der Fundfall (gregor #1761) war genau so ein injizierter Turn
        # (Loop-Aufwachen), und dort fehlte die Erinnerung an den offenen
        # Pflicht-Schritt.
        _finish(_emit_status_note())

    phrases = _load_phrases()
    approval = phrases.get("approval", APPROVAL_PHRASES)
    stop = phrases.get("stop", STOP_PHRASES)
    cont = phrases.get("continue", CONTINUE_PHRASES)
    override = phrases.get("override", OVERRIDE_PHRASES)
    green = phrases.get("green", GREEN_PHRASES)
    if leitstand:
        message, override, stop, cont, green = leitstand[1], [], [], [], []

    try:
        wf_data, wf_path = _read_active_workflow()
    except UnsafeStateError as exc:
        _finish_unsafe(exc, message, stop, cont)

    # #1498: Der Workflow liegt in einem anderen Projekt als die Sitzung: keine Freigabe,
    # kein GREEN, kein Override dafür; nur der Not-Aus (Stop-Lock) wirkt weiter.
    if wf_data and _fremdes_projekt():
        _apply_stop_lock(message, stop, cont)
        if any(_matches(message, ph, leading_only=True)
               for ph in (approval, green, override)):
            _notify(f"WARNUNG: Der aktive Workflow '{wf_data.get('name')}' gehört zu einem "
                    f"anderen Projekt als diese Sitzung ({_session_project_root().name}); "
                    "Freigabe nicht gesetzt.")
        _finish()

    # Override token (works even without workflow)
    override_discarded = None
    if _matches(message, override, leading_only=True, max_extra_words=OVERRIDE_EXTRA_WORDS):
        wf_name = wf_data["name"] if wf_data else "__global__"
        if _create_override_token(wf_name):  # #425: keine falsche Erfolgsmeldung
            _notify(f"Override token created for workflow: {wf_name} {_trigger(message)}")
    else:
        override_discarded = _discard_notice(message, override, OVERRIDE_EXTRA_WORDS)

    # Stop-lock (#754: Halt-Teilsatz-Regel, Halt gewinnt über Aufhebung)
    if _apply_stop_lock(message, stop, cont):
        if override_discarded:
            _notify(override_discarded)
        _finish()

    if not wf_data or not wf_path:
        if override_discarded:
            _notify(override_discarded)
        if _matches(message, approval, leading_only=True) or _matches(message, green, leading_only=True):
            _notify(
                f"WARNUNG: Stichwort erkannt, aber kein auflösbarer Workflow. {gate_diagnostics()}"
            )
        _finish()

    changed = False
    # Eine Freigabe ist eine Nutzer-Willenserklärung: sie darf weder unbemerkt
    # greifen (Issue #46) noch unbemerkt verfallen (Issue #90). Passt die Phase
    # nicht, wird deshalb gewarnt statt still verworfen — aber erst am Ende und
    # nur, wenn dieselbe Nachricht nicht über das jeweils andere Gate regulär
    # gewirkt hat. Sonst erzeugt ein Wort, das in beiden Sets steht (im Fundprojekt
    # ist "go" Freigabe- UND GREEN-Phrase), eine laute Falschmeldung.
    deferred_notices: list[str] = []
    if override_discarded:
        deferred_notices.append(override_discarded)
    approval_took_effect = False
    green_took_effect = False
    budget_note: "str | None" = None
    block_note: "str | None" = None

    # Approval
    if _matches(message, approval, leading_only=True):
        phase = wf_data.get("current_phase", "")
        if phase in ("phase3_spec",) and not wf_data.get("spec_approved"):
            try:
                from workflow import _check_adr
                adr_err = _check_adr(wf_data)
            except Exception:
                adr_err = None
            # PO-Briefing-Gate: Freigabe nur auf Basis eines unabhängig
            # erstellten, zur aktuellen Spec passenden Briefings. Dieselbe
            # Toleranz wie beim ADR-Gate — ein Importfehler darf keine Freigabe
            # verhindern, sonst kippt ein Infrastruktur-Problem in eine
            # Blockade, die der Nutzer nicht auflösen kann.
            try:
                from workflow import _check_po_briefing
                briefing_err = _check_po_briefing(wf_data)
            except Exception:
                briefing_err = None
            # Spec-Inhaltspruefung des CI-Gates (#521), gleiche Toleranz.
            try:
                from workflow import _check_spec_content
                spec_err = _check_spec_content(wf_data)
            except Exception:
                spec_err = None
            if adr_err or briefing_err or spec_err:
                # Alle Gründe nennen, und zwar auch Claude (additionalContext),
                # nicht nur dem Nutzer — sonst kann niemand die Spec reparieren (#372).
                reasons = [r for r in (adr_err, briefing_err, spec_err) if r]
                _notify("Freigabe blockiert: " + " | ".join(reasons))
                block_note = (
                    "Freigabe blockiert — spec_approved NICHT gesetzt, Workflow bleibt "
                    "in phase3_spec. Grund: " + " | ".join(reasons) + " — Spec bzw. "
                    "Briefing korrigieren, dann den Nutzer erneut um Freigabe bitten."
                )
                # spec_approved NICHT setzen, current_phase bleibt phase3_spec
            else:
                wf_data["spec_approved"] = True
                # Bewusst tolerant: Eine Freigabe ist eine Nutzer-Willenserklaerung und
                # darf nicht daran scheitern, dass die Protokollierung stolpert (z.B.
                # workflow.py nicht importierbar). Der Zustandswechsel unten laeuft
                # deshalb auch dann, wenn hier etwas schiefgeht. Preis: ein echter Fehler
                # bliebe unsichtbar — darum die Warnung auf stderr statt `pass`.
                try:
                    import workflow as _wf
                    # Beides fuehren, nicht nur phase_log — sonst fehlt der Uebergang
                    # phase3_spec -> phase4_approved in phase_transitions (Issue #111).
                    # Budget-Ueberschreitung als Rueckfrage an Claude (#341).
                    budget_note = _wf.format_budget_question(
                        _wf.record_transition(wf_data, "phase4_approved", "approval")
                    ) or None
                    _wf.record_approval(  # #1368: Freigeber protokollieren
                        wf_data, "spec", "leitstand" if leitstand else "po",
                        _trigger(message), evidence=leitstand[0] if leitstand else None)
                except Exception as exc:
                    _notify(
                        f"WARNUNG: Phasenwechsel konnte nicht protokolliert werden ({exc}). "
                        "Freigabe gilt trotzdem."
                    )
                wf_data["current_phase"] = "phase4_approved"
                changed = True
                approval_took_effect = True
                _notify(
                    f"Spec approved for '{wf_data['name']}' {_trigger(message)}! "
                    "You may now run /tdd-red"
                )
        elif wf_data.get("spec_approved"):
            deferred_notices.append(
                f"HINWEIS: Spec für '{wf_data['name']}' ist bereits freigegeben. "
                "Zustand unverändert."
            )
        else:
            # In phase6 zusätzlich nennen, was dort stattdessen wirkt (F005).
            green_hint = (f" In {phase} gilt: {format_phrases(green)}."
                          if phase in ("phase6_implement", "phase6b_adversary") else "")
            deferred_notices.append(
                f"WARNUNG: Freigabe-Stichwort '{_leading_approval_phrase(message, approval)}' "
                f"erkannt, aber Workflow steht in '{phase or 'unbekannt'}'; Freigabe wirkt "
                f"nur in phase3_spec.{green_hint} Zustand unverändert — Phase nachziehen "
                "und erneut fragen, NICHT spec_approved von Hand setzen."
            )
    # Erkannt, aber als Erwähnung verworfen (#170) — nur melden, wo die Freigabe
    # in dieser Phase überhaupt etwas bewirkt hätte.
    elif (wf_data.get("current_phase") == "phase3_spec"
          and not wf_data.get("spec_approved")):
        discarded = _discard_notice(message, approval)
        if discarded:
            deferred_notices.append(discarded)

    # New UI flag
    if not leitstand and ("neues ui" in message.lower() or "new ui" in message.lower()):
        wf_data["is_new_ui"] = True
        changed = True

    # GREEN approval
    if _matches(message, green, leading_only=True):
        phase = wf_data.get("current_phase", "")
        if phase in ("phase6_implement", "phase6b_adversary"):
            wf_data["green_approved"] = True
            changed = True
            green_took_effect = True
            _notify(f"GREEN approved {_trigger(message)}.")
            # Post-Implementation-Gate: Marker an den aktuellen Prüflauf binden (#134) —
            # Inhalt = `created`-Wert des lebenden Locks.
            # #422: Lock und Vermerk nur als echte eigene Datei; Fund → kein Vermerk.
            try:
                lock_path = pending_validation_lock_path(_root, wf_data['name'])
                lock = read_pending_validation_lock(lock_path, _root)
                if lock is not None and "created" in lock:
                    approval_path = approval_marker_path(_root, wf_data['name'])
                    atomic_write_text(approval_path, str(lock["created"]), root=_root)
                    _notify(f"Post-implementation gate entsperrt für '{wf_data['name']}'.")
                # Kein Lock vorhanden (Freigabe vor dem ersten Edit) → bewusst KEIN Marker,
                # fail-closed statt Sonderfall auf der Lese-Seite.
            except UnsafeStateError as exc:
                _notify(f"WARNUNG: Freigabevermerk nicht geschrieben: {exc}")
            except OSError:
                pass
        elif not wf_data.get("green_approved"):
            deferred_notices.append(
                f"WARNUNG: GREEN-Stichwort '{_leading_approval_phrase(message, green)}' "
                "erkannt, aber Workflow steht in "
                f"'{phase or 'unbekannt'}'; GREEN wirkt nur in phase6_implement "
                "und phase6b_adversary. Zustand unverändert."
            )
    elif (wf_data.get("current_phase") in ("phase6_implement", "phase6b_adversary")
          and not wf_data.get("green_approved")):
        discarded = _discard_notice(message, green)
        if discarded:
            deferred_notices.append(discarded)

    # Verworfene Stichworte melden — aber nur, wenn die Nachricht nicht ohnehin
    # über das jeweils andere Gate regulär gewirkt hat (überlappende Phrasen-Sets).
    if not (approval_took_effect or green_took_effect):
        for notice in deferred_notices:
            _notify(notice)

    if changed:
        _save_workflow(wf_data, wf_path)

    # #835: erst nach dem Speichern, damit die Nachfolgerin phase4_approved liest.
    if approval_took_effect and not budget_note and not block_note:
        handoff_reason = _approval_handoff(message, approval)
        if handoff_reason:
            _finish(block_reason=handoff_reason)

    # Zuletzt, damit der Vermerk den Zustand NACH einer Freigabe zeigt
    # (phase3_spec -> phase4_approved nennt bereits /40-tdd-red).
    _finish("\n".join(filter(None, [block_note, budget_note, _emit_status_note()])) or None)


if __name__ == "__main__":
    main()
