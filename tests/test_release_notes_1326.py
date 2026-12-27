"""Versionen erst bei der Veroeffentlichung (Issue #1326).

Jede Aenderung bringt nur eine eigene Notizdatei `changes/<Issue>-<kurz>.md`
mit; `scripts/release_notes.py build` fuehrt alle Notizen bei der
Veroeffentlichung zu genau einer neuen Version zusammen. Die Tests arbeiten
mit Wegwerf-Repos (lokales `origin`); GitHub-Aufrufe sind ersetzt.
"""

import importlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
RELEASE_NOTES = SCRIPTS / "release_notes.py"
SHIP = SCRIPTS / "ship.py"
sys.path.insert(0, str(SCRIPTS))

import release_check  # noqa: E402

NAME = "agent-os-openspec"


# --- Helfer --------------------------------------------------------------------

def _g(cwd: Path, *args: str, env: "dict | None" = None) -> subprocess.CompletedProcess:
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                          text=True, env=full_env)


def _gc(cwd: Path, *args: str, env: "dict | None" = None) -> str:
    result = _g(cwd, *args, env=env)
    assert result.returncode == 0, f"git {' '.join(args)}: {result.stderr}"
    return result.stdout


def _init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _gc(path, "init", "-q", "-b", "main")
    _gc(path, "config", "user.email", "test@example.invalid")
    _gc(path, "config", "user.name", "Test")
    _gc(path, "config", "commit.gpgsign", "false")
    _gc(path, "config", "tag.gpgsign", "false")
    return path


def _commit(path: Path, message: str, date: "str | None" = None) -> None:
    env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date} if date else None
    _gc(path, "add", "-A")
    _gc(path, "commit", "-q", "-m", message, env=env)


def _rn():
    """scripts/release_notes.py importieren (rot, solange es fehlt)."""
    sys.modules.pop("release_notes", None)
    return importlib.import_module("release_notes")


def _rn_cli(*args: str, cwd: "Path | None" = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(RELEASE_NOTES), *args],
                          cwd=str(cwd or REPO_ROOT), capture_output=True, text=True)


