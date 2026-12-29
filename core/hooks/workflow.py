#!/usr/bin/env python3
"""
Workflow v3 — Isolated State Manager

Each workflow gets its own JSON file in .claude/workflows/.
Active workflow tracked ONLY via OPENSPEC_ACTIVE_WORKFLOW env var.
The .active symlink fallback is intentionally disabled — using it causes
cross-session drift. Always set: export OPENSPEC_ACTIVE_WORKFLOW=<name>
Atomic writes via tempfile + rename (no file locks).

Usage (Rueckbau #1712, Epic #1709: nur noch Herdr-Steuerung und Ausliefern):
    python3 workflow.py melden <ziel> "<text>"
    python3 workflow.py close-self
    python3 workflow.py handoff [--start] [--mark cloud|herdr] [--same] [--close-prev <terminal>]
    python3 workflow.py claim <N> [--uebernehmen] | claim status [<N>] | claim freigeben [<N>]
    python3 workflow.py context
    python3 workflow.py ship-status | ship-sweep | deploy-config | base-ref
"""

from hook_utils import setup_path, find_project_root
from hook_utils import UnsafeStateError, atomic_write_json, read_state_json
from hook_utils import issue_number_from_name, workflow_issue_number
from hook_utils import resolve_worktree_first, inside_own_roots, is_foreign_worktree_path
from hook_utils import (auftrag_settings, auftrag_path, read_auftrag, write_auftrag,
                        auftrag_open_issues, auftrag_autark_open, auftrag_mark_done,
                        auftrag_note_text, auftrag_owner_key)
setup_path()

import contextlib as _contextlib
import hashlib as _hashlib
import json
import os
import re as _re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

_NAME_RE = _re.compile(r'^[a-zA-Z0-9_-]{1,64}$')


def _worktree_root_if_any() -> "Path | None":
    """If CWD is inside a git worktree, return the worktree root (dir with .git FILE).

    Used to keep workflow state worktree-local and prevent cross-session contamination.
    Returns None if in the main repo (where .git is a directory, not a file).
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


def _worktree_first_root(rel: str) -> Path:
    """Root für versionierte Repo-Inhalte (Spec/Briefing): Worktree vor Hauptrepo.

    Anders als find_project_root() (Quelle für geteilten Workflow-State) muss
    hier der tatsächliche Arbeitsbaum gewinnen, wenn die Datei dort existiert
    (Vorbild: edit_gate.py:254). Existiert `rel` in keinem Worktree, bleibt
    find_project_root() der Fallback (Hauptrepo-Sessions, Regressionsfreiheit).
    Logik in hook_utils.resolve_worktree_first (#516).
    """
    return resolve_worktree_first(rel, wt=_worktree_root_if_any(), main=find_project_root())


def _inside_own_roots(path: Path) -> bool:
    """Grenzregel #516 mit den Wurzeln dieses Moduls (Patch-Punkte bleiben wirksam)."""
    return inside_own_roots(path, wt=_worktree_root_if_any(), main=find_project_root())


def _worktree_first_path(rel: str) -> Path:
    return _worktree_first_root(rel) / rel


PHASES = [
    "phase0_idle",
    "phase1_context",
    "phase2_analyse",
    "phase3_spec",
    "phase4_approved",
    "phase5_tdd_red",
    "phase6_implement",
    "phase6b_adversary",
    "phase7_validate",
    "phase8_complete",
]


# Phasennummer fuer die PO-Anzeige ("Phase 7 von 8"). Bewusst eine eigene
# Tabelle statt PHASES.index(): die Liste enthaelt phase0_idle UND
# phase6b_adversary — index() wuerde phase7_validate als "Phase 8 von 8"
# ausweisen, also ausgerechnet den Zustand, der 3.25.0 ausgeloest hat, als
# fertig darstellen.
PHASE_NUMBERS = {
    "phase0_idle": 0,
    "phase1_context": 1,
    "phase2_analyse": 2,
    "phase3_spec": 3,
    "phase4_approved": 4,
    "phase5_tdd_red": 5,
    "phase6_implement": 6,
    "phase6b_adversary": 6,
    "phase7_validate": 7,
    "phase8_complete": 8,
}

TOTAL_PHASES = 8

# Der Befehl, der die jeweilige Phase weitertreibt. Quelle ist nicht das
# Diagramm, sondern wer die Folgephase schreibt
# (`grep "workflow.py phase phase" core/commands/*.md`): 40-tdd-red setzt am
# Ende phase6_implement, 50-implement am Ende phase7_validate, 60-validate am
# Ende phase8_complete. Wer in Phase X steht, hat also den Befehl offen, der
# X verlaesst.
NEXT_STEP = {
    "phase0_idle": "/00-intake",
    "phase1_context": "/10-context",
    "phase2_analyse": "/20-analyse",
    "phase3_spec": "/30-write-spec",
    "phase4_approved": "/40-tdd-red",
    "phase5_tdd_red": "/40-tdd-red",
    "phase6_implement": "/50-implement",
    "phase6b_adversary": "/50-implement",
    "phase7_validate": "/60-validate",
    "phase8_complete": None,
}

# Erlaubte Schritte fuer `step_override` (#514): nur Workflow-Befehle.
_OVERRIDE_STEPS = frozenset(s for s in NEXT_STEP.values() if s) | {"/99-reset"}

STATUS_NOTE_PREFIX = "[agent-os-openspec]"

# Phasen, in denen `no-build` erlaubt ist und next_step() den Marker auswertet (#424).
_NO_BUILD_PHASES = (
    "phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved", "phase5_tdd_red",
    "phase6_implement", "phase6b_adversary", "phase7_validate",
)  # #926: Ausgang in allen Phasen vor phase8_complete


# Freitext-Schritt (kein "/"), den Claude selbst ausfuehrt (#470). Beginnt mit
# "Auto-": daran erkennt herdr_bridge den Schritt (next=auto).
AUTO_APPROVAL_STEP = "Auto-Freigabe der Spec (workflow.py auto-approve)"
# Gruene Ampel, `auto-approve` lieferte human (#1348): Claude behebt den Grund, nicht der PO.
AUTO_FIX_STEP = ("Auto-Freigabe offen: Grund aus `workflow.py auto-approve` beheben, "
                 "dann wiederholen")
# Freitext-Schritt, wenn die Spec auf das Freigabe-Wort des PO wartet.
APPROVAL_STEP = "Freigabe der Spec (Stichwort: approved)"
# Freitext-Schritt ab dem dritten BROKEN des Pruef-Agenten (#794, #1081): der Leitstand
# entscheidet, ohne Leitstand der PO.
ESCALATION_STEP = ("Leitstand/PO-Entscheidung nach drittem BROKEN: weiter (override nur "
                   "durch den PO), kleiner schneiden oder abbrechen")
# Freitext-Schritt (#1081): genau zwei BROKEN, das letzte BROKEN -> Claude prueft nur die
# behobenen Befunde selbst nach ("Auto-": next=auto), ohne override.
FIX_RECHECK_STEP = ("Auto-Nachprüfung der behobenen Befunde (Zeile „Verdict“ in "
                    "50-implement); betrifft ein Befund Produktumfang "
                    "oder sichtbares Verhalten, stattdessen den PO fragen")
# Freitext-Schritt (#1006, #1081): nach VERIFIED weicht der Stand ab (neuer Hauptstand oder
# eigene Aenderung) -> Claude fuehrt die Nachpruefung selbst aus ("Auto-": next=auto).
RECHECK_STEP = ("Auto-Nachprüfung nach neuem Stand (Abschnitt „Nachprüfung nach "
                "neuem Hauptstand“ in 50-implement)")
_RECHECK_PHASES = ("phase6_implement", "phase6b_adversary", "phase7_validate")


def _auto_approval_pending(data: dict) -> bool:
    """Registrierte gruene Ampel, in jedem Modus (#470, #1497). Wirft nie, im Zweifel False.

    Prueft zusaetzlich die Datei-Aktualitaet (F005): Hash der Briefing-Datei auf
    Platte gleich dem registrierten `briefing_sha256`, Ampel der Datei gruen und
    Pfad im Projekt. Sonst bleibt der normale `approved`-Schritt mit ❗ stehen —
    sonst stuende "Auto-Freigabe" da, waehrend `auto-approve` human liefert.
    """
    try:
        entry = data.get("po_briefing")
        if not (isinstance(entry, dict) and entry.get("ampel") == "green"):
            return False
        return _read_current_briefing(entry) is not None
    except Exception:
        return False


def _auto_human_file(name: str) -> Path:
    """Vermerk „auto-approve lieferte human“ (#1176), neben der State-Datei; die
    State-Datei selbst bleibt bei human byte-identisch (#470)."""
    return _workflows_dir() / f"{name}.auto-human"


def _auto_human_marked(data: dict, entry: dict) -> bool:
    """True, wenn zum registrierten Briefing-Hash ein human-Vermerk vorliegt. Wirft nie."""
    try:
        name = data.get("name")
        if not (isinstance(name, str) and name):
            return False
        text = _auto_human_file(name).read_text(encoding="utf-8").strip()
        return bool(text) and text == entry.get("briefing_sha256")
    except Exception:
        return False


def _briefing_path_inside_project(rel: str) -> "Path | None":
    """Aufgeloester Briefing-Pfad, wenn er (nach Symlink-Aufloesung) im Projekt
    liegt, sonst None (#470 F003). Wirft nie."""
    try:
        root = _worktree_first_root(rel)
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()) or not _inside_own_roots(path):
            return None
        return path
    except Exception:
        return None


# Obergrenze fuer ein Briefing, das gelesen wird (#470 F010). Ein echtes Briefing
# hat ≤ 150 Woerter; alles darueber ist kein Briefing und wird nicht eingelesen.
_BRIEFING_MAX_BYTES = 256 * 1024


def _read_briefing_file(path: Path) -> "str | None":
    """Briefing-Text nur aus einer regulaeren Datei ≤ 256 KiB, sonst None (F010).

    Oeffnet mit O_NONBLOCK (ein FIFO blockiert so nicht beim open) und prueft
    Typ und Groesse per fstat auf DEMSELBEN Deskriptor — kein Tausch zwischen
    Pruefung und Lesen. FIFO, Device, Ordner, zu gross, kein UTF-8 → None.
    Wirft nie.
    """
    try:
        import stat as _stat
        fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    except Exception:
        return None
    try:
        st = os.fstat(fd)
        if not _stat.S_ISREG(st.st_mode) or st.st_size > _BRIEFING_MAX_BYTES:
            return None
        chunks, total = [], 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > _BRIEFING_MAX_BYTES:
                return None
            chunks.append(chunk)
        text = b"".join(chunks).decode("utf-8")
        # Wie Path.read_text() (universal newlines): Hash muss zu set-briefing passen.
        return text.replace("\r\n", "\n").replace("\r", "\n")
    except Exception:
        return None
    finally:
        try:
            os.close(fd)
        except Exception:
            pass


def _read_current_briefing(entry: dict) -> "str | None":
    """Text des registrierten Briefings, wenn es im Projekt liegt, unveraendert ist
    (Hash wie bei `set-briefing`) und eine gruene Ampel traegt; sonst None.
    Ohne Seiteneffekt, wirft nie (#470 F005)."""
    try:
        if not (isinstance(entry, dict) and entry.get("file")
                and entry.get("briefing_sha256")):
            return None
        path = _briefing_path_inside_project(entry["file"])
        if path is None:
            return None
        briefing = _read_briefing_file(path)
        if briefing is None:
            return None
        if _hashlib.sha256(briefing.encode("utf-8")).hexdigest() != entry["briefing_sha256"]:
            return None
        if parse_ampel(briefing) != "green":
            return None
        return briefing
    except Exception:
        return None


def next_step(data: dict) -> "str | None":
    """Naechster Pflicht-Schritt (#1615: ohne Rollenablauf, `ablauf` wird ignoriert)."""
    return _next_step_base(data)


def _next_step_base(data: dict) -> "str | None":
    """Naechster Pflicht-Schritt fuer den Zustand, oder None (Phase 8 / unklar).

    Zwei Phasen sind nicht allein aus `current_phase` bestimmt:
    - phase3_spec deckt Spec schreiben UND auf Freigabe warten ab; liegt eine
      Spec-Datei vor, ist der offene Schritt das Freigabewort, kein Befehl.
    - phase5_tdd_red bleibt stehen, bis /40-tdd-red am Ende phase6_implement
      setzt; sind die RED-Tests laut State fertig, ist /50-implement faellig.

    Fast Track (#688): in phase4_approved folgt bei `workflow_type ==
    "feature-fast"` direkt /50-implement (kein RED-Schritt); `NEXT_STEP`
    bleibt fuer den vollen Prozess unveraendert.
    """
    if not isinstance(data, dict):
        return None
    phase = data.get("current_phase")
    if not isinstance(phase, str) or phase not in NEXT_STEP:
        return None
    if phase in _RECHECK_PHASES and not data.get("no_build_reason") and _recheck_open(data):
        return RECHECK_STEP  # #1006: vor step_override, /99-reset behaelt Vorrang
    override = _valid_step_override(data, phase)
    if override:
        return override  # #514: von `reconcile --apply` gesetzt, gilt bis zum Wechsel
    if phase in _NO_BUILD_PHASES and data.get("no_build_reason"):
        return "/99-reset"  # PO-Entscheidung "nichts bauen" (#424)
    if phase == "phase3_spec" and data.get("spec_file") and not data.get("spec_rework"):
        # spec_rework: nach einem Ruecksprung ist die Spec neu zu schreiben (#647)
        if _auto_approval_pending(data):
            if _auto_human_marked(data, data.get("po_briefing") or {}):
                return AUTO_FIX_STEP  # #1348: gruen, den human-Grund behebt Claude
            return AUTO_APPROVAL_STEP  # Ampel gruen im Auto-Modus (#470)
        return APPROVAL_STEP
    if phase == "phase5_tdd_red" and (
        data.get("red_test_done") or data.get("ui_test_red_done")
    ):
        return "/50-implement"
    if phase == "phase4_approved" and data.get("workflow_type") == "feature-fast":
        return "/50-implement"  # Fast Track ohne RED-Schritt (#688)
    if (phase in ("phase6_implement", "phase6b_adversary") or (
            phase == "phase7_validate"
            and any(v.startswith("VERIFIED") for v in _verdicts(data)))) \
            and _second_broken(data) and data.get("ship_status") != "done":
        # #1038: nach fertiger Auslieferung gibt es nichts mehr zu entscheiden
        if _broken_count(data) == 2:
            return FIX_RECHECK_STEP  # #1081: enge Nachpruefung statt PO-Entscheidung
        return ESCALATION_STEP  # #794: ab drittem BROKEN entscheidet Leitstand/PO
    if phase == "phase6_implement" and data.get("workflow_type") == "direct":
        return DIRECT_STEP  # Direkt-Weg (#781): ein Zug bis Phase 8, keine Uebergabe
    return NEXT_STEP[phase]


def _verdicts(data: dict) -> list:
    """Verdicts aus `adversary_results` (nur dict mit str-`verdict`), gross, ohne Rand."""
    results = data.get("adversary_results")
    if not isinstance(results, list):
        return []
    out = [e["verdict"].strip().upper() for e in results
           if isinstance(e, dict) and isinstance(e.get("verdict"), str)]
    # ABORTED/ENV (Timeout, Umgebungsfehler) zaehlen nicht (#1569)
    return [v for v in out if not v.startswith(("ABORTED", "ENV"))]


def _recheck_open(data: dict) -> bool:
    """Nachpruefung (#1006) entfaellt mit dem Adversary-Gate (#1712): immer False."""
    return False


def _broken_count(data: dict) -> int:
    return sum(1 for v in _verdicts(data) if v.startswith("BROKEN"))


def _second_broken(data: dict) -> bool:
    """>= 2 BROKEN in `adversary_results` und das letzte Ergebnis BROKEN (#794).

    Zaehlt wie agent_spawn_gate nur dict-Eintraege mit str-`verdict`; kaputte
    oder fehlende Daten -> False.
    """
    verdicts = _verdicts(data)
    broken = [v for v in verdicts if v.startswith("BROKEN")]
    return len(broken) >= 2 and verdicts[-1].startswith("BROKEN")


# Direkt-Weg (#781): Freitext-Schritt in phase6_implement, Zeilengrenze fuer Phase 8.
DIRECT_STEP = ("Änderung und Tests (qa_gate.py --run), dann "
               "workflow.py phase phase8_complete")


def _valid_step_override(data: dict, phase: str) -> "str | None":
    """`step_override` (#514), nur bei passender Phase und erlaubtem Befehl, sonst None."""
    override = data.get("step_override")
    if not isinstance(override, dict) or override.get("phase") != phase:
        return None
    step = override.get("step")
    return step if isinstance(step, str) and step in _OVERRIDE_STEPS else None


def issue_number(workflow_name: str) -> "str | None":
    """Issue-Nummer aus dem Namen (#513) — Huelle um hook_utils.issue_number_from_name.

    Liegt der State vor, gilt workflow_issue_number(data) (Feld `issue_number`).
    """
    return issue_number_from_name(workflow_name)


def expected_footer_command(data: dict) -> "str | None":
    """Erwarteter Fusszeilen-Befehl — dieselbe Quelle wie status_note() (#234).

    Duenne Huelle um next_step() + workflow_issue_number(), damit footer_gate.py die
    Fusszeile gegen genau den Wert prueft, den status_note() ansagt. Keine
    eigene Logik: None und Freitext-Schritte werden unveraendert
    durchgereicht.
    """
    step = next_step(data)
    if not step or not step.startswith("/"):
        return step  # None oder Freitext-Schritt (z.B. "Freigabe der Spec ...")
    issue = workflow_issue_number(data)
    return f"{step} #{issue}" if issue else step


# Auslieferung (#612): Commit, Push, PR, CI, Merge als eigener Schritt nach
# "8 Code fertig". `phase8_complete` setzt `ship_status: open`; `ship-status`
# (auch aus scripts/ship.py) fuehrt ihn weiter. Erst `done`/`skipped` macht ✅.
SHIP_STATUS_VALUES = ("running", "done", "failed", "skipped")
SHIP_PENDING_VALUES = ("open", "running", "failed")


def _plan_deploy_mode(deploy) -> str:
    """Deploy-Modus fuer Plan und Endzustand normalisieren (#510, #550).

    True/"configured" -> "configured"; alles andere (False, None, "off",
    "unconfigured") -> "off": ein Projekt ohne `deploy:`-Block gilt als ohne
    Deploy. Plan und `endstate` gehen beide hierueber, damit sie nie auseinanderlaufen.
    """
    if deploy is True or deploy == "configured":
        return "configured"
    return "off"


# Warum-Text der ❗-Zeile je Schritt (#550). Schluessel = Wert aus next_step();
# "/70-deploy" fuer den offenen Deploy, "" als Rueckfall fuer Unbekanntes.
NEXT_WHY = {
    "/00-intake": "die Aufgabe muss zuerst eingeordnet werden",
    "/10-context": "als Nächstes wird der Kontext gesammelt",
    "/20-analyse": "als Nächstes werden die Anforderungen analysiert",
    "/30-write-spec": "als Nächstes wird die Spec geschrieben",
    APPROVAL_STEP: "die Spec wartet auf deine Freigabe",
    ESCALATION_STEP: "die Prüfung ist dreimal gescheitert, du entscheidest, wie es weitergeht",
    "/40-tdd-red": "als Nächstes entstehen die fehlschlagenden Tests",
    "/50-implement": "als Nächstes wird umgesetzt",
    "/60-validate": "als Nächstes wird die Umsetzung geprüft",
    "/99-reset": "es wird nichts gebaut, der Workflow wird geschlossen",
    "/70-deploy": "der Code ist fertig, das Deploy steht noch aus",
    "": "der nächste Schritt liegt bei dir",
}

END_DONE = "✅ Erledigt: {}."
# Mit Vorschlag (#589): dieselbe ✅-Zeile, Schluss nennt die naechste Aufgabe
END_DONE_SUGGEST = "✅ Erledigt: {}. Als Nächstes startet die Sitzung #{} selbst ({})."  # #1202
END_WAITING = "⏳ Läuft noch: {}. Du musst nichts tun, ich melde mich."
LEITSTAND_WAITING = "Leitstand gibt die Spec frei"  # #1368
END_YOU = "❗ Du: {} — {}"
SHIPPED_OPEN_WHY = "ausgeliefert, der Workflow ist aber noch nicht abgeschlossen"  # #1015
RECHECK_WAITING = "Claude führt die Nachprüfung selbst aus"

# Fusszeilen-Regel fuer status_note (#550); gleicher Inhalt wie
# scripts/sync_skills.py::marker_block — beide nennen nur die drei Formen.
END_STATE_RULE = (  # #740 gestrafft
    "Fußzeile GENAU EINMAL: „✅ Erledigt: <was>. …“, „⏳ Läuft noch: <worauf>. …“ "
    "(vorher `workflow.py waiting \"…\"`, danach `--clear`; bei geplantem Warten auf einen "
    "Termin `waiting \"…\" --bis <ISO-Zeit>`) oder "
    "„❗ Du: <Schritt> — <warum>“ (PO am Zug); FOOTER aus `workflow.py endstate`."
)


def _one_line(value) -> str:
    """Freitext auf eine Zeile ohne Schlusspunkt bringen (fuer die Endzeilen)."""
    return " ".join(str(value).split()).rstrip(".")


def _end(kind: str, line: str, cmd: "str | None" = None) -> dict:
    return {"kind": kind, "line": line, "cmd": cmd}


# #1072: Notiz einer gescheiterten Auslieferung/eines Deploys -> Grund in Alltagssprache.
# Feste Textsuche, erster Treffer gewinnt; `AC-<Ziffer>` steht zuletzt (Regex).
FAIL_REASONS = (
    ("CI rot", "eine automatische Prüfung ist fehlgeschlagen"),
    ("Push fehlgeschlagen", "das Hochladen ist fehlgeschlagen"),
    ("PR konnte nicht angelegt", "die Änderung ließ sich nicht zur Prüfung einreichen"),
    ("Merge-Konflikt", "die Änderung passt nicht mehr zum aktuellen Hauptstand"),
    ("Schließ-Vermerk fehlt", "der Verweis auf die Aufgabe fehlt"),
    ("Merge nicht möglich", "das Zusammenführen wurde abgelehnt"),
)
FAIL_REASON_AC = "eine Anforderung ist live nicht erfüllt"


def fail_reason(note) -> str:
    """Grund in Alltagssprache zu `ship_note`/`deploy_note` (#1072), sonst "". Pure."""
    if not isinstance(note, str):
        return ""
    for needle, reason in FAIL_REASONS:
        if needle in note:
            return reason
    return FAIL_REASON_AC if _re.search(r"AC-\d", note) else ""


def _end_fix(what: str, head: str, note, cmd: str) -> dict:
    """⏳-Zeile „Claude behebt <what> von <head>: <Grund>“ (#1072, Auto-Modus)."""
    reason = fail_reason(note)
    text = f"Claude behebt {what} von {head}" + (f": {reason}" if reason else "")
    return _end("waiting", END_WAITING.format(text), cmd)


def _note_is_newer(data: dict, key: str) -> bool:
    """#1072: Vermerk (`waiting_at`) nicht aelter als der Fehlschlag (`key`).

    Ohne oder mit unlesbarem `waiting_at` False; fehlt der Fehlschlag-Zeitpunkt
    (oder ist er unlesbar), zaehlt jeder lesbare Vermerk."""
    try:
        noted = _parse_time(data.get("waiting_at")) if data.get("waiting_at") else None
    except (TypeError, ValueError):
        noted = None
    if noted is None:
        return False
    try:
        failed = _parse_time(data[key]) if data.get(key) else None
    except (TypeError, ValueError):
        failed = None
    return failed is None or noted >= failed


def _suggest_parts(suggest, own) -> "tuple[int, str] | None":
    """(Nummer, Grund) eines gueltigen Vorschlags (#589), sonst None. Pure."""
    if not isinstance(suggest, dict):
        return None
    number = _queue_number(suggest.get("n"))
    reason = suggest.get("reason")
    if number is None or number == _queue_number(own) or not isinstance(reason, str):
        return None
    reason = " ".join(reason.split())
    return (number, reason) if reason else None


def _ship_pending(data: dict) -> bool:
    """Auslieferung (#612) noch nicht abgeschlossen: open/running/failed."""
    return data.get("ship_status") in SHIP_PENDING_VALUES


def _end_state_ship(data: dict, head: str, issue, auto_mode: bool) -> dict:
    """Endzustand, solange die Auslieferung (#612) offen, laufend oder gescheitert ist.

    `open` ist der Stand direkt nach `phase8_complete`: im Auto-Modus liefert Claude
    im selben Turn aus (⏳), sonst wartet der Commit auf das Wort des PO (❗).
    `running` ist immer ⏳ (Push, PR, CI, Merge laufen), `failed` immer ❗ mit dem
    Grund aus `ship_note` — nie ein Git-Auftrag an den PO.
    """
    status = data.get("ship_status")
    raw = data.get("ship_note")
    note = _one_line(raw) if isinstance(raw, str) else ""
    what = f"die Auslieferung von {head}"
    if status == "running":
        return _end("waiting", END_WAITING.format(f"{what} ({note})" if note else what))
    if status == "failed":
        cmd = f"/60-validate #{issue}" if issue else "/60-validate"
        if auto_mode:  # #1072: Claude behebt selbst, kein Befehl an den PO
            return _end_fix("die Auslieferung", head, raw, cmd)
        why = f"Auslieferung fehlgeschlagen ({note}), bitte neu anstoßen" if note else \
            "Auslieferung fehlgeschlagen, bitte neu anstoßen"
        return _end("you", END_YOU.format(cmd, why), cmd)
    if auto_mode:
        return _end("waiting", END_WAITING.format(f"{what} (Commit, PR, CI, Merge)"))
    return _end("you", END_YOU.format(
        "Sichern freigeben",
        f"der Code von {head} ist fertig, Commit und Auslieferung stehen noch aus"))


