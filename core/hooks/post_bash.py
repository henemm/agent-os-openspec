#!/usr/bin/env python3
"""
Post-Bash v3 — PostToolUse Hook for Bash

Extensible post-execution hook. Base implementation is minimal.
Module hooks (e.g., iOS build_lock_release) extend this via config.

Der Test-Output kommt im PostToolUse-Payload unter `tool_response`
(stdout/stderr), NICHT unter `tool_input` — der fruehere Zugriff auf
tool_input["stdout"] war immer leer (gefunden bei der Analyse zu #77/#82).

Beobachtung, kein Urteil (#253): ein erkannter Testlauf landet nur als
Hinweis in `last_test_run`. `adversary_verdict` wird hier nie gelesen oder
geschrieben — ein gruener Testlauf ersetzt den Adversary-Dialog nicht.

Exit Codes: 0 always (never blocks)
"""

from hook_utils import setup_path, find_project_root, get_tool_result, get_active_workflow_name, framework_disabled, strip_ansi, read_state_json, UnsafeStateError
from hook_utils import (context_budget_settings, context_tokens_from_transcript,
                        record_context_usage, context_bucket, context_cut_note,
                        effective_context_threshold, auftrag_autark_open,
                        context_stop_applies)
setup_path()

import json
import os
import re
import sys
from pathlib import Path

_root = find_project_root()

# Fail-Guard: JEDE Fehler-Evidenz im Output macht den Lauf zu 'failed'.
# Ohne diesen Guard wuerde '2 failed, 3 passed' ueber das 'passed'-Muster
# faelschlich als gruen gewertet (False-Pass-Richtung, ausgeschlossen).
_FAILURE_EVIDENCE_RE = re.compile(
    r"\b[1-9]\d*\s+(?:failed|errors?)\b"
    r"|--- FAIL:"
    r"|^FAIL\b"
    r"|\*\* TEST FAILED \*\*"
    r"|test result: FAILED"
    r"|[✖❌]"                       # xcbeautify-Marker (#275)
    r"|\b[1-9]\d*\s+failures?\b",  # XCTest-Zaehler, '0 failures' zaehlt nicht
    re.MULTILINE | re.IGNORECASE,
)

# #275/#273: Lauf ohne Bestandenes, aber mit Uebersprungenem ist nicht 'passed'.
_PASS_COUNT_RE = re.compile(
    r"\b[1-9]\d*\s+passed\b|Tests:.*passed|^ok\s+|test result: ok", re.MULTILINE
)
_SKIPPED_RE = re.compile(r"\b[1-9]\d*\s+(?:tests?\s+)?skipped\b")


def _extract_stdout(payload: dict) -> str:
    """stdout aus dem PostToolUse-Payload (tool_response) lesen.

    tool_response ist bei Bash ein Objekt mit stdout/stderr; aeltere
    Wrapper lieferten teils einen String oder ein 'output'-Feld.
    Legacy-Fallback: manche Test-Harnesse legten stdout in tool_input.
    """
    resp = payload.get("tool_response", {})
    if isinstance(resp, str) and resp:
        return resp
    if isinstance(resp, dict):
        out = resp.get("stdout") or resp.get("output") or ""
        if isinstance(out, str) and out:
            return out
    # #403: PostToolUseFailure hat kein tool_response, sondern `error`
    # ("Exit code N\n<ausgabe>") — ein roter Lauf soll ein altes `passed` ersetzen.
    error = payload.get("error")
    if isinstance(error, str) and error:
        return error
    tool_input = payload.get("tool_input") or {}
    legacy = tool_input.get("stdout", "")
    return legacy if isinstance(legacy, str) else ""