def _write_release_state(root: Path, version: str, unreleased: str = "") -> None:
    (root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": NAME, "version": version}, indent=2) + "\n")
    (root / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [Unreleased]\n\n"
        + (unreleased.strip() + "\n\n" if unreleased.strip() else "")
        + f"## [{version}] - 2026-01-01\n\n### Fixed — Alt (#1)\n- alt\n")
    (root / "README.md").write_text(f"# x\n\n**Version**: {version} · [Changelog](CHANGELOG.md)\n")
    (root / "CLAUDE.md").write_text(f"# Projekt\n\n**Version**: {version}\n")
    (root / "changes").mkdir(exist_ok=True)
    (root / "changes" / "README.md").write_text(
        "# Notizdateien\n\nbump: patch\n\n### Format (#0)\nkeine Notiz\n")


def _note(issue: int, bump: str, title: str, body: str = "- Punkt") -> str:
    return f"bump: {bump}\n\n### Fixed — {title} (#{issue})\n{body}\n"


def _version(root: Path) -> str:
    return json.loads((root / ".claude-plugin" / "plugin.json").read_text())["version"]


def _version_headings(text: str) -> list:
    return [h for h in re.findall(r"^## \[([^\]]+)\]", text, re.MULTILINE)
            if h.lower() != "unreleased"]


# --- AC-1 ----------------------------------------------------------------------

def test_zwei_zweige_ohne_konflikt(tmp_path):
    """AC-1: Zwei Zweige mit je eigener Notiz gehen nacheinander ohne Konflikt
    in den Hauptstand, auch wenn dazwischen eine Version veroeffentlicht wurde."""
    repo = _init(tmp_path / "repo")
    _write_release_state(repo, "2.0.0")
    (repo / "a.txt").write_text("a\n")
    (repo / "b.txt").write_text("b\n")
    _commit(repo, "basis")

    _gc(repo, "switch", "-q", "-c", "feat-a")
    (repo / "a.txt").write_text("a geaendert\n")
    (repo / "changes" / "101-a.md").write_text(_note(101, "patch", "Teil A"))
    _commit(repo, "feat a")

    _gc(repo, "switch", "-q", "main")
    _gc(repo, "switch", "-q", "-c", "feat-b")
    (repo / "b.txt").write_text("b geaendert\n")
    (repo / "changes" / "102-b.md").write_text(_note(102, "minor", "Teil B"))
    _commit(repo, "feat b")

    _gc(repo, "switch", "-q", "main")
    merge_a = _g(repo, "merge", "--no-ff", "-m", "merge a", "feat-a")
    assert merge_a.returncode == 0, merge_a.stdout + merge_a.stderr

    # Veroeffentlichung zwischen beiden Uebernahmen
    built = _rn_cli("build", "--root", str(repo))
    assert built.returncode == 0, built.stdout + built.stderr
    assert _version(repo) == "2.0.1"
    _commit(repo, "release 2.0.1")

    merge_b = _g(repo, "merge", "--no-ff", "-m", "merge b", "feat-b")
    assert merge_b.returncode == 0, f"Konflikt: {merge_b.stdout}{merge_b.stderr}"
    assert not _gc(repo, "diff", "--name-only", "--diff-filter=U").strip()
    assert (repo / "changes" / "102-b.md").is_file()
    assert not (repo / "changes" / "101-a.md").exists()
    assert "Teil A (#101)" in (repo / "CHANGELOG.md").read_text()


# --- AC-2 ----------------------------------------------------------------------

def test_build_fasst_notizen_zusammen(tmp_path):
    """AC-2: hoechste Stufe gewinnt, jede Notiz genau einmal (nach Issue-Nummer
    sortiert) in genau einem neuen Abschnitt, Notizdateien geloescht."""
    rn = _rn()
    assert rn.bump_version("1.2.3", "patch") == "1.2.4"
    assert rn.bump_version("1.2.3", "minor") == "1.3.0"
    assert rn.bump_version("1.2.3", "major") == "2.0.0"
    assert rn.highest_bump(["patch", "minor", "patch"]) == "minor"
    assert rn.highest_bump(["patch", "major", "minor"]) == "major"

    parsed = rn.parse_note(_note(42, "minor", "Etwas"))
    assert parsed["bump"] == "minor"
    assert parsed["issue"] == 42
    assert parsed["block"].startswith("### Fixed — Etwas (#42)")

    repo = _init(tmp_path / "repo")
    _write_release_state(repo, "1.2.3")
    (repo / "changes" / "20-zwanzig.md").write_text(_note(20, "patch", "Zwanzig"))
    (repo / "changes" / "7-sieben.md").write_text(_note(7, "minor", "Sieben"))
    (repo / "changes" / "300-dreihundert.md").write_text(_note(300, "patch", "Dreihundert"))
    # 23:30 bei UTC-2 ist in UTC schon der Folgetag
    _commit(repo, "basis", date="2026-03-04T23:30:00-0200")
    before = _version_headings((repo / "CHANGELOG.md").read_text())

    result = _rn_cli("build", "--root", str(repo))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "VERSION=1.3.0" in result.stdout

    assert _version(repo) == "1.3.0"
    text = (repo / "CHANGELOG.md").read_text()
    after = _version_headings(text)
    assert after == ["1.3.0", *before], "genau eine neue Version, ganz oben"
    assert "## [1.3.0] - 2026-03-05" in text

    section = release_check.changelog_section(text, "1.3.0")
    for title in ("Sieben (#7)", "Zwanzig (#20)", "Dreihundert (#300)"):
        assert text.count(title) == 1, title
        assert title in section, title
    assert section.index("(#7)") < section.index("(#20)") < section.index("(#300)")
    assert "bump:" not in section

    remaining = sorted(p.name for p in (repo / "changes").iterdir())
    assert remaining == ["README.md"], "Notizen geloescht, README bleibt"

    # wiederholbar: derselbe Ausgangsstand ergibt denselben Inhalt
    first = text
    _gc(repo, "checkout", "-q", "--", ".")
    _gc(repo, "clean", "-qfd")
    again = _rn_cli("build", "--root", str(repo))
    assert again.returncode == 0, again.stderr
    assert (repo / "CHANGELOG.md").read_text() == first


# --- AC-3 ----------------------------------------------------------------------

_SNAPSHOT_PATHS = [".claude-plugin", "CHANGELOG.md", "README.md", "CLAUDE.md",
                   "core/commands", "skills", ".claude/commands"]


def test_build_stand_ist_release_bereit(tmp_path):
    """AC-3: Nach `build` sind Version, README, CLAUDE.md und Skills gruen und
    nennen dieselbe neue Version; gefuellter [Unreleased]-Text zieht mit."""
    repo = _init(tmp_path / "repo")
    archive = subprocess.run(["git", "archive", "--format=tar", "HEAD", *_SNAPSHOT_PATHS],
                             cwd=str(REPO_ROOT), capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(repo)], input=archive.stdout, check=True)
    old = _version(repo)

    changelog = repo / "CHANGELOG.md"
    changelog.write_text(changelog.read_text().replace(
        "## [Unreleased]\n",
        "## [Unreleased]\n\n### Changed — Handeintrag (#999)\n- von Hand unter Unreleased\n", 1))
    (repo / "changes").mkdir(exist_ok=True)
    (repo / "changes" / "1326-versionen.md").write_text(
        _note(1326, "patch", "Versionen bei Release"))
    _commit(repo, "basis")

    result = _rn_cli("build", "--root", str(repo))
    assert result.returncode == 0, result.stdout + result.stderr

    new = _version(repo)
    major, minor, patch = (int(x) for x in old.split("."))
    assert new == f"{major}.{minor}.{patch + 1}"

    text = changelog.read_text()
    ok, detail = release_check.check_version_match(new, release_check.latest_changelog_version(text))
    assert ok, detail
    ok, detail = release_check.check_readme_version(new, (repo / "README.md").read_text())
    assert ok, detail
    ok, detail = release_check.check_claude_md_version(new, (repo / "CLAUDE.md").read_text())
    assert ok, detail

    import sync_skills
    drift = sync_skills.check(repo / "core" / "commands", repo / "skills", version=new)
    assert drift == [], f"Skills nicht nachgezogen: {drift}"

    old_marker = f"· {NAME} {old}"
    new_marker = f"· {NAME} {new}"
    for folder in ("skills", ".claude/commands"):
        files = [p for p in (repo / folder).rglob("*.md")]
        assert any(new_marker in p.read_text() for p in files), folder
        stale = [str(p.relative_to(repo)) for p in files if old_marker in p.read_text()]
        assert not stale, f"alte Version in {stale}"

    section = release_check.changelog_section(text, new)
    assert "Handeintrag (#999)" in section
    assert "Versionen bei Release (#1326)" in section
    assert text.count("Handeintrag (#999)") == 1


