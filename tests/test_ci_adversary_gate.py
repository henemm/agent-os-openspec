"""TDD RED — Issue #325: CI-Gate für den gestempelten Adversary-Nachweis.

Spec: docs/specs/feat-325-ci-adversary-gate.md (AC-1 … AC-22, je AC ein Test).

Heute prüft nur das lokale Commit-Gate 5c, ob ein Adversary-Nachweis vorliegt.
`scripts/ci_adversary_gate.py` prüft dasselbe serverseitig: Jeder PR mit
Code-Änderung braucht einen im PR enthaltenen, gültigen Dialog, der jede
geänderte Code-Datei an den PR-Stand bindet — über den ganzen Datei-Hash ODER
über den rebase-stabilen Änderungs-Fingerabdruck `fp`.

Verträge, die diese Tests zusätzlich zur Spec festlegen:

- Aufruf des Gates: `python3 <repo>/scripts/ci_adversary_gate.py --base origin/main`
  mit cwd = PR-Checkout (wie das Spec-Gate: `--base` ist ein vollständiger Ref).
- Dialog im PR: Standardpfad `docs/artifacts/<wf>/adversary-dialog.md`.
- Fingerabdruck (Spec-Formel, hier unabhängig nachgerechnet in `_fp`): sha256
  über die BYTES der Ausgabe von
  `git diff --no-color --no-ext-diff --no-renames --diff-algorithm=myers -U0 <base> -- <datei>`
  nach Entfernen der Kopf-/Hunk-Zeilen; die übrigen Zeilen bleiben unverändert
  samt ihrem Zeilenende (`splitlines(keepends=True)`, dann aneinandergehängt).
- Gate-Tests bauen echte temporäre Git-Repos mit `refs/remotes/origin/main`
  (Muster: tests/test_adversary_rebase_289.py); das `.claude/` dieses Repos wird
  nie berührt, Subprozesse laufen mit bereinigter Umgebung.
"""

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
GATE = REPO_ROOT / "scripts" / "ci_adversary_gate.py"
SHIP = REPO_ROOT / "scripts" / "ship.py"

WF = "wf-325"
DIALOG_REL = f"docs/artifacts/{WF}/adversary-dialog.md"
CODE = "src/app.py"
OTHER = "src/other.py"
LINES = [f"line_{i} = {i}" for i in range(1, 41)]
CFG_ON = "ci_adversary_gate:\n  enabled: true\n"
FP_STRIP_PREFIXES = (
    "diff --git", "index ", "--- ", "+++ ", "@@", "new file mode",
    "deleted file mode", "old mode", "new mode", "similarity", "rename",
)
FREIGABE = "## Freigabe trotz AMBIGUOUS"
HEX64 = re.compile(r"[0-9a-f]{64}")


# --- Umgebung (hermetisch) ---------------------------------------------------

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "PYTHONPATH"}


