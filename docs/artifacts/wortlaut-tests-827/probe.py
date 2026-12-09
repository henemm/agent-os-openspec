"""Umformulierungs- und Schnittstellenprobe fuer #827 in Repo-Kopien.

Aufruf: python probe.py <repo-wurzel> reword|interface
Die Originaldateien bleiben unberuehrt; alle Aenderungen laufen in einer tmp-Kopie.
Nach jeder Textaenderung an core/commands wird skills/ per sync_skills.py neu erzeugt,
damit ein Fehlschlag am Token liegt und nicht an Skill-Drift.
"""
import glob, shutil, subprocess, sys, tempfile
from pathlib import Path

SRC = Path(sys.argv[1]); MODE = sys.argv[2]
PY = "/Users/hem/Developer/agent-os-openspec/.venv/bin/python"

CHANGED = [
    "tests/test_intake_bugs_250a1.py",
    "tests/test_intake_two_tracks_254.py",
    "tests/test_fast_track_standard_742.py::test_intake_nennt_risikofragen_und_standard",
    "tests/test_fast_track_standard_742.py::test_intake_process_mode_und_score_rueckfall",
    "tests/test_fast_track_standard_742.py::test_vier_agenten_nur_in_hintergrund_doku",
    "tests/test_bug_typ_entfernt_333.py::test_docs_have_no_bug_fast_track_left",
    "tests/test_direct_track_781.py::test_intake_nennt_direkt_kriterien_und_upgrade",
    "tests/test_issue_claim_461.py::test_befehlstexte_nennen_uebernehmen_skills_ohne_drift",
    "tests/test_issue_number_513.py::test_tdd_red_command_marks_red",
    "tests/test_spur_591.py::TestDokumentation",
    "tests/test_ampel_kalibrierung_485.py",
    "tests/test_spec_ampel_470.py::test_po_briefer_defines_ampel_section",
    "tests/test_spec_ampel_470.py::test_commands_branch_on_auto_approve_and_skills_in_sync",
    "tests/test_spec_freeze_partial_hash_439.py::test_legacy_hashfunktionen_byte_identisch",
    "tests/test_edit_gate_spec_freeze_230.py",
    "tests/test_phase_listener_followlines_311.py",
    "tests/test_phase_listener_restrictions_277.py",
    "tests/test_phase_skip_514.py::test_tdd_red_command_documents_precheck",
]


def copy():
    d = Path(tempfile.mkdtemp(prefix="probe827-")) / "repo"
    shutil.copytree(SRC, d, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"),
                    symlinks=True)
    return d


def sub(root, pattern, old, new, count_min=1):
    n = 0
    for f in glob.glob(str(root / pattern)):
        t = Path(f).read_text(encoding="utf-8")
        if old in t:
            n += t.count(old)
            Path(f).write_text(t.replace(old, new), encoding="utf-8")
    assert n >= count_min, (pattern, old, n)
    print(f"  ersetzt {n}x in {pattern}: {old!r} -> {new!r}")


