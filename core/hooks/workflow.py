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
from hook_utils import (auftrag_settings, auftrag_path, read_auftrag, write_auftrag,
                        auftrag_open_issues, auftrag_autark_open, auftrag_owner_key)
setup_path()

import json
import os
import re as _re
import sys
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


END_WAITING = "⏳ Läuft noch: {}. Du musst nichts tun, ich melde mich."


def _one_line(value) -> str:
    """Freitext auf eine Zeile ohne Schlusspunkt bringen (fuer die Endzeilen)."""
    return " ".join(str(value).split()).rstrip(".")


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
        import herdr_kontext  # #1745: dieselbe Entscheidung wie der Stop-Hook
        grund = herdr_kontext.kontext_grund(settings, tokens, baseline)
        cut = "on" if grund == "schwelle" else "off"
        grown = grund == "wachstum" and own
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


def _handoff_own_pane() -> "str | None":
    """Eigene Herdr-Pane, in der neuen App die Terminal-ID (#1116), oder None. Wirft nie."""
    try:
        import herdr_bridge
        return herdr_bridge.eigene_sitzung()
    except Exception:
        return None


def _cmd_handoff_same(start: bool) -> None:
    """`handoff --same [--start]` (#696): dieselbe Sitzung leert sich und setzt fort.

    Zeilen: `HANDOFF=herdr|none`, `NEXT=none`, bei `--start`
    `STARTED=yes|no|already` (+ `REASON=` bei no). Ohne `--start` keine Schreibung. Exit 0.
    """
    if start and _handoff_same_clear():
        return
    print("HANDOFF=none")
    print("NEXT=none")
    if start:
        _print_same_start("no", "Weg none", None)


def _handoff_same_clear() -> bool:
    """`handoff --same --start` in der neuen App (#1178): dieselbe Sitzung leert sich per
    Helfer und setzt fort (mit gesichertem Stand). False = keine App."""
    try:
        import herdr_kontext
        if herdr_kontext.ziel() is None:
            return False
        result = herdr_kontext.leeren_starten(None)
    except Exception:
        return False
    if result is None:
        return False
    print(f"HANDOFF={'herdr' if result[0] == 'yes' else 'none'}")
    print("NEXT=none")
    _print_same_start(result[0], result[1], "die Arbeit", selbst=True)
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