def _base_env() -> dict:
    # GIT_* raus: ein geerbtes GIT_DIR würde Fixture-Befehle aufs echte Repo lenken
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _project_env(proj: Path) -> dict:
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _git(repo: Path, *args: str, check: bool = True) -> str:
    res = subprocess.run(
        ["git", "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(repo), capture_output=True, text=True, env=_base_env(),
    )
    if check:
        assert res.returncode == 0, f"git {args} failed: {res.stderr}"
    return res.stdout.strip()


def _write(root: Path, rel: str, content: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def _write_lines(root: Path, lines: list) -> None:
    _write(root, CODE, "\n".join(lines) + "\n")


def _commit(repo: Path, msg: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", msg)
    return _git(repo, "rev-parse", "HEAD")


def _sha_file(repo: Path, rel: str) -> str:
    return hashlib.sha256((repo / rel).read_bytes()).hexdigest()


def _fp(repo: Path, rel: str, base: str) -> str:
    """Änderungs-Fingerabdruck nach der Spec-Formel, unabhängig nachgerechnet."""
    res = subprocess.run(
        ["git", "diff", "--no-color", "--no-ext-diff", "--no-renames",
         "--diff-algorithm=myers", "-U0", base, "--", rel],
        cwd=str(repo), capture_output=True, env=_base_env(),
    )
    assert res.returncode == 0, res.stderr
    # Kopfzeilen nur vor dem ersten `@@` entfernen; danach nur `@@`-Zeilen —
    # eine Inhaltszeile `-- x`/`++ x` erscheint als `--- x`/`+++ x` (F001).
    kept, in_hunk = [], False
    for line in res.stdout.splitlines(keepends=True):
        text = line.decode("utf-8", "replace")
        if text.startswith("diff --git"):
            in_hunk = False
        elif text.startswith("@@"):
            in_hunk = True
        elif in_hunk or not text.startswith(FP_STRIP_PREFIXES):
            kept.append(line)
    return hashlib.sha256(b"".join(kept)).hexdigest()


def _merge_base(repo: Path) -> str:
    return _git(repo, "merge-base", "origin/main", "HEAD")


# --- PR-Repo und Dialog ------------------------------------------------------

def _make_pr_repo(root: Path, *, config: "str | None" = CFG_ON,
                  own_change: bool = True, extra_base: "dict | None" = None) -> Path:
    """main (= origin/main) mit Code + Config, Zweig `feature` mit eigener Änderung."""
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _write_lines(root, LINES)
    _write(root, "README.md", "# Projekt\n")
    if config is not None:
        _write(root, "openspec.yaml", config)
    for rel, content in (extra_base or {}).items():
        _write(root, rel, content)
    base = _commit(root, "base")
    _git(root, "update-ref", "refs/remotes/origin/main", base)
    _git(root, "checkout", "-q", "-b", "feature")
    if own_change:
        own = list(LINES)
        own[29] = "line_30 = 'eigene Aenderung'"
        _write_lines(root, own)
        _commit(root, "eigene Aenderung")
    return root


def _dialog_body(verdict: str = "VERIFIED", files=(CODE,), rounds: int = None,
                 unchecked: bool = False) -> str:
    from_rounds = rounds if rounds is not None else _min_rounds()
    lines = [f"# Adversary Dialog — {WF}", "Spec: docs/specs/feat-x.md", "",
             "## Checkliste"]
    for i, rel in enumerate(files, 1):
        lines.append(f"- [x] AC-{i}: Verhalten belegt — Beweis: Testlauf")
        lines.append(f"  Code reference: {rel}:30")
    if unchecked:
        lines.append("- [ ] AC-99: noch offen — OFFEN")
    lines += ["", "## Dialog", ""]
    for n in range(1, from_rounds + 1):
        lines += [f"### Runde {n}", f"**Adversary:** Angriff {n}",
                  f"**Implementierer:** Beweis {n}", ""]
    lines += ["## Verdict", f"**{verdict}**", ""]
    return "\n".join(lines)


def _stamp_block(repo: Path, files=(CODE,)) -> str:
    """'## Geprüfte Dateien' (sha256) + '## Prüfbasis' (base + fp) wie der Stempel."""
    base = _merge_base(repo)
    out = ["## Geprüfte Dateien", ""]
    for rel in sorted(files):
        out.append(f"- sha256:{_sha_file(repo, rel)}  {rel}")
    out += ["", "## Prüfbasis", "", f"- base: {base}"]
    for rel in sorted(files):
        out.append(f"- fp:{_fp(repo, rel, base)}  {rel}")
    out.append("")
    return "\n".join(out)


def _add_dialog(repo: Path, *, verdict: str = "VERIFIED", files=(CODE,),
                rounds: int = None, unchecked: bool = False, extra: str = "",
                commit: bool = True) -> Path:
    art = repo / DIALOG_REL
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(_dialog_body(verdict, files, rounds, unchecked) + "\n"
                   + _stamp_block(repo, files) + extra)
    if commit:
        _commit(repo, "Adversary-Nachweis")
    return art


def _advance_main_and_rebase(repo: Path, change) -> str:
    """main bekommt einen Commit (Nachbarbereich), `feature` setzt per Rebase auf."""
    _git(repo, "checkout", "-q", "main")
    lines = list(LINES)
    change(lines)
    _write_lines(repo, lines)
    new_main = _commit(repo, "upstream")
    _git(repo, "update-ref", "refs/remotes/origin/main", new_main)
    _git(repo, "checkout", "-q", "feature")
    _git(repo, "rebase", "-q", "main")
    return new_main


def _neighbor_change(lines: list) -> None:
    lines[2] = "line_3 = 'upstream fern'"
    lines[31] = "line_32 = 'upstream nah'"  # Nachbarbereich der eigenen Zeile 30


def _gate(repo: Path, *extra: str) -> "tuple[int, str]":
    assert GATE.is_file(), f"{GATE.relative_to(REPO_ROOT)} fehlt (AC: neues CI-Gate)"
    res = subprocess.run(
        [sys.executable, str(GATE), "--base", "origin/main", *extra],
        cwd=str(repo), capture_output=True, text=True, env=_base_env(), timeout=120,
    )
    return res.returncode, res.stdout + res.stderr


def _min_rounds() -> int:
    mod = _adversary_dialog()
    return mod.MIN_ROUNDS


def _adversary_dialog():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import adversary_dialog  # noqa: PLC0415
    return adversary_dialog


@pytest.fixture
def ad(tmp_path, monkeypatch):
    """adversary_dialog in-process, hermetisch: kein echter Workflow-State."""
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "CLAUDE_PROJECT_DIR"):
        monkeypatch.delenv(var, raising=False)
    mod = _adversary_dialog()
    monkeypatch.setattr(mod, "_persist_adversary_metrics", lambda scan: "")
    return mod


# --- AC-1 / AC-2: Fingerabdruck und Stempel ---------------------------------

def test_change_fingerprint_rebase_stable(tmp_path, monkeypatch, ad):
    """AC-1.
    GIVEN eine Code-Datei mit eigener Änderung (Zeile 30) gegen Basis B1
    WHEN  `change_fingerprint` vor und nach einem Rebase auf eine Basis B2 läuft,
          die den Nachbarbereich (Zeile 3 und 32) geändert hat
    THEN  ist der Fingerabdruck identisch (64 hex, = Spec-Formel);
          nach Änderung der eigenen Zeile ist er verschieden.
    """
    fn = getattr(ad, "change_fingerprint", None)
    assert callable(fn), "adversary_dialog.change_fingerprint fehlt"
    repo = _make_pr_repo(tmp_path / "repo")
    monkeypatch.setattr(ad, "_hash_root", lambda: repo)
    monkeypatch.chdir(repo)

    base1 = _merge_base(repo)
    fp1 = fn(CODE, base1)
    assert isinstance(fp1, str) and HEX64.fullmatch(fp1), fp1
    assert fp1 == _fp(repo, CODE, base1), "Fingerabdruck weicht von der Spec-Formel ab"

    base2 = _advance_main_and_rebase(repo, _neighbor_change)
    assert base2 != base1
    fp2 = fn(CODE, _merge_base(repo))
    assert fp2 == fp1, "Rebase mit geändertem Nachbarbereich änderte den Fingerabdruck"

    text = (repo / CODE).read_text().replace("eigene Aenderung", "andere Aenderung")
    (repo / CODE).write_text(text)
    fp3 = fn(CODE, _merge_base(repo))
    assert fp3 != fp1, "geänderte eigene Zeile muss den Fingerabdruck ändern"


def test_stamp_writes_fp_lines(tmp_path, monkeypatch, ad):
    """AC-2.
    GIVEN ein Stempelvorgang mit Git und `origin/main`
    WHEN  `stamp_dialog_artifact` läuft
    THEN  enthält `## Prüfbasis` je Datei `- fp:<64hex>  <pfad>` (= Spec-Formel gegen
          merge-base origin/main HEAD); ohne `origin/main` bzw. ohne Git fehlt die
          Zeile, ohne Fehler.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    monkeypatch.setattr(ad, "_hash_root", lambda: repo)
    monkeypatch.chdir(repo)
    art = repo / "dialog.md"
    art.write_text(_dialog_body())
    ok, msg = ad.stamp_dialog_artifact(str(art))
    assert ok, msg
    text = art.read_text()
    assert ad.REVIEW_BASE_SECTION in text
    block = text[text.rindex(ad.REVIEW_BASE_SECTION):]
    m = re.search(r"(?m)^- fp:([0-9a-f]{64})  (\S+)\s*$", block)
    assert m, f"keine '- fp:<64hex>  <pfad>'-Zeile im Prüfbasis-Block:\n{block}"
    assert m.group(2) == CODE
    assert m.group(1) == _fp(repo, CODE, _merge_base(repo))

    # ohne origin/main: kein fp, kein Fehler
    _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    art2 = repo / "dialog2.md"
    art2.write_text(_dialog_body())
    ok, msg = ad.stamp_dialog_artifact(str(art2))
    assert ok, msg
    assert "fp:" not in art2.read_text()

    # ohne Git: kein fp, kein Fehler
    plain = tmp_path / "plain"
    _write(plain, CODE, "\n".join(LINES) + "\n")
    monkeypatch.setattr(ad, "_hash_root", lambda: plain)
    monkeypatch.chdir(plain)
    art3 = plain / "dialog.md"
    art3.write_text(_dialog_body())
    ok, msg = ad.stamp_dialog_artifact(str(art3))
    assert ok, msg
    assert "fp:" not in art3.read_text()


# --- AC-3 … AC-17: CI-Gate gegen temporäre Git-Repos -------------------------

def test_valid_dialog_passes(tmp_path):
    """AC-3.
    GIVEN ein PR mit Code-Datei, gültigem Dialog und passendem Hash
    WHEN  das CI-Gate läuft
    THEN  Exit 0.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    _add_dialog(repo)
    rc, out = _gate(repo)
    assert rc == 0, out


def test_rebase_neighbor_change_stays_green(tmp_path):
    """AC-4.
    GIVEN ein gültig gestempelter PR, danach auf eine Basis mit geänderten
          Nachbarzeilen umgepflanzt (Datei-Hash passt nicht mehr)
    WHEN  das CI-Gate läuft
    THEN  Exit 0 — Bindung über `fp`.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    stamped = _sha_file(repo, CODE)
    _add_dialog(repo)
    _advance_main_and_rebase(repo, _neighbor_change)
    assert _sha_file(repo, CODE) != stamped, "Fixture: Hash müsste abweichen"
    rc, out = _gate(repo)
    assert rc == 0, out


def test_own_line_changed_blocks(tmp_path):
    """AC-5.
    GIVEN ein Dialog mit passendem Stempel
    WHEN  danach eine eigene Zeile der Code-Datei geändert (und committet) wird
    THEN  Exit 1, die Datei wird genannt.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    _add_dialog(repo)
    text = (repo / CODE).read_text().replace("eigene Aenderung", "heimlich geaendert")
    (repo / CODE).write_text(text)
    _commit(repo, "Nacharbeit nach dem Dialog")
    rc, out = _gate(repo)
    assert rc == 1, out
    assert CODE in out


def test_missing_dialog_blocks(tmp_path):
    """AC-6.
    GIVEN ein PR mit Code-Änderung ohne Dialog im PR
    WHEN  das CI-Gate läuft
    THEN  Exit 1 mit Hinweis auf den fehlenden Nachweis.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    rc, out = _gate(repo)
    assert rc == 1, out
    assert re.search(r"(?i)adversary|dialog|nachweis", out), out


def test_unbound_file_blocks(tmp_path):
    """AC-7.
    GIVEN ein gültiger Dialog, der eine geänderte Code-Datei nicht im letzten
          `## Geprüfte Dateien`-Block führt
    WHEN  das CI-Gate läuft
    THEN  Exit 1 mit Nennung der Datei.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    _write(repo, OTHER, "VALUE = 1\n")
    _commit(repo, "zweite Code-Datei")
    _add_dialog(repo, files=(CODE,))
    rc, out = _gate(repo)
    assert rc == 1, out
    assert OTHER in out


def test_broken_verdict_blocks(tmp_path):
    """AC-8.
    GIVEN ein Dialog mit Verdict BROKEN
    WHEN  das CI-Gate läuft
    THEN  Exit 1.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    _add_dialog(repo, verdict="BROKEN")
    rc, out = _gate(repo)
    assert rc == 1, out
    assert "BROKEN" in out


def test_ambiguous_requires_release_section(tmp_path):
    """AC-9.
    GIVEN ein Dialog mit Verdict AMBIGUOUS
    WHEN  er keinen bzw. einen leeren Abschnitt `## Freigabe trotz AMBIGUOUS` hat
    THEN  Exit 1; mit nichtleerem Abschnitt Exit 0.
    """
    bare = _make_pr_repo(tmp_path / "ohne")
    _add_dialog(bare, verdict="AMBIGUOUS")
    rc, out = _gate(bare)
    assert rc == 1, out

    empty = _make_pr_repo(tmp_path / "leer")
    _add_dialog(empty, verdict="AMBIGUOUS", extra=f"\n{FREIGABE}\n\n")
    rc, out = _gate(empty)
    assert rc == 1, out

    released = _make_pr_repo(tmp_path / "frei")
    _add_dialog(released, verdict="AMBIGUOUS",
                extra=f"\n{FREIGABE}\n\nBefund F1 bewusst akzeptiert (User-Review).\n")
    rc, out = _gate(released)
    assert rc == 0, out


def test_skip_trailer_with_and_without_reason(tmp_path):
    """AC-10.
    GIVEN ein PR-Commit mit Trailer `Adversary-Gate: skip <Grund>`
    WHEN  das CI-Gate läuft
    THEN  Exit 0 und der Grund wird ausgegeben; bei leerem Grund Exit 1.
    """
    reason = "Notfall-Hotfix ohne Dialog"
    repo = _make_pr_repo(tmp_path / "grund")
    _git(repo, "commit", "-q", "--allow-empty", "-m",
         f"hotfix\n\nAdversary-Gate: skip {reason}\n")
    rc, out = _gate(repo)
    assert rc == 0, out
    assert reason in out

    repo2 = _make_pr_repo(tmp_path / "leer")
    _git(repo2, "commit", "-q", "--allow-empty", "-m",
         "hotfix\n\nAdversary-Gate: skip\n")
    rc, out = _gate(repo2)
    assert rc == 1, out


def test_fast_spec_exempt(tmp_path):
    """AC-11.
    GIVEN ein PR mit Code-Änderung und Fast-Spec unter `docs/specs/fast/`
    WHEN  das CI-Gate läuft
    THEN  Exit 0 ohne Dialog.
    """
    repo = _make_pr_repo(tmp_path / "repo")
    _write(repo, "docs/specs/fast/fix-klein.md", "# Fast Track\n")
    _commit(repo, "fast spec")
    rc, out = _gate(repo)
    assert rc == 0, out


def test_docs_only_exempt(tmp_path):
    """AC-12.
    GIVEN ein PR ohne Code-Datei (nur Doku)
    WHEN  das CI-Gate läuft
    THEN  Exit 0.
    """
    repo = _make_pr_repo(tmp_path / "repo", own_change=False)
    _write(repo, "README.md", "# Projekt\n\nMehr Doku.\n")
    _write(repo, "docs/notes.md", "Notiz\n")
    _commit(repo, "nur Doku")
    rc, out = _gate(repo)
    assert rc == 0, out


def test_kill_switch(tmp_path):
    """AC-13.
    GIVEN `ci_adversary_gate.enabled: false` in der Basis-Config
    WHEN  das CI-Gate läuft
    THEN  Exit 0 auch ohne Dialog.
    """
    repo = _make_pr_repo(tmp_path / "repo",
                         config="ci_adversary_gate:\n  enabled: false\n")
    rc, out = _gate(repo)
    assert rc == 0, out


def test_warn_mode_exit_zero(tmp_path):
    """AC-14.
    GIVEN `mode: warn`
    WHEN  Befunde vorliegen (Code ohne Dialog)
    THEN  werden sie ausgegeben, Exit 0; ohne Angabe gilt `block` (Exit 1).
    """
    repo = _make_pr_repo(tmp_path / "warn",
                         config="ci_adversary_gate:\n  enabled: true\n  mode: warn\n")
    rc, out = _gate(repo)
    assert rc == 0, out
    assert CODE in out, "warn-Modus muss die Befunde ausgeben"

    repo2 = _make_pr_repo(tmp_path / "default", config=CFG_ON)
    rc, out = _gate(repo2)
    assert rc == 1, out


def test_config_from_base_not_pr_head(tmp_path):
    """AC-15.
    GIVEN ein PR, der die Config im PR-Head auf `enabled: false` setzt, die Basis nicht
    WHEN  das CI-Gate läuft
    THEN  gilt die Basis-Config: Exit 1 ohne Dialog.
    """
    repo = _make_pr_repo(tmp_path / "repo", config=CFG_ON)
    _write(repo, "openspec.yaml", "ci_adversary_gate:\n  enabled: false\n")
    _commit(repo, "Gate im PR abschalten")
    rc, out = _gate(repo)
    assert rc == 1, out


def test_deleted_file_needs_no_binding(tmp_path):
    """AC-16.
    GIVEN eine gelöschte Code-Datei in der Änderungsmenge
    WHEN  das CI-Gate läuft
    THEN  braucht sie keine Bindung (Dialog bindet nur die verbleibende Datei).
    """
    repo = _make_pr_repo(tmp_path / "repo", extra_base={"src/old.py": "OLD = 1\n"})
    _git(repo, "rm", "-q", "src/old.py")
    _commit(repo, "alte Datei entfernt")
    _add_dialog(repo, files=(CODE,))
    rc, out = _gate(repo)
    assert rc == 0, out


def test_dialog_rules_shared_with_validator(tmp_path):
    """AC-17.
    GIVEN Dialoge mit zu wenigen Runden bzw. unvollständiger Checkliste
    WHEN  das CI-Gate läuft
    THEN  Exit 1 nach denselben Regeln wie `validate_dialog_artifact_ex`
          (Mindestrunden `MIN_ROUNDS`; die Meldung des Validators erscheint).
    """
    ad = _adversary_dialog()

    few = _make_pr_repo(tmp_path / "runden")
    art = _add_dialog(few, rounds=ad.MIN_ROUNDS - 1)
    ok, msg, _kind = ad.validate_dialog_artifact_ex(str(art), min_rounds=ad.MIN_ROUNDS)
    assert not ok and "Runde" in msg, f"Fixture: {msg}"
    rc, out = _gate(few)
    assert rc == 1, out
    assert msg in out, f"Validator-Meldung {msg!r} fehlt in der Gate-Ausgabe:\n{out}"

    open_item = _make_pr_repo(tmp_path / "checkliste")
    art = _add_dialog(open_item, unchecked=True)
    ok, msg, _kind = ad.validate_dialog_artifact_ex(str(art), min_rounds=ad.MIN_ROUNDS)
    assert not ok and "offen" in msg, f"Fixture: {msg}"
    rc, out = _gate(open_item)
    assert rc == 1, out
    assert msg in out, f"Validator-Meldung {msg!r} fehlt in der Gate-Ausgabe:\n{out}"


# --- AC-18 … AC-21: lokale Fortschreibung ------------------------------------

def _make_project(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q")
    (root / ".claude" / "workflows").mkdir(parents=True)
    return root


def _registered(path: str, art_type: str = "adversary_dialog",
                phase: str = "phase6b_adversary") -> dict:
    return {"type": art_type, "path": path, "description": f"{art_type} fixture",
            "phase": phase, "created": "2026-12-02T10:00:00"}


def _write_state(root: Path, *, verdict=None, phase="phase6_implement",
                 artifacts=(), **extra) -> Path:
    data = {
        "name": WF, "workflow_type": "feature", "current_phase": phase,
        "context_file": "docs/context.md", "spec_file": "docs/specs/s.md",
        "spec_approved": True, "red_test_done": True,
        "test_artifacts": [dict(a) for a in artifacts],
        "adversary_verdict": verdict, "phase_transitions": [], "phase_log": [],
    }
    data.update(extra)
    path = root / ".claude" / "workflows" / f"{WF}.json"
    path.write_text(json.dumps(data, indent=2))
    return path


def _hook(script: str, args: list, cwd: Path, env: dict, stdin: "str | None" = None):
    io = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run([sys.executable, str(HOOKS_DIR / script), *args],
                          capture_output=True, text=True, cwd=str(cwd), env=env,
                          timeout=60, **io)


def test_override_ambiguous_writes_section(tmp_path):
    """AC-18.
    GIVEN ein aktiver Workflow mit registriertem AMBIGUOUS-Dialog-Artefakt
    WHEN  `workflow.py override-ambiguous <grund>` ausgeführt wird
    THEN  steht der Grund im State UND im Abschnitt `## Freigabe trotz AMBIGUOUS`
          des registrierten Dialog-Artefakts.
    """
    proj = _make_project(tmp_path / "proj")
    rel = f"docs/artifacts/{WF}/dialog-final.md"  # bewusst nicht der Standardpfad
    _write(proj, rel, _dialog_body(verdict="AMBIGUOUS"))
    _write_state(proj, verdict="AMBIGUOUS:User review", phase="phase6b_adversary",
                 artifacts=[_registered(rel)])
    reason = "Befund F2 ist Absicht, mit PO abgestimmt"

    r = _hook("workflow.py", ["override-ambiguous", reason], proj, _project_env(proj))

    assert r.returncode == 0, r.stdout + r.stderr
    state = json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())
    assert state["adversary_ambiguous_override"]["reason"] == reason
    text = (proj / rel).read_text()
    assert FREIGABE in text, f"Abschnitt {FREIGABE!r} fehlt im Dialog:\n{text}"
    section = text[text.rindex(FREIGABE) + len(FREIGABE):]
    nxt = re.search(r"(?m)^##\s", section)
    section = section[:nxt.start()] if nxt else section
    assert reason in section, f"Grund nicht im Abschnitt:\n{section}"


def _import_setup():
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import setup as setup_py  # noqa: PLC0415
    return setup_py


TRIPLE = ("!docs/artifacts/*/", "docs/artifacts/*/*", "!docs/artifacts/*/adversary-dialog.md")


def _ignored(repo: Path, rel: str) -> bool:
    res = subprocess.run(["git", "check-ignore", "-q", rel], cwd=str(repo),
                         capture_output=True, env=_base_env())
    assert res.returncode in (0, 1), res.stderr
    return res.returncode == 0


def test_setup_gitignore_idempotent_and_workflow_install(tmp_path, capsys):
    """AC-19.
    GIVEN eine Konsumenten-`.gitignore` (mit `docs/artifacts/*`)
    WHEN  setup.py die `.gitignore` zweimal pflegt
    THEN  steht die Dreierregel genau einmal darin; `git check-ignore` meldet
          `docs/artifacts/<wf>/adversary-dialog.md` als nicht ignoriert, andere Dateien
          dort als ignoriert (im Framework-Repo ebenso); `install_ci_gate` kopiert das
          Gate, installiert `adversary-gate.yml` mit Default `warn` und überschreibt
          eine vorhandene Datei nie.
    """
    setup_py = _import_setup()
    proj = tmp_path / "consumer"
    proj.mkdir()
    _git(proj, "init", "-q")
    (proj / ".gitignore").write_text("node_modules/\ndocs/artifacts/*\n")

    setup_py.ensure_gitignore_entries(proj)
    setup_py.ensure_gitignore_entries(proj)
    entries = [line.strip() for line in (proj / ".gitignore").read_text().splitlines()]
    for rule in TRIPLE:
        assert entries.count(rule) == 1, f"{rule!r} {entries.count(rule)}x in .gitignore"
    assert entries.index(TRIPLE[0]) < entries.index(TRIPLE[1]) < entries.index(TRIPLE[2])

    _write(proj, DIALOG_REL, "dialog\n")
    _write(proj, f"docs/artifacts/{WF}/test-red-output.txt", "log\n")
    assert not _ignored(proj, DIALOG_REL), "Dialog bleibt ignoriert — CI sieht ihn nie"
    assert _ignored(proj, f"docs/artifacts/{WF}/test-red-output.txt")

    # Framework-Repo selbst (nur lesend)
    assert not _ignored(REPO_ROOT, "docs/artifacts/x-325-probe/adversary-dialog.md")
    assert _ignored(REPO_ROOT, "docs/artifacts/x-325-probe/test-red-output.txt")

    setup_py.install_ci_gate(proj)
    copied = proj / ".claude" / "scripts" / "ci_adversary_gate.py"
    assert copied.is_file(), "install_ci_gate kopiert ci_adversary_gate.py nicht"
    assert copied.read_bytes() == GATE.read_bytes()
    action = proj / ".github" / "workflows" / "adversary-gate.yml"
    assert action.is_file(), "adversary-gate.yml nicht installiert"
    text = action.read_text()
    assert "ci_adversary_gate.py" in text
    assert "warn" in text, "Konsumenten-Default muss warn sein"
    assert any("block" in line for line in text.splitlines() if line.lstrip().startswith("#")), \
        "Umschalten auf block gehört als Kommentar in die Vorlage"

    custom = "# eigene CI des Projekts\nname: eigen\n"
    action.write_text(custom)
    setup_py.install_ci_gate(proj)
    assert action.read_text() == custom, "vorhandene adversary-gate.yml überschrieben"
    capsys.readouterr()


def test_ship_stages_dialog(tmp_path):
    """AC-20.
    GIVEN ein aktiver Workflow mit registriertem bzw. Standard-Dialog (untracked)
    WHEN  `scripts/ship.py` ausliefert (Push auf ein lokales origin, `gh` fehlt)
    THEN  ist der Dialog Teil des gepushten Commits — andere lose Dateien nicht.
    """
    git_bin = shutil.which("git")
    assert git_bin
    bindir = tmp_path / "bin"
    bindir.mkdir()
    os.symlink(git_bin, bindir / "git")  # PATH ohne gh: ship.py endet nach dem Push

    for case, rel, registered in (
        ("registriert", f"docs/artifacts/{WF}/dialog-final.md", True),
        ("standard", DIALOG_REL, False),
    ):
        origin = tmp_path / case / "origin.git"
        origin.mkdir(parents=True)
        _git(origin, "init", "-q", "--bare", "-b", "main")
        proj = tmp_path / case / "proj"
        proj.mkdir()
        _git(proj, "init", "-q", "-b", "main")
        _write(proj, ".gitignore", ".claude/\n")
        _write(proj, "README.md", "# Projekt\n")
        _commit(proj, "base")
        _git(proj, "remote", "add", "origin", str(origin))
        _git(proj, "push", "-q", "origin", "main")
        _git(proj, "checkout", "-q", "-b", "feat-325-ship")
        _write(proj, CODE, "VALUE = 1\n")
        _commit(proj, "code")
        _write(proj, rel, _dialog_body())
        _write(proj, "notizen.txt", "lose Datei\n")
        (proj / ".claude" / "workflows").mkdir(parents=True)
        _write_state(proj, verdict="VERIFIED:pytest", phase="phase7_validate",
                     artifacts=[_registered(rel)] if registered else [])

        env = _project_env(proj)
        env["PATH"] = str(bindir)
        # CI-Runner haben keine globale Git-Identitaet; ship.py committet den Dialog selbst.
        env.update({"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                    "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"})
        r = subprocess.run([sys.executable, str(SHIP), "--no-wait"], cwd=str(proj),
                           capture_output=True, text=True, env=env, timeout=120)

        pushed = _git(origin, "ls-tree", "-r", "--name-only", "refs/heads/feat-325-ship",
                      check=False)
        assert CODE in pushed, f"[{case}] Push fehlgeschlagen: {r.stdout}{r.stderr}"
        assert rel in pushed.splitlines(), (
            f"[{case}] Dialog {rel} nicht im gepushten Commit:\n{pushed}\n{r.stdout}{r.stderr}")
        assert "notizen.txt" not in pushed.splitlines(), f"[{case}] fremde Datei mitgestagt"


def test_bash_gate_5c_unversioned_hint(tmp_path):
    """AC-21.
    GIVEN ein gültiger, gestempelter Dialog, der untracked bzw. ignoriert ist
    WHEN  das Commit-Gate 5c läuft
    THEN  blockiert es mit Hinweis `git add <pfad>` und schreibt selbst keine Datei;
          derselbe Dialog versioniert (gestagt) öffnet den Commit.
    """
    for case, gitignore in (("untracked", None), ("ignoriert", "docs/artifacts/*\n")):
        proj = _make_project(tmp_path / case)
        if gitignore:
            _write(proj, ".gitignore", gitignore)
        _write(proj, "src/checked_module.py", "VALUE = 1\n")
        art = proj / DIALOG_REL
        art.parent.mkdir(parents=True, exist_ok=True)
        art.write_text(_dialog_body(files=("src/checked_module.py",)))
        env = _project_env(proj)
        st = _hook("adversary_dialog.py", ["stamp", str(art)], proj, env)
        assert st.returncode == 0, st.stdout + st.stderr
        _write_state(proj, verdict="VERIFIED:pytest", phase="phase6_implement",
                     artifacts=[_registered(DIALOG_REL)])

        payload = json.dumps({"tool_name": "Bash",
                              "tool_input": {"command": "git commit -m wip"}})

        # Gegenprobe: versioniert (gestagt) -> Commit offen
        _git(proj, "add", "-f", DIALOG_REL)
        ok = _hook("bash_gate.py", [], proj, env, stdin=payload)
        assert ok.returncode == 0, f"[{case}] Fixture: versionierter Dialog blockiert: {ok.stderr}"
        _git(proj, "rm", "-q", "--cached", DIALOG_REL)

        before_art = art.read_bytes()
        before_index = _git(proj, "ls-files", "--stage")
        before_ignore = (proj / ".gitignore").read_bytes() if gitignore else None

        r = _hook("bash_gate.py", [], proj, env, stdin=payload)

        assert r.returncode == 2, f"[{case}] nicht versionierter Dialog durchgelassen: {r.stderr}"
        assert f"git add {DIALOG_REL}" in r.stderr, r.stderr
        assert art.read_bytes() == before_art
        assert _git(proj, "ls-files", "--stage") == before_index, "Gate hat gestagt"
        if gitignore:
            assert (proj / ".gitignore").read_bytes() == before_ignore
        else:
            assert not (proj / ".gitignore").exists(), "Gate hat .gitignore geschrieben"


# --- AC-22: Registrierung im Framework-Repo ----------------------------------

def test_ci_job_and_config_sections_registered():
    """AC-22.
    GIVEN das Framework-Repo
    WHEN  `.github/workflows/ci.yml` und die Config-Sektionslisten gelesen werden
    THEN  existiert der Job `adversary-gate` (Checkout `head.sha`, `fetch-depth: 0`,
          Modus block) und `ci_adversary_gate` steht in `config_loader.py` und
          `scripts/ci_spec_gate.py`.
    """
    yaml = pytest.importorskip("yaml")
    ci = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text())
    jobs = ci.get("jobs", {})
    assert "adversary-gate" in jobs, f"Job adversary-gate fehlt: {sorted(jobs)}"
    job = jobs["adversary-gate"]
    steps = job.get("steps", [])
    checkout = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout")]
    assert checkout, "kein actions/checkout im Job"
    with_ = checkout[0].get("with", {}) or {}
    assert with_.get("ref") == "${{ github.event.pull_request.head.sha }}", with_
    assert int(with_.get("fetch-depth", -1)) == 0, with_
    runs = "\n".join(str(s.get("run", "")) for s in steps)
    assert "ci_adversary_gate.py" in runs, runs
    assert "warn" not in json.dumps(job), "Framework-Job muss im Modus block laufen"

    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import config_loader  # noqa: PLC0415
    assert "ci_adversary_gate" in config_loader.PLUGIN_CONFIG_KEYS

    spec = importlib.util.spec_from_file_location(
        "ci_spec_gate_325", REPO_ROOT / "scripts" / "ci_spec_gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert "ci_adversary_gate" in mod._FALLBACK_PLUGIN_KEYS

    cfg = yaml.safe_load((REPO_ROOT / "config.yaml").read_text()) or {}
    section = cfg.get("ci_adversary_gate") or {}
    assert section.get("mode", "block") == "block", section
    assert section.get("enabled", True) is not False, section


# --- Regressionen aus dem Adversary-Dialog (F001 … F007) ---------------------

def test_f001_content_lines_like_header_prefixes_block(tmp_path):
    """F001: `++ evil();` angehängt bzw. Zeile `-- foo` gelöscht nach dem Stempel → Exit 1."""
    repo = _make_pr_repo(tmp_path / "plus")
    _add_dialog(repo)
    with open(repo / CODE, "a") as fh:
        fh.write("++ evil();\n")
    _commit(repo, "nach dem Stempel angehängt")
    rc, out = _gate(repo)
    assert rc == 1, out
    assert CODE in out

    repo2 = _make_pr_repo(tmp_path / "minus", extra_base={OTHER: "a = 1\n-- foo\nb = 2\n"})
    _write(repo2, OTHER, "a = 1\n-- foo\nb = 3\n")
    _commit(repo2, "eigene Änderung an other")
    _add_dialog(repo2, files=(CODE, OTHER))
    _write(repo2, OTHER, "a = 1\nb = 3\n")
    _commit(repo2, "Zeile '-- foo' nach dem Stempel gelöscht")
    rc, out = _gate(repo2)
    assert rc == 1, out
    assert OTHER in out


def test_f001_fingerprint_keeps_hunk_lines(tmp_path, monkeypatch, ad):
    """F001: `+++ `/`--- `-Inhaltszeilen ändern den Fingerabdruck; Formel = `_fp`."""
    repo = _make_pr_repo(tmp_path / "repo")
    monkeypatch.setattr(ad, "_hash_root", lambda: repo)
    monkeypatch.chdir(repo)
    base = _merge_base(repo)
    before = ad.change_fingerprint(CODE, base)
    with open(repo / CODE, "a") as fh:
        fh.write("++ evil();\n")
    after = ad.change_fingerprint(CODE, base)
    assert before != after
    assert after == _fp(repo, CODE, base)


@pytest.mark.parametrize("line", ["docs/artifacts/", "docs/artifacts", "/docs/artifacts/",
                                  "/docs/artifacts"])
def test_f002_directory_ignore_rewritten(tmp_path, line):
    """F002: verzeichnisförmiges Ignore wird zu `docs/artifacts/*`; Dialog versionierbar."""
    setup_py = _import_setup()
    proj = tmp_path / "consumer"
    proj.mkdir()
    _git(proj, "init", "-q")
    (proj / ".gitignore").write_text(f"node_modules/\n{line}\n")
    setup_py.ensure_gitignore_entries(proj)
    setup_py.ensure_gitignore_entries(proj)
    entries = [e.strip() for e in (proj / ".gitignore").read_text().splitlines()]
    assert line not in entries or line == "docs/artifacts/*", entries
    assert entries.count("docs/artifacts/*") == 1, entries
    for rule in TRIPLE:
        assert entries.count(rule) == 1, entries
    _write(proj, DIALOG_REL, "dialog\n")
    _write(proj, f"docs/artifacts/{WF}/test-red-output.txt", "log\n")
    _write(proj, "docs/artifacts/lose.txt", "x\n")
    assert not _ignored(proj, DIALOG_REL)
    assert _ignored(proj, f"docs/artifacts/{WF}/test-red-output.txt")
    assert _ignored(proj, "docs/artifacts/lose.txt")


def test_f003_fast_spec_exception_needs_md_change(tmp_path):
    """F003: junk.txt unter docs/specs/fast/ bzw. unveränderte Basis-Fast-Spec → Exit 1."""
    repo = _make_pr_repo(tmp_path / "junk")
    _write(repo, "docs/specs/fast/junk.txt", "kein spec\n")
    _commit(repo, "junk")
    rc, out = _gate(repo)
    assert rc == 1, out

    fast = "docs/specs/fast/fix-alt.md"
    repo2 = _make_pr_repo(tmp_path / "alt", extra_base={fast: "# Fast Track alt\n"})
    rc, out = _gate(repo2)
    assert rc == 1, out
    rc, out = _gate(repo2, "--changed-files", CODE, fast)
    assert rc == 1, out

    _write(repo2, fast, "# Fast Track alt\n\nNachtrag.\n")
    _commit(repo2, "Fast-Spec geändert")
    rc, out = _gate(repo2)
    assert rc == 0, out


def test_f005_trailer_line_anchored(tmp_path):
    """F005: Trailer mitten im Fließtext oder über einen Zeilenumbruch → keine Ausnahme."""
    repo = _make_pr_repo(tmp_path / "text")
    _git(repo, "commit", "-q", "--allow-empty", "-m",
         "fix\n\nHinweis: Adversary-Gate: skip nur ein Zitat\n")
    rc, out = _gate(repo)
    assert rc == 1, out

    repo2 = _make_pr_repo(tmp_path / "umbruch")
    _git(repo2, "commit", "-q", "--allow-empty", "-m",
         "fix\n\nAdversary-Gate:\nskip Grund auf der nächsten Zeile\n")
    rc, out = _gate(repo2)
    assert rc == 1, out
    assert "skip per Commit-Trailer" not in out


def test_f006_mini_parser_strips_inline_comments(monkeypatch):
    """F006: Mini-Parser (ohne PyYAML) entfernt ` # …` nach Werten, nicht in Anführungszeichen."""
    spec = importlib.util.spec_from_file_location(
        "ci_spec_gate_f006", REPO_ROOT / "scripts" / "ci_spec_gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setitem(sys.modules, "yaml", None)  # erzwingt den Mini-Parser
    text = ("ci_adversary_gate:\n  enabled: false  # x\n  mode: warn # x\n"
            "  label: \"a # b\"\n")
    section = mod._section_from_text(text, "ci_adversary_gate")
    assert section["enabled"] is False, section
    assert section["mode"] == "warn", section
    assert section["label"] == '"a # b"', section


def test_f006_inline_comment_in_base_config_gate(tmp_path):
    """F006: `enabled: false  # x` bzw. `mode: warn # x` in der Basis-Config wirken."""
    off = _make_pr_repo(tmp_path / "aus",
                        config="ci_adversary_gate:\n  enabled: false  # x\n")
    rc, out = _gate(off)
    assert rc == 0, out
    warn = _make_pr_repo(tmp_path / "warn",
                         config="ci_adversary_gate:\n  enabled: true\n  mode: warn # x\n")
    rc, out = _gate(warn)
    assert rc == 0, out
    assert CODE in out


def test_f007_stamp_line_is_not_a_reason(tmp_path, ad):
    """F007: Abschnitt nur mit Stempelzeile zählt als leer; Gate blockt."""
    stamp = "(workflow.py override-ambiguous, 2026-12-02T10:00:00)"
    scan = f"x\n\n{FREIGABE}\n\n{stamp}\n"
    assert ad.ambiguous_release_text(scan) == ""
    assert ad.ambiguous_release_text(f"x\n\n{FREIGABE}\n\nGrund\n\n{stamp}\n") == "Grund"

    repo = _make_pr_repo(tmp_path / "repo")
    _add_dialog(repo, verdict="AMBIGUOUS", extra=f"\n{FREIGABE}\n\n{stamp}\n")
    rc, out = _gate(repo)
    assert rc == 1, out


def test_f007_override_ambiguous_blank_reason_writes_no_section(tmp_path):
    """F007: `override-ambiguous` mit Whitespace-Grund schreibt keinen Abschnitt."""
    proj = _make_project(tmp_path / "proj")
    rel = f"docs/artifacts/{WF}/adversary-dialog.md"
    _write(proj, rel, _dialog_body(verdict="AMBIGUOUS"))
    _write_state(proj, verdict="AMBIGUOUS:User review", phase="phase6b_adversary",
                 artifacts=[_registered(rel)])
    r = _hook("workflow.py", ["override-ambiguous", "   "], proj, _project_env(proj))
    assert r.returncode == 0, r.stdout + r.stderr
    assert FREIGABE not in (proj / rel).read_text()