def _finished(head: str, issue, partial, suffix: str = "") -> str:
    """„#N ist fertig<suffix>“ bzw. mit `partial` (#600) der Teilschritt-Text."""
    title = partial.get("title") if isinstance(partial, dict) else None
    if issue and isinstance(title, str) and title.strip():
        return f"Teilschritt {_one_line(title)} von {head} ist fertig{suffix}, {head} bleibt offen"
    return f"{head} ist fertig{suffix}"


def _end_state_final(data: dict, deploy, autonomous: bool, suggest=None,
                     auto_mode: bool = False, partial=None) -> dict:
    """Endzustand fuer Phase 8 bzw. archiviert (#550, Tabelle der Spec).

    `suggest` (#589) aendert nur die ✅-Zeilen: Schluss nennt die naechste Aufgabe.
    Eine nicht abgeschlossene Auslieferung (#612, `ship_status`) kommt vor dem
    Deploy: erst gemergt, dann deployt, dann ✅. `partial` (#600) macht aus
    „#N ist fertig“ den Teilschritt eines offen bleibenden Issues.
    """
    issue = workflow_issue_number(data)
    head = f"#{issue}" if issue else (str(data.get("name") or "") or "der Workflow")
    parts = _suggest_parts(suggest, issue)

    def done(what: str) -> dict:
        if parts:
            return _end("done", END_DONE_SUGGEST.format(what, *parts))
        return _end("done", END_DONE.format(what))

    if data.get("status") == "abandoned":
        return done(f"{head} ist abgebrochen")
    if data.get("no_build_reason"):
        return done(f"{head} ist ohne Code-Änderung beendet")
    if _ship_pending(data):
        return _end_state_ship(data, head, issue, auto_mode)
    shipped = data.get("ship_status") == "done"
    if _plan_deploy_mode(deploy) != "configured":
        return done(_finished(head, issue, partial, " und ausgeliefert" if shipped else ""))
    status = data.get("deploy_status")
    cmd = f"/70-deploy #{issue}" if issue else "/70-deploy"
    if status == "done":
        return done(_finished(head, issue, partial, " und deployt"))
    if status == "running":
        return _end("waiting", END_WAITING.format(f"das Deploy von {head}"))
    if status == "failed":
        raw = data.get("deploy_note")  # #555: nur ein String zaehlt, kein Repr
        if auto_mode and autonomous:  # #1072; ohne `autonomous` bleibt es beim PO (#707)
            return _end_fix("das Deploy", head, raw, cmd)
        note = _one_line(raw) if isinstance(raw, str) else ""
        why = f"Deploy fehlgeschlagen ({note}), bitte neu anstoßen" if note else \
            "Deploy fehlgeschlagen, bitte neu anstoßen"
        return _end("you", END_YOU.format(cmd, why), cmd)
    if autonomous:
        return _end("waiting", END_WAITING.format(f"Claude deployt {head}"))
    return _end("you", END_YOU.format(cmd, NEXT_WHY["/70-deploy"]), cmd)


def _auto_approved(data: dict) -> bool:
    """True, wenn die juengste Spec-Freigabe in `approvals` automatisch war (#688).

    Rein lesend, ohne Config-Zugriff, wirft nie: fehlt `approvals`, ist es keine
    Liste oder hat es keinen dict-Eintrag mit `gate == "spec"`, ist das Ergebnis False.

    Manuelle Freigaben schreiben keinen `approvals`-Eintrag. Deshalb entscheidet
    zuerst der juengste dict-Eintrag in `phase_transitions` mit
    `to == "phase4_approved"`: ist sein `trigger` nicht "auto" (z.B. "approval"
    vom Listener nach einem Ruecksprung), ist das Ergebnis False. Fehlt ein
    solcher Eintrag, bleibt die `approvals`-Logik massgeblich.
    """
    if not isinstance(data, dict):
        return False
    transitions = data.get("phase_transitions")
    if isinstance(transitions, list):
        for entry in reversed(transitions):
            if isinstance(entry, dict) and entry.get("to") == "phase4_approved":
                if entry.get("trigger") != "auto":
                    return False
                break
    approvals = data.get("approvals")
    if not isinstance(approvals, list):
        return False
    for entry in reversed(approvals):
        if isinstance(entry, dict) and entry.get("gate") == "spec":
            return entry.get("by") == "auto"
    return False


def _end_state_open(data: dict, self_driven: bool = False,
                    auto_mode: bool = False) -> dict:
    """Endzustand fuer Phasen vor 8: Schritt aus next_step(), Warum aus NEXT_WHY.

    `self_driven` (#555): Auto-Modus mit offenem autarkem Auftrag — einen
    Slash-Schritt fuehrt Claude selbst aus, also ⏳ statt einer erfundenen
    PO-Aufgabe. Freigabe-Woerter und Freitext-Schritte bleiben ❗.

    Nach einer Auto-Freigabe (#688, juengster Spec-Eintrag in `approvals` mit
    `by == "auto"`) gilt in phase4_approved dasselbe: Claude fuehrt den
    naechsten Slash-Schritt selbst aus, also ⏳ statt ❗.

    `auto_mode` (#773): Autonomie `auto` — jeden Slash-Schritt ausser
    `/00-intake` fuehrt Claude selbst aus, also ⏳ statt ❗.

    Ausgeliefert (#1015, `ship_status: done`) vor Phase 8: kein ⏳, sondern ❗
    mit dem naechsten Befehl (`_end_state_shipped`); im Auto-Modus (#1072) ⏳.
    """
    state = _end_state_steps(data, self_driven, auto_mode)
    if state["kind"] == "waiting" and data.get("ship_status") == "done":
        return _end_state_shipped(data, auto_mode)
    return state


def _end_state_shipped(data: dict, auto_mode: bool = False) -> dict:
    """❗-Zeile fuer „ausgeliefert, nicht abgeschlossen“ (#1015): naechster Schritt
    mit Issue-Nummer, ohne Befehl `/00-intake #N`. Im Auto-Modus (#1072) ⏳
    „Claude schließt #N ab …“, der Befehl bleibt als `cmd` fuer den Dirigenten."""
    issue = workflow_issue_number(data)
    cmd = expected_footer_command(data)
    if not (cmd and cmd.startswith("/")):
        cmd = f"/00-intake #{issue}" if issue else "/00-intake"
    if auto_mode:
        head = f"#{issue}" if issue else (str(data.get("name") or "") or "der Workflow")
        return _end("waiting", END_WAITING.format(
            f"Claude schließt {head} ab (ausgeliefert, aber noch nicht abgeschlossen)"), cmd)
    return _end("you", END_YOU.format(cmd, SHIPPED_OPEN_WHY), cmd)


def _intake_question(data: dict, why: str) -> dict:
    """❗-Frage statt `/00-intake` im Auto-Modus (#1072), ohne Befehl."""
    issue = workflow_issue_number(data)
    question = f"Soll ich #{issue} jetzt angehen?" if issue else "Welche Aufgabe soll ich angehen?"
    return _end("you", END_YOU.format(question, why))


def _briefing_registered(data: dict) -> bool:
    """Ist ein PO-Briefing registriert (#1487)? Ohne Briefing schreibt es im Auto-Modus
    Claude (#470), der PO ist noch nicht dran."""
    entry = data.get("po_briefing")
    return isinstance(entry, dict) and bool(entry.get("file"))


def _end_state_steps(data: dict, self_driven: bool, auto_mode: bool) -> dict:
    """Endzustand vor Phase 8 nach Schritt und Autonomie (ohne #1015-Regel)."""
    step = next_step(data)
    if step == AUTO_APPROVAL_STEP:
        return _end("waiting", END_WAITING.format("Auto-Freigabe der Spec läuft"))
    if step == AUTO_FIX_STEP:  # #1348
        return _end("waiting", END_WAITING.format("Claude behebt den Grund der Auto-Freigabe"))
    if step in (RECHECK_STEP, FIX_RECHECK_STEP):  # #1006/#1081: Claude selbst, auch manuell
        return _end("waiting", END_WAITING.format(RECHECK_WAITING))
    if step == APPROVAL_STEP and data.get("spec_leitstand"):  # #1368
        return _end("waiting", END_WAITING.format(LEITSTAND_WAITING))
    if step == DIRECT_STEP:  # #781 F002: Claude arbeitet in einem Zug bis Phase 8
        return _end("waiting", END_WAITING.format("Claude setzt die Direkt-Änderung um"))
    if step == APPROVAL_STEP and auto_mode and not _briefing_registered(data):  # #1487
        return _end("waiting", END_WAITING.format("Claude schreibt das PO-Briefing"))
    why = NEXT_WHY.get(step or "", NEXT_WHY[""])
    if step and step.startswith("/"):
        cmd = expected_footer_command(data)
        if self_driven or (auto_mode and step != "/00-intake") or (
            data.get("current_phase") == "phase4_approved" and _auto_approved(data)
        ):
            return _end("waiting", END_WAITING.format(f"Claude führt {cmd} selbst aus"), cmd)
        if auto_mode and step == "/00-intake":  # #1072: Frage statt Befehl
            return _intake_question(data, why)
        return _end("you", END_YOU.format(cmd, why), cmd)
    if auto_mode and not step:  # #1072: Rueckfall ohne bekannten Schritt
        return _intake_question(data, why)
    return _end("you", END_YOU.format(step or "/00-intake", why))


