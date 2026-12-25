#!/usr/bin/env python3
"""
Agent Spawn Gate — PreToolUse (Matcher `Agent|Task`), Issue #578

Setzt das Adversary-Limit aus CLAUDE.md mechanisch durch: Nach VERIFIED ist
Schluss; nach dem zweiten BROKEN genau eine enge Nachpruefung der behobenen
Befunde (#1081); danach entscheidet der Leitstand (ohne Leitstand der PO).

Regeln:
- Wahrheitsquelle ist `adversary_results` im aktiven Workflow (Eintraege
  `{at, verdict, source}`, geschrieben von `workflow.py set-verdict`), nicht
  die Zahl der Starts: ein haengender Lauf ohne Verdict zaehlt nicht.
  Die CLI `set-verdict` nimmt nur BROKEN an; VERIFIED/AMBIGUOUS schreibt nur
  qa_gate.py (interner Import), und nur der Lauf mit `--checklist` zaehlt.
- Ein Start des Pruef-Agenten (subagent_type endet auf
  `implementation-validator` ODER die ersten 400 Zeichen des Prompts enthalten
  `Lies zuerst <pfad>implementation-validator.md`; beides ohne Ruecksicht auf
  Gross-/Kleinschreibung) wird mit Exit 2 abgelehnt,
  wenn der letzte Eintrag mit VERIFIED beginnt, mindestens drei Eintraege mit
  BROKEN beginnen oder zwei BROKEN von einem Urteil gefolgt sind, das weder
  BROKEN noch VERIFIED ist. AMBIGUOUS allein sperrt nie.
- Ausnahme (#1006, #1081): ist nach VERIFIED die Nachpruefung faellig (neuer
  Hauptstand oder eigene Aenderung, `adversary_dialog.recheck_due`), entfaellt
  allein der VERIFIED-Grund.
- Ein gueltiges PO-„override“-Token (override_token.has_valid_token) laesst
  die Zusatzrunde durch. Einen von Claude aufrufbaren Freigabebefehl gibt es
  bewusst nicht (waere selbst-zertifizierbar).
- Jeder nicht gesperrte Start im aktiven Workflow wird best-effort per
  `workflow.py record-spawn [--adversary]` gezaehlt; ein Fehler dabei aendert
  die Entscheidung nie.
- FAIL-OPEN: kein aktiver Workflow, kaputtes JSON, kaputter Zustand, falscher
  Feldtyp, jede Ausnahme → Exit 0. Der Hook ist eine Kostenbremse, keine
  Sicherheitsgrenze.

Exit-Codes: 0 = erlaubt, 2 = blockiert
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent
ADVERSARY_AGENT = "implementation-validator"
PROMPT_SCAN_CHARS = 400
_PROMPT_RE = re.compile(r"Lies zuerst\s+\S*implementation-validator\.md", re.IGNORECASE)
RECORD_TIMEOUT_S = 3
# Zeitueberschreitung und Umgebungsfehler sind kein Befund am Code (#1569): zaehlen nicht
UNCOUNTED = ("ABORTED", "ENV")


def _setup() -> None:
    hooks_dir = str(HOOKS_DIR)
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)


def is_adversary_start(tool_input: dict) -> bool:
    """Start des Pruef-Agenten? Agent-Typ (auch mit Plugin-Praefix) oder Prompt-Anfang."""
    subagent = tool_input.get("subagent_type")
    if isinstance(subagent, str) and subagent.strip().lower().endswith(ADVERSARY_AGENT):
        return True
    prompt = tool_input.get("prompt")
    if isinstance(prompt, str) and _PROMPT_RE.search(prompt[:PROMPT_SCAN_CHARS]):
        return True
    return False


def limit_reached(results, recheck=None) -> "str | None":
    """Sperrgrund oder None. Nur eindeutige Eintraege (dict mit str-verdict) zaehlen.

    `recheck` (#1006): Aufruf ohne Argumente, nur nach VERIFIED gefragt; True laesst
    allein den VERIFIED-Sperrgrund fallen (Nachpruefung nach neuem Stand).
    Ein Fehler beim Fragen laesst die Sperre stehen. Zwei BROKEN mit BROKEN oder
    VERIFIED zuletzt erlauben einen weiteren Start (#1081). Eine faellige Nachpruefung
    nach VERIFIED erlaubt den Start unabhaengig von frueheren BROKEN (#1643).
    """
    if not isinstance(results, list):
        return None
    verdicts = [e["verdict"].strip() for e in results
                if isinstance(e, dict) and isinstance(e.get("verdict"), str)
                and not e["verdict"].strip().upper().startswith(UNCOUNTED)]
    if not verdicts:
        return None
    if verdicts[-1].upper().startswith("VERIFIED"):
        if _recheck_open(recheck):
            return None
        return "Die letzte Gegenpruefung endete mit VERIFIED"
    broken = sum(1 for v in verdicts if v.upper().startswith("BROKEN"))
    last = verdicts[-1].upper()
    if broken >= 3 or (broken == 2 and not last.startswith(("BROKEN", "VERIFIED"))):
        return f"Die Gegenpruefung endete bereits {broken}x mit BROKEN"
    return None


def _recheck_open(recheck) -> bool:
    try:
        return recheck is not None and recheck() is True
    except Exception:
        return False


def _recheck_due(name: str, data: dict) -> bool:
    from adversary_dialog import recheck_due
    return recheck_due({**data, "name": data.get("name") or name})


def _block_message(reason: str, results: list) -> str:
    verdicts = [e.get("verdict") for e in results
                if isinstance(e, dict) and isinstance(e.get("verdict"), str)]
    return (
        f"BLOCKED [agent_spawn_gate]: Adversary-Limit erreicht (#578). {reason} "
        f"(bisherige Ergebnisse: {', '.join(verdicts)}).\n"
        "  Regel: nach VERIFIED ist Schluss; nach dem zweiten BROKEN genau eine enge "
        "Nachpruefung der behobenen Befunde; danach entscheidet der Leitstand.\n"
        "  Keine weitere Gegenpruefung starten. Lage dem Leitstand melden; ohne "
        "Leitstand dem PO in Alltagssprache schildern:\n"
        "    - weiter: Zusatzrunde, nur der PO tippt \"override\" (gilt 1 h)\n"
        "    - kleiner schneiden: Rest als eigenes Issue abtrennen\n"
        "    - abbrechen: workflow.py abandon --reason \"...\"\n"
        "  Nach VERIFIED stattdessen: workflow.py phase phase7_validate"
    )


def _record_spawn(adversary: bool) -> None:
    """Best-effort zaehlen; jeder Fehler wird verschluckt."""
    try:
        cmd = [sys.executable, str(HOOKS_DIR / "workflow.py"), "record-spawn"]
        if adversary:
            cmd.append("--adversary")
        subprocess.run(cmd, capture_output=True, text=True, timeout=RECORD_TIMEOUT_S)
    except Exception:
        pass


def _read_payload() -> "dict | None":
    raw = sys.stdin.read()
    if not raw.strip():
        return None
    data = json.loads(raw)
    return data if isinstance(data, dict) else None


def decide() -> int:
    """Entscheidung als Exit-Code. Wirft bei Zweifeln; main() macht daraus Exit 0."""
    _setup()
    payload = _read_payload()
    if payload is None:
        return 0
    tool_name = payload.get("tool_name")
    if tool_name not in ("Agent", "Task"):
        return 0
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0

    from hook_utils import adopt_payload_cwd
    adopt_payload_cwd(payload)

    from workflow import read_active_workflow_fast
    active = read_active_workflow_fast()
    if not active:
        return 0
    name, data = active
    if not isinstance(data, dict):
        return 0

    adversary = is_adversary_start(tool_input)
    if adversary:
        results = data.get("adversary_results")
        reason = limit_reached(results, lambda: _recheck_due(name, data))
        if reason:
            try:
                from override_token import has_valid_token
                overridden = bool(has_valid_token(name))
            except Exception:
                overridden = False
            if not overridden:
                message = _block_message(reason, results)
                try:  # Messung (#741): Sperre protokollieren, aendert nie die Entscheidung
                    from hook_utils import log_gate_event
                    log_gate_event("agent_spawn_gate", tool_name, message,
                                   str(tool_input.get("subagent_type") or ""))
                except Exception:
                    pass
                print(message, file=sys.stderr)
                return 2
            print("agent_spawn_gate: Adversary-Limit erreicht, Zusatzrunde per "
                  "PO-override freigegeben (#578).", file=sys.stderr)

    _record_spawn(adversary)
    return 0


def main() -> None:
    try:
        code = decide()
    except BaseException:
        code = 0
    sys.exit(code)


if __name__ == "__main__":
    main()
