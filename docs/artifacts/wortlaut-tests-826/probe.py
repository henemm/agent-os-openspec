"""Umformulierungs- und Schnittstellenprobe fuer #826 in Repo-Kopien."""
import glob, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

SRC = Path(sys.argv[1]); MODE = sys.argv[2]
PY = "/Users/hem/Developer/agent-os-openspec/.venv/bin/python"
FILES = ["tests/test_skill_stop_instruction.py", "tests/test_skills_sync.py",
         "tests/test_repo_own_aliases_147.py",
         "tests/test_plugin_refresh_746.py::test_docs_and_config_defaults",
         "tests/test_cloud_agents_577.py::test_skills_in_sync_and_template_documents_rule"]

def copy():
    d = Path(tempfile.mkdtemp(prefix="probe826-")) / "repo"
    shutil.copytree(SRC, d, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"), symlinks=True)
    return d

def sub(root, pattern, old, new, count_min=1):
    n = 0
    for f in glob.glob(str(root / pattern)):
        t = Path(f).read_text(encoding="utf-8")
        if old in t:
            n += t.count(old); Path(f).write_text(t.replace(old, new), encoding="utf-8")
    if pattern.startswith(".claude/"):
        count_min = 0  # Alias-Kopien: nur Vollkopien enthalten den Text
    assert n >= count_min, (pattern, old, n)
    print(f"  ersetzt {n}x in {pattern}: {old!r} -> {new!r}")

def run(root, tests):
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", *tests],
                       cwd=root, capture_output=True, text=True)
    out = r.stdout.strip().splitlines()
    for l in out:
        if l.startswith(("FAILED", "ERROR", "E ")) or " passed" in l or " failed" in l:
            print("  " + l)
    return r.returncode

if MODE == "reword":
    root = copy()
    print(f"Kopie: {root}")
    for skill in ("50-implement", "60-validate"):
        for pat in ("core/commands/*.md", "skills/*/SKILL.md", ".claude/commands/*.md"):
            sub(root, pat, f"Rufe den Skill `{skill}` jetzt sofort selbst auf",
                f"Starte danach eigenständig `{skill}`")
    # .claude/commands/*.md sind Alias-Kopien der Skills (Sync-Test), gleich mitumformuliert.
    for pat in ("core/commands/*.md", "skills/*/SKILL.md", ".claude/commands/*.md"):
        sub(root, pat, "in 2 Sätzen", "knapp zusammengefasst")
        sub(root, pat, "kein `workflow.py switch`", "ohne den Workflow umzuschalten")
    sub(root, "docs/architektur.md", "Restrisiko „Tippen in derselben Sekunde“", "Offene Lücke beim gleichzeitigen Tippen")
    sub(root, "docs/architektur.md", "Sekunde", "Moment")
    sub(root, "templates/agent_orchestration.md", "Benannter Typ ohne `model`", "Benannter Typ, Modell kommt aus dem Frontmatter")
    rc = run(root, FILES)
    print(f"ERGEBNIS Umformulierungsprobe: {'GRUEN' if rc == 0 else 'ROT'} (rc={rc})")
    sys.exit(rc)

if MODE == "interface":
    cases = [
        ("workflow.py chain 50-implement",
         [("skills/40-tdd-red/SKILL.md", "$WF chain 50-implement", "$WF next"),
          ("core/commands/40-tdd-red.md", "workflow.py chain 50-implement", "workflow.py next")],
         ["tests/test_skill_stop_instruction.py"]),
        ("workflow.py resume 42",
         [("core/commands/10-context.md", "workflow.py resume 42", "workflow.py status")],
         ["tests/test_skills_sync.py::test_reentry_commands_resolve_the_workflow_from_disk"]),
        ("OPENSPEC_PLUGIN_REFRESH",
         [("docs/architektur.md", "OPENSPEC_PLUGIN_REFRESH", "PLUGIN_SCHALTER")],
         ["tests/test_plugin_refresh_746.py::test_docs_and_config_defaults"]),
        ("jetzt: `phase6_implement`",
         [("core/commands/40-tdd-red.md", "jetzt: `phase6_implement`", "jetzt: `<phase>`")],
         ["tests/test_skills_sync.py::test_tdd_red_summary_names_the_phase_it_sets"]),
    ]
    bad = 0
    for token, edits, tests in cases:
        root = copy()
        print(f"\n== Token entfernt: {token}  (Kopie {root})")
        for pat, old, new in edits:
            sub(root, pat, old, new)
        rc = run(root, tests)
        ok = rc != 0
        bad += not ok
        print(f"ERGEBNIS: {'ROT (erwartet)' if ok else 'GRUEN (FEHLER: Test schlaegt nicht an)'}")
    sys.exit(bad)
