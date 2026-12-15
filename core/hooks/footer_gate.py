#!/usr/bin/env python3
"""Footer-Gate (Stop-Hook): prueft die ❗Du-Fusszeile gegen next_step() (#234).

Die ❗Du-Zeile ist die einzige Zeile, die der PO als „das tippe ich jetzt"
liest. `workflow.next_step()` kennt den korrekten Schritt deterministisch aus
dem State — dieser Hook gleicht die Fusszeile mechanisch dagegen ab und
erzwingt bei Abweichung per Exit 2 eine Korrektur, statt (wie #174/#209/#213/
#221) erneut nur Prompt-Text zu verschaerfen.

TRAGENDE ANFORDERUNG IST FAIL-OPEN, NICHT DIE ERKENNUNGSRATE: der Hook laeuft
im Plugin-Modus bei jedem Turn-Ende in jedem Konsumenten-Projekt. Jeder
unklare Fall endet mit Exit 0; keine Ausnahme darf nach aussen dringen.
"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from hook_utils import setup_path
setup_path()

from hook_utils import adopt_payload_cwd, block, find_project_root, framework_disabled, resolve_active_workflow  # noqa: E402
from hook_utils import atomic_write_json, read_state_json, UnsafeStateError  # noqa: E402
from workflow import (  # noqa: E402
    PHASE_NAMES, end_state, end_state_kwargs, expected_footer_command)

# Marker-Zeile: „❗ Du: ..." bzw. „‼️ Du: ..." (Variation Selector optional).
DU_LINE_RE = re.compile(r"^\s*(?:❗|‼)️?\s*Du\s*:")

# Abschluss-Zeile „✅ Erledigt …" — vor Phase 8 falsch (#948).
DONE_LINE_RE = re.compile(r"^\s*✅\ufe0f?\s*Erledigt", re.MULTILINE)

# Slash-Befehl. Zwei Feinheiten, beide belegt:
# 1. Die Befehle dieses Frameworks beginnen mit Ziffern (/40-tdd-red,
#    /50-implement) — ein Muster wie `/[a-zA-Z][\w-]*` wuerde ausgerechnet
#    sie nicht finden.
# 2. Der Lookbehind verwirft jeden Slash, dem ein Wortzeichen oder ein
#    weiterer Slash vorausgeht. Ohne ihn gewann ein relativer Pfad oder eine
#    URL VOR dem Befehl ("siehe docs/specs/x.md, dann `/50-implement`" ->
#    `/specs`, "https://example.com/foo" -> `/example`).
# Gegen alles, was der Lookbehind nicht erwischt (absoluter Pfad, zweiter
# gueltiger Befehl, Markdown-Link), hilft nicht das Muster, sondern die
# Auswertung: siehe _footer_commands().
SLASH_CMD_RE = re.compile(r"(?<![\w/])/[A-Za-z0-9][\w-]*")

STATE_FILE = "footer_gate_state.json"

# Ohne `prompt_id` ist die Turn-Kennung ein Hash der Antwort. Korrigiert
# Claude die Fusszeile, aendert sich der Text und damit die Kennung — der
# Kennungsvergleich allein kann eine Schleife dann nicht beenden. In diesem
# Fall zieht zusaetzlich eine Zeitgrenze: hoechstens eine Blockade je Fenster.
# Mit vorhandenem `prompt_id` bleibt es beim exakten Vergleich.
_LOOP_WINDOW_SECONDS = 120


def _state_path() -> Path:
    """Worktree-lokale Zustandsdatei (Vorbild: phase_listener._stop_lock_path)."""
    try:
        from hook_utils import _find_worktree_root
        wt = _find_worktree_root()
        if wt is not None:
            return wt / ".claude" / STATE_FILE
    except Exception:
        pass
    return find_project_root() / ".claude" / STATE_FILE


def _prompt_id(payload: dict) -> "str | None":
    """`prompt_id` aus der Payload, oder None (Claude Code < v2.1.196)."""
    pid = payload.get("prompt_id")
    if isinstance(pid, str) and pid.strip():
        return pid.strip()
    return None


def _turn_id(payload: dict, message: str) -> str:
    """Kennung des laufenden Turns fuer den Schleifenschutz.

    Ohne `prompt_id` traegt ein Hash der Antwort die Kennung — allein aber
    nicht ausreichend, siehe _LOOP_WINDOW_SECONDS.
    """
    pid = _prompt_id(payload)
    if pid:
        return pid
    return "sha256:" + hashlib.sha256(message.encode("utf-8", "replace")).hexdigest()


def _read_state() -> dict:
    """Nur aus eigener normaler Datei (#422); Verweis → leer, mit Log."""
    try:
        path = _state_path()
        data = read_state_json(path, path.parent.parent)
        return data if isinstance(data, dict) else {}
    except UnsafeStateError as exc:
        print(f"WARNUNG: footer_gate_state: {exc}", file=sys.stderr)
        return {}
    except Exception:
        return {}


def _blocked_within_window(state: dict) -> bool:
    """True, wenn die letzte Blockade weniger als das Fenster zurueckliegt.

    Ein fehlender, kaputter oder nicht vergleichbarer Zeitstempel bedeutet
    ausschliesslich „keine Grenze aktiv" — nie einen Absturz.

    Die Differenz muss in der Vergangenheit liegen (>= 0). Ohne diese
    Untergrenze haette ein Zeitstempel aus der ZUKUNFT (kaputte
    Zustandsdatei, Uhr-Drift) das Fenster dauerhaft wahr gemacht und das Gate
    still abgeschaltet — die eine Richtung, in der Fail-open kippt: nicht ein
    Fehlalarm, sondern gar keine Pruefung mehr.
    """
    try:
        last = datetime.fromisoformat(state.get("last_block_at"))
        elapsed = (datetime.now() - last).total_seconds()
        return 0 <= elapsed < _LOOP_WINDOW_SECONDS
    except Exception:
        return False


def _remember(turn_id: str) -> None:
    try:
        path = _state_path()
        atomic_write_json(path, {
            "last_turn_id": turn_id,
            "last_block_at": datetime.now().isoformat(),
        }, root=path.parent.parent)
    except Exception:
        pass  # Fund (#422) oder Schreibfehler: nicht schreiben, fail-open


def _footer_commands(message: str) -> list:
    """ALLE Slash-Befehle der LETZTEN ❗Du-Zeile, in Reihenfolge der Zeile.

    Bewusst eine Liste statt eines einzelnen Treffers: weder der erste noch
    der letzte Treffer ist zuverlaessig der gemeinte. Der erste verliert gegen
    alles, was davor steht ("nicht mehr `/40-tdd-red`, sondern
    `/50-implement`", "[veraltet](/40-tdd-red) — jetzt `/50-implement`",
    "/root/x.txt lesen, dann `/50-implement`"); der letzte verliert gegen die
    Normalform ("`/60-validate` — danach siehe docs/...").

    Blockiert wird deshalb nur, wenn der erwartete Befehl unter KEINEM Treffer
    ist. Preis dieser Regel, vom PO ausdruecklich so entschieden: eine Zeile,
    die den erwarteten Befehl irgendwo nennt, aber auf einen anderen zeigt,
    kommt durch. Fail-open ist die tragende Anforderung.
    """
    marker = None
    for line in message.splitlines():
        if DU_LINE_RE.match(line):
            marker = line
    if marker is None:
        return []
    return SLASH_CMD_RE.findall(marker)


def _expected_command(name: str) -> "tuple[str | None, str | None]":
    """(Erwarteter Slash-Befehl, aktuelle Phase) aus dem State; (None, None) fail-open."""
    try:
        root = find_project_root()
        path = root / ".claude" / "workflows" / f"{name}.json"
        data = read_state_json(path, root)
        if not isinstance(data, dict):
            return None, None
        data.setdefault("name", name)
        expected = expected_footer_command(data)
        phase = data.get("current_phase")
    except UnsafeStateError as exc:
        # #416: kein Abgleich gegen einen moeglicherweise gefaelschten State.
        print(f"WARNUNG: {exc}", file=sys.stderr)
        return None, None
    except Exception:
        return None, None
    if not isinstance(expected, str) or not expected.startswith("/"):
        return None, None
    return expected.split()[0], (phase if isinstance(phase, str) else None)


def _reason_line(name: str, phase: "str | None", expected: str) -> str:
    """Grund-Zeile der Blockmeldung: Workflow, Phase, Bezeichnung; leer bei Fehler."""
    try:
        if not phase:
            return ""
        label = PHASE_NAMES.get(phase) if isinstance(PHASE_NAMES, dict) else None
        suffix = f" ({label})" if label else ""
        return (f"Grund: Workflow `{name}` steht in `{phase}`{suffix}; "
                f"diese Phase verlässt nur `{expected}`.\n")
    except Exception:
        return ""


def _workflow_data(name: str) -> "dict | None":
    """State des aktiven Workflows; None bei jedem Fehler (fail-open)."""
    try:
        root = find_project_root()
        data = read_state_json(root / ".claude" / "workflows" / f"{name}.json", root)
    except UnsafeStateError as exc:
        print(f"WARNUNG: {exc}", file=sys.stderr)
        return None
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    data.setdefault("name", name)
    return data


def _done_line_hint(name: str) -> "str | None":
    """Korrekte end_state-Zeile, wenn „✅ Erledigt" vor Phase 8 steht (#948).

    None, wenn nichts zu beanstanden ist oder irgendetwas unklar bleibt.
    """
    data = _workflow_data(name)
    if data is None:
        return None
    try:
        if data.get("current_phase") == "phase8_complete":
            return None
        line = end_state(data, **end_state_kwargs(data))["line"]
    except Exception:
        return None
    return line if isinstance(line, str) and line else None


def _already_blocked(payload: dict, message: str) -> bool:
    """Schleifenschutz: True = diese Runde nicht (erneut) blocken.

    Exit 2 setzt den Turn fort — ohne Schutz entstuende eine Endlosschleife.
    Der eigene Zaehler traegt die Garantie allein; `stop_hook_active` ist ein
    undokumentierter, rein defensiver Zusatz. Merkt sich sonst die Runde.
    """
    if payload.get("stop_hook_active") is True:
        return True
    state = _read_state()
    turn_id = _turn_id(payload, message)
    if state.get("last_turn_id") == turn_id:
        return True
    if _prompt_id(payload) is None and _blocked_within_window(state):
        return True
    _remember(turn_id)
    return False


def _active_name() -> "str | None":
    try:
        name, source = resolve_active_workflow()
    except Exception:
        return None
    if not name or source == "none":
        return None
    return name


def _check_du_line(payload: dict, message: str, actuals: list) -> None:
    """Blockt bei falscher ❗Du-Zeile; sonst Rueckkehr (✅-Pruefung folgt, #948)."""
    name = _active_name()
    if not name:
        return
    expected, phase = _expected_command(name)
    if not expected or expected in actuals:
        return
    if _already_blocked(payload, message):
        sys.exit(0)
    # Genannt wird der ERSTE Treffer — die Meldung bleibt damit wortgleich zum
    # bisherigen Verhalten.
    block(
        f"FUSSZEILE FALSCH: Fußzeile nennt `{actuals[0]}`, korrekt ist `{expected}`.\n"
        f"{_reason_line(name, phase, expected)}"
        "Gib die Fußzeile erneut mit dem korrekten Befehl aus."
    )


def _check_done_line(payload: dict, message: str) -> None:
    """„✅ Erledigt" vor `phase8_complete` beanstanden (#948)."""
    name = _active_name()
    if not name:
        sys.exit(0)
    line = _done_line_hint(name)
    if not line or _already_blocked(payload, message):
        sys.exit(0)
    block(
        "FUSSZEILE FALSCH: „✅ Erledigt“ gilt erst in `phase8_complete`; "
        f"Workflow `{name}` ist noch nicht fertig.\n"
        f"Korrekte Zeile (aus `workflow.py endstate`): {line}\n"
        "Gib die Fußzeile erneut mit dieser Zeile aus."
    )


def main() -> None:
    # "aus" wie bisher im Start-cwd
    disabled = framework_disabled()
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = None
    adopt_payload_cwd(payload)
    if disabled or not isinstance(payload, dict):
        sys.exit(0)

    message = payload.get("last_assistant_message")
    if not isinstance(message, str) or not message:
        sys.exit(0)

    actuals = _footer_commands(message)
    if actuals:
        _check_du_line(payload, message, actuals)
    if DONE_LINE_RE.search(message):
        _check_done_line(payload, message)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        # Fail-open: ein Absturz hier wuerde jedes Turn-Ende stoeren.
        sys.exit(0)