def sync(root):
    r = subprocess.run([PY, "scripts/sync_skills.py"], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def run(root, tests, parallel=False):
    cmd = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", *tests]
    if parallel:
        cmd += ["-n", "4"]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    for l in r.stdout.strip().splitlines():
        if l.startswith(("FAILED", "ERROR", "E ")) or " passed" in l or " failed" in l:
            print("  " + l)
    return r.returncode


if MODE == "reword":
    root = copy()
    print(f"Kopie: {root}")
    C = "core/commands/"
    # Prosa-Saetze und Ueberschriften, an denen die alten Tests hingen
    sub(root, C + "00-intake.md", "**Fast Track ist Standard.**", "**Standard ist der schnelle Weg (Fast Track).**")
    sub(root, C + "00-intake.md", "### 1a. Mehr-Issue-Auftrag sichern (#551)", "### Auftrag aus mehreren Issues (#551)")
    sub(root, C + "00-intake.md", "### 1c. Bugs: Vorprüfung vor dem Scoring", "### Fehlermeldungen vorab klären")
    sub(root, C + "00-intake.md", "Ursache bekannt", "Grund klar")
    sub(root, C + "00-intake.md", "Auto-Modus", "Automatik")
    sub(root, C + "00-intake.md", "Epic", "Sammel-Issue", count_min=0)
    sub(root, C + "00-intake.md", "Fast Track nur bei Summe 0", "Fast Track nur ohne Punkte", count_min=0)
    for f in ("00-intake.md", "10-context.md", "80-workflow.md"):
        sub(root, C + f, "Registrierung", "Anmeldung", count_min=0)
        sub(root, C + f, "registriert", "angemeldet", count_min=0)
    sub(root, C + "40-tdd-red.md", "Register Artifacts", "Belege eintragen")
    sub(root, C + "40-tdd-red.md", "schon grün", "bereits bestanden")
    sub(root, "docs/befehle/60-validate.md", "## Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)",
        "## Vollständige Prüfung (`VALIDATE_AGENTS=full`)")
    sub(root, "core/agents/po-briefer.md", "abschließend", "vollständig", count_min=0)
    sub(root, "core/agents/po-briefer.md", "nicht rot", "kein Rot", count_min=0)
    sub(root, "core/agents/docs-updater.md", "freigegeben", "abgenommen", count_min=0)
    sub(root, "docs/specs/fix-170-go-freigabe-phrase.md", "Zusatzwörter", "Zusatzworte", count_min=0)
    # Legacy-Spec fix-230 im Repo aendern: der Hash-Test liest die eingefrorene Fixture-Kopie
    spec230 = root / "docs/specs/fix-230-spec-freeze-after-approval.md"
    spec230.write_text(spec230.read_text(encoding="utf-8") + "\nUmformuliert (Probe #827).\n",
                       encoding="utf-8")
    print("  angehaengt an docs/specs/fix-230-spec-freeze-after-approval.md")
    sync(root)
    rc = run(root, CHANGED, parallel=True)
    print(f"ERGEBNIS Umformulierungsprobe: {'GRUEN' if rc == 0 else 'ROT'} (rc={rc})")
    sys.exit(rc)

if MODE == "interface":
    C = "core/commands/"
    cases = [
        ("--uebernehmen", [(C + "00-intake.md", "--uebernehmen", "--force")],
         ["tests/test_issue_claim_461.py::test_befehlstexte_nennen_uebernehmen_skills_ohne_drift"]),
        ("INTAKE_RULE=score", [(C + "00-intake.md", "INTAKE_RULE=score", "INTAKE_RULE=punkte")],
         ["tests/test_fast_track_standard_742.py::test_intake_process_mode_und_score_rueckfall"]),
        ("Ampel: rot", [("core/agents/po-briefer.md", "Ampel: rot", "Ampel: stopp")],
         ["tests/test_spec_ampel_470.py::test_po_briefer_defines_ampel_section"]),
        ("--spur <name>", [(C + "00-intake.md", "--spur <name>", "--reihe <name>")],
         ["tests/test_spur_591.py::TestDokumentation::test_befehlstext_und_skill_synchron"]),
        ("workflow.py upgrade", [(C + "00-intake.md", "workflow.py upgrade", "workflow.py hochstufen")],
         ["tests/test_direct_track_781.py::test_intake_nennt_direkt_kriterien_und_upgrade"]),
        ("adversary_dialog.py risk", [(C + "00-intake.md", "adversary_dialog.py risk", "adversary_dialog.py rounds")],
         ["tests/test_intake_two_tracks_254.py::test_intake_calls_adversary_dialog_risk"]),
        ("gh issue list", [(C + "00-intake.md", "gh issue list", "gh search issues")],
         ["tests/test_intake_bugs_250a1.py::test_intake_has_bug_section_before_scoring"]),
        ("Kundenwirkung: Ja|Nein", [(C + "00-intake.md", "Kundenwirkung: Nein", "Kundenwirkung — Nein")],
         ["tests/test_fast_track_standard_742.py::test_intake_nennt_risikofragen_und_standard"]),
        ("workflow.py add-artifact", [(C + "40-tdd-red.md", "workflow.py add-artifact", "workflow.py artefakt")],
         ["tests/test_issue_number_513.py::test_tdd_red_command_marks_red"]),
        ("AUTONOMY=auto", [(C + "00-intake.md", "AUTONOMY=auto", "AUTONOMIE=auto")],
         ["tests/test_spec_ampel_470.py::test_commands_branch_on_auto_approve_and_skills_in_sync"]),
        ('description="TEST CHECK"', [("docs/befehle/60-validate.md", 'description="TEST CHECK"', 'description="TESTPRUEFUNG"')],
         ["tests/test_fast_track_standard_742.py::test_vier_agenten_nur_in_hintergrund_doku"]),
        ("/00-bug (in README)", [("README.md", "# ", "# /00-bug ")],
         ["tests/test_bug_typ_entfernt_333.py::test_docs_have_no_bug_fast_track_left"]),
    ]
    stop_case = ("**STOP** (F001)", [(C + "00-intake.md", "**STOP**", "Halt")],
                 ["tests/test_intake_bugs_250a1.py::test_intake_has_bug_section_before_scoring"])
    cases.append(stop_case)
    if len(sys.argv) > 3 and sys.argv[3] == "stop-only":
        cases = [stop_case]
    bad = 0
    for token, edits, tests in cases:
        root = copy()
        print(f"\n== Token entfernt/verletzt: {token}  (Kopie {root})")
        for pat, old, new in edits:
            sub(root, pat, old, new)
        sync(root)
        rc = run(root, tests)
        ok = rc != 0
        bad += not ok
        print(f"ERGEBNIS: {'ROT (erwartet)' if ok else 'GRUEN (FEHLER: Test schlaegt nicht an)'}")
    print(f"\nGESAMT Schnittstellenprobe: {len(cases) - bad}/{len(cases)} Faelle rot wie erwartet")
    sys.exit(bad)