def _detect_test_output(command: str, stdout: str, failed_exit: bool = False) -> None:
    """Detect test framework output and record it as `last_test_run` (#253).

    failed_exit (#403): Ereignis PostToolUseFailure — der Befehl endete mit Exit != 0.
    """
    # Only process test-like commands
    test_indicators = ["pytest", "jest", "xcodebuild", "go test", "cargo test",
                       "npm test", "yarn test", "vitest", "mocha"]
    hits = [t for t in test_indicators if t in command]
    if not hits:
        return
    # Laengster Treffer: 'cargo test' enthaelt 'go test' als Teilstring.
    runner = max(hits, key=len)

    if not stdout:
        return

    stdout = strip_ansi(stdout)  # ANSI darf Fehler-Evidenz nicht verdecken (#275)
    if failed_exit:  # #403: Bash-Fehlschlag mit testlauf-artiger Ausgabe ist nie gruen
        if (_FAILURE_EVIDENCE_RE.search(stdout) or _PASS_COUNT_RE.search(stdout)
                or _SKIPPED_RE.search(stdout) or re.search(r"\berrors?\b", stdout, re.I)):
            _record_test_run("failed", runner)
        return
    if _FAILURE_EVIDENCE_RE.search(stdout):
        _record_test_run("failed", runner)  # alter gruener Hinweis bleibt nicht stehen
        return

    # Nichts bestanden, aber etwas uebersprungen: auch '** TEST SUCCEEDED **'
    # macht daraus keinen gruenen Lauf (#275). Bleibt ein Hinweis (#253).
    if not _PASS_COUNT_RE.search(stdout) and _SKIPPED_RE.search(stdout):
        _record_test_run("skipped", runner)
        return

    # Check for framework-specific pass patterns (pytest, jest, xcodebuild, go, cargo)
    pass_patterns = [
        r"\b\d+\s+passed\b",
        r"Tests:.*passed",
        r"\*\* TEST SUCCEEDED \*\*",
        r"^ok\s+",
        r"test result: ok",
    ]

    if any(re.search(pattern, stdout, re.MULTILINE) for pattern in pass_patterns):
        _record_test_run("passed", runner)
    # Unbestimmbare Ausgabe: State bleibt unberuehrt.


def _record_test_run(result: str, runner: str) -> None:
    """Write `last_test_run` into the active workflow JSON — and nothing else.

    `runner` is the test indicator, deliberately not the command itself (it
    can carry inline credentials). Resolution is env/settings only (via
    get_active_workflow_name) — the .active symlink is intentionally not used.
    """
    import tempfile
    from datetime import datetime

    def _atomic_write(wf_file: Path, data: dict) -> None:
        fd, tmp = tempfile.mkstemp(dir=str(wf_file.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2)
            os.rename(tmp, str(wf_file))
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass

    name = get_active_workflow_name()
    if not name:
        return
    wf_file = _root / ".claude" / "workflows" / f"{name}.json"
    if wf_file.exists():
        fd = None
        try:
            import herdr_bridge
            fd = herdr_bridge._pp_flock(wf_file)  # #737: gemeinsame State-Sperre
        except Exception:
            fd = None
        try:
            data = read_state_json(wf_file, _root)
            data["last_test_run"] = {
                "result": result,
                "runner": runner,
                "at": datetime.now().isoformat(timespec="seconds"),
            }
            _atomic_write(wf_file, data)
        except (OSError, json.JSONDecodeError, UnsafeStateError):
            pass  # #416: bei Verweis still, nicht zurueckschreiben
        finally:
            if fd is not None:
                os.close(fd)


def _track_context(payload: dict) -> None:
    """Kontextgroesse messen, ab der Schwelle einmal je Stufe hinweisen (Kontext-Haushalt).

    Liest das Transcript (`transcript_path`), merkt den Wert samt Grundkontext
    (`baseline_tokens`, #557) je Sitzung unter `.claude/context_usage/<session_id>.json`
    und gibt beim Erreichen der wirksamen Schwelle (`max(clear_threshold_tokens,
    Baseline + growth_tokens)`; danach je 50k erneut) `additionalContext` fuer
    Claude aus. Beobachtung, kein Gate: fail-open, jeder Fehler ist still, Exit bleibt 0.
    """
    try:
        settings = context_budget_settings()
        if not settings["enabled"]:
            return
        session_id = payload.get("session_id")
        transcript = payload.get("transcript_path")
        if not session_id or not transcript:
            return
        tokens = context_tokens_from_transcript(transcript)
        if tokens is None:
            return
        usage = record_context_usage(str(session_id), tokens, _root) or {}
        last_bucket = usage.get("announced_bucket", 0)
        last_bucket = last_bucket if type(last_bucket) is int else 0
        threshold = effective_context_threshold(settings, usage.get("baseline_tokens"))
        bucket = context_bucket(tokens, threshold)
        if bucket > last_bucket:
            record_context_usage(str(session_id), tokens, _root, announced_bucket=bucket)
            try:
                stop = context_stop_applies(_root)  # #658
            except Exception:
                stop = True
            note = context_cut_note(tokens, threshold,
                                    autark=auftrag_autark_open(_root),  # #551
                                    stop=stop)
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": payload.get("hook_event_name") or "PostToolUse",  # #403
                "additionalContext": note,
            }}, ensure_ascii=False))
    except Exception:
        pass


