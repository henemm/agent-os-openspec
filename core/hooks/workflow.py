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
    python3 workflow.py deploy-config | base-ref
"""

from hook_utils import setup_path, find_project_root
from hook_utils import UnsafeStateError, atomic_write_json, read_state_json
from hook_utils import workflow_issue_number
from hook_utils import resolve_worktree_first, inside_own_roots
from hook_utils import (auftrag_settings, auftrag_path, read_auftrag, write_auftrag,
                        auftrag_open_issues, auftrag_autark_open, auftrag_owner_key)
setup_path()

import contextlib as _contextlib
import hashlib as _hashlib
import json
import os
import re as _re
import sys
import time
from datetime import datetime
from pathlib import Path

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
DIRECT_STEP = "Änderung und Tests, dann ausliefern"


def _valid_step_override(data: dict, phase: str) -> "str | None":
    """`step_override` (#514), nur bei passender Phase und erlaubtem Befehl, sonst None."""
    override = data.get("step_override")
    if not isinstance(override, dict) or override.get("phase") != phase:
        return None
    step = override.get("step")
    return step if isinstance(step, str) and step in _OVERRIDE_STEPS else None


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


END_WAITING = "⏳ Läuft noch: {}. Du musst nichts tun, ich melde mich."


def _one_line(value) -> str:
    """Freitext auf eine Zeile ohne Schlusspunkt bringen (fuer die Endzeilen)."""
    return " ".join(str(value).split()).rstrip(".")


def _waiting_stamp() -> str:
    """Zeitpunkt fuer `waiting_at` (#1011), UTC ISO in Sekunden."""
    from datetime import timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _score_stage(score) -> "str | None":
    """Score-Stufe aus `intake_score` (#620): "0", "1-3", "4-6", sonst None."""
    if not _is_num(score) or int(score) != score or not 0 <= score <= 6:
        return None
    return "0" if score == 0 else ("1-3" if score <= 3 else "4-6")


def _workflows_dir() -> Path:
    return find_project_root() / ".claude" / "workflows"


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


def _workflow_file(name: str) -> Path:
    return _workflows_dir() / f"{name}.json"


def _archive_dir() -> Path:
    return _workflows_dir() / "_archive"


def _atomic_write(path: Path, data: dict, keep_perms: bool = False) -> None:
    """Write JSON atomically via tempfile + rename (hook_utils.atomic_write_json)."""
    atomic_write_json(path, data, keep_perms=keep_perms)


def _read_workflow(path: Path) -> dict:
    """State nur aus echter eigener Datei lesen (#416, wirft UnsafeStateError)."""
    return read_state_json(path, find_project_root())


def read_active_workflow_fast() -> "tuple[str, dict] | None":
    """Return (name, data) for the active workflow, or None if no workflow is active.

    Never calls sys.exit(). Intended for hooks that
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


# Teil-Hash nur ueber den freigegebenen Teil (#439). Eine Quelle (hook_utils),
# hier re-exportiert: das CI-Gate ruft `workflow.frozen_spec_sha256` per
# getattr auf und faellt bei aelteren Kopien auf den Byte-Gesamt-Hash zurueck.
from hook_utils import frozen_spec_sha256  # noqa: E402,F401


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


# --- Commands ---


def cmd_claim(args: list[str]) -> None:
    """`claim <N> [--uebernehmen]`, `claim status [<N>]`, `claim freigeben [<N>]` (#1712)."""
    import claim_issue
    sys.exit(claim_issue.main(args))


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


def cmd_close_self(args: list[str]) -> None:
    """`close-self [--same] [--delay N] [--dry-run]` (#1574): eigene Sitzung schliessen."""
    import selbst_schliessen
    sys.exit(selbst_schliessen.main(args))


def cmd_melden(args: list[str]) -> None:
    """`melden <Adresse> "<Text>"` (#1593): Meldung an eine Sitzung, auch auf anderem Rechner."""
    import melden
    sys.exit(melden.main(args))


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


def _handoff_rest_line(open_rest: "list[int]", auftrag: dict) -> "str | None":
    """Restliche Issues des Auftrags als Text (#1712: `queue add` gibt es nicht mehr)."""
    if not open_rest:
        return None
    line = ("Danach offen im selben Auftrag: "
            + ", ".join(f"#{n}" for n in open_rest)
            + " (je Issue eine eigene Sitzung).")
    note = " ".join((auftrag.get("note") or "").split())
    return f"{line} Hinweis zum Auftrag: {note}" if note else line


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
    rest_line = _handoff_rest_line([n for n in open_rest if n != number], auftrag)
    report =([f"Nenne in deiner ersten Meldung in einem Satz das Ergebnis von #{prev} "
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
        *_handoff_steps([close, rest_line]),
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
    Restzeile wie `handoff_prompt` (alle offenen Issues) und die autark-Zeile.
    Stand am Issue (#1712: `resume`/`waiting` gibt es nicht mehr); Schritt 1 schliesst die Vorgaengerin (#706),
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
        steps += [_handoff_rest_line(
            [n for n in auftrag_open_issues(auftrag) if n != number], auftrag)]
    if number:
        steps += [f"Lies den Stand am Issue #{number} (letzter Stand-Kommentar)."]
    steps += [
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
                 "(erledigt und nächster Schritt).")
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


COMMANDS = {
    "base-ref": cmd_base_ref,
    "deploy-config": cmd_deploy_config,
    "close-self": cmd_close_self,
    "melden": cmd_melden,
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