# --- AC-4 ----------------------------------------------------------------------

@pytest.fixture
def gate_repo(tmp_path, monkeypatch):
    origin = tmp_path / "origin.git"
    _gc(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    work = _init(tmp_path / "work")
    _write_release_state(work, "3.0.0")
    _commit(work, "basis")
    _gc(work, "remote", "add", "origin", str(origin))
    _gc(work, "push", "-q", "-u", "origin", "main")
    _gc(work, "switch", "-q", "-c", "feature")

    monkeypatch.setattr(release_check, "REPO_ROOT", work)
    monkeypatch.setattr(release_check, "PLUGIN_JSON", work / ".claude-plugin" / "plugin.json")
    monkeypatch.setattr(release_check, "CHANGELOG", work / "CHANGELOG.md")
    monkeypatch.setattr(release_check, "README", work / "README.md")
    monkeypatch.setattr(release_check, "CLAUDE_MD", work / "CLAUDE.md")
    monkeypatch.setattr(release_check, "check_skills_sync", lambda: (True, "stub"))
    monkeypatch.setattr(release_check, "check_cloud_hooks", lambda *a, **k: (True, "stub"))
    monkeypatch.setattr(release_check, "check_cloud_agents", lambda *a, **k: (True, "stub"))
    return work


def _gate(work: Path, capsys) -> "tuple[int, str]":
    _commit(work, "pr")
    capsys.readouterr()
    code = release_check.run_pr_gate("origin/main")
    captured = capsys.readouterr()
    return code, captured.out + captured.err


@pytest.mark.parametrize("name,content,reason", [
    ("11-ohne-bump.md", "### Fixed — Ohne Bump (#11)\n- x\n", "bump"),
    ("12-falscher-bump.md", "bump: huge\n\n### Fixed — Falsch (#12)\n- x\n", "bump"),
    ("13-ohne-block.md", "bump: patch\n\nNur Fliesstext zu #13\n", "###"),
    ("14-ohne-issue.md", "bump: patch\n\n### Fixed — Ohne Nummer\n- x\n", "#"),
], ids=["ohne-bump", "falscher-bump", "ohne-block", "ohne-issue"])
def test_pr_gate_prueft_notizen(gate_repo, capsys, name, content, reason):
    """AC-4: falsches Notizformat ist rot und nennt Datei und Grund; Notiz plus
    eigener Versions-Bump ist rot; ein gueltiger PR mit Notiz ist gruen."""
    # falsches Format: rot, Datei und Grund genannt
    (gate_repo / "changes" / name).write_text(content)
    code, out = _gate(gate_repo, capsys)
    assert code == 1, out
    assert name in out, out
    assert reason in out.lower(), out

    # gueltige Notiz (die kaputte entfernt): gruen
    (gate_repo / "changes" / name).unlink()
    (gate_repo / "changes" / "15-gut.md").write_text(_note(15, "patch", "Gut"))
    code, out = _gate(gate_repo, capsys)
    assert code == 0, out

    # Notiz plus eigener Versions-Bump im selben PR: rot
    _write_release_state(gate_repo, "3.0.1")
    code, out = _gate(gate_repo, capsys)
    assert code == 1, out
    assert "15-gut.md" in out, out
    assert "bump" in out.lower(), out


# --- AC-5 ----------------------------------------------------------------------

def test_testumfang_fail_closed():
    """AC-5: kurz nur bei Tested-Nachweis des Elterncommits UND identischem
    Nachbau; jede Abweichung und jeder Fehler ergibt die volle Suite."""
    rn = _rn()
    decide = rn.decide_test_scope
    assert decide(proof=True, rebuilt_tree="abc123", commit_tree="abc123") == "short"
    assert decide(proof=False, rebuilt_tree="abc123", commit_tree="abc123") == "full"
    assert decide(proof=None, rebuilt_tree="abc123", commit_tree="abc123") == "full"
    assert decide(proof=True, rebuilt_tree="abc123", commit_tree="def456") == "full"
    assert decide(proof=True, rebuilt_tree=None, commit_tree="abc123") == "full"
    assert decide(proof=True, rebuilt_tree="abc123", commit_tree=None) == "full"
    assert decide(proof=True, rebuilt_tree="", commit_tree="") == "full"
    assert decide(proof="yes", rebuilt_tree="abc123", commit_tree="abc123") == "full"

    def boom(*_a, **_k):
        raise RuntimeError("kaputt")

    ok = dict(proof=lambda sha: True, rebuild_tree=lambda sha: "t1",
              commit_tree=lambda sha: "t1")
    assert rn.determine_test_scope("cafe", **ok) == "short"
    for key in ok:
        broken = dict(ok, **{key: boom})
        assert rn.determine_test_scope("cafe", **broken) == "full", key
    assert rn.determine_test_scope(
        "cafe", proof=lambda sha: True, rebuild_tree=lambda sha: "t1",
        commit_tree=lambda sha: "t2") == "full"
    assert rn.determine_test_scope(
        "cafe", proof=lambda sha: False, rebuild_tree=lambda sha: "t1",
        commit_tree=lambda sha: "t1") == "full"


# --- AC-6 ----------------------------------------------------------------------

def test_kein_release_bei_abweichung():
    """AC-6: Hauptstand weiter, Checks rot/Zeitueberschreitung oder Schluessel
    fehlt: main und Tags unberuehrt, Hilfszweig weg; nur 'Hauptstand weiter'
    endet gruen."""
    rn = _rn()
    decide = rn.publish_decision

    good = decide(key_present=True, checks="green", main_moved=False)
    assert good["push_main"] is True and good["tag"] is True
    assert good["delete_branch"] is True and good["ok"] is True

    moved = decide(key_present=True, checks="green", main_moved=True)
    assert moved["push_main"] is False and moved["tag"] is False
    assert moved["delete_branch"] is True
    assert moved["ok"] is True, "Hauptstand weiter endet gruen"
    assert moved["reason"]

    for case in (dict(key_present=False, checks="green", main_moved=False),
                 dict(key_present=True, checks="red", main_moved=False),
                 dict(key_present=True, checks="timeout", main_moved=False),
                 dict(key_present=True, checks="unbekannt", main_moved=False),
                 dict(key_present=True, checks="green", main_moved=None),
                 dict(key_present=None, checks="green", main_moved=False)):
        result = decide(**case)
        assert result["push_main"] is False, case
        assert result["tag"] is False, case
        assert result["delete_branch"] is True, case
        assert result["ok"] is False, case
        assert result["reason"], case


# --- AC-7 ----------------------------------------------------------------------

def test_alter_weg_bleibt(tmp_path):
    """AC-7: PR nach altem Muster (eigener Bump, keine Notiz) wird wie bisher
    veroeffentlicht, ohne neuen Versions-Commit."""
    repo = _init(tmp_path / "repo")
    _write_release_state(repo, "5.0.0")
    _commit(repo, "release 5.0.0")
    _gc(repo, "tag", "-a", f"{NAME}--v5.0.0", "-m", "v5.0.0")

    plan = _rn_cli("plan", "--root", str(repo))
    assert plan.returncode == 0, plan.stderr
    assert "MODE=none" in plan.stdout

    # alter Weg: eigener Versions-Bump, keine Notiz
    _write_release_state(repo, "5.1.0")
    _commit(repo, "fix mit eigenem Bump")
    head = _gc(repo, "rev-parse", "HEAD").strip()

    plan = _rn_cli("plan", "--root", str(repo))
    assert plan.returncode == 0, plan.stderr
    assert "MODE=legacy" in plan.stdout

    built = _rn_cli("build", "--root", str(repo))
    assert built.returncode == 0, built.stdout + built.stderr
    assert "NOTES=none" in built.stdout
    assert _version(repo) == "5.1.0"
    assert _gc(repo, "rev-parse", "HEAD").strip() == head
    assert not _gc(repo, "status", "--porcelain").strip(), "kein neuer Versions-Commit"

    # unveroeffentlichte Version geht vor, auch wenn schon Notizen liegen
    (repo / "changes" / "60-neu.md").write_text(_note(60, "patch", "Neu"))
    _commit(repo, "notiz")
    plan = _rn_cli("plan", "--root", str(repo))
    assert "MODE=legacy" in plan.stdout

    # nach der Veroeffentlichung uebernimmt der neue Weg
    _gc(repo, "tag", "-a", f"{NAME}--v5.1.0", "-m", "v5.1.0")
    plan = _rn_cli("plan", "--root", str(repo))
    assert "MODE=notes" in plan.stdout

    workflow = (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text()
    assert "release_check.py --tested-proof" in workflow
    assert "gh release create" in workflow
    assert "release_notes.py plan" in workflow


# --- AC-8 ----------------------------------------------------------------------

def _load_ship():
    spec = importlib.util.spec_from_file_location("ship_1326", SHIP)
    ship = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ship)
    return ship


@pytest.fixture
def ship_repo(tmp_path):
    origin = tmp_path / "origin.git"
    _gc(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    work = _init(tmp_path / "work")
    _write_release_state(work, "6.0.0")
    _commit(work, "basis")
    _gc(work, "remote", "add", "origin", str(origin))
    _gc(work, "push", "-q", "-u", "origin", "main")
    _gc(work, "switch", "-q", "-c", "feature")
    (work / "changes" / "77-sieben.md").write_text(_note(77, "patch", "Sieben"))
    _commit(work, "feature mit notiz")
    # der Merge: Notiz liegt jetzt auf origin/main
    _gc(work, "push", "-q", "origin", "feature:main")
    other = tmp_path / "other"
    _gc(tmp_path, "clone", "-q", str(origin), str(other))
    _gc(other, "config", "user.email", "test@example.invalid")
    _gc(other, "config", "user.name", "Test")
    _gc(other, "config", "commit.gpgsign", "false")
    return work, other


def test_ship_wartet_auf_release(ship_repo, monkeypatch, capsys):
    """AC-8: Nach dem Merge eines PR mit Notiz wartet ship.py, bis die Notiz auf
    origin/main aufgegangen ist (hoechstens 40 min), meldet RELEASE=yes bzw.
    RELEASE=pending, aktualisiert erst danach und endet mit Exit 0."""
    work, other = ship_repo
    ship = _load_ship()
    monkeypatch.chdir(work)

    assert ship.RELEASE_WAIT_S == 40 * 60
    assert ship.pr_note_files("origin/main~1") == ["changes/77-sieben.md"]

    # Notiz liegt noch auf origin/main: Zeit laeuft ab
    assert ship.wait_for_release(["changes/77-sieben.md"], timeout_s=0, interval_s=0) is False

    # Release-Lauf hat die Notiz auf origin/main aufgehen lassen
    (other / "changes" / "77-sieben.md").unlink()
    _commit(other, "release 6.0.1")
    _gc(other, "push", "-q", "origin", "main")
    assert ship.wait_for_release(["changes/77-sieben.md"], timeout_s=0, interval_s=0) is True

    # Ablauf in main(): Warten vor Hauptordner und Plugin-Staenden, Exit 0
    for released, expected in ((True, "RELEASE=yes"), (False, "RELEASE=pending")):
        ship = _load_ship()
        order = []
        ok = subprocess.CompletedProcess([], 0, "", "")
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "stage_dialog", lambda *a, **k: None)
        monkeypatch.setattr(ship, "ensure_direct_trailer", lambda *a, **k: None)
        monkeypatch.setattr(ship, "current_branch", lambda: "feature")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship, "_gh", lambda *a: ok)
        monkeypatch.setattr(ship.shutil, "which", lambda n: f"/usr/bin/{n}")
        monkeypatch.setattr(ship, "find_pr", lambda b: {"number": 5, "url": "u", "isDraft": False})
        monkeypatch.setattr(ship, "_issue_number", lambda: 77)
        monkeypatch.setattr(ship, "ensure_closes", lambda n, i: True)
        monkeypatch.setattr(ship, "wait_ci", lambda *a: ("green", [], {"mergeable": "MERGEABLE"}))
        monkeypatch.setattr(ship, "merge_pr", lambda *a: order.append("merge") or True)
        monkeypatch.setattr(ship, "pr_note_files", lambda base: ["changes/77-sieben.md"])

        def _wait(notes, *a, _r=released, **k):
            order.append("wait")
            return _r

        monkeypatch.setattr(ship, "wait_for_release", _wait)
        monkeypatch.setattr(ship, "has_release_workflow", lambda *a, **k: True)
        monkeypatch.setattr(ship, "sync_main_folder", lambda: order.append("sync"))
        monkeypatch.setattr(ship, "start_plugin_refresh",
                            lambda *a, **k: order.append("refresh") or True)
        capsys.readouterr()
        rc = ship.main(["--merge", "squash", "--interval", "1", "--timeout", "5"])
        out = capsys.readouterr().out
        assert rc == 0, out
        assert expected in out, out
        assert order == ["merge", "wait", "sync", "refresh"], order

    # ohne Notiz im PR: kein Warten
    ship = _load_ship()
    order = []
    for attr, value in (
            ("ship_status", lambda *a, **k: None), ("stage_dialog", lambda *a, **k: None),
            ("ensure_direct_trailer", lambda *a, **k: None),
            ("current_branch", lambda: "feature"), ("default_branch", lambda: "main"),
            ("push", lambda b: True), ("_gh", lambda *a: ok),
            ("find_pr", lambda b: {"number": 5, "url": "u", "isDraft": False}),
            ("_issue_number", lambda: 77), ("ensure_closes", lambda n, i: True),
            ("wait_ci", lambda *a: ("green", [], {"mergeable": "MERGEABLE"})),
            ("merge_pr", lambda *a: order.append("merge") or True),
            ("pr_note_files", lambda base: []),
            ("wait_for_release", lambda *a, **k: order.append("wait") or True),
            ("sync_main_folder", lambda: order.append("sync")),
            ("start_plugin_refresh", lambda *a, **k: order.append("refresh") or True)):
        monkeypatch.setattr(ship, attr, value)
    monkeypatch.setattr(ship.shutil, "which", lambda n: f"/usr/bin/{n}")
    rc = ship.main(["--merge", "squash", "--interval", "1", "--timeout", "5"])
    assert rc == 0
    assert order == ["merge", "sync", "refresh"], order


