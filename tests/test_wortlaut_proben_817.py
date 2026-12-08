"""Robustheits- und Versionsprobe fuer die umgestellten Tests (Issue #817).

- AC-1: kein Test prueft mehr einen festen CHANGELOG-Versionsabschnitt, den
  `[Unreleased]`-Anker, einen `### Added`-Unterabschnitt oder einen
  `- **#NNN`-Zeilenanfang (statischer Grep ueber tests/*.py).
- AC-2: kein Einzeltest (B-Dateien der Bestandsliste) prueft mehr eine
  Versions-Untergrenze oder die `**Version**:`-Zeile.
- AC-4: die A-Dateien laufen gruen gegen eine CHANGELOG-Kopie mit umbenannten
  Versionsueberschriften und ohne `[Unreleased]` (Unterlauf, OPENSPEC_TEST_CHANGELOG).
- Test Plan 4 (Versionsprobe mit plugin.json auf 5.0.0) ist durch den AC-2-Grep
  ersetzt: ohne Zwang, plugin.json nur ueber den Helfer zu lesen, bewiese der
  Unterlauf nichts; diesen Zwang auf Zugriffe ohne Versionsbezug auszudehnen
  waere ein Scope-Bruch, und der Unterlauf kostete rund eine Minute.

Damit der Unterlauf etwas beweist, duerfen die A-Dateien CHANGELOG.md des Repos
nicht selbst lesen, sondern nur ueber tests/_changelog.py.

Quelle der Dateilisten: docs/tests/wortlaut-inventar-817.md (Kategorie A bzw. B).
tests/test_plan_pane_lifecycle_496.py (#818) ist bewusst ausgenommen.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent

A_FILES = [
    "test_adversary_coverage_gate_259.py",
    "test_allowlist_haertung_437.py",
    "test_always_allowed_worktree_409.py",
    "test_auto_green_worktree_509.py",
    "test_auto_ship_525.py",
    "test_bash_gate_whitelist_unzerlegbar_711.py",
    "test_bug_typ_entfernt_333.py",
    "test_cloud_agents_577.py",
    "test_cloud_gates_522.py",
    "test_cloud_hooks_520.py",
    "test_commands_slim_740.py",
    "test_default_branch_fallback_530.py",
    "test_feat_696_handoff_same.py",
    "test_feat_739_uebergabe_datei.py",
    "test_fix_700_handoff_same_reset.py",
    "test_fix_756_kette.py",
    "test_fix_774_handoff_doppelstart.py",
    "test_handoff_self_766.py",
    "test_handoff_workspace_743.py",
    "test_hook_budget_740.py",
    "test_kurztitel_593.py",
    "test_naechster_vorschlag_589.py",
    "test_rueckbau_autoclear_663.py",
    "test_session_model_759.py",
    "test_ship_default_branch_528.py",
    "test_spec_content_gate_521.py",
    "test_spur_591.py",
    "test_state_files_source_422.py",
    "test_state_followups_425.py",
    "test_tdd_enforcement_tap_yaml_508.py",
    "test_token_analyse_535.py",
    "test_token_report.py",
    "test_validate_slim_795.py",
    "test_worktree_boundary_516.py",
]

# B ohne tests/test_readme_version_195.py: das ist die zentrale Versionspruefung.
B_FILES = [
    "test_allowlist_haertung_437.py",
    "test_bash_gate_whitelist_unzerlegbar_711.py",
    "test_ci_nachweis_444.py",
    "test_commands_slim_740.py",
    "test_feat_696_handoff_same.py",
    "test_feat_739_uebergabe_datei.py",
    "test_fix_700_handoff_same_reset.py",
    "test_fix_756_kette.py",
    "test_fix_774_handoff_doppelstart.py",
    "test_handoff_self_766.py",
    "test_handoff_workspace_743.py",
    "test_kurztitel_593.py",
    "test_rueckbau_autoclear_663.py",
    "test_session_model_759.py",
    "test_spur_591.py",
    "test_state_files_source_422.py",
    "test_token_report.py",
    "test_validate_slim_795.py",
    "test_worktree_boundary_516.py",
]

# Dateien, die die verbotenen Muster bewusst enthalten duerfen.
AC1_EXEMPT = {
    "test_plan_pane_lifecycle_496.py",   # #818, nie anfassen
    "test_changelog_helper_817.py",      # Helfer-Selbsttest
    "test_wortlaut_proben_817.py",       # diese Datei (Musterdefinitionen)
    "_changelog.py",                     # der Helfer selbst
    # Unit-Tests von scripts/release_check.py: pruefen changelog_section() gegen
    # eigenen Fixture-Text (z. B. startswith("## [3.11.4]")), nicht den echten
    # CHANGELOG; der Anker ist dort Gegenstand des Tests, keine Festschreibung.
    "test_release_check_93.py",
}

# AC-1: nur Verwendungen als eigenes String-Literal bzw. als Zeilenanfang-Pruefung.
# Fixture-Daten (z. B. "# Changelog\n\n## [Unreleased]\n...") stehen mitten in
# einem laengeren Literal und treffen diese Muster deshalb nicht.
AC1_PATTERNS = {
    "[Unreleased]-Anker": re.compile(r"""["']## \[Unreleased\]["']"""),
    "fester Versionsabschnitt": re.compile(r"""["']## \[\d+\.\d+\.\d+\]["']"""),
    "_changelog_section(...)": re.compile(r"_changelog_section\("),
    "### Added-Unterabschnitt": re.compile(r"""["']\^?### Added"""),
    "- **#NNN-Zeilenanfang": re.compile(r"""["']- \*\*#"""),
}