def _queue_number(value) -> "int | None":
    """Positive Issue-Nummer aus `queue_next` (int oder Ziffern-String), sonst None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str) and _re.fullmatch(r"[0-9]+", value) and int(value) > 0:
        return int(value)
    return None


def _end_state_queue(number: int, autark: bool, auto_mode: bool = False) -> dict:
    """Workflow fertig, Auftrag hat ein naechstes Issue (#551): ⏳ autark, sonst ❗
    (im Auto-Modus als Frage ohne Befehl, #1072)."""
    if autark:
        return _end("waiting", END_WAITING.format(f"Claude startet #{number} aus deinem Auftrag"))
    if auto_mode:
        return _end("you", END_YOU.format(f"Soll ich mit #{number} weitermachen?",
                                          "nächstes Issue aus deinem Auftrag"))
    cmd = f"/00-intake #{number}"
    return _end("you", END_YOU.format(cmd, "nächstes Issue aus deinem Auftrag"), cmd)


def waiting_note(data) -> str:
    """Gueltiger Wartevermerk (`waiting_on`, einzeilig) oder "" (#1011).

    Einzige Stelle der Regel „Vermerk veraltet“: `ship_status` done/skipped und
    kein `waiting_at` -> Altbestand aus der Zeit vor #1011, gilt nicht mehr.
    Der State wird dafuer nicht umgeschrieben."""
    data = data if isinstance(data, dict) else {}
    note = _one_line(data.get("waiting_on") or "")
    if note and data.get("ship_status") in ("done", "skipped") and not data.get("waiting_at"):
        return ""
    return note


def _waiting_stamp() -> str:
    """Zeitpunkt fuer `waiting_at` (#1011), UTC ISO in Sekunden."""
    from datetime import timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def end_state(data, archived: bool = False, deploy="off",
              autonomous: bool = False, queue_next=None, autark: bool = False,
              self_driven: bool = False, suggest=None, auto_mode: bool = False,
              partial=None) -> dict:
    """Genau einer von drei Endzustaenden (#550): done | waiting | you.

    Rueckgabe `{"kind", "line", "cmd"}`; `line` ist die ganze Zeile fuer
    Chat-Fusszeile, Plan-Schluss und Seitenleiste. Kein Config-Zugriff: Deploy-
    Modus und `autonomous` liefern die Aufrufer. Ein gesetztes `waiting_on`
    (CI, Hintergrund-Agent, Server) hat Vorrang — ausser vor einem
    fehlgeschlagenen Deploy, der eine Handlung verlangt. `queue_next`/`autark`
    (#551) aendern nur den Fall „Workflow fertig“ (Art done): naechstes Issue
    aus dem Auftrag statt ✅; die eigene Issue-Nummer zaehlt dabei nie (#555).
    `self_driven` (#555, aus `queue_end_args`) gilt nur fuer Phasen vor 8.
    `suggest` (#589, `next_suggestion.choose`) aendert nur die ✅-Zeile ohne
    naechstes Issue aus dem Auftrag: "Als Nächstes startet die Sitzung #M selbst (<Grund>)".
    `auto_mode` (#612, aus `queue_end_args`): Autonomie `auto` — eine offene
    Auslieferung ist dann ⏳ (Claude liefert selbst aus) statt ❗.
    `partial` (#600, `{"title": T}` aus `queue_end_args`): nur die ✅-Zeile wird
    „Teilschritt T von #N ist fertig, #N bleibt offen“.
    """
    data = data if isinstance(data, dict) else {}
    final = archived or data.get("current_phase") == "phase8_complete"
    if final and not archived and data.get("ship_status") in ("open", "failed") \
            and _recheck_open(data):
        state = _end("waiting", END_WAITING.format(RECHECK_WAITING))  # #1006
    elif final:
        state = _end_state_final(data, deploy, autonomous, suggest, auto_mode is True, partial)
    else:
        state = _end_state_open(data, self_driven is True, auto_mode is True)
    waiting = waiting_note(data)  # #1011: veralteter Vermerk nach Auslieferung zaehlt nicht
    failed = state["kind"] == "you" and final and (
        data.get("deploy_status") == "failed" or data.get("ship_status") == "failed")
    number = _queue_number(queue_next)
    own = _queue_number(workflow_issue_number(data))
    if number is not None and number == own:
        number = None  # eigenes, fertiges Issue ist kein "naechstes" (#555)
    if final and state["kind"] == "done" and number is not None:
        state = _end_state_queue(number, autark is True, auto_mode is True)
    if waiting and not failed and not _fix_beats_note(data, state, final):
        return _end("waiting", END_WAITING.format(waiting))
    return state


def _fix_beats_note(data: dict, state: dict, final: bool) -> bool:
    """#1072: „Claude behebt …“ (⏳ mit Befehl in Phase 8) bleibt stehen, wenn der
    Vermerk aelter als der Fehlschlag ist (`waiting_at` < `ship_at`/`deploy_at`)."""
    if not (final and state["kind"] == "waiting" and state["cmd"]):
        return False
    key = "ship_at" if data.get("ship_status") == "failed" else "deploy_at"
    return not _note_is_newer(data, key)


def cached_suggestion(data) -> "dict | None":
    """Vorschlagslogik (#589) entfaellt (#1712): immer None."""
    return None


def _auto_mode_flag() -> bool:
    """Autonomie `auto` als Flag fuer `end_state` (#612); jede Ausnahme -> False."""
    try:
        return autonomy_mode() == "auto"
    except Exception:
        return False


def cached_partial(data) -> "dict | None":
    """Teilschritt-Erkennung (#600) entfaellt mit der Vorschlagslogik (#1712): immer None."""
    return None


def queue_end_args(data) -> dict:
    """`{"queue_next", "autark", "self_driven", "auto_mode", "suggest", "partial"}`
    fuer `end_state`. Wirft nie.

    Gemeinsame Quelle fuer `endstate`, Plan und Seitenleiste (#551, #555):
    `queue_next` ist die erste offene Nummer, die nicht die des geprueften
    Workflows ist; `self_driven` ist Autonomie `auto` UND ein offener autarker
    Auftrag. Ohne Auftrag, mit Kill-Switch oder bei Fehlern alles leer bzw.
    False. `suggest` (#589) kommt nur ohne `queue_next` und nur aus dem Cache,
    `partial` (#600) nur aus dem Cache der Issue-Fakten.
    """
    empty = {"queue_next": None, "autark": False, "self_driven": False,
             "auto_mode": False}
    try:
        auto = _auto_mode_flag()
        auftrag = read_auftrag()
        if not auftrag:
            return {**empty, "auto_mode": auto, "suggest": cached_suggestion(data),
                    "partial": cached_partial(data)}
        own = workflow_issue_number(data)
        own_n = int(own) if own else None
        open_issues = auftrag_open_issues(auftrag)
        nxt = next((n for n in open_issues if n != own_n), None)
        autark = auftrag["autark"] is True
        driven = bool(autark and open_issues) and autonomy_mode() == "auto"
        return {"queue_next": nxt, "autark": autark, "self_driven": driven,
                "auto_mode": auto,
                "suggest": None if nxt is not None else cached_suggestion(data),
                "partial": cached_partial(data)}
    except Exception:
        return empty


# --- Zeitschätzung (#620) ----------------------------------------------------
# Erfahrungswerte aus dem Archiv (`phase_log`), reine Anzeige, fail-open.
# #642: `defaults` bleibt gültiger Schlüssel, wird aber nicht mehr angezeigt.
TIME_ESTIMATE_DEFAULTS = {"enabled": True, "min_samples": 3, "quantiles": [0.1, 0.9],
                          "defaults": {"feature": [60, 240], "feature-fast": [20, 60]},
                          "idle_gap_min": 15, "display_timezone": "Europe/Berlin"}


def _is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _score_stage(score) -> "str | None":
    """Score-Stufe aus `intake_score` (#620): "0", "1-3", "4-6", sonst None."""
    if not _is_num(score) or int(score) != score or not 0 <= score <= 6:
        return None
    return "0" if score == 0 else ("1-3" if score <= 3 else "4-6")


def _activity_path(name) -> "Path | None":
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        return None
    return _workflows_dir() / "_activity" / f"{name}.json"


def load_activity(name) -> "dict | None":
    """Aktivitätsdatei des Workflows (#628) als `{last, phases}` mit nur
    gültigen Minuten; None, wenn fehlend oder kaputt. Wirft nie."""
    try:
        path = _activity_path(name)
        if path is None or path.is_symlink() or not path.is_file():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        phases = raw.get("phases") if isinstance(raw.get("phases"), dict) else {}
        return {"last": raw.get("last") if isinstance(raw.get("last"), str) else None,
                "phases": {k: float(v) for k, v in phases.items()
                           if isinstance(k, str) and _is_num(v) and 0 <= v < float("inf")}}
    except Exception:
        return None


def _idle_gap_min() -> float:
    """`time_estimate.idle_gap_min` (Zahl > 0), sonst Standard 15 (#628)."""
    try:
        from config_loader import load_config
        value = (load_config().get("time_estimate") or {}).get("idle_gap_min")
        if _is_num(value) and value > 0:
            return float(value)
    except Exception:
        pass
    return float(TIME_ESTIMATE_DEFAULTS["idle_gap_min"])


def note_activity(name, phase, now) -> None:
    """Aktivitätsschlag (#628): liegt `last` höchstens `idle_gap_min` zurück,
    zählt die Differenz für `phase`; sonst wird nur `last` gesetzt. Schreibt
    atomar `.claude/workflows/_activity/<name>.json`, nie das Workflow-JSON.
    Wirft nie."""
    try:
        path = _activity_path(name)
        if path is None or not isinstance(phase, str) or not isinstance(now, datetime):
            return
        now = _parse_time(now)
        current = load_activity(name) or {}
        phases = dict(current.get("phases") or {})
        try:
            gap = (now - _parse_time(current["last"])).total_seconds() / 60
        except Exception:
            gap = None
        if gap is not None and 0 < gap <= _idle_gap_min():
            phases[phase] = round(phases.get(phase, 0.0) + gap, 2)
        from hook_utils import atomic_write_text
        atomic_write_text(path, json.dumps(
            {"last": now.isoformat(timespec="seconds"), "phases": phases}, indent=2))
    except Exception:
        pass


def _parse_time(value) -> datetime:
    """ISO-Zeitstempel oder datetime als naive Ortszeit; wirft bei Ungültigem."""
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return dt.astimezone().replace(tzinfo=None) if dt.tzinfo else dt


STATUS_NOTE_SEEN_KEY = "status_note_seen"   # #740: Entprell-Marker im Workflow-State
MAX_STATUS_NOTE_SEEN = 20


def status_note(data: dict, session_id=None) -> "str | None":
    """Statusvermerk fuer den UserPromptSubmit-Hook, oder None.

    None heisst: nichts anhaengen — kein Workflow, Phase 8, oder State
    unbrauchbar. Der Vermerk ist die einzige Stelle, die Claude auch in frei
    formulierten Nachrichten NACH dem Ende einer Phase (Loop-Aufwachen,
    Zwischenfragen) daran erinnert, dass ein Pflicht-Schritt offen ist.
    Ein offener Auftrag (#551) haengt seinen Satz an (fail-open).
    #740: Mit `session_id` stehen die Regelzeilen nur beim ersten Prompt je
    Sitzung + Workflow + Phase + naechstem Schritt (Marker `status_note_seen`,
    gesetzt von `remember_status_note`), danach nur die Kopfzeile. Ohne
    `session_id` immer voll (fail-open).
    """
    note = _status_note_base(data)
    if note is None:
        return None
    if _status_note_marker(data, session_id) in _status_note_seen(data):
        note = note.split("\n", 1)[0]
    try:
        extra = auftrag_note_text(read_auftrag())
    except Exception:
        extra = ""
    return f"{note}\n{extra}" if extra else note


def _status_note_seen(data) -> list:
    seen = data.get(STATUS_NOTE_SEEN_KEY) if isinstance(data, dict) else None
    return [m for m in seen if isinstance(m, str)] if isinstance(seen, list) else []


def _status_note_marker(data, session_id) -> "str | None":
    """Marker `<sitzung>|<workflow>|<phase>|<schritt>` (#740), None ohne Sitzung."""
    sid = str(session_id or "").strip()
    if not sid or not isinstance(data, dict):
        return None
    try:
        step = next_step(data)
    except Exception:
        return None
    return f"{sid}|{data.get('name')}|{data.get('current_phase')}|{step}"


def remember_status_note(data: dict, session_id) -> bool:
    """Marker fuer den gezeigten Vollvermerk in `data` eintragen (#740), begrenzte Liste
    (Vorbild plugin_refresh `notices`). True = `data` geaendert (Aufrufer speichert)."""
    marker = _status_note_marker(data, session_id)
    seen = _status_note_seen(data)
    if marker is None or marker in seen:
        return False
    seen.append(marker)
    data[STATUS_NOTE_SEEN_KEY] = seen[-MAX_STATUS_NOTE_SEEN:]
    return True


def reset_status_note_marker(session_id) -> bool:
    """Marker der Sitzung im aktiven Workflow loeschen (#740, SessionStart clear/compact/
    resume): der naechste Prompt bekommt wieder die vollen Regeln. Wirft nie."""
    sid = str(session_id or "").strip()
    if not sid:
        return False
    try:
        from hook_utils import get_active_workflow_name
        name = get_active_workflow_name()
        if not name:
            return False
        path = _workflow_file(name)
        with _state_lock(path):  # #859: frisch lesen und schreiben unter der Sperre
            data = _read_workflow(path)
            seen = data.get(STATUS_NOTE_SEEN_KEY)
            if not isinstance(seen, list):
                return False
            kept = [m for m in seen if not (isinstance(m, str) and m.startswith(f"{sid}|"))]
            if len(kept) == len(seen):
                return False
            data[STATUS_NOTE_SEEN_KEY] = kept
            _atomic_write(path, data)
        return True
    except Exception:
        return False


def _status_note_base(data: dict) -> "str | None":
    """Statusvermerk ohne Auftragssatz (siehe `status_note`)."""
    if not isinstance(data, dict):
        return None
    name = data.get("name")
    if not isinstance(name, str) or not name:
        return None
    phase = data.get("current_phase")
    if not isinstance(phase, str) or phase not in PHASE_NUMBERS:
        return None
    if phase == "phase8_complete":
        return None
    step = next_step(data)
    if not step:
        return None
    if step.startswith("/"):
        issue = workflow_issue_number(data)
        if issue:
            step = f"{step} #{issue}"
    if step in (RECHECK_STEP, FIX_RECHECK_STEP):
        where = ("Abschnitt „Nachprüfung nach neuem Hauptstand“" if step == RECHECK_STEP
                 else "Zeile „Verdict“")
        return (  # #1006/#1081: Claude fuehrt die Nachpruefung selbst aus, keine Du-Pflicht
            f"{STATUS_NOTE_PREFIX} AKTIVER WORKFLOW {name} · "
            f"Phase {PHASE_NUMBERS[phase]} von {TOTAL_PHASES} ({phase}) · "
            f"Nächster Pflicht-Schritt: {step}\n"
            f"Schritt selbst ausführen ({where} in 50-implement), ohne Du-Zeile; Fußzeile: „⏳ Läuft noch: Claude führt die "
            "Nachprüfung selbst aus. Du musst nichts tun, ich melde mich.“\n"
            "Workflow „fertig“ erst ab phase8_complete."
        ) + _reconcile_hint(data, phase)
    if step == APPROVAL_STEP and data.get("spec_leitstand"):
        return (  # #1368: der Leitstand gibt frei, keine Du-Pflicht
            f"{STATUS_NOTE_PREFIX} AKTIVER WORKFLOW {name} · "
            f"Phase {PHASE_NUMBERS[phase]} von {TOTAL_PHASES} ({phase}) · "
            f"Nächster Pflicht-Schritt: {step}\n"
            f"Die Spec ist Leitstand {data['spec_leitstand']} gemeldet, ohne Du-Zeile; "
            f"Fußzeile: „{END_WAITING.format(LEITSTAND_WAITING)}“\n"
            "Workflow „fertig“ erst ab phase8_complete."
        ) + _reconcile_hint(data, phase)
    if step == AUTO_FIX_STEP:
        return (  # #1348: Ampel gruen, kein PO-Wort noetig
            f"{STATUS_NOTE_PREFIX} AKTIVER WORKFLOW {name} · "
            f"Phase {PHASE_NUMBERS[phase]} von {TOTAL_PHASES} ({phase}) · "
            f"Nächster Pflicht-Schritt: {step}\n"
            "Schritt selbst ausführen, ohne Du-Zeile, den PO nicht um `approved` bitten: "
            "REASON aus `workflow.py auto-approve` beheben (Spec, ADR, Briefing neu mit "
            "`set-briefing`), `auto-approve` wiederholen; Fußzeile: „⏳ Läuft noch: Claude "
            "behebt den Grund der Auto-Freigabe. Du musst nichts tun, ich melde mich.“\n"
            "Workflow „fertig“ erst ab phase8_complete."
        ) + _reconcile_hint(data, phase)
    if step == AUTO_APPROVAL_STEP:
        # Auto-Fall (#470): der PO muss nichts tippen — keine Du-Pflicht.
        return (
            f"{STATUS_NOTE_PREFIX} AKTIVER WORKFLOW {name} · "
            f"Phase {PHASE_NUMBERS[phase]} von {TOTAL_PHASES} ({phase}) · "
            f"Nächster Pflicht-Schritt: {step}\n"
            "Schritt selbst ausführen (Auto-Modus, Ampel grün), ohne Du-Zeile; Fußzeile: "
            "„⏳ Läuft noch: Auto-Freigabe der Spec läuft. Du musst nichts tun, ich melde "
            "mich.“ Bei AUTO_APPROVE=human aus `workflow.py auto-approve` entscheidet der "
            "PO per Freigabe-Stichwort.\n"
            "Workflow „fertig“ erst ab phase8_complete."
        ) + _reconcile_hint(data, phase)
    return (  # #740: Regelzeilen gestrafft
        f"{STATUS_NOTE_PREFIX} AKTIVER WORKFLOW {name} · "
        f"Phase {PHASE_NUMBERS[phase]} von {TOTAL_PHASES} ({phase}) · "
        f"Nächster Pflicht-Schritt: {step}\n"
        "Schritt als Pflicht nennen, nie „bei Bedarf“/„optional“; keine /clear- oder "
        "Kosten-Empfehlung darüber.\n"
        f"{END_STATE_RULE}\n"
        "Nach eigenem `workflow.py phase` gilt der neue Stand; Marker-Zeilen bleiben, "
        "keine eigene „ℹ️ Status“-Zeile.\n"
        "Workflow „fertig“ erst ab phase8_complete."
    ) + _reconcile_hint(data, phase)


RECONCILE_HINT = "Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen."


def _reconcile_hint(data: dict, phase: str) -> str:
    """Hinweiszeile aus dem gespeicherten `reconcile_result` (#514), kein git/gh."""
    result = data.get("reconcile_result")
    if isinstance(result, dict) and result.get("main_ahead") is True \
            and result.get("phase") == phase:
        return "\n" + RECONCILE_HINT
    return ""


def _workflows_dir() -> Path:
    return find_project_root() / ".claude" / "workflows"


def _issue_titles_file() -> Path:
    """Cache der Issue-Kurztitel (#490): .claude/issue_titles.json."""
    return _workflows_dir().parent / "issue_titles.json"


def _read_issue_titles() -> dict:
    """Cache lesen; fehlend/kaputt gilt als leer. Wirft nie."""
    try:
        data = json.loads(_issue_titles_file().read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def cached_issue_title(issue) -> "str | None":
    """Kurztitel aus dem Cache oder None (#490). Wirft nie."""
    try:
        value = _read_issue_titles().get(str(issue))
        return value if isinstance(value, str) and value else None
    except Exception:
        return None


# --- Issue-Kurzfassung (#612): Problem/Ziel aus dem Issue-Text fuer den Plan-Kopf ----


def _issue_briefs_file() -> Path:
    """Cache der Issue-Kurzfassungen (#612): .claude/issue_briefs.json."""
    return _workflows_dir().parent / "issue_briefs.json"


def _read_issue_briefs() -> dict:
    """Cache lesen; fehlend/kaputt gilt als leer. Wirft nie."""
    try:
        data = json.loads(_issue_briefs_file().read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def cached_issue_brief(issue) -> "dict | None":
    """Kurzfassung aus dem Cache (dict mit title/problem/goal/source) oder None."""
    try:
        value = _read_issue_briefs().get(str(issue))
        return value if isinstance(value, dict) else None
    except Exception:
        return None


def _active_link() -> Path:
    return _workflows_dir() / ".active"


def _workflow_file(name: str) -> Path:
    return _workflows_dir() / f"{name}.json"


def _archive_dir() -> Path:
    return _workflows_dir() / "_archive"


def _atomic_write(path: Path, data: dict, keep_perms: bool = False) -> None:
    """Write JSON atomically via tempfile + rename (hook_utils.atomic_write_json)."""
    atomic_write_json(path, data, keep_perms=keep_perms)


def _write_settings_local(path: Path, data: dict, old_text: str = "") -> None:
    """settings.local.json schreiben, Zeilenende-Stil und Modus erhalten (#1576)."""
    import hook_utils
    text = json.dumps(data, indent=2) + ("\n" if old_text.endswith("\n") else "")
    hook_utils.atomic_write_text(path, text, keep_perms=True)


def _tracked_by_git(path: Path) -> bool:
    """True, wenn die Datei von git versioniert wird (#1576)."""
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(path.parent), "ls-files", "--error-unmatch",
                            path.name], capture_output=True, timeout=10)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _read_workflow(path: Path) -> dict:
    """State nur aus echter eigener Datei lesen (#416, wirft UnsafeStateError)."""
    return read_state_json(path, find_project_root())


def _read_active() -> tuple[dict, str]:
    """Read the active workflow. Returns (data, name).

    Workflow-name resolution is delegated to hook_utils.resolve_active_workflow()
    — the single source of truth with worktree-aware priority (worktree-local
    active_workflow file > worktree settings.local.json > OPENSPEC_ACTIVE_WORKFLOW
    env var, each validated where applicable). This fixes the live bug (Issue #13)
    where the old FATAL path read the env var first and crashed when a stale env
    value pointed at a non-existent workflow, even though the worktree-local file
    and settings.local.json correctly pointed at a valid workflow.

    The resolved name is validated against the concrete workflows/<name>.json.
    The .active symlink fallback is intentionally removed (causes cross-session drift).
    """
    from hook_utils import resolve_active_workflow

    name, source = resolve_active_workflow()

    if name:
        wf_file = _workflow_file(name)
        if wf_file.exists():
            data = _read_workflow(wf_file)
            return data, data.get("name", wf_file.stem)
        print(
            f"FATAL: Resolved active workflow '{name}' (source={source}) but no "
            f"matching workflow file exists.\n"
            f"  The name may come from the worktree active_workflow file, "
            f"settings.local.json, or the OPENSPEC_ACTIVE_WORKFLOW env var.\n"
            f"  Run: python3 .claude/hooks/workflow.py list",
            file=sys.stderr,
        )
        sys.exit(1)

    # Symlink fallback is DISABLED. If a stale .active symlink exists, tell the user
    # what to do instead of silently using it — but ONLY if the target still
    # exists as an active workflow. After complete/abandon is "no active
    # workflow" the WANTED state (Issue #82): no FATAL, and never suggest
    # re-activating the workflow that was just archived.
    link = _active_link()
    if link.is_symlink():
        target = Path(os.readlink(str(link)))
        name = target.stem
        if _workflow_file(name).exists():
            print(
                f"No active workflow set.\n"
                f"  A .active symlink points to '{name}', but symlink fallback is disabled.\n"
                f"  Run: python3 .claude/hooks/workflow.py switch {name}",
                file=sys.stderr,
            )
            sys.exit(1)

    print("No active workflow. Run: python3 .claude/hooks/workflow.py start <name>", file=sys.stderr)
    sys.exit(1)


def read_active_workflow_fast() -> "tuple[str, dict] | None":
    """Return (name, data) for the active workflow, or None if no workflow is active.

    Unlike _read_active(), this never calls sys.exit(). Intended for hooks that
    should silently skip when no workflow is running.

    Thin wrapper around hook_utils.resolve_active_workflow() (the single source of
    truth for worktree-aware name resolution) plus the workflows/<name>.json
    existence check. Return contract is unchanged: (name, data) or None.
    """
    from hook_utils import resolve_active_workflow

    name, _source = resolve_active_workflow()
    if name:
        wf_file = _workflow_file(name)
        if wf_file.exists():
            data = _read_workflow(wf_file)
            return data.get("name", wf_file.stem), data
    return None


def _persist_env(name: "str | None", clearing: "str | None" = None) -> None:
    """Write (or remove) OPENSPEC_ACTIVE_WORKFLOW to session-local storage.

    Worktree-aware: when called from a worktree session, writes ONLY to the worktree's
    own .claude/settings.local.json and active_workflow file. This prevents one session's
    workflow from contaminating new sessions that open in the main repo — each session
    starts with a clean slate and only inherits workflows from its own worktree.

    When called from the main repo (not a worktree), writes to the main repo's
    settings.local.json (backward compat for single-session projects).

    On completion (name=None) from a worktree: also clears the main repo's settings to
    avoid stale state if the main settings.local.json was set before isolation was in place.
    #1031: in the main repo `name` also writes the session's own pointer; with
    `clearing` a shared pointer is removed only if it carries that name.
    """
    project_root = find_project_root()
    worktree_root = _worktree_root_if_any()

    if worktree_root is not None:
        # Worktree session: write ONLY to this worktree's own .claude/
        targets = [worktree_root / ".claude" / "settings.local.json"]
        active_file = worktree_root / ".claude" / "active_workflow"

        if not name:
            # On complete: also clear the shared main repo locations so future
            # main-repo sessions start clean (handles pre-isolation contamination).
            _clear_shared_env(project_root, clearing)
    else:
        # Main repo: write to main locations (single-session backward compat)
        targets = [project_root / ".claude" / "settings.local.json"]
        active_file = project_root / ".claude" / "active_workflow"
        # #1576: versionierte Datei bleibt sauber, der Zeiger genuegt
        if name and _write_own_pointer(project_root, name) and _tracked_by_git(targets[0]):
            targets = []

    for settings_path in targets:
        old_text = ""
        try:
            old_text = settings_path.read_text() if settings_path.exists() else ""
            settings = json.loads(old_text) if old_text else {}
        except (json.JSONDecodeError, OSError):
            settings = {}

        env = settings.setdefault("env", {})
        if name:
            env["OPENSPEC_ACTIVE_WORKFLOW"] = name
        elif not clearing or env.get("OPENSPEC_ACTIVE_WORKFLOW") == clearing:
            env.pop("OPENSPEC_ACTIVE_WORKFLOW", None)
            if not env:
                settings.pop("env", None)

        settings_path.parent.mkdir(parents=True, exist_ok=True)
        # schreibt mit keep_perms=True (#1575)
        _write_settings_local(settings_path, settings, old_text)

    if name:
        active_file.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(active_file.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                f.write(name)
            os.rename(tmp, str(active_file))
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    elif not clearing or _pointer_text(active_file) == clearing:
        try:
            active_file.unlink(missing_ok=True)
        except OSError:
            pass


def _pointer_text(path: Path) -> str:
    """Inhalt eines gemeinsamen Zeigers (#1031), "" wenn nicht lesbar."""
    try:
        return path.read_text().strip()
    except (OSError, ValueError):
        return ""


def _write_own_pointer(project_root: Path, name: str) -> bool:
    """Zeiger je Sitzung `.claude/active_workflows/<key>.json` (#1031); ohne Kennung nichts.

    Gibt True zurueck, wenn der Zeiger geschrieben wurde (#1576).
    """
    import hook_utils
    key = hook_utils.auftrag_owner_key()
    if not key:
        return False
    folder = project_root / ".claude" / hook_utils.ACTIVE_WORKFLOWS_DIRNAME
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / ".gitignore").exists():  # Bestandsprojekte ohne neues Setup
        (folder / ".gitignore").write_text("*\n")
    for other, data in hook_utils.wf_pointers(project_root):  # ein Zeiger je Prozess
        if other != key and hook_utils.same_claude_process(hook_utils._pointer_owner(data)):
            (folder / f"{other}.json").unlink(missing_ok=True)
    import herdr_env  # #1116: in der neuen Herdr-App die Terminal-ID
    pane = herdr_env.hc_terminal() if herdr_env.umgebung() == "hc" else ""
    _atomic_write(folder / f"{key}.json", {
        "name": name, "owner": hook_utils._auftrag_owner_record(key), "pane": pane})
    return True


def _drop_pointers(name: str) -> None:
    """Alle Zeiger je Sitzung auf `name` entfernen (#1031, Abschluss und Abbruch)."""
    import hook_utils
    root = find_project_root()
    folder = root / ".claude" / hook_utils.ACTIVE_WORKFLOWS_DIRNAME
    for key, data in hook_utils.wf_pointers(root):
        if data["name"].strip() == name:
            try:
                (folder / f"{key}.json").unlink(missing_ok=True)
            except OSError:
                pass
    _clear_shared_env(root, name)  # gemeinsame Ablagen nur bei diesem Namen (F001)


def _clear_shared_env(project_root: Path, clearing: "str | None" = None) -> None:
    """Remove OPENSPEC_ACTIVE_WORKFLOW from the main repo's shared locations.

    Called by _persist_env(None) from a worktree to ensure cleanup propagates
    to the main repo's settings.local.json (handles pre-isolation contamination).
    """
    settings_path = project_root / ".claude" / "settings.local.json"
    try:
        old_text = settings_path.read_text() if settings_path.exists() else ""
        settings = json.loads(old_text) if old_text else {}
        env = settings.get("env", {})
        if "OPENSPEC_ACTIVE_WORKFLOW" in env and (
                not clearing or env["OPENSPEC_ACTIVE_WORKFLOW"] == clearing):
            env.pop("OPENSPEC_ACTIVE_WORKFLOW")
            if not env:
                settings.pop("env", None)
            # schreibt mit keep_perms=True (#1575)
            _write_settings_local(settings_path, settings, old_text)
    except (OSError, json.JSONDecodeError):
        pass
    active_file = project_root / ".claude" / "active_workflow"
    if clearing and _pointer_text(active_file) != clearing:
        return
    try:
        active_file.unlink(missing_ok=True)
    except OSError:
        pass


def _herdr(action: str, data: "dict | None" = None) -> None:
    """Herdr-Sidebar aktualisieren (#466) — display-only, fail-open, nie stdout."""
    try:
        import herdr_bridge
        if action == "clear":
            herdr_bridge.clear()
        else:
            herdr_bridge.report_workflow(data)
    except Exception:
        pass


@_contextlib.contextmanager
def _state_lock(path: Path):
    """Exklusive Sperre `<path>.lock` um Lesen+Schreiben der State-Datei (#737).

    Fail-open wie `herdr_bridge._pp_flock` (max ~2 s, danach ohne Sperre weiter).
    Nicht reentrant: flock sperrt je geoeffneter Datei, ein verschachtelter
    Aufruf im selben Prozess blockiert sich selbst ~2 s. Nie um _herdr,
    _write_handoff_file oder Netzaufrufe legen.
    """
    fd = None
    try:
        import herdr_bridge
        fd = herdr_bridge._pp_flock(path)
    except Exception:
        fd = None
    try:
        yield
    finally:
        if fd is not None:
            os.close(fd)


def _patch_state(path: Path, apply) -> dict:
    """State unter `_state_lock` frisch lesen, `apply(data)` anwenden, schreiben (#859).

    Fremde Felder (z. B. ein parallel geschriebener `issue_claim`) bleiben erhalten.
    Nicht verschachteln (Sperre nicht reentrant); `apply` ohne Netz- oder herdr-Aufruf.
    """
    with _state_lock(path):
        data = _read_workflow(path)
        apply(data)
        _atomic_write(path, data)
    return data


def trusted_config() -> "dict | None":
    """Die EINE Config-Quelle fuer Autonomie-Entscheidungen (#470, Ursachen-Fix F008).

    Wurzel = `hook_utils.find_project_root()` — dieselbe Funktion, mit der
    `bash_gate.py::_writes_effective_config` die wirksame Config schreibschuetzt
    und unter der der Workflow-State liegt. Datei =
    `config_loader.find_config_file(<diese Wurzel>)`. Gelesen wird NUR das YAML
    dieser Datei: keine Defaults, keine Local-Overrides (`settings.local.json`),
    kein `config_loader.find_project_root()` (das haelt bei einer Unterordner-
    Config an, F008). Fehlende Datei → {}. Jeder Fehler → None; Aufrufer sind
    fail-closed (manual bzw. human). Wirft nie.
    """
    try:
        import config_loader
        root = find_project_root()
        # Worktree-Sitzung: gemergter Stand wie load_config (#885): origin/HEAD,
        # fehlt er, origin/main, ersatzweise origin/master
        text = config_loader.merged_config_text(root)
        path = config_loader.find_config_file(root) if text is None else None
        if text is None and path is None:
            return {}
        if config_loader.yaml is None:
            return None
        loaded = config_loader.yaml.safe_load(text if text is not None else Path(path).read_text())
        if loaded is None:
            return {}
        return loaded if isinstance(loaded, dict) else None
    except Exception:
        return None


def autonomy_mode() -> str:
    """Aktueller Autonomie-Modus: "auto" nur bei exakt `autonomy.mode: auto` (#469).

    Fail-closed: jeder andere Wert, falscher Typ und jede Ausnahme ergibt
    "manual". Kein Trimmen, kein Lowercase. Wirft nie. Gelesen wird seit #470
    nur ueber `trusted_config()` (zur Laufzeit aufgeloest), nie
    `settings.local.json` und nie eine Unterordner-Config.

    #481: Hat die Projekt-Config keinen `autonomy.mode`, entscheidet die
    benutzerweite Variable `OPENSPEC_AUTONOMY` (getrimmt, ohne Gross/Klein:
    nur "auto" schaltet an). Ein Projekteintrag hat immer Vorrang.
    """
    try:
        cfg = trusted_config()
        if not isinstance(cfg, dict):
            return "manual"
        section = cfg.get("autonomy")
        if isinstance(section, dict) and "mode" in section:
            return "auto" if section.get("mode") == "auto" else "manual"
        if os.environ.get("OPENSPEC_AUTONOMY", "").strip().lower() == "auto":
            return "auto"
    except Exception:
        pass
    return "manual"


def record_approval(data: dict, gate: str, by: str, reason: str,
                    evidence=None) -> dict:
    """Freigabe an `data["approvals"]` anhaengen und den Eintrag zurueckgeben (#469).

    Speichert nicht selbst — der Aufrufer ruft wie bisher `_save_active`.
    Aeltere States ohne `approvals` bekommen die Liste per setdefault.
    """
    entry = {
        "gate": gate,
        "by": by,
        "mode": autonomy_mode(),
        "at": datetime.now().isoformat(),
        "reason": reason,
        "evidence": evidence,
    }
    data.setdefault("approvals", []).append(entry)
    return entry


def _log_phase_transition(data: dict, new_phase: str) -> None:
    """Record phase transition timestamp in phase_log.

    Call BEFORE setting data['current_phase']. Closes the current log entry
    (sets exited_at + duration_min) and opens a new one for new_phase.
    """
    now = datetime.now().isoformat()
    log = data.setdefault("phase_log", [])
    if log:
        last = log[-1]
        if last.get("exited_at") is None:
            last["exited_at"] = now
            try:
                entered = datetime.fromisoformat(last["entered_at"])
                exited = datetime.fromisoformat(now)
                last["duration_min"] = round((exited - entered).total_seconds() / 60, 1)
            except (ValueError, KeyError):
                pass
    log.append({"phase": new_phase, "entered_at": now, "exited_at": None, "duration_min": None})


def effort_budget_exceeded(data: dict, budget: "dict | None") -> list:
    """Ueberschrittene Metriken des Stufen-Budgets (Issue #250, Teil B). Reine Funktion.

    `fix_loops` = `fix_loop_iterations`; `phase_reentries` = hoechster Wiedereintritts-
    zaehler je Phase (Eintraege in `phase_transitions` mit `to == Phase`, minus 1).
    Ueberschritten heisst strikt groesser als die Grenze.
    """
    if not budget:
        return []
    entries: dict = {}
    for t in data.get("phase_transitions", []) or []:
        to = t.get("to") if isinstance(t, dict) else None
        if to:
            entries[to] = entries.get(to, 0) + 1
    values = {
        "fix_loops": int(data.get("fix_loop_iterations", 0) or 0),
        "phase_reentries": max([n - 1 for n in entries.values()] or [0]),
    }
    exceeded = []
    for metric, key in (("fix_loops", "max_fix_loops"), ("phase_reentries", "max_phase_reentries")):
        limit = budget.get(key)
        if isinstance(limit, int) and values[metric] > limit:
            exceeded.append({"metric": metric, "value": values[metric], "limit": limit})
    return exceeded


def _record_budget_events(data: dict) -> list:
    """Neue Budget-Ueberschreitungen (je Metrik+Wert einmal) ablegen und protokollieren."""
    try:
        from config_loader import get_effort_budget
        stage = data.get("workflow_type") or "feature"
        exceeded = effort_budget_exceeded(data, get_effort_budget(stage))
    except Exception:
        return []  # Budget darf einen Phasenwechsel nie stoeren
    known = {(e.get("metric"), e.get("value")) for e in data.get("budget_events", [])}
    new = [e for e in exceeded if (e["metric"], e["value"]) not in known]
    for event in new:
        event["stage"] = stage
        event["at"] = datetime.now().isoformat()
        data.setdefault("budget_events", []).append(event)
        try:
            from hook_utils import log_gate_event
            log_gate_event(
                "effort_budget", "workflow",
                f"Stufe {stage}: {event['metric']} {event['value']} > Grenze {event['limit']}",
            )
        except Exception:
            pass
    return new


def record_transition(data: dict, target: str, trigger: str = "command") -> list:
    """Einen Phasenwechsel vollstaendig protokollieren: `phase_transitions` UND `phase_log`.

    Die EINZIGE Stelle, die einen Phasen-WECHSEL aufzeichnet — jeder Aufrufer muss sie
    benutzen (Issue #111). Ausnahme ist `cmd_start`: die Startphase wird nicht betreten,
    sie ist der Ausgangspunkt und hat kein `from`; dort ist der direkte
    `_log_phase_transition()`-Aufruf korrekt.

    Vorher haengte nur `cmd_phase` an `phase_transitions` an, waehrend der Freigabe-Pfad im
    `phase_listener` ausschliesslich `_log_phase_transition()` rief. `phase_transitions` war
    dadurch je nach Uebergangsart unterschiedlich vollstaendig.

    Aufruf BEVOR `data['current_phase']` gesetzt wird — die Ausgangsphase wird von hier
    gelesen. Setzt `current_phase` bewusst NICHT selbst, damit Aufrufer mit Zusatzlogik
    (Fix-Loop-Zaehler, Gate-Pruefungen) die Reihenfolge behalten.

    Gibt neue Ueberschreitungen des Stufen-Budgets zurueck (Issue #250, Teil B); der
    Wechsel wird dadurch nie verweigert.
    """
    data.setdefault("phase_transitions", []).append({
        "from": data.get("current_phase", "phase0_idle"),
        "to": target,
        "at": datetime.now().isoformat(),
        "trigger": trigger,
    })
    _log_phase_transition(data, target)
    data.pop("waiting_on", None)  # #550: kein veralteter Wartezustand nach dem Wechsel
    data.pop("waiting_at", None)  # #1011
    data.pop("handoff_same", None)  # #700: Doppelstart-Vermerk gilt nur bis zum naechsten Wechsel
    data.pop("step_override", None)  # #514: Override gilt nur in seiner Phase
    if target in PHASES and PHASES.index(target) >= PHASES.index("phase4_approved"):
        # #647: Freigabe auf jedem Weg (cmd_phase, phase_listener, Auto) beendet die
        # Nacharbeit; ein Ruecksprung setzt das Flag vorher und zielt unter phase4.
        data.pop("spec_rework", None)
    return _record_budget_events(data)


# --- ADR Reflection Gate ---

def _check_adr(data: dict, config: "dict | None" = None) -> "str | None":
    """Enforce a filled '## Architektur-Entscheidung (ADR)' section at spec approval.

    Returns an error message if the spec has an ADR section that is not filled
    (no ADR number and no justified 'keine'/'none'), otherwise None. Lenient by
    design: the hook must never break — missing config, missing/unreadable spec,
    or a missing ADR section all return None (grandfathering).
    """
    # 1. Kill-switch — only an explicit enabled: False disables the gate.
    #    `config` von aussen (auto-approve, #470 F001): nur die wirksame Config,
    #    nie settings.local.json. Ohne Angabe wie bisher load_config().
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        adr_cfg = config.get("adr_gate", {}) if isinstance(config, dict) else {}
        if isinstance(adr_cfg, dict) and adr_cfg.get("enabled") is False:
            return None
    except Exception:
        pass  # Config load failure → feature stays ON (lenient)

    # 2. Spec path
    spec_file = data.get("spec_file")
    if not spec_file:
        return None
    spec_path = _worktree_first_path(spec_file)

    # 3. Read
    try:
        content = spec_path.read_text()
    except Exception:
        return None

    return check_adr_content(content)


def check_adr_content(content: str) -> "str | None":
    """Prüft den Spec-TEXT auf eine ausgefüllte ADR-Sektion. Meldung oder None.

    Aus `_check_adr` herausgelöst, damit das CI-Gate (scripts/ci_spec_gate.py)
    exakt dieselbe Regel anwendet wie der lokale Hook — eine Regel, zwei Aufrufer.
    Grandfathering (keine ADR-Sektion → None) bleibt Teil dieser Funktion.
    """
    # 4. Extract the ADR section body (case-insensitive heading match).
    #    Accept ## or ### headings; body reaches up to the next heading of ANY
    #    rank 1-3 (#, ## or ###) or end of file. The end-lookahead must stop at
    #    #-level H1 too, otherwise an unrelated '**ADR-Nr.:**' line under a later
    #    H1 heading (e.g. '# Anhang') leaks into the section and falsely passes
    #    the gate even though the real ADR section is empty (F003).
    match = _re.search(
        r"^#{2,3}\s*Architektur-Entscheidung\s*\(ADR\)\s*$(.*?)(?=^#{1,3}\s|\Z)",
        content,
        _re.IGNORECASE | _re.MULTILINE | _re.DOTALL,
    )
    if not match:
        return None  # Grandfathering: no ADR section → not blocked
    body = match.group(1)

    # 5. Extract ONLY the value of the '**ADR-Nr.:**' bullet line (tolerate small
    #    format variants: bullet/dash optional, colon inside or outside the **).
    #    Intra-line whitespace only ([ \t]*, never \s*): a \s* after the closing
    #    ** would eat the newline and capture the following Rationale line when the
    #    value is empty (F001).
    nr_match = _re.search(
        r"(?im)^[ \t]*[-*]?[ \t]*\*\*[ \t]*ADR-Nr\.?[ \t]*:?[ \t]*\*\*[ \t]*:?[ \t]*(.*)$",
        body,
    )
    if not nr_match:
        # Section present but without the canonical '**ADR-Nr.:**' field →
        # treat as not filled (the canonical template always emits this line).
        return (
            "Spec ohne ausgefülltes ADR-Feld — Sektion "
            "'## Architektur-Entscheidung (ADR)' braucht ADR-Nr. oder begründetes 'keine'."
        )
    value = nr_match.group(1)

    # 6. Strip bracket placeholders from the value, then apply the criterion ONLY
    #    to that value (never to the free-form Rationale prose).
    v = _re.sub(r"\[[^\]]*\]", "", value).lower()
    if _re.search(r"adr-\d+", v) or _re.search(r"\bkeine\b|\bnone\b", v):
        return None

    # 7. Not filled
    return (
        "Spec ohne ausgefülltes ADR-Feld — Sektion "
        "'## Architektur-Entscheidung (ADR)' braucht ADR-Nr. oder begründetes 'keine'."
    )


# --- PO-Briefing-Gate (unabhängiges Freigabe-Briefing vor Phase 4) ---------

# Pflicht-Abschnitte des Briefings. Die Freigabe-Frage "passt das so?" ist nur
# beantwortbar, wenn alle vier beantwortet sind — was gebaut wird, wann es
# fertig ist, wie das geprüft wird, und was daran fragwürdig ist.
# Je Eintrag: (kanonischer Name für Meldungen, Regex für die Überschrift).
# Umlaute bewusst tolerant ('geprüft'/'geprueft'): ein Gate, das an der
# Schreibweise eines Umlauts scheitert, blockt den Nutzer aus einem Grund, der
# mit der Sache nichts zu tun hat.
PO_BRIEFING_SECTIONS = (
    ("Was gebaut wird", r"Was\s+gebaut\s+wird"),
    ("Definition of Done", r"(?:Definition\s+of\s+Done|DoD)"),
    ("Wie geprüft wird", r"Wie\s+gepr(?:ü|ue)ft\s+wird"),
    ("Kritische Anmerkungen", r"Kritische\s+Anmerkungen"),
)

# Mindest-Textlänge je Abschnitt (Zeichen, ohne Rahmen). Ein Abschnitt darunter
# ist eine Überschrift ohne Aussage.
_PO_BRIEFING_MIN_BODY = 20

# Die EINE Platzhalter-Liste (#521) fuer Spec und Briefing; das CI-Gate nutzt
# sie ueber `check_spec_content`. Kleingeschrieben, Pruefung case-insensitive
# und rein textuell: auch zitierte Zeilen zaehlen.
PLACEHOLDER_MARKERS = ("[todo", "[tbd", "todo:", "fixme:", "xxx:", "<platzhalter")


def find_placeholder(content: str) -> "str | None":
    """Erster Marker aus PLACEHOLDER_MARKERS (Listen-Reihenfolge) im Text oder None."""
    lowered = content.lower()
    for marker in PLACEHOLDER_MARKERS:
        if marker in lowered:
            return marker
    return None

# Obergrenze für die Wortzahl (Pflicht-Abschnitte + Freigabe-Frage). Der
# po-briefer zielt auf ≤ 120 Wörter; 150 lässt Puffer, damit das Gate nicht an
# einem Wort zu viel scheitert. Konfigurierbar: po_briefing_gate.max_words.
_PO_BRIEFING_MAX_WORDS = 150

# Optionaler Abschnitt, der mitgezählt wird, wenn vorhanden. Fehlt er, zählt er
# 0 Wörter — Vollständigkeit prüfen die Pflicht-Abschnitte, nicht dieser.
_PO_BRIEFING_QUESTION = r"Freigabe-?\s*Frage"

# Optionaler Abschnitt für sichtbare Änderungen (#1315): Heute / Danach / Wegfall.
# Zählt NICHT zur Gesamtgrenze, sondern hat eine eigene; fehlt er (Briefings
# ohne sichtbare Änderung, alte Briefings), ändert sich nichts.
_PO_BRIEFING_VISIBLE = r"Sichtbare\s+(?:Ä|Ae|A\u0308)nderung"
_PO_BRIEFING_VISIBLE_MAX_WORDS = 130


def spec_sha256(content: str) -> str:
    """SHA-256 des Spec-Inhalts — bindet ein Briefing an genau diese Spec-Fassung."""
    return _hashlib.sha256(content.encode("utf-8")).hexdigest()


# Teil-Hash nur ueber den freigegebenen Teil (#439). Eine Quelle (hook_utils),
# hier re-exportiert: das CI-Gate ruft `workflow.frozen_spec_sha256` per
# getattr auf und faellt bei aelteren Kopien auf den Byte-Gesamt-Hash zurueck.
from hook_utils import frozen_spec_sha256  # noqa: E402,F401


def _read_spec_content(data: dict) -> "str | None":
    spec_file = data.get("spec_file")
    if not spec_file:
        return None
    try:
        return _worktree_first_path(spec_file).read_text()
    except Exception:
        return None


def _briefing_section_body(content: str, pattern: str) -> "str | None":
    """Rohtext eines Briefing-Abschnitts oder None, wenn die Überschrift fehlt.

    Überschrift ## oder ###, Zusatztext dahinter erlaubt ("## Definition of
    Done (DoD)"). Body reicht bis zur nächsten Überschrift Rang 1-3 oder EOF.
    """
    match = _re.search(
        r"^#{2,3}\s*" + pattern + r"[^\n]*$(.*?)(?=^#{1,3}\s|\Z)",
        content,
        _re.IGNORECASE | _re.MULTILINE | _re.DOTALL,
    )
    return match.group(1) if match else None


def count_briefing_words(content: str) -> int:
    """Wörter in den Pflicht-Abschnitten + Freigabe-Frage (falls vorhanden).

    Titel, Meta-Zeilen (Spec/Issue/Datum) und Frontmatter zählen nicht — der
    PO liest sie nicht als Inhalt. Als Wort gilt jedes Leerzeichen-getrennte
    Token mit mindestens einem Buchstaben oder einer Ziffer; Aufzählungszeichen
    und Gedankenstriche zählen also nicht.
    """
    patterns = [pattern for _, pattern in PO_BRIEFING_SECTIONS] + [_PO_BRIEFING_QUESTION]
    total = 0
    for pattern in patterns:
        body = _briefing_section_body(content, pattern)
        if body:
            total += sum(1 for tok in body.split() if _re.search(r"\w", tok))
    return total


def count_briefing_visible_words(content: str) -> int:
    """Wörter im optionalen Abschnitt „Sichtbare Änderung“ (0, wenn er fehlt)."""
    body = _briefing_section_body(content, _PO_BRIEFING_VISIBLE)
    return sum(1 for tok in body.split() if _re.search(r"\w", tok)) if body else 0


def check_briefing_content(content: str, max_words: "int | None" = None) -> "str | None":
    """Prüft den Briefing-TEXT auf Vollständigkeit und Länge. Fehlermeldung oder None.

    Bewusst rein textuell und ohne Workflow-Bezug, damit `set-briefing` (bei der
    Registrierung) und das Gate (bei der Freigabe) exakt dasselbe prüfen.
    `max_words` kommt von konfigurationskundigen Aufrufern
    (po_briefing_gate.max_words); ohne Angabe gilt `_PO_BRIEFING_MAX_WORDS`.
    """
    marker = find_placeholder(content)
    if marker:
        return f"PO-Briefing enthält noch einen Platzhalter ('{marker}') — nicht fertig."

    for section, pattern in PO_BRIEFING_SECTIONS:
        raw = _briefing_section_body(content, pattern)
        if raw is None:
            return f"PO-Briefing ohne Abschnitt '## {section}'."
        body = _re.sub(r"[\s\-*>]+", " ", raw).strip()
        if len(body) < _PO_BRIEFING_MIN_BODY:
            return f"PO-Briefing: Abschnitt '## {section}' ist leer bzw. zu dünn."

    limit = _PO_BRIEFING_MAX_WORDS if max_words is None else max_words
    words = count_briefing_words(content)
    if words > limit:
        return (
            f"Briefing zu lang ({words} Wörter, max {limit}) — "
            "po-briefer erneut dispatchen."
        )

    visible = count_briefing_visible_words(content)
    if visible > _PO_BRIEFING_VISIBLE_MAX_WORDS:
        return (
            f"Briefing: Abschnitt 'Sichtbare Änderung' zu lang ({visible} Wörter, "
            f"max {_PO_BRIEFING_VISIBLE_MAX_WORDS}) — po-briefer erneut dispatchen."
        )

    return None


_AMPEL_GREEN = ("gruen", "grün", "green")

_FENCE_OPEN_RE = _re.compile(r"^[ \t>]*(`{3,}|~{3,})")
# Markdown-Markup am Zeilenanfang: Einrueckung, Zitat, Listenpraefix, Ueberschrift,
# Hervorhebung. Danach beginnt eine Ampel-Zeile mit "Ampel" (+ Markup) ":".
_AMPEL_MARKUP_PREFIX_RE = _re.compile(r"^(?:[ \t>#_*+-]|\d+[.)][ \t])*")
_AMPEL_LINE_RE = _re.compile(r"^Ampel[ \t*_]*:", _re.IGNORECASE)


def _strip_hidden_markdown(text: str) -> str:
    """Code-Fences (``` / ~~~) und HTML-Kommentare samt Inhalt entfernen (#470 F004).

    Auch ungeschlossen bis Dateiende: ein offener Fence/Kommentar verbirgt alles
    dahinter. Zeilenweise; Kommentare duerfen inline und mehrzeilig sein.
    """
    out = []
    fence = None          # (zeichen, laenge) des offenen Fence
    in_comment = False
    for line in text.splitlines():
        if fence is not None:
            m = _FENCE_OPEN_RE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] \
                    and not line[m.end():].strip():
                fence = None
            continue
        kept = ""
        rest = line
        while rest:
            if in_comment:
                end = rest.find("-->")
                if end < 0:
                    rest = ""
                    break
                rest = rest[end + 3:]
                in_comment = False
                continue
            start = rest.find("<!--")
            if start < 0:
                kept += rest
                break
            kept += rest[:start]
            rest = rest[start + 4:]
            in_comment = True
        if not in_comment or kept.strip():
            m = _FENCE_OPEN_RE.match(kept)
            if m:
                fence = (m.group(1)[0], len(m.group(1)))
                continue
        out.append(kept)
    return "\n".join(out)


def _is_ampel_line(line: str) -> bool:
    """Zeile, die nach Entfernen von Markdown-Markup mit `Ampel:` beginnt (F004)."""
    stripped = _AMPEL_MARKUP_PREFIX_RE.sub("", line, count=1)
    return bool(_AMPEL_LINE_RE.match(stripped))


def parse_ampel(text) -> str:
    """Ampel des PO-Briefings: "green" oder "red" (#470). Wirft nie.

    Vorab werden Code-Fences und HTML-Kommentare entfernt (auch ungeschlossen):
    was gerendert nicht sichtbar ist, zaehlt nicht (F004).
    Gruen NUR, wenn es genau einen Abschnitt `## Ampel` gibt, dieser genau eine
    nicht-leere Zeile `Ampel: <wert>` enthaelt, im ganzen Text genau eine
    Ampel-Zeile steht (auch `**Ampel: x**`, `- Ampel: x`, `> Ampel: x` zaehlen)
    und `<wert>` (getrimmt, case-insensitiv) gruen/grün/green ist. Alles andere —
    rot, fehlend, doppelt, mehrzeilig, unklar — ist "red".
    """
    try:
        if not isinstance(text, str):
            return "red"
        import unicodedata
        text = _strip_hidden_markdown(unicodedata.normalize("NFC", text))
        heads = _re.findall(r"^#{2,3}[ \t]*Ampel\b[^\n]*$", text,
                            _re.IGNORECASE | _re.MULTILINE)
        if len(heads) != 1:
            return "red"
        if sum(1 for line in text.splitlines() if _is_ampel_line(line)) != 1:
            return "red"
        body = _briefing_section_body(text, r"Ampel\b")
        if body is None:
            return "red"
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        if len(lines) != 1:
            return "red"
        match = _re.fullmatch(r"Ampel[ \t]*:(.*)", lines[0], _re.IGNORECASE)
        if not match:
            return "red"
        return "green" if match.group(1).strip().lower() in _AMPEL_GREEN else "red"
    except Exception:
        return "red"


def po_briefing_max_words(cfg: "dict | None" = None) -> int:
    """Konfigurierte Wortgrenze (po_briefing_gate.max_words) oder Default.

    Lenient: fehlende/kaputte Konfiguration oder ein unbrauchbarer Wert → Default.
    """
    if cfg is None:
        try:
            from config_loader import load_config
            config = load_config()
            cfg = config.get("po_briefing_gate", {}) if isinstance(config, dict) else {}
        except Exception:
            cfg = {}
    value = cfg.get("max_words") if isinstance(cfg, dict) else None
    if isinstance(value, bool):
        return _PO_BRIEFING_MAX_WORDS
    try:
        value = int(value)
    except (TypeError, ValueError):
        return _PO_BRIEFING_MAX_WORDS
    return value if value > 0 else _PO_BRIEFING_MAX_WORDS


def _check_po_briefing(data: dict, config: "dict | None" = None) -> "str | None":
    """Enforce an independent PO briefing at spec approval (Phase 3→4).

    Returns an error message if no current, complete briefing is registered,
    otherwise None. Lenient in the same spirit as `_check_adr`: missing config,
    missing/unreadable spec or a disabled gate all return None.
    """
    # 1. Kill-switch — only an explicit enabled: False disables the gate.
    #    `config` von aussen (auto-approve, #470 F002): nur die wirksame Config,
    #    nie settings.local.json. Ohne Angabe wie bisher load_config().
    cfg = {}
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        if isinstance(config, dict):
            cfg = config.get("po_briefing_gate", {}) or {}
        if isinstance(cfg, dict) and cfg.get("enabled") is False:
            return None
    except Exception:
        cfg = {}  # Config load failure → feature stays ON (lenient)

    # 2. Fast-Track: per Default kein Briefing (dort gibt es weder spec-writer
    #    noch Validator-Agenten). Abschaltbar via skip_fast_track: false.
    #    Im Auto-Modus gilt die Ausnahme nicht: das Briefing traegt die Ampel,
    #    ohne Briefing keine Freigabe-Grundlage (#470).
    skip_fast = True
    if isinstance(cfg, dict) and cfg.get("skip_fast_track") is False:
        skip_fast = False
    if skip_fast and autonomy_mode() == "auto":
        skip_fast = False
    if skip_fast and data.get("workflow_type") == "feature-fast":
        return None

    # 3. Ohne Spec kein Briefing-Gate (ein anderes Gate greift dann zuerst).
    spec_content = _read_spec_content(data)
    if spec_content is None:
        return None

    hint = (
        " → po-briefer-Agent laufen lassen (/30-write-spec Step 3b), "
        "danach: workflow.py set-briefing <pfad>"
    )

    # 4. Registrierung im State
    entry = data.get("po_briefing")
    if not isinstance(entry, dict) or not entry.get("file"):
        return "Kein unabhängiges PO-Briefing registriert" + hint
    # F010: nur regulaere Datei ≤ 256 KiB (kein FIFO/Device — sonst haengt die Freigabe).
    try:
        briefing = _read_briefing_file(_worktree_first_path(entry["file"]))
    except Exception:
        briefing = None
    if briefing is None:
        return f"PO-Briefing '{entry['file']}' nicht lesbar oder nicht vorhanden" + hint

    # 5. Inhalt + Länge
    content_err = check_briefing_content(briefing, po_briefing_max_words(cfg))
    if content_err:
        return content_err + hint

    # 6. Aktualität: das Briefing muss zu DIESER Spec-Fassung gehören. Sonst
    #    gibt der PO ein Briefing frei, das eine zwischenzeitlich umgeschriebene
    #    Spec beschreibt — das Gate wäre eine Attrappe.
    #    #439: bevorzugt der Teil-Hash (nur der freigegebene Teil); fehlt er
    #    (Legacy-Briefing), gilt der Gesamt-Hash.
    frozen = entry.get("spec_frozen_sha256")
    if frozen:
        stale = frozen != frozen_spec_sha256(spec_content)
    else:
        stored = entry.get("spec_sha256")
        stale = bool(stored) and stored != spec_sha256(spec_content)
    if stale:
        return (
            "PO-Briefing ist veraltet — die Spec wurde nach dem Briefing geändert."
            + hint
        )

    return None


# --- Spec-Inhaltspruefung des CI-Gates, lokal bei der Freigabe (#521) -------

# Pflicht-Sektionen einer Spec: (Name fuer Meldungen, Regex fuer die Ueberschrift).
SPEC_REQUIRED_SECTIONS = (
    ("Scope", r"Scope"),
    ("Definition of Done", r"(?:Definition\s+of\s+Done|DoD)"),
    ("Acceptance Criteria", r"Acceptance\s+Criteria"),
    ("Test Plan", r"Test\s*Plan"),
)


def check_spec_content(content: str) -> "list[str]":
    """Prueft den Spec-TEXT wie das CI-Gate. Liste der Befunde (leer = in Ordnung).

    Eine Regel, zwei Aufrufer: `scripts/ci_spec_gate.py` setzt den Pfad davor,
    die Freigabe (`_check_spec_content`) verbindet die Befunde zu einer Meldung.
    """
    from hook_utils import extract_ac_entries

    findings = []
    for label, pattern in SPEC_REQUIRED_SECTIONS:
        if _briefing_section_body(content, pattern) is None:
            findings.append(f"Pflicht-Sektion '## {label}' fehlt.")

    marker = find_placeholder(content)
    if marker:
        findings.append(f"enthält noch einen Platzhalter ('{marker}').")

    if _briefing_section_body(content, r"Acceptance\s+Criteria") is not None:
        entries = extract_ac_entries(content)
        if not entries:
            findings.append(
                "'## Acceptance Criteria' ohne AC-N-Einträge "
                "(Format: '- **AC-1:** Given ... / When ... / Then ...')."
            )
        for label, desc, _raw in entries:
            if len(desc.strip()) < 30:
                findings.append(
                    f"{label} ist zu knapp ({len(desc.strip())} Zeichen, ≥ 30 nötig)."
                )

    adr_err = check_adr_content(content)
    if adr_err:
        findings.append(adr_err)
    return findings


def _ci_checked_spec_rel(spec_file: str) -> "str | None":
    """Relativer Spec-Pfad, wenn das CI-Gate diese Spec prueft, sonst None.

    Wie `ci_spec_gate._is_spec`/`_is_fast_spec`: unter docs/specs/, Endung .md,
    nicht _template.md, nicht docs/specs/fast/. Absolute Pfade zaehlen relativ
    zur Worktree- bzw. Projekt-Wurzel.
    """
    import posixpath
    raw = str(spec_file).replace("\\", "/")
    if Path(raw).is_absolute():
        rel = None
        for root in (_worktree_root_if_any(), find_project_root()):
            if root is None:
                continue
            for a, b in ((Path(raw), root), (Path(raw).resolve(), root.resolve())):
                try:
                    rel = a.relative_to(b).as_posix()
                    break
                except ValueError:
                    continue
            if rel is not None:
                break
        if rel is None:
            return None
    else:
        rel = raw
    rel = posixpath.normpath(rel)
    if (not rel.startswith("docs/specs/") or not rel.endswith(".md")
            or Path(rel).name == "_template.md" or rel.startswith("docs/specs/fast/")):
        return None
    return rel


def _check_spec_content(data: dict, config: "dict | None" = None) -> "str | None":
    """CI-Spec-Gate lokal bei der Freigabe (#521). Meldung oder None.

    Lenient wie `_check_adr`: Kill-Switch `ci_spec_gate.enabled: false`, eine
    Spec, die die CI nicht prueft, oder eine fehlende/unlesbare Spec ergeben
    None. Ein Config-Fehler laesst die Pruefung an. Den ADR-Befund meldet
    `_check_adr` schon, solange das ADR-Gate aktiv ist.
    """
    adr_gate_on = True
    try:
        if config is None:
            from config_loader import load_config
            config = load_config()
        if isinstance(config, dict):
            ci_cfg = config.get("ci_spec_gate", {})
            if isinstance(ci_cfg, dict) and ci_cfg.get("enabled") is False:
                return None
            adr_cfg = config.get("adr_gate", {})
            if isinstance(adr_cfg, dict) and adr_cfg.get("enabled") is False:
                adr_gate_on = False
    except Exception:
        pass  # Config load failure → Pruefung bleibt an (lenient)

    spec_file = data.get("spec_file")
    if not spec_file or _ci_checked_spec_rel(spec_file) is None:
        return None
    content = _read_spec_content(data)
    if content is None:
        return None

    findings = check_spec_content(content)
    if adr_gate_on:
        adr_err = check_adr_content(content)
        findings = [f for f in findings if f != adr_err]
    if not findings:
        return None
    return "Spec besteht das CI-Spec-Gate nicht: " + " | ".join(findings)


# --- Phase Transition Validation ---

def _not_approved_msg() -> str:
    """Blockade-Meldung mit den TATSAECHLICH konfigurierten Freigabe-Phrasen.

    Die Meldung nannte fest verdrahtet 'approved' (Issue #90). `approval_phrases`
    ist über openspec.yaml konfigurierbar, und Projekte nutzen das — die Meldung
    nannte dort also ein Wort, das gar nicht das vereinbarte war, und verschwieg
    das vereinbarte. Zusammen mit der Phasenbindung, der eigentlichen Falle, ist
    der Nutzer sonst auf Raten angewiesen und greift zu
    `set-field spec_approved true` — genau dem Anti-Pattern, das das Gate
    verhindern soll.
    """
    base = "Spec not approved"
    try:
        from config_loader import get_approval_phrases
        phrases = [str(p).strip() for p in get_approval_phrases() if str(p).strip()]
    except Exception:
        phrases = []
    if phrases:
        base += " — user must say one of: " + ", ".join(phrases)
    else:
        base += " — user must say one of the configured approval phrases"
    return base + " (wirkt nur in phase3_spec)"


def _final_loc(data: dict) -> "tuple[int, int] | None":
    """Zeilenbudget seit der Phase-8-Basis (#250 B) entfaellt mit dem Adversary-Gate (#1712)."""
    return None


# --- Commands ---


def _claim_ctx(data: dict) -> "tuple[object, dict, str] | None":
    """(Modul, Einstellungen, Issue) wenn die Registrierung fuer `data` gilt, sonst None."""
    try:
        import issue_claim
        cfg = issue_claim.settings()
        if not cfg["enabled"]:
            return None
        issue = workflow_issue_number(data)
        return (issue_claim, cfg, issue) if issue else None
    except Exception:
        return None


def _claim_release(data: dict, name: str) -> None:
    """Eintrag am Issue freigeben (`ship-status done|skipped`, `abandon`). Fail-open."""
    ctx = _claim_ctx(data)
    claim = data.get("issue_claim")
    if ctx is None or not isinstance(claim, dict):
        return
    status = claim.get("status")  # F001: pending mit ID kann am Issue aktiv stehen
    if not (status == "aktiv" or (status == "pending" and claim.get("comment_id"))):
        return
    mod, cfg, issue = ctx
    new_claim, error = mod.release(claim, name, data.get("current_phase", ""), cfg=cfg)
    data["issue_claim"] = new_claim
    if error:
        print(f"⚠ WARNUNG: Eintrag an Issue #{issue} nicht freigegeben ({error}).",
              file=sys.stderr)


def cmd_claim(args: list[str]) -> None:
    """`claim <N> [--uebernehmen]`, `claim status [<N>]`, `claim freigeben [<N>]` (#1712)."""
    import claim_issue
    sys.exit(claim_issue.main(args))


def format_budget_question(exceeded: list) -> str:
    """Rueckfrage-Text zu Budget-Ueberschreitungen; leer ohne Ereignisse (#250, #341)."""
    return "\n".join(
        f"RÜCKFRAGE AN DEN PO: Stufe {event.get('stage')}: {event['metric']} "
        f"steht bei {event['value']}, Grenze {event['limit']}.\n"
        f"  Lege dem PO jetzt den Stand vor und frage: weiter, kleiner schneiden "
        f"oder abbrechen?"
        for event in exceeded or []
    )


def _as_count(value) -> int:
    """Zaehler aus dem State; fehlt oder kein int >= 0 -> 0 (#578)."""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return 0


# --- Benannter Phase-Skip und Abgleich (Issue #514) -------------------------
# `phase-skip` springt ueber phase5_tdd_red, wenn die Tests der Spec schon gruen
# sind. Die Beleg-Pruefung ist eine heuristische Huerde, kein Beweis; jeder Skip
# steht mit Grund, Beleg und sha256 im State und im Execution-Log.

SKIP_PHASE = "phase5_tdd_red"
_SKIP_PASSED_RE = _re.compile(r"\b\d+ passed\b")
_SKIP_OK_RE = _re.compile(r"^OK", _re.M)
_SKIP_RED_RE = _re.compile(r"failed|error", _re.I)


def _file_sha256(path: Path) -> "str | None":
    try:
        return _hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _green_text_problem(text: str) -> "str | None":
    """Inhalt eines Gruen-Belegs pruefen (#514): None, wenn er als gruen gilt."""
    if not (_SKIP_PASSED_RE.search(text) or _SKIP_OK_RE.search(text)):
        return "Beleg enthaelt weder `N passed` noch eine `OK`-Zeile"
    if _SKIP_RED_RE.search(text):
        return "Beleg enthaelt failed/error"
    return None


def _skip_evidence_intact(data: dict) -> bool:
    """Skip-Eintrag fuer phase5_tdd_red mit unveraenderter Beleg-Datei? (#514)"""
    for entry in data.get("phase_skips") or []:
        if not isinstance(entry, dict) or entry.get("phase") != SKIP_PHASE:
            continue
        rel, sha = entry.get("evidence"), entry.get("evidence_sha256")
        if not (isinstance(rel, str) and rel and isinstance(sha, str) and sha):
            continue
        path = _green_artifact_file(rel)
        if path is not None and _file_sha256(path) == sha:
            return True
    return False


def _phase_skips_log_lines(data: dict) -> "list[str]":
    """Block `phase_skips` fuer das Execution-Log (#514)."""
    skips = [e for e in data.get("phase_skips") or [] if isinstance(e, dict)]
    if not skips:
        return ["phase_skips: []"]
    lines = ["phase_skips:"]
    for entry in skips:
        lines.append(f"  - phase: {json.dumps(str(entry.get('phase', '')), ensure_ascii=False)}")
        for key in ("reason", "evidence", "at"):
            value = json.dumps(str(entry.get(key, "")), ensure_ascii=False)
            lines.append(f"    {key}: {value}")
    return lines


# Abgleich State gegen Wirklichkeit (#514): fail-open, nur im CLI, nie pro Prompt.
RECONCILE_GIT_TIMEOUT = 5
RECONCILE_GH_TIMEOUT = 10
_RECONCILE_UNKNOWN = "unbekannt"
# Laeuft der Hauptzweig voraus, ist in diesen Phasen /50-implement der Schritt.
_RECONCILE_AHEAD_FROM = ("phase4_approved", "phase5_tdd_red")
# Issue geschlossen und PR gemergt: lokaler Stand ist anderswo abgeschlossen (#755).
CLOSED_ELSEWHERE_COMMAND = "workflow.py closed-elsewhere"


def _reconcile_spec_in_main(root: Path, spec_file, base_ref: str = "origin/main") -> str:
    """Spec im Basiszweig (#876, Default origin/main)? `ja`/`nein`/`unbekannt` (git, 5 s)."""
    import subprocess
    if not isinstance(spec_file, str) or not spec_file:
        return _RECONCILE_UNKNOWN
    base = ["git", "-C", str(root)]
    try:
        ref = subprocess.run(base + ["rev-parse", "--verify", "-q", base_ref],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=RECONCILE_GIT_TIMEOUT)
        if ref.returncode != 0:
            return _RECONCILE_UNKNOWN
        res = subprocess.run(base + ["cat-file", "-e", f"{base_ref}:{spec_file}"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=RECONCILE_GIT_TIMEOUT)
    except Exception:
        return _RECONCILE_UNKNOWN
    return "ja" if res.returncode == 0 else "nein"


def _reconcile_pr_merged(root: Path, issue: "str | None") -> str:
    """Gemergter PR zur Issue-Nummer? `ja`/`nein`/`unbekannt` (gh, Timeout 10 s)."""
    import subprocess
    if not issue:
        return _RECONCILE_UNKNOWN
    try:
        res = subprocess.run(
            ["gh", "pr", "list", "--search", str(issue), "--state", "merged",
             "--json", "number,title,body", "--limit", "30"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RECONCILE_GH_TIMEOUT, cwd=str(root))
        if res.returncode != 0:
            return _RECONCILE_UNKNOWN
        prs = json.loads(res.stdout or "[]")
    except Exception:
        return _RECONCILE_UNKNOWN
    if not isinstance(prs, list):
        return _RECONCILE_UNKNOWN
    ref = _re.compile(rf"#{_re.escape(str(issue))}(?!\d)")
    hit = any(isinstance(p, dict) and ref.search(f"{p.get('title') or ''}\n{p.get('body') or ''}")
              for p in prs)
    return "ja" if hit else "nein"


def _reconcile_pr_any(root: Path, issue: "str | None") -> str:
    """Irgendein PR (offen, gemergt, geschlossen) zur Issue-Nummer? (#947, gh, Timeout 10 s)."""
    import subprocess
    if not issue:
        return _RECONCILE_UNKNOWN
    try:
        res = subprocess.run(
            ["gh", "pr", "list", "--search", str(issue), "--state", "all",
             "--json", "number,title,body", "--limit", "30"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RECONCILE_GH_TIMEOUT, cwd=str(root))
        if res.returncode != 0:
            return _RECONCILE_UNKNOWN
        prs = json.loads(res.stdout or "[]")
    except Exception:
        return _RECONCILE_UNKNOWN
    if not isinstance(prs, list):
        return _RECONCILE_UNKNOWN
    ref = _re.compile(rf"#{_re.escape(str(issue))}(?!\d)")
    hit = any(isinstance(p, dict) and ref.search(f"{p.get('title') or ''}\n{p.get('body') or ''}")
              for p in prs)
    return "ja" if hit else "nein"


def _reconcile_unshipped_commits(root: Path, issue: "str | None") -> str:
    """Commit mit `#N` im Betreff auf einem Zweig ausserhalb `origin/main`? (#947, git)."""
    import subprocess
    if not issue:
        return _RECONCILE_UNKNOWN
    base = ["git", "-C", str(root)]
    try:
        ref = subprocess.run(base + ["rev-parse", "--verify", "-q", "origin/main"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=RECONCILE_GIT_TIMEOUT)
        if ref.returncode != 0:
            return _RECONCILE_UNKNOWN
        res = subprocess.run(base + ["log", "--all", "--not", "origin/main", "--fixed-strings",
                                     f"--grep=#{issue}", "--format=%s"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=RECONCILE_GIT_TIMEOUT)
        if res.returncode != 0:
            return _RECONCILE_UNKNOWN
    except Exception:
        return _RECONCILE_UNKNOWN
    pat = _re.compile(rf"#{_re.escape(str(issue))}(?!\d)")
    return "ja" if any(pat.search(ln) for ln in res.stdout.splitlines()) else "nein"


def _unsecured_ahead(root: Path, ref: str) -> "bool | None":
    """Hat `ref` Commits ausserhalb `origin/main`? None bei Git-Fehler (#947)."""
    out = _git_out(root, "rev-list", "--count", ref, "--not", "origin/main")
    if out is None or not out.strip().isdigit():
        return None
    return int(out.strip()) > 0


def _reconcile_unsecured_work(root: Path, issue: "str | None") -> str:
    """Ungesicherte Arbeit im Projektordner? `ja`/`nein`/`unbekannt` (#947 Nacharbeit).

    `ja` bei (a) geaenderter tracked Datei, (b) ausgechecktem Zweig (auch main) mit
    Commits ausserhalb `origin/main`, (c) lokalem Zweig mit der Issue-Nummer als ganzer
    Zahl im Namen und Commits ausserhalb `origin/main`. Git-Fehler -> `unbekannt`."""
    if _git_out(root, "rev-parse", "--verify", "-q", "origin/main") is None:
        return _RECONCILE_UNKNOWN
    status = _git_out(root, "status", "--porcelain", "--untracked-files=no")
    refs = _git_out(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/")
    if status is None or refs is None:
        return _RECONCILE_UNKNOWN
    if status.strip():
        return "ja"
    branches = ["HEAD"]  # auch main/master: lokal voraus ist ungesichert
    if issue:
        pat = _re.compile(rf"(?<!\d){_re.escape(str(issue))}(?!\d)")
        branches += [b for b in refs.split() if pat.search(b)]
    for ref in branches:
        ahead = _unsecured_ahead(root, ref)
        if ahead is None:
            return _RECONCILE_UNKNOWN
        if ahead:
            return "ja"
    return "nein"


def _reconcile_issue_closed(root: Path, issue: "str | None") -> str:
    """Issue geschlossen? `ja`/`nein`/`unbekannt` (gh, Timeout 10 s, #755)."""
    import subprocess
    if not issue:
        return _RECONCILE_UNKNOWN
    try:
        res = subprocess.run(
            ["gh", "issue", "view", str(issue), "--json", "state"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RECONCILE_GH_TIMEOUT, cwd=str(root))
        if res.returncode != 0:
            return _RECONCILE_UNKNOWN
        state = (json.loads(res.stdout or "{}") or {}).get("state")
    except Exception:
        return _RECONCILE_UNKNOWN
    if not isinstance(state, str):
        return _RECONCILE_UNKNOWN
    return "ja" if state.upper() == "CLOSED" else "nein"


def _reconcile_tests_green(data: dict) -> str:
    """Tests gruen nur aus vorhandenen Belegen (Skip, test_output-Artefakt); fuehrt nichts aus."""
    if _skip_evidence_intact(data):
        return "ja"
    for art in data.get("test_artifacts") or []:
        if not (isinstance(art, dict) and art.get("type") == "test_output"
                and art.get("phase") in ("phase6_implement", "phase7_validate")):
            continue
        path = _green_artifact_file(str(art.get("path") or ""))
        try:
            if path is not None and _green_text_problem(path.read_text(errors="replace")) is None:
                return "ja"
        except OSError:
            continue
    return _RECONCILE_UNKNOWN


def reconcile_result(data: dict) -> dict:
    """Abgleich von State und Wirklichkeit mit Vorschlag (#514). Wirft nie."""
    root = find_project_root()
    phase = data.get("current_phase")
    from hook_utils import workflow_base_ref
    spec = _reconcile_spec_in_main(root, data.get("spec_file"), workflow_base_ref(data))
    pr = _reconcile_pr_merged(root, workflow_issue_number(data))
    issue_closed = _reconcile_issue_closed(root, workflow_issue_number(data))
    ahead = "ja" in (spec, pr)
    suggest_command = None
    if issue_closed == "ja" and pr == "ja":  # #755: anderswo abgeschlossen
        suggest_phase, suggest_step = phase, None
        suggest_command = CLOSED_ELSEWHERE_COMMAND
    elif ahead and phase in _RECONCILE_AHEAD_FROM:
        suggest_phase, suggest_step = "phase6_implement", "/50-implement"
    else:
        normal = dict(data)
        normal.pop("step_override", None)
        suggest_phase, suggest_step = phase, next_step(normal)
    return {"spec_in_main": spec, "pr_merged": pr, "tests_green": _reconcile_tests_green(data),
            "issue_closed": issue_closed, "main_ahead": ahead, "phase": phase,
            "suggest_phase": suggest_phase, "suggest_step": suggest_step,
            "suggest_command": suggest_command, "at": datetime.now().isoformat()}


def _adversary_results_summary(data: dict) -> str:
    """Verdicts aus `adversary_results` als JSON-Liste (#578); leer/fehlt -> []."""
    results = data.get("adversary_results")
    if not isinstance(results, list):
        return "[]"
    verdicts = [str(e.get("verdict")) for e in results
                if isinstance(e, dict) and e.get("verdict") is not None]
    return json.dumps(verdicts, ensure_ascii=False)


def _write_execution_log(data: dict, name: str, outcome: str = "success") -> Path:
    """Execution-Log fuer `data`/`name` schreiben (aus `cmd_write_log`, #691)."""
    log_dir = find_project_root() / ".claude" / "workflows" / "_log"
    log_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    log_file = log_dir / f"{date_str}_{name}.yaml"
    # `phase_log` ist die verlaessliche Quelle fuer besuchte Phasen (Issue #111):
    # Die Startphase eines Workflows taucht in `phase_transitions` nur als `from` auf,
    # nie als `to` — aus dem `to`-Feld gebaut galt `phase1_context` systematisch als
    # uebersprungen. `_log_phase_transition()` wird dagegen von jedem Codepfad gerufen.
    phases_visited = {
        e.get("phase") for e in data.get("phase_log", []) if isinstance(e, dict)
    }
    phases_visited.discard(None)
    phases_visited.add(data.get("current_phase", "phase0_idle"))
    phases_completed = [p for p in PHASES if p in phases_visited and p != "phase0_idle"]
    impl_idx = PHASES.index("phase6_implement")
    expected = PHASES[1:impl_idx + 1]
    phases_skipped = [p for p in expected if p not in phases_visited]
    # "nie gesetzt" != "explizit 0" (#278): beide Kennzahlen schreibt erst `stamp`.
    persisted = "adversary_findings_total" in data
    findings_total = data["adversary_findings_total"] if persisted else "unbekannt"
    files_changed = len(data.get("affected_files", [])) if persisted else "unbekannt"
    final = _final_loc(data)
    loc_delta = f"+{final[0]}" if final else data.get("loc_delta_current", "+0")
    lines = [
        f"workflow_id: {name}",
        f"project: {find_project_root().name}",
        f"completed_at: {datetime.now().isoformat()}",
        "phases_completed:",
    ] + [f"  - {p}" for p in phases_completed] + [
        "phases_skipped:",
    ] + [f"  - {p}" for p in phases_skipped] + _phase_skips_log_lines(data) + [
        f"override_used: {bool(data.get('adversary_ambiguous_override'))}",
        f"tdd_red_confirmed: {bool(data.get('red_test_done') or data.get('ui_test_red_done'))}",
        f"adversary_verdict: {data.get('adversary_verdict') or 'none'}",
        f"adversary_findings_total: {findings_total}",
        f"adversary_fix_loop_iterations: {data.get('fix_loop_iterations', 0)}",
        f"scope_files_changed: {files_changed}",
        f"scope_loc_delta: {loc_delta}",
        f"effort_budget_exceeded: {len(data.get('budget_events', []))}",
        f"agent_spawns: {_as_count(data.get('agent_spawns'))}",
        f"adversary_spawns: {_as_count(data.get('adversary_spawns'))}",
        f"adversary_results: {_adversary_results_summary(data)}",
        f"outcome: {outcome}",
    ]
    log_file.write_text("\n".join(lines) + "\n")
    return log_file


def _auftrag_mark_issue(data: dict, name: str) -> None:
    """#551: Issue im Auftrag abhaken; aendert weder Ausgabe noch Exit."""
    try:
        issue = workflow_issue_number(data) or workflow_issue_number({"name": name})
        if issue:
            auftrag_mark_done(find_project_root(), issue)
    except Exception:
        pass


def _remove_handoff_file(name: str) -> None:
    """Uebergabe-Datei des Workflows entfernen; gilt nur fuer laufende Workflows
    (#739, Abbruch-Pfad #752). Wirft nie."""
    try:
        import handoff_file
        handoff_file.remove_handoff(name)
    except Exception:
        pass


def _finalize_archive(data: dict, name: str, clear_active: bool = True) -> None:
    """Abschluss wie `complete` (#691): archivieren, Arbeitsdatei loeschen, Aktiv-Zeiger
    nur bei `clear_active` loeschen, dann Issue im Auftrag abhaken."""
    archive = _archive_dir()
    archive.mkdir(parents=True, exist_ok=True)
    _atomic_write(archive / f"{name}.json", data)
    wf_file = _workflow_file(name)
    if wf_file.exists():
        wf_file.unlink()
    _remove_handoff_file(name)
    _drop_pointers(name)  # #1031: auch bei clear_active=False
    if clear_active:
        link = _active_link()
        if link.is_symlink():
            link.unlink()
        _persist_env(None, clearing=name)
        _herdr("clear")
    _auftrag_mark_issue(data, name)


def _deploy_steps(value) -> "list[str]":
    """`deploy.<feld>` als Liste von Befehlen (String oder Liste von Strings)."""
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def _deploy_block() -> dict:
    """`deploy:`-Block der Projekt-Config, sonst {} (#81)."""
    try:
        from config_loader import load_config
        block = load_config().get("deploy") or {}
    except Exception:
        block = {}
    return block if isinstance(block, dict) else {}


def _deploy_config_steps(block: dict) -> "dict[str, list[str]]":
    """`deploy:`-Block als {command, verify, rollback} -> Befehlsliste (#81, #478)."""
    return {k: _deploy_steps(block.get(k)) for k in ("command", "verify", "rollback")}


def _deploy_is_configured(steps: dict) -> bool:
    """Deploy gilt als beschrieben, wenn `command` UND `verify` gesetzt sind."""
    return bool(steps.get("command") and steps.get("verify"))


def deploy_mode() -> str:
    """Deploy-Modus fuer den Plan (#510): "configured" | "unconfigured" | "off".

    "off" nur bei explizit `deploy.enabled: false`; "configured" nach der Regel
    aus #478 (`command` UND `verify`); jede Ausnahme -> "unconfigured".
    """
    try:
        block = _deploy_block()
        if block.get("enabled") is False:
            return "off"
        if _deploy_is_configured(_deploy_config_steps(block)):
            return "configured"
    except Exception:
        pass
    return "unconfigured"


def _ship_owner_record() -> "dict | None":
    """Besitzer-Vermerk der laufenden Sitzung (#1133); None ohne Kennung und PID."""
    import hook_utils
    owner = hook_utils._auftrag_owner_record(auftrag_owner_key())
    return owner if owner["key"] or owner["pid"] else None


def _ship_owner_is_own(owner) -> bool:
    """Gehoert der Vermerk zur laufenden Sitzung (#1133)? Gleiche Kennung oder gleicher
    Claude-Prozess samt Boot-Id (`same_claude_process`); leere Werte treffen nie."""
    import hook_utils
    if not isinstance(owner, dict):
        return False
    key = auftrag_owner_key()
    if key and str(owner.get("key") or "") == key:
        return True
    return hook_utils.same_claude_process(owner)


def _state_issue_nr(data) -> "str | None":
    """Vermerkte Issue-Nummer (#1133, wie `ship.py::_state_issue`): `issue_number`, sonst
    `issue`, sonst `issue_claim.issue`; nie aus dem Namen. Wirft nie."""
    if not isinstance(data, dict):
        return None
    claim = data.get("issue_claim")
    for raw in (data.get("issue_number"), data.get("issue"),
                claim.get("issue") if isinstance(claim, dict) else None):
        digits = str(raw or "").strip().lstrip("#")
        if _re.fullmatch(r"[0-9]+", digits) and int(digits) > 0:
            return str(int(digits))
    return None


def _ship_branch() -> str:
    """Git-Zweig im cwd (#1133); "" auf `main`/`master`, losgeloest oder ohne Git."""
    branch = (_git_out(Path.cwd(), "symbolic-ref", "--short", "-q", "HEAD") or "").strip()
    return "" if branch in ("main", "master") else branch


def _ship_branch_match(data: dict, branch: str) -> int:
    """Wie `ship.py::_branch_match` (#789): 2 = Name, 1 = vermerkte Issue-Nummer, 0 = nicht."""
    name = str(data.get("name") or "")
    if name and (branch in (name, f"worktree-{name}") or branch.endswith(f"/{name}")):
        return 2
    issue = _state_issue_nr(data)
    if issue and _re.search(rf"(?<![0-9]){issue}(?![0-9])", branch):
        return 1
    return 0


def _ship_fallback_target() -> "tuple[Path, dict, str] | None":
    """Eigener archivierter Workflow mit nicht abgeschlossener Auslieferung (#612, #1133).

    `complete` archiviert den Workflow, bevor Push, PR und CI durch sind;
    `ship-status` ohne Nummer muss ihn trotzdem noch finden — auch nach einem
    `failed`, damit ein erneuter `ship.py`-Lauf den Stand weiterfuehrt (F001).
    Eigen (#1133): passt zum Git-Zweig (Name vor Issue-Nummer, geht vor), sonst
    Besitzer-Vermerk der laufenden Sitzung; je Stufe der juengste. Fremde nie.
    """
    folder = _archive_dir()
    if not folder.is_dir():
        return None
    hits = []
    for f in folder.glob("*.json"):
        try:
            data = _read_workflow(f)
        except (Exception, SystemExit):
            continue
        if isinstance(data, dict) and data.get("ship_status") in SHIP_PENDING_VALUES:
            hits.append((f.stat().st_mtime, f, data))
    branch = _ship_branch() if hits else ""
    own = [(_ship_branch_match({"name": f.stem, **d}, branch) if branch else 0, m, f, d)
           for m, f, d in hits]
    own = [t for t in own if t[0]] or [
        (0, m, f, d) for m, f, d in hits if _ship_owner_is_own(d.get("ship_owner"))]
    if not own:
        return None
    _, _, path, data = max(own, key=lambda t: (t[0], t[1]))
    return path, data, data.get("name") or path.stem


def cmd_ship_status(args: list[str]) -> None:
    """`ship-status <running|done|failed|skipped> [<issue-nr|name>] [--note <Text>]` (#612).

    Setzt `ship_status`/`ship_at` (und `ship_note`) im Workflow-State — ohne
    zweites Argument im aktiven Workflow, ersatzweise im eigenen archivierten
    mit offener Auslieferung (Zweig oder Besitzer-Vermerk, #1133), sonst im
    laufenden oder archivierten Treffer.
    Solange der Stand `open`/`running`/`failed` ist, zeigen Plan, Fusszeile und
    Seitenleiste ⏳ bzw. ❗ statt ✅. Rein informativ, keine Gate-Wirkung.
    `scripts/ship.py` ruft den Befehl selbst auf.
    """
    split = _split_note_arg(args)
    rest, note = split if split is not None else ([], None)
    if not rest or rest[0] not in SHIP_STATUS_VALUES:
        print("Usage: workflow.py ship-status <running|done|failed|skipped> [<issue-nr|name>]"
              " [--note <Text>]", file=sys.stderr)
        sys.exit(1)
    value = rest[0]
    is_active = False
    if len(rest) > 1:
        path, data, name = _status_target(rest[1])
        is_active = name == _active_name_quiet()
    else:
        try:
            data, name = _read_active()
            path = _workflow_file(name)
            is_active = True
        except SystemExit:
            found = _ship_fallback_target()
            if found is None:
                print("KEIN aktiver Workflow und kein archivierter mit offener Auslieferung"
                      " — Issue-Nummer oder Name angeben.", file=sys.stderr)
                sys.exit(1)
            path, data, name = found
    data = _ship_write(path, data, name, value, " ".join((note or "").split()))
    try:  # Seitenleiste zeigt den neuen Stand, fail-open (wie `waiting`, #555)
        _herdr("report", {"name": name, **data})
    except Exception:
        pass
    print(f"SHIP_STATUS={value} ({name})")
    if value in ("done", "skipped"):
        _ship_finalize(path, data, name, is_active)


def _ship_write(path: Path, data: dict, name: str, value: str, note: str) -> dict:
    """`ship_status`/`ship_at`/`ship_note` schreiben (#612), unter der Sperre (#859).

    Bei done/skipped zuerst `_claim_release` (Netz, #461) auf `data`, ausserhalb der
    Sperre; nur ein dabei geaenderter `issue_claim` ersetzt den der Platte.
    Rueckgabe: frischer Stand."""
    from datetime import timezone
    import copy
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    before = copy.deepcopy(data.get("issue_claim"))
    if value in ("done", "skipped"):
        _claim_release(data, name)  # #461: Ende der Auslieferung gibt das Issue frei
    claim = data.get("issue_claim")
    changed = claim != before
    owner = _ship_owner_record()  # #1133: jeder Lauf vermerkt die laufende Sitzung

    def apply(fresh: dict) -> None:
        fresh["ship_status"] = value
        fresh["ship_at"] = at
        if owner:
            fresh["ship_owner"] = owner
        if note:
            fresh["ship_note"] = note
        else:
            fresh.pop("ship_note", None)
        if changed:
            fresh["issue_claim"] = claim
        if value in ("done", "skipped"):  # #1011: Auslieferung fertig, Wartevermerk erledigt
            for key in ("waiting_on", "waiting_until", "waiting_at"):
                fresh.pop(key, None)

    return _patch_state(path, apply)


def _ship_finalize(path: Path, data: dict, name: str, is_active: bool) -> None:
    """#691: Auslieferung fertig -> Workflow in Phase 8 abschliessen, fail-open.

    Archiviertes Ziel: nur abhaken (idempotent). Laufendes Ziel in
    `phase8_complete`: Log falls fehlend, archivieren, abhaken, `ARCHIVED=<name>`.
    Sonst nichts. Fehler aendern weder Ausgabe noch Exit-Code."""
    try:
        if path.parent.resolve() == _archive_dir().resolve():
            _auftrag_mark_issue(data, name)
            return
        if data.get("current_phase") != "phase8_complete":
            return
        log_dir = find_project_root() / ".claude" / "workflows" / "_log"
        if not (log_dir.is_dir() and any(log_dir.glob(f"*_{name}.yaml"))):
            _write_execution_log(data, name)
        _finalize_archive(data, name, clear_active=is_active)
        print(f"ARCHIVED={name}")
    except (Exception, SystemExit):
        pass


def _deploy_status_target(ref: str) -> "Path | None":
    """Workflow-Datei zu Issue-Nummer oder Name (#510): erst laufend, dann Archiv.

    Eine im Zustand vermerkte Nummer (#1133) geht der Nummer im Namen vor."""
    ref = ref.lstrip("#")
    pat = _re.compile(rf"(^|[-_]){_re.escape(ref)}([-_]|$)") if ref.isdigit() else None

    def hit(f: Path) -> bool:
        if f.stem == ref:
            return True
        if pat is None:
            return False
        try:
            nr = _state_issue_nr(read_state_json(f))
        except Exception:
            nr = None
        return nr == (ref.lstrip("0") or "0") if nr else bool(pat.search(f.stem))

    def hits(folder: Path) -> "list[Path]":
        if not folder.is_dir():
            return []
        return [f for f in folder.glob("*.json") if hit(f)]

    running = sorted(hits(_workflows_dir()))
    if running:
        return _pick_running_target(running, ref)
    archived = hits(_archive_dir())
    if archived:
        return max(archived, key=lambda f: f.stat().st_mtime)  # juengster gewinnt
    return None


def _active_name_quiet() -> "str | None":
    """Name des aktiven Workflows oder None, ohne Abbruch und ohne Meldung."""
    import contextlib
    import io
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return _read_active()[1]
    except (Exception, SystemExit):
        return None


def _pick_running_target(running: "list[Path]", ref: str) -> Path:
    """Rangfolge unter laufenden Treffern (#647/#648 Nebenbefund): exakter Name,
    aktiver Workflow, nicht phase8_complete, dann juengster nach mtime."""
    exact = [f for f in running if f.stem == ref]
    if exact:
        return exact[0]
    if len(running) == 1:
        return running[0]
    active = _active_name_quiet()
    for f in running:
        if active and f.stem == active:
            return f

    def open_(f: Path) -> bool:
        try:
            return read_state_json(f).get("current_phase") != "phase8_complete"
        except Exception:
            return False

    candidates = [f for f in running if open_(f)] or running
    return max(candidates, key=lambda f: f.stat().st_mtime)


def _split_note_arg(args: list[str]) -> "tuple[list[str], str | None] | None":
    """`--note <Grund>` aus den Argumenten loesen (#561): (Rest, Text oder None);
    `--note` ohne folgendes Argument -> None."""
    if "--note" not in args:
        return list(args), None
    idx = args.index("--note")
    if idx + 1 >= len(args):
        return None
    return args[:idx] + args[idx + 2:], args[idx + 1]


def _status_target(ref: "str | None") -> "tuple[Path, dict, str]":
    """Ziel fuer deploy-status/waiting/endstate (#510, #550): ohne `ref` der aktive
    Workflow, sonst laufend oder (juengster) archivierter Treffer; kein Treffer -> Exit 1."""
    if ref is None:
        data, name = _read_active()
        return _workflow_file(name), data, name
    path = _deploy_status_target(ref)
    if path is None:
        print(f"KEIN Workflow fuer '{ref}' (laufend oder im Archiv).", file=sys.stderr)
        sys.exit(1)
    data = _read_workflow(path)
    return path, data, data.get("name") or path.stem


def deploy_autonomous() -> bool:
    """`deploy.autonomous: true` in der Projekt-Config (#550); jede Ausnahme -> False.

    In einer Worktree-Sitzung gilt der gemergte Stand (#707), siehe
    `_merged_deploy_autonomous`; sonst wie bisher der Haupt-Ordner.
    """
    try:
        merged = _merged_deploy_autonomous() if _in_worktree_session() else None
        if merged is not None:
            return merged
        return _deploy_block().get("autonomous") is True
    except Exception:
        return False


def _in_worktree_session() -> bool:
    """True, wenn CLAUDE_PROJECT_DIR oder das cwd in einem Git-Worktree liegt (#707)."""
    from hook_utils import find_main_repo_from_worktree
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    if env_dir and find_main_repo_from_worktree(Path(env_dir)) is not None:
        return True
    return _worktree_root_if_any() is not None


def _git_out(main: Path, *args: str) -> "str | None":
    """stdout eines lesenden git-Aufrufs im Haupt-Ordner, None bei Fehler (#707)."""
    import subprocess
    try:
        res = subprocess.run(["git", "-C", str(main), *args], capture_output=True,
                             text=True, timeout=5, stdin=subprocess.DEVNULL)
    except Exception:
        return None
    return res.stdout if res.returncode == 0 else None


def _merged_deploy_autonomous() -> "bool | None":
    """`deploy.autonomous` aus dem gemergten Stand fuer Worktrees (#707, #885).

    Grenzen kommen aus dem Haupt-Ordner (#153); ein Zweig kann sich also nichts
    selbst erlauben. Damit ein bereits gemergtes `autonomous: true` sofort wirkt,
    obwohl der Haupt-Ordner hinterherhinkt, zaehlt hier der Stand von
    `refs/remotes/origin/HEAD`, fehlt dieser Verweis, der von `origin/main`,
    ersatzweise `origin/master` — aber nur, wenn die Config im Haupt-Ordner nicht
    eigens geaendert ist. Quelle ist `config_loader.merged_config_text` (#885);
    None dort -> None, der Aufrufer nimmt dann den Haupt-Ordner-Wert.
    """
    import config_loader
    text = config_loader.merged_config_text(config_loader.find_project_root())
    if text is None or config_loader.yaml is None:
        return None
    data = config_loader.yaml.safe_load(text) or {}
    block = data.get("deploy") if isinstance(data, dict) else None
    return isinstance(block, dict) and block.get("autonomous") is True


def cmd_close_self(args: list[str]) -> None:
    """`close-self [--same] [--delay N] [--dry-run]` (#1574): eigene Sitzung schliessen."""
    import selbst_schliessen
    sys.exit(selbst_schliessen.main(args))


def cmd_melden(args: list[str]) -> None:
    """`melden <Adresse> "<Text>"` (#1593): Meldung an eine Sitzung, auch auf anderem Rechner."""
    import melden
    sys.exit(melden.main(args))


def _own_pr_state(root: Path, note) -> "str | None":
    """#984: Zustand des in `ship_note` genannten PR (`PR <N>`, scripts/ship.py).

    None ohne PR-Nummer; `unbekannt` bei Fehler oder unklarer Auskunft."""
    import subprocess
    m = _re.match(r"PR (\d+)\b", note) if isinstance(note, str) else None
    if not m:
        return None
    try:
        res = subprocess.run(["gh", "pr", "view", m.group(1), "--json", "state"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=RECONCILE_GH_TIMEOUT, cwd=str(root))
        state = (json.loads(res.stdout or "{}") or {}).get("state") if res.returncode == 0 else None
    except Exception:
        state = None
    return state if state in ("OPEN", "MERGED", "CLOSED") else _RECONCILE_UNKNOWN


def _endstate_outcome(root: Path, issue: "str | None",
                      data: "dict | None" = None) -> "tuple[str, str] | None":
    """Ausgang des Abgleichs: (ship_status, Notiz) oder None (unveraendert).

    #984: zuerst der eigene PR aus `ship_note`: offen/unklar -> None, gemergt bei
    `failed` -> done (auch bei wieder offenem Issue). #927: Issue zu und PR gemergt
    -> done. #947: Issue zu, kein PR zur Nummer, kein Commit `#N` ausserhalb
    `origin/main` und keine ungesicherte Arbeit -> skipped. Jedes `unbekannt` -> None."""
    own = _own_pr_state(root, (data or {}).get("ship_note"))
    if own in ("OPEN", _RECONCILE_UNKNOWN):
        return None
    if own == "MERGED" and (data or {}).get("ship_status") == "failed":
        return "done", "Abgleich: eigener PR gemergt"
    if _reconcile_issue_closed(root, issue) != "ja":
        return None
    merged = _reconcile_pr_merged(root, issue)
    if merged == "ja":
        return "done", "Abgleich: Issue geschlossen, PR gemergt"
    if merged != "nein" or _reconcile_pr_any(root, issue) != "nein":
        return None
    if _reconcile_unshipped_commits(root, issue) != "nein":
        return None
    if _reconcile_unsecured_work(root, issue) != "nein":  # #947: nie ungesicherte Arbeit
        return None
    return "skipped", "Abgleich: Issue geschlossen, kein PR"


def _endstate_reconcile(path: Path, data: dict, name: str, is_active: bool) -> "tuple[Path, dict]":
    """#927: offene Auslieferung gegen die Wirklichkeit abgleichen (Issue zu, PR gemergt).

    Nur in phase8_complete oder archiviert und nur bei `_ship_pending`; sonst
    unveraendert. Ausgang aus `_endstate_outcome` (done, #947 auch skipped):
    schreiben, abschliessen, Wartevermerk leeren.
    Fail-open: jede Ausnahme liefert den unveraenderten Stand."""
    try:
        archived = path.parent == _archive_dir()
        if not _ship_pending(data) or not (archived or data.get("current_phase") == "phase8_complete"):
            return path, data
        root = find_project_root()
        issue = workflow_issue_number(data)
        outcome = _endstate_outcome(root, issue, data)
        if outcome is None:
            return path, data
        data = _ship_write(path, dict(data), name, *outcome)
        _ship_finalize(path, data, name, is_active)
        if not archived and (_archive_dir() / path.name).exists():
            path = _archive_dir() / path.name
        data = dict(_read_workflow(path))
        if data.get("waiting_on"):
            data = _patch_state(path, lambda fresh: fresh.pop("waiting_on", None))
        return path, data
    except (Exception, SystemExit):
        return path, data


SHIP_SWEEP_LIMIT = 20
SHIP_SWEEP_RUNNING_MIN_AGE = 3600  # #984: doppelter Standard-Timeout von scripts/ship.py


def _ship_at_ts(data: dict) -> "float | None":
    """`ship_at` als Zeitstempel (Sekunden), None wenn fehlend oder unlesbar."""
    try:
        return _parse_time(data["ship_at"]).timestamp() if data.get("ship_at") else None
    except Exception:
        return None


def _ship_sweep_candidates() -> "list[tuple[Path, dict, str]]":
    """Offene Auslieferungen (#984: open, running, failed) in phase8_complete oder
    archiviert, neueste `ship_at` zuerst (ohne zuletzt), hoechstens SHIP_SWEEP_LIMIT.

    `running` erst, wenn `ship_at` aelter als 3600 s ist oder fehlt (Wettlauf mit ship.py)."""
    found = []
    now = datetime.now().timestamp()
    for folder in (_workflows_dir(), _archive_dir()):
        for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            try:
                data = dict(_read_workflow(path))
            except (Exception, SystemExit):
                continue
            archived = folder == _archive_dir()
            if data.get("ship_status") not in SHIP_PENDING_VALUES or \
                    not (archived or data.get("current_phase") == "phase8_complete"):
                continue
            at = _ship_at_ts(data)
            if data.get("ship_status") == "running" and at is not None and \
                    now - at < SHIP_SWEEP_RUNNING_MIN_AGE:
                continue
            found.append((at, path, data))
    found.sort(key=lambda c: (c[0] is None, -(c[0] or 0)))
    return [(path, data, path.stem) for _, path, data in found[:SHIP_SWEEP_LIMIT]]


SHIP_SWEEP_STALE_AGE = 24 * 3600  # #1038: Ruhefrist fuer liegen gebliebene phase7-Staende
_STALE_TIME_KEYS = ("ship_at", "last_updated", "waiting_at")


def _stale_quiet_enough(data: dict, now: float) -> bool:
    """#1038: juengste Zeit aus ship_at/last_updated/waiting_at >= 24 h alt.
    Unlesbare oder gar keine Zeit -> False."""
    stamps = []
    for key in _STALE_TIME_KEYS:
        if data.get(key) is None:
            continue
        try:
            stamps.append(_parse_time(data[key]).timestamp())
        except Exception:
            return False
    return bool(stamps) and now - max(stamps) >= SHIP_SWEEP_STALE_AGE


def _session_locked(name: str, issue: "str | None") -> bool:
    """#1038: lebender Sitzungs-Lock zu Name oder Issue (auch Komma-Liste) oder
    unlesbare Lock-Datei -> True. Liest nur, loescht nichts; Fehler -> True."""
    try:
        import session_singleton_guard as guard
        folder = guard._locks_dir()
        now = time.time()
        names = sorted(os.listdir(folder)) if folder.exists() else []  # Fehler -> gesperrt
        for f in (folder / n for n in names if n.endswith(".json")):
            entry = guard._read_lock(f)
            if entry is None:
                return True
            if not guard._is_alive(entry, now):
                continue
            issues = [s.strip().lstrip("#") for s in str(entry.get("issue") or "").split(",")]
            if entry.get("workflow") == name or (issue and issue in issues):
                return True
        return False
    except Exception:
        return True


def _stale_shipped_candidates(active: "str | None") -> "list[tuple[Path, dict, str, str]]":
    """#1038: laufende phase7-Staende mit `ship_status: done`, Ruhefrist vorbei,
    nicht aktiv, ohne lebenden Lock und mit Issue-Nummer (nur lokale Pruefungen)."""
    found = []
    now = datetime.now().timestamp()
    folder = _workflows_dir()
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            data = dict(_read_workflow(path))
            name = path.stem
            issue = workflow_issue_number(data)
            if _stale_local_ok(data, name, active, now):
                found.append((path, data, name, str(issue)))
        except (Exception, SystemExit):
            continue
    return found


def _stale_local_ok(data: dict, name: str, active: "str | None", now: float) -> bool:
    """#1038: lokale Bedingungen 1 bis 5 (Phase, done, Ruhefrist, nicht aktiv, kein Lock)."""
    issue = workflow_issue_number(data)
    return data.get("current_phase") == "phase7_validate" and \
        data.get("ship_status") == "done" and name != active and bool(issue) and \
        _stale_quiet_enough(data, now) and not _session_locked(name, str(issue))


def _stale_shipped_settled(root: Path, data: dict, issue: str) -> bool:
    """#1038: Issue geschlossen und PR gemergt (eigener PR aus ship_note, sonst
    gemergter PR zum Issue und kein `#N`-Commit ausserhalb origin/main)."""
    if _reconcile_issue_closed(root, issue) != "ja":
        return False
    note = data.get("ship_note")
    own = _own_pr_state(root, note)
    if own is not None:
        return own == "MERGED"
    if isinstance(note, str) and _re.search(r"\bPR\s*#?\s*\d+", note, _re.I):
        return False  # PR-Nummer in anderer Schreibweise: nicht raten (Gegenpruefung F002)
    return _reconcile_pr_merged(root, issue) == "ja" and \
        _reconcile_unshipped_commits(root, issue) == "nein"


def _close_stale_shipped(data: dict, name: str) -> None:
    """#1038: Log `shipped-unverified`, Wartevermerk leeren, archivieren ohne
    phase8 und ohne den Aktiv-Zeiger anzufassen."""
    data = dict(data)
    for key in ("waiting_on", "waiting_until", "waiting_at"):
        data.pop(key, None)
    _write_execution_log(data, name, outcome="shipped-unverified")
    _finalize_archive(data, name, clear_active=False)


def _close_if_unchanged(path: Path, data: dict, name: str) -> int:
    """#1038 (Gegenpruefung F001): unter `_state_lock` frisch lesen; nur wenn der Stand
    der vor den Netzabfragen gelesenen Kopie gleicht und die lokalen Bedingungen
    (auch Aktiv-Zeiger und Locks) weiter gelten, abschliessen. 1 bei Abschluss, sonst 0.
    Log, Archiv und Loeschen sperren selbst nicht (Sperre nicht reentrant)."""
    with _state_lock(path):
        if dict(_read_workflow(path)) != data:
            return 0
        if not _stale_local_ok(data, name, _active_name_quiet(), datetime.now().timestamp()):
            return 0
        _close_stale_shipped(data, name)
    return 1


def _sweep_stale_shipped(active: "str | None") -> int:
    """#1038: liegen gebliebene, ausgelieferte phase7-Staende abschliessen.
    Gibt die Zahl der Abschluesse zurueck; Fehler je Stand werden verschluckt."""
    import contextlib
    import io
    closed = 0
    root = find_project_root()
    for path, data, name, issue in _stale_shipped_candidates(active):
        try:
            if not _stale_shipped_settled(root, data, issue):
                continue
            with contextlib.redirect_stdout(io.StringIO()):
                closed += _close_if_unchanged(path, data, name)
        except (Exception, SystemExit):
            continue
    return closed


def cmd_ship_sweep(args: list[str]) -> None:
    """`ship-sweep` (#947): offene Altfaelle mit `_endstate_reconcile` aufraeumen.

    Gibt nur Zaehler aus (`done=`, `skipped=`, `open=`); idempotent, Fehler pro
    Stand werden verschluckt, Exit 0."""
    import contextlib
    import io
    counts = {"done": 0, "skipped": 0, "open": 0}
    try:
        active = _active_name_quiet()
        for path, data, name in _ship_sweep_candidates():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    _, data = _endstate_reconcile(path, data, name, is_active=name == active)
                status = data.get("ship_status")
            except (Exception, SystemExit):
                status = "open"
            counts[status if status in counts else "open"] += 1
        counts["done"] += _sweep_stale_shipped(active)  # #1038
    except (Exception, SystemExit):
        pass
    print(" ".join(f"{k}={v}" for k, v in counts.items()))


def end_state_kwargs(data) -> dict:
    """Gemeinsame `end_state`-Argumente (#948): deploy, autonomous, Queue.

    Ohne Netz (kein Vorschlags-Refresh), ohne `archived`. Wirft nie; bei
    Fehlern `{}`.
    """
    try:
        return {"deploy": deploy_mode(), "autonomous": deploy_autonomous(),
                **queue_end_args(data)}
    except Exception:
        return {}


def cmd_deploy_config(args: list[str]) -> None:
    """Deploy-Ablauf des Projekts aus `deploy:` in der Projekt-Config (#81). Rein lesend.

    Ausgabe immer mit Rueckgabecode 0; `DEPLOY_CONFIGURED=yes` nur, wenn
    `command` UND `verify` gesetzt sind — ohne Nachpruefung gilt ein Deploy
    nicht als beschrieben. `/70-deploy` verzweigt auf dieser Zeile.
    """
    block = _deploy_block()
    steps = _deploy_config_steps(block)
    configured = _deploy_is_configured(steps)
    print(f"DEPLOY_CONFIGURED={'yes' if configured else 'no'}")
    for key in ("command", "verify", "rollback"):
        if steps[key]:
            for line in steps[key]:
                print(f"{key}: {line}")
        else:
            print(f"{key}: (nicht gesetzt)")
    print(f"autonomous: {'true' if block.get('autonomous') is True else 'false'}")
    if not configured:
        # #372: eine Root-config.yaml nur mit `deploy:` gilt als App-Config und
        # wird uebergangen — sonst traegt /70-deploy dort ein und dreht sich im Kreis.
        try:
            from config_loader import skipped_app_config_note
            note = skipped_app_config_note()
        except Exception:
            note = ""
        if note:
            print(f"HINWEIS: {note}")


def _base_ref_state(arg: "str | None") -> "dict | None":
    """State fuer `base-ref` (#876): Name, Issue-Nummer oder aktiver Workflow; sonst None."""
    if not arg:
        hit = read_active_workflow_fast()
        return hit[1] if hit else None
    for folder in (_workflows_dir(), _archive_dir()):  # #876: Archiv als Rueckfall
        hit = _base_ref_match(folder, arg)
        if hit is not None:
            return hit
    return None


def _base_ref_match(folder: Path, arg: str) -> "dict | None":
    """Workflow in `folder` per Name, sonst per Issue-Nummer (neueste Datei zuerst)."""
    if _NAME_ARG_RE.fullmatch(arg) and (folder / f"{arg}.json").is_file():
        return _read_workflow(folder / f"{arg}.json")
    issue = arg.lstrip("#")
    pat = _re.compile(rf"(^|[-_]){_re.escape(issue)}([-_]|$)")
    files = folder.glob("*.json") if folder.is_dir() else []
    for f in sorted(files, key=lambda p: (p.stat().st_mtime, p.name), reverse=True):
        try:
            d = _read_workflow(f)
        except Exception:
            continue
        if workflow_issue_number(d) == issue or pat.search(f.stem):
            return d
    return None


def cmd_base_ref(args: list[str]) -> None:
    """`base-ref [<issue-nr|name>]` (#876): `BASE_REF=origin/<zweig>`, rein lesend.

    Ohne Workflow oder ohne Feld `base_branch`: `origin/main`. Exit 0.
    """
    from hook_utils import workflow_base_ref
    try:
        data = _base_ref_state(args[0].strip() if args else None)
    except (Exception, SystemExit):
        data = None
    print(f"BASE_REF={workflow_base_ref(data)}")


_NAME_ARG_RE = _re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _context_measurement(root) -> "tuple[int | None, int | None, bool]":
    """(tokens, baseline, own) fuer `cmd_context` (#675): 1. eigene Messdatei,
    2. eigenes Transcript (ohne Baseline), 3. juengste Messdatei. Liest nur.
    `own` (#696) ist True nur fuer 1. und 2., nie fuer den Rueckfall auf 3."""
    from hook_utils import (context_tokens_from_transcript, read_context_usage,
                            session_transcript_path)
    usage = read_context_usage(None, root, fallback_newest=False)
    if isinstance(usage, dict) and type(usage.get("tokens")) is int:
        return usage["tokens"], usage.get("baseline_tokens"), True
    path = session_transcript_path()
    tokens = context_tokens_from_transcript(path) if path is not None else None
    if type(tokens) is int:
        return tokens, None, True
    usage = read_context_usage(None, root)
    if isinstance(usage, dict) and type(usage.get("tokens")) is int:
        return usage["tokens"], usage.get("baseline_tokens"), False
    return None, None, False


def _same_handoff_possible() -> bool:
    """Weg herdr fuer `handoff --same` (#696): Autonomie auto, nicht Cloud, Herdr-Pane
    bzw. Terminal der neuen App (#1116) und `claude` im PATH. Wirft nie."""
    try:
        if autonomy_mode() != "auto":
            return False
        if os.environ.get("CLAUDE_CODE_REMOTE", "").strip().lower() == "true":
            return False
        import shutil
        import herdr_bridge
        return bool(herdr_bridge.eigene_sitzung() and shutil.which("claude"))
    except Exception:
        return False


HANDOFF_MIN_GROWTH_DEFAULT = 20000


def _handoff_growth_reached(growth: int) -> bool:
    """Frische Sitzung an jeder Phasengrenze (#739): Verlauf seit Sitzungsstart >=
    `autonomy.handoff_min_growth_tokens` (Default 20000). `autonomy.handoff_each_phase`
    mit einem YAML-Wahrheitswert falsch (`false`, `no`, `off`; ueber `trusted_config`
    per `yaml.safe_load`) schaltet ab. Wirft nie."""
    try:
        cfg = trusted_config()
        section = cfg.get("autonomy") if isinstance(cfg, dict) else None
        section = section if isinstance(section, dict) else {}
        if section.get("handoff_each_phase") is False:
            return False
        limit = section.get("handoff_min_growth_tokens")
        if type(limit) is not int or limit < 0:
            limit = HANDOFF_MIN_GROWTH_DEFAULT
        return growth >= limit
    except Exception:
        return False


def cmd_context(args: list[str]) -> None:
    """Auskunft, kein Gate: `CONTEXT_TOKENS=<n|unknown>`, `CONTEXT_CUT=on|off` und als
    letzte Zeile `CONTEXT_STOP=on|off`, Exit immer 0.

    Quelle ist die Messung von `post_bash.py` unter
    `.claude/context_usage/<session_id>.json` (Sitzung aus `CLAUDE_CODE_SESSION_ID`,
    sonst die juengste Messung). `on` nur bei eingeschaltetem `context_budget` und
    Messung >= wirksamer Schwelle `max(clear_threshold_tokens, baseline_tokens +
    growth_tokens)` (#557; ohne Baseline nur `clear_threshold_tokens`, Default
    100000); die Zeile `CONTEXT_THRESHOLD=` nennt sie. Bewusst ohne aktiven
    Workflow (Vorbild `autonomy`). `CONTEXT_CUT` ist der Messfakt, `CONTEXT_STOP`
    die Entscheidung (#658): `on` genau dann, wenn CUT=on und
    `hook_utils.context_stop_applies()` (Modus `manual`, #662).
    Nur bei `CONTEXT_STOP=on` rufen die Phasen-Befehle den Folge-Skill nicht mehr
    selbst auf, sondern beenden den Turn mit Checkpoint und Du-Zeile, damit
    `/clear` den Kontext schneidet. CUT=on ohne Halt (Auto-Modus) meldet
    zusaetzlich `CONTEXT_REASON=AUTO_NO_CLEAR`. Ein
    Fehler im Helfer ergibt STOP = CUT. Bei offenem autarkem Auftrag (#551) immer
    `CONTEXT_CUT=off` plus `CONTEXT_REASON=AUTARK` (ohne Schwellen-Zeile).
    Fehlt die eigene Messdatei, liest `context` das eigene Transcript, bevor es auf
    die juengste fremde Messung zurueckfaellt (#675, siehe `_context_measurement`).
    Vor `CONTEXT_STOP=` steht `CONTEXT_HANDOFF=on|off` (#696): `on` nur bei
    Messfakt CUT (vor dem AUTARK-Zwang), Messung der eigenen Sitzung und Weg
    herdr (`_same_handoff_possible`); dann uebergeben die Phasen-Befehle per
    `handoff --same --start` an eine frische Sitzung. #739: ebenso `on` ohne CUT,
    wenn die eigene Messung seit Sitzungsstart genug gewachsen ist
    (`_handoff_growth_reached`); ohne eigene Messung mit Baseline wie bisher.
    """
    tokens, cut, autark, threshold, own, grown = None, "off", False, None, False, False
    try:
        from hook_utils import context_budget_settings, effective_context_threshold
        settings = context_budget_settings()
        tokens, baseline, own = _context_measurement(find_project_root())
        threshold = effective_context_threshold(settings, baseline)
        if settings["enabled"] and tokens is not None and tokens >= threshold:
            cut = "on"
        grown = (settings["enabled"] and own and type(baseline) is int
                 and tokens is not None and _handoff_growth_reached(tokens - baseline))
        autark = auftrag_autark_open()
    except Exception:
        cut = "off"
    handoff = ("on" if (cut == "on" or grown) and own and _same_handoff_possible()
               else "off")
    if autark:
        cut = "off"
    stop = cut
    if cut == "on":
        try:
            import hook_utils
            stop = "on" if hook_utils.context_stop_applies() else "off"
        except Exception:
            stop = cut  # #658: Fehler im Helfer -> bisheriges Verhalten
    try:
        print(f"CONTEXT_TOKENS={tokens if tokens is not None else 'unknown'}")
        print(f"CONTEXT_CUT={cut}")
        if autark:
            print("CONTEXT_REASON=AUTARK")
        elif threshold is not None:
            print(f"CONTEXT_THRESHOLD={threshold}")
        if cut == "on" and stop == "off":
            print("CONTEXT_REASON=AUTO_NO_CLEAR")
        print(f"CONTEXT_HANDOFF={handoff}")
        print(f"CONTEXT_STOP={stop}")
    except Exception:
        pass


def _captured(func, *args) -> "list[str]":
    """Ausgabe eines Unterkommandos als Zeilen (fuer `chain`), fail-open."""
    import contextlib
    import io
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            func(*args)
    except (Exception, SystemExit):
        pass
    return buf.getvalue().splitlines()


HANDOFF_USAGE = ("Usage: workflow.py handoff [--start] [--mark cloud|herdr] | "
                 "handoff --same [--start] | "
                 "handoff --close-prev [<pane>] [--timeout-ms N] [--grace S] [--retry S] [--fertig]")
HANDOFF_MARK_MODES = ("cloud", "herdr")


def _cmd_handoff_close_prev(rest: list[str]) -> None:
    """`handoff --close-prev [<pane>]` (#706): Vorgaengerin (Standard: aus der Startumgebung)
    schliessen und nachpruefen. `CLOSED=yes`, wenn ihre Pane weg ist, sonst `CLOSED=no` +
    `REASON=` mit Exit 1. Standardfrist 90 s: unter dem Zeitlimit des Bash-Werkzeugs.
    `--fertig` (#882, Dirigent): Issue geschlossen, Schliessen ohne Uebergabe-Beleg."""
    import herdr_bridge
    fertig = "--fertig" in rest
    rest = [a for a in rest if a != "--fertig"]
    given = int(bool(rest) and not rest[0].startswith("-"))
    pane = (rest[0] if given else os.environ.get(herdr_bridge.HANDOFF_ENV, "")).strip()
    parsed = herdr_bridge._hc_parse([pane or "?", "--timeout-ms", "90000", "--retry", "3",
                                     *rest[given:]])
    if parsed is None:
        sys.exit(HANDOFF_USAGE)  # stderr, Exit 1
    closed, reason = False, "keine gültige Pane der Vorgängerin angegeben"
    if _re.fullmatch(herdr_bridge.PANE_ID_RE, pane):
        extra = {"fertig": True} if fertig else {}
        closed, reason = herdr_bridge.close_predecessor(*parsed, **extra)
    print("CLOSED=yes" if closed else f"CLOSED=no\nREASON={' '.join(reason.split())}")
    sys.exit(0 if closed else 1)


def _handoff_parse(args: list[str]) -> "tuple[bool, str | None, bool]":
    """(--start, --mark-Weg, --same) aus den Argumenten; Fehler (auch `--same` mit
    `--mark`, #696) -> Usage auf stderr, Exit 1."""
    start, mark, same, i = False, None, False, 0
    while i < len(args):
        if args[i] == "--start":
            start = True
        elif args[i] == "--same":
            same = True
        elif args[i] == "--mark" and i + 1 < len(args) and args[i + 1] in HANDOFF_MARK_MODES:
            mark, i = args[i + 1], i + 1
        else:
            print(HANDOFF_USAGE, file=sys.stderr)
            sys.exit(1)
        i += 1
    if same and mark:
        print(HANDOFF_USAGE, file=sys.stderr)
        sys.exit(1)
    return start, mark, same


def _handoff_own_issue() -> "int | None":
    """Issue-Nummer des aktiven Workflows oder None (kein/archivierter Workflow). Wirft nie."""
    try:
        found = read_active_workflow_fast()
        if not found:
            return None
        own = workflow_issue_number(found[1] if isinstance(found[1], dict) else {})
        return int(own) if own else None
    except (Exception, SystemExit):
        return None


def _handoff_repo_url(root: Path) -> str:
    """https-URL von `origin` ohne `.git` und ohne Zugangsdaten, sonst "none". Wirft nie."""
    try:
        import subprocess
        res = subprocess.run(["git", "remote", "get-url", "origin"], cwd=str(root),
                             capture_output=True, text=True, timeout=10,
                             stdin=subprocess.DEVNULL)
        url = res.stdout.strip() if res.returncode == 0 else ""
        if not url.startswith("https://"):
            return "none"
        rest = url[len("https://"):]
        host, sep, path = rest.partition("/")
        host = host.rpartition("@")[2]
        url = f"https://{host}{sep}{path}".rstrip("/")
        if url.endswith(".git"):
            url = url[:-len(".git")]
        return url if host and not _re.search(r"\s", url) else "none"
    except Exception:
        return "none"


def _handoff_hooks_rel(root: Path) -> str:
    """Pfad des Hook-Ordners relativ zum Repo-Root (`.claude/hooks` bzw. `core/hooks`)."""
    hooks = Path(os.path.abspath(__file__)).parent
    bases = [root] + [p for p in hooks.parents if (p / ".git").exists()][:1]
    for base in bases:
        try:
            return hooks.relative_to(Path(os.path.abspath(base))).as_posix()
        except Exception:
            continue
    return str(hooks)


def _handoff_same_hooks() -> str:
    """Hook-Pfad fuer den Startauftrag `--same` (#701): relativ zur Worktree-Wurzel, in
    der die Nachfolgerin startet; liegen die Hooks nicht darunter (Plugin-Betrieb),
    absolut. Ohne ermittelbare Wurzel wie bisher `_handoff_hooks_rel`."""
    hooks = Path(os.path.abspath(__file__)).parent
    top = _worktree_toplevel()
    if top is None:
        return _handoff_hooks_rel(find_project_root())
    for h in (hooks, Path(os.path.realpath(hooks))):
        for base in (Path(top), Path(os.path.realpath(top))):
            try:
                return h.relative_to(base).as_posix()
            except ValueError:
                continue
    return str(Path(os.path.realpath(hooks)))


def _handoff_steps(steps: "list[str | None]") -> "list[str]":
    """Nummerierte Schritte eines Startauftrags (#706); None faellt weg."""
    return [f"{i}. {step}" for i, step in enumerate(filter(None, steps), 1)]


def _handoff_close_line(hooks: str, pane: "str | None", ssh: "str | None" = None) -> str:
    """Pflichtschritt 1 der Startauftraege (#706): Vorgaengerin schliessen und nachpruefen. Ohne
    Pane gilt die Startumgebung (kein `$`: Sitzungsschutz). `ssh`: fertiger Befehl (Fernstart)."""
    import shlex
    cmd = ssh or shlex.join(["python3", f"{hooks}/workflow.py", "handoff", "--close-prev",
                             *([pane] if pane else [])])
    where = (" Dieser Befehl geht erst im eigenen Worktree (EnterWorktree zuerst), im "
             "Haupt-Ordner sperrt ihn der Sitzungsschutz." if ssh else "")
    return (f"Pflicht, sofort, vor allem anderen: Schließe die Vorgängerin{' ' + pane if pane else ''}, "
            f"die diese Sitzung gestartet hat, und prüfe, dass sie weg ist: `{cmd}`.{where} "
            "Erledigt ist der Schritt erst bei `CLOSED=yes`. Bei `CLOSED=no` (sie arbeitet noch "
            "oder wartet auf eine Antwort) weiterarbeiten und den Befehl vor deiner ersten "
            "Meldung und an jeder Phasengrenze erneut ausführen, bis `CLOSED=yes` kommt. "
            "Nur diese Vorgängerin schließen, keinen anderen Bereich.")


def _handoff_close_ssh(root: Path, pane: str, quelle: str) -> str:
    """Schliess-Befehl vom Zielrechner aus (#706): per ssh, mit absoluten Pfaden. #1382: statt
    alter herdr-Variablen der `hc`-Pfad dieses Rechners als `OPENSPEC_HC_BIN`."""
    import shlex
    script = Path(os.path.abspath(__file__)).parent / "workflow.py"
    hc = None
    try:
        import herdr_env
        hc = herdr_env.hc_binary()
    except Exception:
        pass
    inner = ["env", *([f"OPENSPEC_HC_BIN={os.path.abspath(hc)}"] if hc else []),
             f"CLAUDE_PROJECT_DIR={os.path.abspath(root)}", "python3", str(script)]
    return shlex.join(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", quelle,
                       shlex.join([*inner, "handoff", "--close-prev", pane])])


LABEL_MAX_DEFAULT = 16  # #1073: die Seitenleiste der Herdr-App zeigt nur ~15 Zeichen


def _label_max() -> int:
    """`herdr.label_max` (ganze Zahl >= 8), sonst 16 (#1073)."""
    try:
        from config_loader import load_config
        wert = ((load_config() or {}).get("herdr") or {}).get("label_max")
        if isinstance(wert, int) and not isinstance(wert, bool) and wert >= 8:
            return wert
    except Exception:
        pass
    return LABEL_MAX_DEFAULT


def _handoff_label(number: int) -> str:
    """Kurzes Label `#M <Titel bis zum ersten Doppelpunkt>` (#1073), ohne Steuerzeichen."""
    title = str((cached_issue_brief(number) or {}).get("title") or "")
    title = "".join(" " if c.isspace() else c for c in title)
    title = " ".join(_re.sub(r"[\x00-\x1f\x7f]", "", title).split())
    title = title.split(":", 1)[0].strip()
    return f"#{number} {title}"[:_label_max()].strip()


def _ordnernamen() -> set:
    """Ordnernamen des Arbeitsbaums und des Haupt-Repos (#1652). Wirft nie."""
    try:
        import subprocess
        top = _worktree_toplevel()
        res = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             capture_output=True, text=True, timeout=10)
        haupt = os.path.dirname(res.stdout.strip()) if res.returncode == 0 else ""
        return {os.path.basename(p) for p in (top, haupt) if p}
    except Exception:
        return set()


def _eigener_bereichsname() -> "str | None":
    """Vom Nutzer gesetzter Name des eigenen Herdr-Bereichs (#1073) oder None.

    Aus `herdr-app ls`: Bereich mit dem Terminal `HC_TERMINAL_ID`; ein Name ohne
    fuehrendes `#` gilt als vom Nutzer gesetzt, ausser er gleicht dem Ordnernamen des
    Arbeitsbaums oder Haupt-Repos (#1652, automatisch vergeben). Jeder Fehler -> None."""
    import shutil
    import subprocess
    try:
        from herdr_env import umgebung
        ident, app = os.environ.get("HC_TERMINAL_ID", ""), shutil.which("herdr-app")
        if umgebung() != "hc" or not ident or not app:
            return None
        res = subprocess.run([app, "ls"], capture_output=True, text=True, timeout=5)
        if res.returncode != 0:
            return None
        for space in json.loads(res.stdout).get("spaces") or []:
            terminals = [t.get("terminal") for tab in space.get("tabs") or []
                         for t in tab.get("terminals") or []]
            if ident in terminals:
                name = space.get("name")
                if (isinstance(name, str) and name.strip() and not name.startswith("#")
                        and name.strip() not in _ordnernamen()):
                    return name.strip()
                return None
    except Exception:
        pass
    return None


HANDOFF_AUTARK_LINE = (
    "Autarker Auftrag: kein Halt für /clear; halte nur an PO-Punkten (Freigabe ohne "
    "Auto-Freigabe, AMBIGUOUS, Override, Produktfragen per AskUserQuestion).")


def _handoff_queue_add(open_rest: "list[int]", auftrag: dict, hooks: str) -> str:
    """`python3 <hooks>/workflow.py queue add <N...> --autark [--note ..] [--spur ..]` (#667)."""
    import shlex
    cmd = ["python3", f"{hooks}/workflow.py", "queue", "add",
           *[str(n) for n in open_rest], "--autark"]
    note = " ".join((auftrag.get("note") or "").split())
    if note:
        cmd += ["--note", note]
    if auftrag.get("spur"):
        cmd += ["--spur", auftrag["spur"]]
    # #585: `~/` im Hook-Pfad bleibt unquotiert, damit die Shell des Zielrechners es
    # aufloest; jedes andere Argument wird immer quotiert (#766 F001)
    return " ".join("~/" + shlex.quote(part[2:]) if i == 1 and part.startswith("~/")
                    else shlex.quote(part) for i, part in enumerate(cmd))


def _handoff_cloud_core(number: int) -> str:
    """Kerninhalt fuer den Cloud-Startauftrag (#739): dort liegt keine Uebergabe-Datei."""
    brief = cached_issue_brief(number) or {}
    goal = " ".join(str(brief.get("goal") or brief.get("title") or "").split())
    goal = goal[:200] if goal else f"siehe Issue #{number}"
    return (f"Kerninhalt: Ziel: {goal}; Phase: noch keine (neuer Workflow); "
            f"nächster Schritt: `/00-intake #{number}`.")


def handoff_prompt(number: int, open_rest: "list[int]", auftrag: dict, hooks: str,
                   prev: "int | None" = None, route: "str | None" = None,
                   pane: "str | None" = None, close: "str | None" = None) -> str:
    """Startauftrag der frischen Sitzung (#667), ohne Gespraechswissen lesbar.

    Weg cloud: Kerninhalt (Ziel, Phase, naechster Schritt) im Auftrag selbst (#739);
    Weg herdr: Schritt 1 schliesst die Vorgaengerin (#706), absoluter Hook-Pfad wegen des
    Sitzungsschutzes im Haupt-Ordner; `close`: fertiger Schritt 1 (Fernstart).
    """
    queue_add = _handoff_queue_add(open_rest, auftrag, hooks)
    report = ([f"Nenne in deiner ersten Meldung in einem Satz das Ergebnis von #{prev} "
               "(Abschlusskommentar am Issue).", ""] if prev else [])
    extra = []
    if route == "cloud":
        extra = ["", _handoff_cloud_core(number)]
    elif route == "herdr":
        close = _handoff_close_line(str(Path(os.path.abspath(__file__)).parent), pane)
    return "\n".join([
        f"Bitte Issue #{number} in diesem Repo bearbeiten: erst die Schritte unten, dann der Befehl 00-intake "
        f"für #{number} (Kurzbefehl `00-intake` mit Argument `#{number}`; fehlt das Plugin, "
        "liegt der Befehlstext unter skills/00-intake/SKILL.md bzw. im Konsumenten-Projekt "
        "der Redirect-Alias); folge dem Workflow bis zur Auslieferung.",
        "",
        *_handoff_steps([close, f"Lege den Auftrag neu an: `{queue_add}`"]),
        "",
        *report,
        HANDOFF_AUTARK_LINE,
        "",
        "Diese Sitzung startet bewusst mit frischem Kontext (#667).",
        "",
        "Nenne beim Abschluss im Abschlusskommentar des Issues den Wert `CONTEXT_TOKENS` aus "
        f"`python3 {hooks}/workflow.py context` (Kontextgröße dieser Sitzung).",
    ] + extra)


_HANDOFF_BELEGT: list = []  # #1503: von `handoff_route` uebersprungene Issues


def _handoff_repo_roots() -> list:
    """Projektordner und (im Worktree) Haupt-Repo, normalisiert. Wirft nie."""
    try:
        root = str(find_project_root().resolve())
    except Exception:
        return []
    roots = [root]
    if "/.claude/worktrees/" in root:
        roots.append(root.split("/.claude/worktrees/", 1)[0])
    return roots


def _handoff_label_belegt(n: int, terms: list, roots: list) -> bool:
    """Ein anderes Terminal dieses Repos traegt `openspec.ticket=<n>` (#1503)."""
    import herdr_env
    own = herdr_env.hc_terminal()
    for t in terms:
        labels = t.get("labels") if isinstance(t.get("labels"), dict) else {}
        if str(labels.get("openspec.ticket") or "") != str(n):
            continue
        if own and own in (t.get("id"), t.get("address")):
            continue
        cwd = os.path.realpath(os.path.expanduser(str(t.get("cwd") or "")))
        if any(cwd == r or cwd.startswith(r + "/") for r in roots):
            return True
    return False


def _handoff_claim_belegt(n: int, mod, cfg, terms: list, weg: list) -> bool:
    """Fremder aktiver Eintrag mit lebt/unklar/ungeprueft; Lesefehler: frei (#1503)."""
    import claim_inhaber
    try:
        is_open, entries = mod.read_claims(n, cfg["timeout"])
    except Exception:
        return False
    keep = (claim_inhaber.LEBT, claim_inhaber.UNKLAR, claim_inhaber.UNGEPRUEFT)
    return any(claim_inhaber.lage(e, terms, weg) in keep
               for e in mod.valid_entries(entries, is_open))


def _handoff_belegt(candidates: list) -> set:
    """Nummern, die eine andere Sitzung haelt (#1503). Kill-Switch: leer. Wirft nie."""
    try:
        import issue_claim
        cfg = issue_claim.settings()
        if not cfg["enabled"] or not candidates:
            return set()
        import claim_inhaber
        terms, weg = claim_inhaber.terminals()
        roots = _handoff_repo_roots()
        return {n for n in candidates if _handoff_label_belegt(n, terms, roots)
                or _handoff_claim_belegt(n, issue_claim, cfg, terms, weg)}
    except Exception:
        return set()


def _handoff_selbst_gestartet(auftrag: dict) -> "int | None":
    """Issue, das genau diese Sitzung schon gestartet hat (Vermerk `handoff`, #1652): das
    Ticket-Label ihrer Nachfolgerin darf es nicht zum naechsten Issue weiterschieben."""
    mark = auftrag.get("handoff")
    if not isinstance(mark, dict) or not mark.get("pane") or mark["pane"] != _handoff_own_pane():
        return None
    return mark.get("issue")


def handoff_route() -> "tuple[str, int | None, dict | None]":
    """(Weg none|cloud|herdr|inline, naechstes Issue, Auftrag) nach #667. Wirft nie.
    Ueberspringt Issues, die eine andere Sitzung haelt (#1503, `_HANDOFF_BELEGT`)."""
    try:
        if not auftrag_settings()["enabled"]:
            return "none", None, None
        auftrag = read_auftrag()
        if not auftrag:
            return "none", None, None
        own = _handoff_own_issue()
        candidates = [n for n in auftrag_open_issues(auftrag) if n != own]
        belegt = _handoff_belegt([n for n in candidates if n != _handoff_selbst_gestartet(auftrag)])
        _HANDOFF_BELEGT[:] = [n for n in candidates if n in belegt]
        nxt = next((n for n in candidates if n not in belegt), None)
        if nxt is None or not auftrag["autark"] or autonomy_mode() != "auto":
            return "none", nxt, auftrag
        if os.environ.get("CLAUDE_CODE_REMOTE", "").strip().lower() == "true":
            return "cloud", nxt, auftrag
        import shutil
        import herdr_bridge
        if herdr_bridge.eigene_sitzung() and shutil.which("claude"):
            return "herdr", nxt, auftrag
        return "inline", nxt, auftrag
    except Exception:
        return "none", None, None


def _handoff_mark(root: Path, number: int, mode: str) -> None:
    """Start-Vermerk unter Sperre setzen (#668): Auftrag neu lesen, Feld `handoff`, schreiben.

    Sperre wie die Plan-Pane-Datei (`herdr_bridge._pp_flock`); ohne Sperre (Timeout)
    fail-open weiter. Kein Auftrag mehr -> RuntimeError (zaehlt als Fehlschlag).
    """
    from datetime import timezone
    import herdr_bridge
    fd = herdr_bridge._pp_flock(auftrag_path(root, auftrag_owner_key()))
    try:
        data = read_auftrag(root)
        if data is None:
            raise RuntimeError("kein Auftrag")
        data["handoff"] = {"issue": number, "mode": mode,
                           "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        pane = _handoff_own_pane() if mode == "herdr" else None
        if pane:  # #716: Beleg fuer das Aufraeumen der Vorgaengerin
            data["handoff"]["pane"] = pane
        write_auftrag(root, data)
    finally:
        if fd is not None:
            os.close(fd)


def _worktree_toplevel() -> "str | None":
    """Wurzel des aktuellen Worktrees (`git rev-parse --show-toplevel` im cwd, #696),
    nicht `find_project_root()` (das loest Worktrees zum Haupt-Repo auf). Wirft nie."""
    try:
        import subprocess
        res = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, timeout=10, stdin=subprocess.DEVNULL)
        top = res.stdout.strip() if res.returncode == 0 else ""
        return top if top and os.path.isdir(top) else None
    except Exception:
        return None


def handoff_same_prompt(name: str, number: "int | None", next_cmd: str,
                        auftrag: "dict | None", hooks: str, pane: "str | None" = None,
                        close: bool = True, worktree: "str | None" = None) -> str:
    """Startauftrag fuer `handoff --same` (#696): derselbe Workflow, frischer Kontext.

    `auftrag` nur, wenn `.claude/auftrag.json` offene Issues hat; dann dieselbe
    `queue add`-Zeile wie `handoff_prompt` (alle offenen Issues) und die autark-Zeile.
    Stand ueber `workflow.py resume <name>` (#739); Schritt 1 schliesst die Vorgaengerin (#706),
    ausser bei `close=False` (dieselbe Sitzung nach dem Leeren, #1178). Mit `worktree`
    ist Schritt 1 der Wechsel per `EnterWorktree` in die Arbeitskopie (#1586).
    """
    cmd, _sep, arg = next_cmd.lstrip("/").partition(" ")
    issue = f" für Issue #{number}" if number else ""
    call = f"Kurzbefehl `{cmd}`" + (f" mit Argument `{arg}`" if arg else "")
    steps = [_handoff_close_line(hooks, pane)] if close else []
    if worktree:
        steps.insert(0, f"Wechsle zuerst in die Arbeitskopie des Workflows: `EnterWorktree` mit "
                        f"dem Pfad `{worktree}` (bestehende Arbeitskopie, keine neue anlegen).")
    if auftrag:
        queue_add = _handoff_queue_add(auftrag_open_issues(auftrag), auftrag, hooks)
        steps += [f"Lege den Auftrag neu an: `{queue_add}`"]
    steps += [
        f"Hebe dann den Wartevermerk der Vorgängerin auf: `python3 {hooks}/workflow.py "
        "waiting --clear`",
        f"Lies den Stand mit `python3 {hooks}/workflow.py resume {name}` (Status und "
        "Übergabe-Datei).",
        f"Führe danach den nächsten Schritt `{next_cmd}` aus ({call}; fehlt das Plugin, "
        f"liegt der Befehlstext unter skills/{cmd}/SKILL.md bzw. im Konsumenten-Projekt "
        "der Redirect-Alias) und folge dem Workflow weiter.",
    ]
    lines = [f"Bitte den laufenden Workflow `{name}`{issue} in diesem Worktree fortsetzen.",
             "", *_handoff_steps(steps), "",
             "Diese Sitzung setzt den Workflow mit frischem Kontext fort (#696).", ""]
    if auftrag:
        lines += [HANDOFF_AUTARK_LINE, ""]
    lines.append("Nenne in deiner ersten Meldung in einem Satz den Stand des Workflows "
                 "(Phase und nächster Schritt).")
    return "\n".join(lines)


def _handoff_same_route() -> "tuple[str, str | None, dict | None, str | None]":
    """(Weg herdr|none, NEXT, State, Workflow-Name) fuer `handoff --same` (#696). Wirft nie."""
    try:
        found = read_active_workflow_fast()
        if not found or not isinstance(found[1], dict):
            return "none", None, None, None
        name, data = found
        nxt = expected_footer_command(data)
        if not (isinstance(nxt, str) and nxt.startswith("/")):
            return "none", None, None, None
        if not _same_handoff_possible():
            return "none", None, None, None
        return "herdr", nxt, data, name
    except Exception:
        return "none", None, None, None


def _handoff_same_auftrag() -> "dict | None":
    """Offener Auftrag fuer den Startauftrag (#696), sonst None. Wirft nie."""
    try:
        if not auftrag_settings()["enabled"]:
            return None
        auftrag = read_auftrag()
        return auftrag if auftrag and auftrag_open_issues(auftrag) else None
    except Exception:
        return None


def _session_model(nxt, data) -> "str | None":
    """Modell fuer die Folgesitzung (#759) aus `autonomy.session_model: {default, deep}`.

    `deep` nur bei Score-Stufe "4-6" und naechstem Befehl `/20-analyse` bzw.
    `/30-write-spec`, sonst `default`. Fehlt/ungueltig -> None. Wirft nie.
    Fable-Sperre (#782): ein Wert, der `fable` enthaelt (Gross-/Kleinschreibung egal),
    wird nie zurueckgegeben; `deep` Fable -> `default`, `default` Fable -> None.
    """
    try:
        cfg = trusted_config()
        section = cfg.get("autonomy") if isinstance(cfg, dict) else None
        mapping = section.get("session_model") if isinstance(section, dict) else None
        if not isinstance(mapping, dict):
            return None
        default = mapping.get("default")
        if "fable" in str(default).lower():
            default = None
        stage = _score_stage((data or {}).get("intake_score")) if isinstance(data, dict) else None
        command = str(nxt).split()[0] if isinstance(nxt, str) and nxt.split() else ""
        if stage == "4-6" and command in ("/20-analyse", "/30-write-spec") \
                and "deep" in mapping:
            deep = mapping.get("deep")
            return default if "fable" in str(deep).lower() else deep
        return default
    except Exception:
        return None


ORT_TIMEOUT_S = 20  # Zeitlimit fuer `<starter> --ort <projekt>` (#585)


def _parse_ort(stdout) -> "tuple[str, str] | None":
    """Starter-Antwort (#585): `ZIEL=iMac` + absoluter `ORDNER=` -> ("iMac", ordner),
    sonst None. Pure."""
    if not isinstance(stdout, str):
        return None
    values = {}
    for line in stdout.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip()
    folder = values.get("ORDNER", "")
    ziel = values.get("ZIEL")
    if ziel not in ("iMac", "MacBook") or not folder or not os.path.isabs(folder):
        return None
    return ziel, folder


def _handoff_ort_query(starter: str, projekt: str) -> "tuple[str, str] | None":
    """`<starter> --ort <projekt>` (ohne Shell, Zeitlimit) -> `_parse_ort` oder None."""
    try:
        import subprocess
        res = subprocess.run([starter, "--ort", projekt], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=ORT_TIMEOUT_S)
        return _parse_ort(res.stdout) if res.returncode == 0 else None
    except Exception:
        return None


def _handoff_ort_cfg() -> "dict | None":
    """`autonomy.handoff_ort: {starter, projekt, maschine, quelle}` (#585); unvollstaendig ->
    None. `quelle` (#706): ssh-Name dieses Rechners, Standard kurzer Rechnername."""
    try:
        cfg = trusted_config()
        section = cfg.get("autonomy") if isinstance(cfg, dict) else None
        ort = section.get("handoff_ort") if isinstance(section, dict) else None
        if not isinstance(ort, dict):
            return None
        starter, projekt = ort.get("starter"), ort.get("projekt")
        machine = ort.get("maschine", "iMac")
        if not all(isinstance(v, str) and v.strip() for v in (starter, projekt, machine)):
            return None
        import socket
        names = (ort.get("quelle"), socket.gethostname().split(".")[0].lower(), "localhost")
        return {"starter": os.path.expanduser(starter.strip()), "projekt": projekt.strip(),
                "maschine": machine.strip(),
                "quelle": next(n for n in names if isinstance(n, str) and _re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", n))}
    except Exception:
        return None


def _handoff_ort_default(root: Path) -> "dict | None":
    """Ohne `handoff_ort`-Config (#1251): Starter des Servers, Projektname = Ordnername des
    Haupt-Repos (nicht des Worktrees). Kein Starter -> None."""
    try:
        starter = next((p for p in ("~/henemm-infra/scripts/sitzung-starten.sh",
                                    "~/Developer/henemm-infra/scripts/sitzung-starten.sh")
                        if os.path.isfile(os.path.expanduser(p))), None)
        if starter is None:
            return None
        import subprocess
        common = subprocess.run(["git", "-C", str(root), "rev-parse", "--path-format=absolute",
                                 "--git-common-dir"], capture_output=True, text=True,
                                timeout=10).stdout.strip()
        projekt = Path(common).parent.name if common else Path(root).name
        return {"starter": os.path.expanduser(starter), "projekt": projekt,
                "maschine": "iMac", "quelle": "rennwienix"}
    except Exception:
        return None


def _handoff_start_mac(root: Path, nxt: int, auftrag: dict, cfg: dict,
                       ordner: str) -> "tuple[bool, str]":
    """Folgesitzung auf dem MacBook Pro per `herdr_app.starten_ssh` (#1251). Die Nachfolgerin
    schliesst die Vorgaengerin per ssh (Schlusszeile im Auftrag, #706). Wirft nie."""
    try:
        import shlex
        import herdr_app
        import herdr_bridge
        own = _handoff_own_issue()
        rest = [n for n in auftrag_open_issues(auftrag) if n != own]
        pane = _handoff_own_pane()
        close = pane and _handoff_close_line("", pane, _handoff_close_ssh(root, pane, cfg["quelle"]))
        prompt = handoff_prompt(nxt, rest, auftrag, _handoff_remote_hooks(root), own, close=close)
        key = herdr_bridge._plugin_key()
        plugin = ["--settings", json.dumps({"enabledPlugins": {key: True}})] if key else []
        model = shlex.split(herdr_bridge._model_arg(_session_model(None, None)))
        new, why = herdr_app.starten_ssh("MacBook", ordner, prompt, _handoff_label(nxt),
                                         model, plugin)
        return (True, f"Sitzung auf MacBook in {new} gestartet") if new else (False, why)
    except Exception as exc:
        return False, f"Fehler {type(exc).__name__}"


def _handoff_remote_hooks(root: Path) -> str:
    """Hook-Pfad fuer den Startauftrag auf einem anderen Rechner (#585): repo-relativ,
    sonst `~/…` relativ zu HOME, nie ein absoluter Pfad des Quell-Rechners (Rueckfall
    absolut nur, wenn die Hooks ausserhalb von HOME liegen)."""
    for rel in ("core/hooks", ".claude/hooks"):
        if (Path(root) / rel / "workflow.py").is_file():
            return rel
    hooks = Path(os.path.abspath(__file__)).parent
    try:
        return "~/" + hooks.relative_to(Path.home()).as_posix()
    except Exception:
        return str(hooks)


def _handoff_try_remote(root: Path, nxt: int, auftrag: dict) -> "tuple[bool, str]":
    """Folgesitzung auf dem vom Starter gewaehlten Rechner (#585). (False, "") = nicht
    versucht bzw. gescheitert -> lokaler Start. Nie auf macOS (Sitzung laeuft dort
    schon auf dem iMac); Start nur auf dem MacBook per ssh (#1251). Wirft nie."""
    try:
        cfg = _handoff_ort_cfg() or _handoff_ort_default(root)
        if cfg is None or sys.platform == "darwin":
            return False, ""
        ort = _handoff_ort_query(cfg["starter"], cfg["projekt"])
        if ort is None:
            return False, ""
        if ort[0] == "MacBook":  # #1251: neue Herdr-App per ssh
            return _handoff_start_mac(root, nxt, auftrag, cfg, ort[1])
        return False, ""
    except Exception:
        return False, ""


def _handoff_same_start(name: str, data: dict, nxt: str, prompt: str) -> "tuple[str, str]":
    """Start fuer `handoff --same --start` (#696): (STARTED, REASON).

    Gleicher Vermerk `handoff_same` (Phase + NEXT) -> already ohne Start. Sonst
    Worktree-Wurzel als cwd, `herdr_bridge.start_session` mit eigenem Arbeitsbereich
    (#763, Rueckfall Tab, dann Split; `track=False`: kein Auftragseintrag, #867);
    nur bei Erfolg Vermerk
    `handoff_same` und `waiting_on` (Endzustand ⏳) in den Workflow-State schreiben.
    Der Vermerk wird bei jedem Phasenwechsel und bei `complete` verworfen (#700).
    #706-2: der Vermerk traegt die Pane der Aufruferin; `already` nur bei Vermerk aus
    derselben Pane oder Vermerk ohne Pane (Altstand), ohne herdr-Abfrage. Die Pane
    landet zusaetzlich dauerhaft in `handed_over_panes` (Beleg fuer das Aufraeumen, #716).
    #774: der Vermerk traegt die gestartete Pane als `to`; mit `to` startet nur noch
    die Pane `to` neu, jede andere (Absenderin, dritte, keine) bekommt `already`.
    #815: steht die eigene Pane in `handed_over_panes`, already ohne Start, egal ob Phase
    oder Vermerk passen (Ausnahme: Pane ist `to` des Vermerks, die Nachfolgerin, #774).
    """
    from datetime import timezone
    import herdr_bridge
    phase = data.get("current_phase")
    note = data.get("handoff_same")
    pane = _handoff_own_pane()
    done = data.get("handed_over_panes")
    if pane and isinstance(done, list) and pane in done and not (
            isinstance(note, dict) and note.get("to") == pane):
        return "already", ""
    if isinstance(note, dict) and note.get("phase") == phase and note.get("next") == nxt:
        if note.get("to"):
            # #774: nur die gestartete Nachfolgerin darf erneut uebergeben (#706-2)
            if not pane or pane != note.get("to"):
                return "already", ""
        elif not note.get("pane") or note.get("pane") == pane:
            return "already", ""
    cwd = _worktree_toplevel()
    if cwd is None:
        return "no", "Worktree-Wurzel nicht ermittelbar (git rev-parse --show-toplevel)"
    number = workflow_issue_number(data)
    label = _eigener_bereichsname() or (_handoff_label(int(number)) if number else name[:40])
    info: dict = {"ticket": int(number)} if number else {}
    before = _handover_note(name, pane)  # #1031: vorlaeufiger Vermerk vor dem Start
    ok, reason = False, "Start abgebrochen"
    try:
        ok, reason = herdr_bridge.start_session(prompt, cwd, label, workspace=True,
                                                model=_session_model(nxt, data), info=info,
                                                track=False)  # #867: eigener Workflow
    finally:
        if not ok and before is not None:
            _handover_note_undo(name, before)  # #1031: auch bei Ausnahme/Abbruch
    if not ok:
        return "no", reason
    mark = {"phase": phase, "next": nxt,
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if info.get("pane"):
        mark["to"] = info["pane"]  # gestartete Nachfolgerin (#774)
        herdr_bridge.nachfolge_vermerken(info["pane"])  # #1652
    if pane:
        mark["pane"] = pane

    def apply(fresh: dict) -> None:  # #859: unter der Sperre, start_session lief vorher
        if pane:
            panes = fresh.get("handed_over_panes")
            panes = [p for p in panes if isinstance(p, str)] if isinstance(panes, list) else []
            fresh["handed_over_panes"] = (
                [p for p in panes if p != pane] + [pane])[-HANDED_OVER_MAX:]
        fresh.pop("handover_pending", None)  # #1031: jetzt dauerhaft belegt
        fresh["handoff_same"] = mark
        fresh["waiting_on"] = _one_line(f"frische Sitzung setzt {nxt} fort")
        fresh["waiting_at"] = _waiting_stamp()  # #1011

    _patch_state(_workflow_file(name), apply)
    return "yes", ""


HANDED_OVER_MAX = 20  # dauerhafter Beleg je Workflow (#716), aelteste fallen weg


def _handover_note(name: str, pane: "str | None") -> "str | None":
    """Vorlaeufiger Weitergabe-Vermerk (#1031) `handover_pending` vor dem Start; nur die
    Aufloesung liest ihn, er verfaellt nach `HANDOVER_PENDING_TTL` (SIGKILL).
    Rueckgabe: State-Text davor, sonst None. Wirft nie."""
    if not pane:
        return None
    path = _workflow_file(name)
    try:
        with _state_lock(path):
            before = path.read_text()
            data = _read_workflow(path)
            data["handover_pending"] = {"pane": pane, "at": time.time()}
            _atomic_write(path, data)
        return before
    except Exception:
        return None


def _handover_note_undo(name: str, before: str) -> None:
    """Fehlstart (#1031): Vermerk zuruecknehmen; ohne fremde Aenderung byte-genau."""
    from hook_utils import atomic_write_text
    path = _workflow_file(name)
    try:
        with _state_lock(path):
            data = _read_workflow(path)
            data.pop("handover_pending", None)
            orig = json.loads(before)
            if data == orig:
                atomic_write_text(path, before)
            else:
                _atomic_write(path, data)
    except Exception:
        pass


def _handoff_own_pane() -> "str | None":
    """Eigene Herdr-Pane, in der neuen App die Terminal-ID (#1116), oder None. Wirft nie."""
    try:
        import herdr_bridge
        return herdr_bridge.eigene_sitzung()
    except Exception:
        return None


HANDED_OVER_HALT = (
    "BLOCKED: Übergabe ist erfolgt: diese Sitzung hat an eine frische Sitzung "
    "übergeben (#774). Nichts weiter starten, Turn mit ⏳ beenden.")


def own_pane_handed_over() -> bool:
    """True genau dann, wenn die eigene Herdr-Pane in `handed_over_panes` des aktiven
    Workflows steht (#774: diese Sitzung hat uebergeben). Jede Ausnahme -> False."""
    try:
        pane = _handoff_own_pane()
        if not pane:
            return False
        found = read_active_workflow_fast()
        if not found or not isinstance(found[1], dict):
            return False
        panes = found[1].get("handed_over_panes")
        return isinstance(panes, list) and pane in [p for p in panes if isinstance(p, str)]
    except BaseException:
        return False


def _cmd_handoff_same(start: bool) -> None:
    """`handoff --same [--start]` (#696): laufenden Workflow an eine frische Sitzung geben.

    Zeilen: `HANDOFF=herdr|none`, `NEXT=<Folgebefehl inkl. #N>|none`, bei `--start`
    `STARTED=yes|no|already` (+ `REASON=` bei no), bei herdr der Startauftrag
    zwischen `PROMPT_BEGIN`/`PROMPT_END`. Ohne `--start` keine Schreibung. Exit 0.
    """
    if start and _handoff_same_clear():
        return
    route, nxt, data, name = _handoff_same_route()
    prompt = None
    if route == "herdr":
        try:
            number = workflow_issue_number(data)
            prompt = handoff_same_prompt(name, int(number) if number else None, nxt,
                                         _handoff_same_auftrag(), _handoff_same_hooks(),
                                         _handoff_own_pane())
        except Exception:
            route, nxt = "none", None
    print(f"HANDOFF={route}")
    print(f"NEXT={nxt or 'none'}")
    if start:
        started, reason = "no", f"Weg {route}"
        if route == "herdr":
            try:
                started, reason = _handoff_same_start(name, data, nxt, prompt)
            except Exception as exc:
                started, reason = "no", f"Fehler {type(exc).__name__}"
        _print_same_start(started, reason, nxt)
    if prompt:
        print("PROMPT_BEGIN")
        print(prompt)
        print("PROMPT_END")


def _clear_worktree_path() -> "str | None":
    """Pfad der Arbeitskopie, in der die Sitzung laeuft (#1586), sonst None. Wirft nie."""
    top = _worktree_toplevel()
    return top if top and "/.claude/worktrees/" in top else None


def handoff_clear_prompt() -> "str | None":
    """Fortsetzungsauftrag nach dem Leeren derselben Sitzung (#1178): `handoff_same_prompt`
    ohne Schliess-Zeile; None ohne aktiven Workflow mit Folgebefehl. Wirft nie."""
    try:
        found = read_active_workflow_fast()
        if not found or not isinstance(found[1], dict):
            return None
        name, data = found
        nxt = expected_footer_command(data)
        if not (isinstance(nxt, str) and nxt.startswith("/")):
            return None
        number = workflow_issue_number(data)
        return handoff_same_prompt(name, int(number) if number else None, nxt,
                                   _handoff_same_auftrag(),
                                   str(Path(os.path.abspath(__file__)).parent), close=False,
                                   worktree=_clear_worktree_path())
    except Exception:
        return None


def _model_switch(nxt: str, data: dict) -> bool:
    """Verlangt der naechste Schritt ein anderes Modell als das laufende? (#782, #1178)"""
    wanted = _model_family(_session_model(nxt, data))
    return wanted is not None and wanted != _model_family(_current_session_model())


def _handoff_same_clear() -> bool:
    """`handoff --same --start` in der neuen App (#1178): dieselbe Sitzung leert sich per
    Helfer und setzt fort, auch ohne Workflow (dann mit gesichertem Stand). Nicht in
    `handed_over_panes`. False = alter Weg (keine App, Modellwechsel)."""
    try:
        import herdr_kontext
        if herdr_kontext.ziel() is None:
            return False
        found = read_active_workflow_fast()
        nxt = None
        if found and isinstance(found[1], dict):
            nxt = expected_footer_command(found[1])
            if (autonomy_mode() != "auto"
                    or not (isinstance(nxt, str) and nxt.startswith("/"))
                    or _model_switch(nxt, found[1])):
                return False
        result = herdr_kontext.leeren_starten(handoff_clear_prompt() if nxt else None)
    except Exception:
        return False
    if result is None:
        return False
    print(f"HANDOFF={'herdr' if result[0] == 'yes' else 'none'}")
    print(f"NEXT={nxt or 'none'}")
    _print_same_start(result[0], result[1], nxt or "die Arbeit", selbst=True)
    return True


SCHLIESSEN_KEIN = ("SCHLIESSEN=nichts: dieselbe Sitzung setzt im selben Terminal fort; "
                   "weder `hc kill` noch einen Bereich schließen (#1312)")
SCHLIESSEN_EIGENES = ("SCHLIESSEN=nur das eigene Terminal: `workflow.py close-self --same` "
                      "(= `hc kill $HC_TERMINAL_ID`), zeitversetzt nach der letzten Antwort; nie den ganzen Bereich schließen (#1312)")


def _print_same_start(started: str, reason, nxt, selbst: bool = False) -> None:
    """Zeilen `STARTED=`, `REASON=` (bei no) bzw. `FOOTER=` (bei yes) fuer
    `handoff --same --start` und `model-switch --start` (#716, #782)."""
    print(f"STARTED={started}")
    if started == "no":
        print(f"REASON={' '.join(str(reason or 'unbekannt').split())}")
    elif started == "yes":  # #716: Pflicht-Endzeile der Vorgaengerin
        print("FOOTER=" + END_WAITING.format(_one_line(f"frische Sitzung setzt {nxt} fort")))
        print(SCHLIESSEN_KEIN if selbst else SCHLIESSEN_EIGENES)  # #1312: je Weg


MODEL_FAMILIES = ("sonnet", "opus", "haiku", "fable")


def _model_family(model) -> "str | None":
    """Modell-Familie (#782): `sonnet|opus|haiku|fable`, sonst voller Name klein; leer -> None."""
    text = str(model or "").strip().lower()
    if not text:
        return None
    return next((f for f in MODEL_FAMILIES if f in text), text)


def _current_session_model() -> "str | None":
    """`message.model` der juengsten Assistenten-Zeile im eigenen Transcript (#782),
    `<synthetic>` und kaputte Zeilen uebersprungen; nichts gefunden -> None. Wirft nie."""
    try:
        from hook_utils import session_transcript_path
        path = session_transcript_path()
        if path is None:
            return None
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in reversed(lines):
            try:
                entry = json.loads(line)
            except Exception:
                continue
            if not isinstance(entry, dict) or entry.get("type") != "assistant":
                continue
            message = entry.get("message")
            model = message.get("model") if isinstance(message, dict) else None
            if isinstance(model, str) and model.strip() and model.strip() != "<synthetic>":
                return model.strip()
        return None
    except Exception:
        return None


def cmd_handoff(args: list[str]) -> None:
    """`handoff [--start] [--mark cloud|herdr]` (#667, #668): naechstes Auftrags-Issue frisch starten.

    Zeilen in dieser Reihenfolge: `HANDOFF=none|cloud|herdr|inline`, `NEXT=<M>|none`,
    bei cloud `REPO_URL=<https ohne .git>|none`, `HANDOFF_DONE=<weg>` wenn fuer
    NEXT schon ein Start vermerkt ist (#668), bei `--mark` `MARKED=yes|no`
    (+ `WARN=` bei Schreibfehler), bei `--start` `STARTED=yes|no|already`
    (+ `REASON=` bei no bzw. `WARN=` wenn der Start lief, der Vermerk aber
    scheiterte), bei HANDOFF != none der Startauftrag zwischen `PROMPT_BEGIN`
    und `PROMPT_END`. `--start` startet im Weg herdr eine neue Claude-Sitzung als
    eigenen Eintrag in der Seitenleiste (Arbeitsbereich, #743; Rueckfall Tab #694,
    dann Split); `--mark` vermerkt einen Start (Cloud: nach `create_session`).
    Vermerk im Auftragsfeld `handoff` (unter Sperre neu gelesen); derselbe Vermerk
    macht `--start` zu `STARTED=already`. Exit immer 0 (fail-open), ausser
    ungueltigen Argumenten (Usage auf stderr, Exit 1, keine Schreibung).
    `--same` (#696) uebergibt stattdessen den laufenden Workflow, siehe `_cmd_handoff_same`.
    `--close-prev` (#706) schliesst die Vorgaengerin, siehe `_cmd_handoff_close_prev`.
    """
    if args[:1] == ["--close-prev"]:
        return _cmd_handoff_close_prev(args[1:])
    start, mark, same = _handoff_parse(args)
    if same:
        _cmd_handoff_same(start)
        return
    route, nxt, auftrag, prompt = "none", None, None, None
    _HANDOFF_BELEGT.clear()
    try:
        route, nxt, auftrag = handoff_route()
        root = find_project_root()
        if route != "none":
            own = _handoff_own_issue()
            rest = [n for n in auftrag_open_issues(auftrag) if n != own]
            prompt = handoff_prompt(nxt, rest, auftrag, _handoff_hooks_rel(root), own,
                                    route=route, pane=_handoff_own_pane())
    except Exception:
        route, prompt = "none", None
    print(f"HANDOFF={route}")
    print(f"NEXT={nxt if nxt is not None else 'none'}")
    if _HANDOFF_BELEGT:  # #1503: direkt nach NEXT=
        print(f"BELEGT={','.join(str(n) for n in _HANDOFF_BELEGT)}")
    if route == "cloud":
        print(f"REPO_URL={_handoff_repo_url(root)}")
    done = {}
    if route != "none":
        done = (auftrag or {}).get("handoff") or {}
        if not isinstance(done, dict):
            done = {}
        if done.get("issue") == nxt:
            print(f"HANDOFF_DONE={done.get('mode') or 'unbekannt'}")
    if mark:
        marked, warn = "no", ""
        if route != "none":
            try:
                _handoff_mark(root, nxt, mark)
                marked = "yes"
            except Exception as exc:
                warn = f"Vermerk fehlgeschlagen ({type(exc).__name__})"
        print(f"MARKED={marked}")
        if warn:
            print(f"WARN={warn}")
    if start:
        started, reason, warn = "no", f"Weg {route}", ""
        try:
            if route != "none" and done.get("issue") == nxt:
                started, reason = "already", ""
            elif route == "herdr":
                import herdr_bridge
                ok, reason = _handoff_try_remote(root, nxt, auftrag)  # #585
                if not ok:
                    ok, reason = herdr_bridge.start_session(
                        prompt, root, _handoff_label(nxt), workspace=True,
                        model=_session_model(None, None), track=False)  # #867
                if ok:
                    started = "yes"
                    try:
                        _handoff_mark(root, nxt, "herdr")
                    except Exception as exc:
                        warn = f"Vermerk fehlgeschlagen ({type(exc).__name__})"
        except Exception as exc:
            started, reason = "no", f"Fehler {type(exc).__name__}"
        print(f"STARTED={started}")
        if started == "no":
            print(f"REASON={' '.join(str(reason or 'unbekannt').split())}")
        elif warn:
            print(f"WARN={warn}")
        if started == "yes":  # #716: Pflicht-Endzeile der Vorgaengerin
            print("FOOTER=" + END_WAITING.format(f"Claude startet #{nxt} aus deinem Auftrag"))
    if prompt:
        print("PROMPT_BEGIN")
        print(prompt)
        print("PROMPT_END")


def _green_artifact_file(rel: str) -> "Path | None":
    """Pfad des GREEN-Artefakts, nur wenn regulaere Datei innerhalb des Projekts (#471).

    Relative Pfade: Worktree vor Hauptrepo (#509, `_worktree_first_root`), Grenze
    nur gegen genau diese Wurzel. Absolute Pfade: innerhalb Worktree- oder
    Projekt-Root. Symlink, Verzeichnis, Geraet oder ausserhalb (nach
    `resolve()`) → None, ohne die Datei zu lesen. Fremde Worktrees unter dem
    Hauptrepo gelten als ausserhalb (#516).
    """
    import stat as _stat
    candidate = Path(rel)
    try:
        root = None
        if not candidate.is_absolute():
            root = _worktree_first_root(rel)
            candidate = root / candidate
        if not _stat.S_ISREG(os.lstat(candidate).st_mode):
            return None
        resolved = candidate.resolve(strict=True)
        if root is None:
            if not _inside_own_roots(resolved):
                return None
        elif (not resolved.is_relative_to(root.resolve())
              or is_foreign_worktree_path(resolved, _worktree_root_if_any(),
                                          find_project_root())):
            return None
    except (OSError, ValueError, RuntimeError):
        return None
    return resolved


COMMANDS = {
    "base-ref": cmd_base_ref,
    "deploy-config": cmd_deploy_config,
    "ship-status": cmd_ship_status,
    "close-self": cmd_close_self,
    "melden": cmd_melden,
    "ship-sweep": cmd_ship_sweep,
    "handoff": cmd_handoff,
    "claim": cmd_claim,
    "context": cmd_context,
}


def main():
    if len(sys.argv) < 2:
        print("Usage: workflow.py <command> [args...]", file=sys.stderr)
        print(f"Commands: {', '.join(COMMANDS.keys())}", file=sys.stderr)
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd not in COMMANDS:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        sys.exit(1)

    if any(a in ("--help", "-h") for a in sys.argv[2:]):  # #928: Hilfe ohne Wirkung
        print(f"Usage: workflow.py <cmd> [args...]  (aufgerufen: {cmd})")
        print(f"Commands: {', '.join(COMMANDS.keys())}")
        sys.exit(0)

    try:
        COMMANDS[cmd](sys.argv[2:])
    except UnsafeStateError as exc:
        # #416: unsicherer State → Meldung statt Traceback, kein Weiterarbeiten
        print(f"BLOCKED: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