# #982: auch „Teil von Epic #N“ und „Teil von [owner/]repo#N“
_EPIC_RE = re.compile(r"(?:teil von|part of)\s+(?:epic(?:\s+|(?=#)))?"
                      r"(?:(?:([\w.-]+)/)?([\w.-]+))?#(\d+)", re.IGNORECASE)
_ISSUE_URL_RE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)")


def _body_file_text(command: str) -> str:
    m = re.search(r"(?:^|\s)(?:--body-file|-F)[ =]+(\"[^\"]+\"|'[^']+'|\S+)", command)
    if not m:
        return ""
    try:
        return Path(m.group(1).strip("\"'")).expanduser().read_text()
    except OSError:
        return ""


def link_sub_issue(command: str, stdout: str, run=None):
    """#900: `gh issue create` mit „Teil von #N“ haengt das neue Issue als Unter-Issue unter #N.

    Gibt eine Meldung (Erfolg oder FEHLGESCHLAGEN) zurueck, sonst None (kein API-Aufruf).
    Die Meldung geht als additionalContext an Claude; der Exit-Code bleibt 0.
    """
    if not re.search(r"\bgh\s+issue\s+create\b", command):
        return None
    url = _ISSUE_URL_RE.search(stdout or "")
    if not url:
        return None
    epic = _EPIC_RE.search(command) or _EPIC_RE.search(_body_file_text(command))
    if not epic:
        return None
    if run is None:
        import subprocess
        run = lambda args, **kw: subprocess.run(args, capture_output=True, text=True, timeout=30, **kw)
    repo, num, epic_n = url.group(1), url.group(2), epic.group(3)
    ziel = f"{epic.group(1) or repo.split('/')[0]}/{epic.group(2)}" if epic.group(2) else repo
    fail = (f"FEHLGESCHLAGEN: #{num} konnte nicht als Unter-Issue von {ziel}#{epic_n} "
            "verknüpft werden")
    try:
        r = run(["gh", "api", f"repos/{repo}/issues/{num}", "--jq", ".id"])
        issue_id = (r.stdout or "").strip()
        if r.returncode != 0 or not issue_id.isdigit():
            return f"{fail} (Issue-ID nicht ermittelbar). Bitte manuell verknüpfen."
        r = run(["gh", "api", "-X", "POST", f"repos/{ziel}/issues/{epic_n}/sub_issues",
                 "-F", f"sub_issue_id={issue_id}"])
        if r.returncode != 0:
            return f"{fail}: {(r.stderr or '').strip()[:200]}. Bitte manuell verknüpfen."
    except Exception as e:  # noqa: BLE001 - nichts verschlucken, melden
        return f"{fail}: {e}. Bitte manuell verknüpfen."
    return f"{repo}#{num} als Unter-Issue von {ziel}#{epic_n} verknüpft"


def _announce_sub_issue(payload: dict, command: str) -> None:
    try:
        msg = link_sub_issue(command, _extract_stdout(payload))
    except Exception:
        return
    if msg:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": payload.get("hook_event_name") or "PostToolUse",
            "additionalContext": msg,
        }}, ensure_ascii=False))


def main():
    # Testlauf-Erkennung gehoert zum Workflow; ohne ihn gibt es keine Phase,
    # in die ein Test-Ergebnis gemeldet werden koennte (#132).
    if framework_disabled():
        sys.exit(0)

    payload = get_tool_result()
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command", "")
    if not command:
        sys.exit(0)

    failed_exit = (payload.get("hook_event_name") == "PostToolUseFailure"
                   or (not payload.get("tool_response") and bool(payload.get("error"))))
    _detect_test_output(command, _extract_stdout(payload), failed_exit)
    _announce_sub_issue(payload, command)
    _track_context(payload)

    sys.exit(0)


if __name__ == "__main__":
    main()