# AC-2: Versions-Untergrenzen und kopierte **Version**:-Zeilen in Einzeltests.
AC2_PATTERNS = {
    "Untergrenze (x, y, z)": re.compile(r">=\s*\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\)"),
    "minor >=": re.compile(r"\bminor\s*>="),
    "VERSION-Konstante": re.compile(r"""^VERSION\s*=\s*["']\d+\.\d+\.\d+["']""", re.M),
    "**Version**:-Zeile": re.compile(r"""["']\*\*Version\*\*: .*\sin\s"""),
}

# Direktes Lesen der echten Dateien (statt ueber tests/_changelog.py).
DIRECT_CHANGELOG = re.compile(r"""\b(REPO_ROOT|REPO|ROOT)\s*/\s*["']CHANGELOG\.md["']""")


def _hits(path: Path, patterns: dict) -> list:
    out = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        for name, pat in patterns.items():
            if pat.search(line):
                out.append(f"{path.name}:{lineno} [{name}] {line.strip()[:100]}")
    return out


def test_listed_files_exist():
    missing = [f for f in set(A_FILES) | set(B_FILES) if not (TESTS / f).is_file()]
    assert not missing, missing


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_no_changelog_anchor_patterns_in_tests():
    hits = []
    for path in sorted(TESTS.glob("*.py")):
        if path.name in AC1_EXEMPT:
            continue
        hits += _hits(path, AC1_PATTERNS)
    assert not hits, "Anker-/Abschnittspruefungen im CHANGELOG:\n" + "\n".join(hits)


# --- AC-2 ---------------------------------------------------------------------

def test_ac2_no_version_floor_in_single_tests():
    hits = []
    for name in B_FILES:
        hits += _hits(TESTS / name, AC2_PATTERNS)
    assert not hits, "Versions-Untergrenzen/Versionszeilen in Einzeltests:\n" + "\n".join(hits)


# --- Probe-Voraussetzung: nur der Helfer liest die echten Dateien -----------------

def test_a_files_read_changelog_only_via_helper():
    hits = []
    for name in A_FILES:
        hits += _hits(TESTS / name, {"liest CHANGELOG.md direkt": DIRECT_CHANGELOG})
    assert not hits, "\n".join(hits)


# --- Unterlaeufe ----------------------------------------------------------------

def _run_pytest(files: list, env_updates: dict) -> subprocess.CompletedProcess:
    import os

    import importlib.util

    env = dict(os.environ)
    env.update(env_updates)
    # Parallel wie die Suite (-n 4, CLAUDE.md), sonst dauert ein Unterlauf Minuten.
    parallel = ["-n", "4"] if importlib.util.find_spec("xdist") else []
    return subprocess.run(
        [sys.executable, "-m", "pytest", *[str(TESTS / f) for f in files],
         "-q", "-p", "no:cacheprovider", *parallel],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=1200,
    )


def _mangled_changelog(text: str) -> str:
    text = re.sub(r"(?m)^## \[(\d+\.\d+\.\d+)\]", r"## [\1-umbenannt]", text)
    text = re.sub(r"(?m)^## \[Unreleased\][^\n]*\n", "", text)
    return text


def test_mangled_changelog_fixture_is_really_mangled():
    mangled = _mangled_changelog((REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    assert not re.search(r"(?m)^## \[Unreleased\]", mangled)
    assert not re.search(r"(?m)^## \[\d+\.\d+\.\d+\]", mangled)
    assert "-umbenannt]" in mangled


def test_ac4_robustness_probe_renamed_versions_no_unreleased(tmp_path):
    copy = tmp_path / "CHANGELOG.md"
    copy.write_text(
        _mangled_changelog((REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")),
        encoding="utf-8")
    result = _run_pytest(A_FILES, {"OPENSPEC_TEST_CHANGELOG": str(copy)})
    assert result.returncode == 0, (result.stdout[-4000:] + result.stderr[-2000:])