def test_ship_ohne_release_workflow_kein_warten_1685(ship_repo, monkeypatch, capsys):
    """#1685: Hat der Hauptstand keine release.yml, gibt --merge sofort RELEASE=none aus."""
    work, other = ship_repo
    ship = _load_ship()
    monkeypatch.chdir(work)
    assert ship.has_release_workflow("main") is False
    (other / ".github" / "workflows").mkdir(parents=True)
    (other / ".github" / "workflows" / "release.yml").write_text("name: release\n")
    _commit(other, "release.yml")
    _gc(other, "push", "-q", "origin", "main")
    assert ship.has_release_workflow("main") is True
    _gc(other, "rm", "-q", "-r", ".github")
    _commit(other, "ohne release.yml")
    _gc(other, "push", "-q", "origin", "main")

    order = []
    ok = subprocess.CompletedProcess([], 0, "", "")
    for attr, value in (
            ("ship_status", lambda *a, **k: None), ("stage_dialog", lambda *a, **k: None),
            ("ensure_direct_trailer", lambda *a, **k: None),
            ("current_branch", lambda: "feature"), ("default_branch", lambda: "main"),
            ("push", lambda b: True), ("_gh", lambda *a: ok),
            ("find_pr", lambda b: {"number": 5, "url": "u", "isDraft": False}),
            ("_issue_number", lambda: 77), ("ensure_closes", lambda n, i: True),
            ("wait_ci", lambda *a: ("green", [], {"mergeable": "MERGEABLE"})),
            ("merge_pr", lambda *a: order.append("merge") or True),
            ("pr_note_files", lambda base: ["changes/77-sieben.md"]),
            ("wait_for_release", lambda *a, **k: order.append("wait") or True),
            ("sync_main_folder", lambda: order.append("sync")),
            ("start_plugin_refresh", lambda *a, **k: order.append("refresh") or True)):
        monkeypatch.setattr(ship, attr, value)
    monkeypatch.setattr(ship.shutil, "which", lambda n: f"/usr/bin/{n}")
    rc = ship.main(["--merge", "squash", "--interval", "1", "--timeout", "5"])
    assert rc == 0
    assert "RELEASE=none" in capsys.readouterr().out
    assert order == ["merge", "sync", "refresh"], order
