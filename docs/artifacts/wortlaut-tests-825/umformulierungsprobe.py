#!/usr/bin/env python3
"""Umformulierungs- und Schnittstellenprobe fuer Issue #825 (Wortlaut-Tests).

Kopiert den Worktree (git ls-files, ohne .git) in ein Temp-Verzeichnis, aendert dort
Texte und laesst die 14 Testdateien aus docs/specs/fast/wortlaut-tests-825.md laufen.

Modi:
  umformulierungsprobe.py                       Umformulierung (harmlose Prosa)
  umformulierungsprobe.py --streng              zusaetzlich der Prosa-Anker, den
                                                test_autonomy_kette_472 schon beim
                                                Sammeln liest (Collection-Fehler der Datei)
  umformulierungsprobe.py --tests T1 [T2 ...]   nur diese Testdateien (kombinierbar)
  umformulierungsprobe.py --schnittstelle DATEI TOKEN [DATEI TOKEN ...]
                                                entfernt TOKEN aus DATEI (relativ zum Repo),
                                                sonst keine Aenderung

Schnittstellen-Tokens (Marker KEY=, workflow.py-Aufrufe, Konfig-Schluessel, ❗Du-Zeilen,
Agentnamen, Issue-Nummern) bleiben in der Umformulierung unangetastet. Ausgabe-
bloecke an den PO ("### Ausgabe: Zusammenfassung", "### Freigabe-Ausgabe") und
CHANGELOG-Versionskoepfe bleiben ebenfalls.

Exitcode = Exitcode von pytest.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

TEST_FILES = [
    "tests/test_autonomy_kette_472.py",
    "tests/test_auto_chain_flat_662.py",
    "tests/test_handoff_667.py",
    "tests/test_handoff_668.py",
    "tests/test_handoff_workspace_743.py",
    "tests/test_fix_774_handoff_doppelstart.py",
    "tests/test_context_stop_658.py",
    "tests/test_rueckbau_autoclear_663.py",
    "tests/test_kontext_haushalt.py",
    "tests/test_clear_checkpoint_blocks.py",
    "tests/test_wakeup_blocks.py",
    "tests/test_session_model_759.py",
    "tests/test_session_register_docs_120_121.py",
    "tests/test_naechster_vorschlag_589.py",
]

# Die 28 Eintraege aus Issue #825 (774 und 589 zaehlen doppelt: "beide Eintraege").
TARGETS = [
    ("test_autonomy_kette_472", "test_human_gates_named"),
    ("test_autonomy_kette_472", "test_intake_auto_starts_without_question"),
    ("test_autonomy_kette_472", "test_intake_auto_keeps_bug_stop"),
    ("test_autonomy_kette_472", "test_context_analyse_chain_self_invokes"),
    ("test_autonomy_kette_472", "test_analyse_open_questions_still_stop"),
    ("test_autonomy_kette_472", "test_tdd_red_chain_exists"),
    ("test_autonomy_kette_472", "test_validate_auto_commit_and_push_feature_branch"),
    ("test_autonomy_kette_472", "test_validate_auto_push_skips_remote_default_branch"),
    ("test_autonomy_kette_472", "test_validate_auto_never_deploys"),
    ("test_autonomy_kette_472", "test_validate_lists_auto_approvals"),
    ("test_auto_chain_flat_662", "test_phase_commands_without_herdr_paragraph"),
    ("test_handoff_667", "test_command_texts_mention_handoff"),
    ("test_handoff_668", "test_command_texts_handoff_done"),
    ("test_handoff_workspace_743", "test_command_texts_say_workspace_and_skills_in_sync"),
    ("test_fix_774_handoff_doppelstart", "test_docs_skills_and_version_consistent"),
    ("test_context_stop_658", "test_phase_commands_read_context_stop"),
    ("test_rueckbau_autoclear_663", "test_docs_and_version_consistent"),
    ("test_kontext_haushalt", "test_phase_commands_stop_chain_at_context_cut"),
    ("test_kontext_haushalt", "test_lookup_rule_in_context_and_implement"),
    ("test_kontext_haushalt", "test_orchestration_template_has_lookup_agent"),
    ("test_clear_checkpoint_blocks", "test_summary_stays_single_and_last"),
    ("test_wakeup_blocks", "test_replacement_paragraph_mentions_automatic_recall"),
    ("test_session_model_759", "test_docs_and_config_example_present"),
    ("test_session_register_docs_120_121", "test_feat_106_ac11_marked_superseded"),
    ("test_session_register_docs_120_121", "test_intake_claims_issue_before_track_assessment"),
    ("test_naechster_vorschlag_589", "test_befehlstext_skill_sync_und_changelog"),
]

# Mit #825 gestrichene Tests (Begruendung: streichungen.md); fehlen sie im Lauf, ist das
# kein Collection-Fehler, sondern gewollt.
GESTRICHEN = {
    ("test_autonomy_kette_472", "test_human_gates_named"),
    ("test_wakeup_blocks", "test_replacement_paragraph_mentions_automatic_recall"),
    ("test_session_register_docs_120_121", "test_feat_106_ac11_marked_superseded"),
}

PROSE_FILES = ["core/commands/*.md", "docs/befehle/*.md", "templates/agent_orchestration.md",
               "docs/modell-je-sitzung.md", "CLAUDE.md"]

# (Datei-Globs, Regex, Ersatz, Beschreibung) — nur Prosa, keine Schnittstellen-Tokens.
REWRITES = [
    (PROSE_FILES, r"Immer menschlich", "Stets beim Menschen", "Gate-Zeile (472)"),
    (PROSE_FILES, r"ohne Rückfrage", "ohne Nachfrage", "Satz (472)"),
    (["core/commands/00-intake.md", "docs/befehle/00-intake.md"], r"\bsofort\b",
     "unverzüglich", "Wort 'sofort' in 00-intake (472)"),
    (PROSE_FILES, r"Fast Track ist Standard", "Standard ist der Fast Track", "Satz (472)"),
    (PROSE_FILES, r"Ursache unklar", "Ursache nicht geklärt", "Bug-STOP-Satz (472)"),
    (PROSE_FILES, r"Rufe den Skill `([0-9]{2}-[\w-]+)` jetzt sofort selbst auf",
     r"Starte `\1` jetzt direkt selbst", "Kettensatz (472/658)"),
    (PROSE_FILES, r"Skill `([0-9]{2}-[\w-]+)`", r"`\1`-Skill", "Phrase 'Skill `x`' (658)"),
    (PROSE_FILES, r"offene Fragen?", "ungeklärte Punkte", "Phrase (472)"),
    (PROSE_FILES, r"Feature-Branch", "Arbeitszweig", "Prosa Auslieferung (472)"),
    (PROSE_FILES, r"Default-Branch des Remotes", "Standardzweig des Remotes",
     "Prosa Auslieferung (472)"),
    (PROSE_FILES, r"nicht gepusht", "bleibt ungepusht", "Prosa Auslieferung (472)"),
    (PROSE_FILES, r"löst nie ein Deploy aus", "startet kein Deploy", "Prosa Auslieferung (472)"),
    (PROSE_FILES, r"Gate, Zeit, Grund", "Freigabestelle, Uhrzeit, Begründung",
     "approvals-Satz (472)"),
    (PROSE_FILES, r"Kette bei offenem Auftrag", "Offener Auftrag, weiterketten",
     "Prosa-Abschnittsanker (667)"),
    (PROSE_FILES, r"keine weitere Sitzung", "keine zusätzliche Sitzung", "Fenster-Prosa (668)"),
    (PROSE_FILES, r"Seitenleiste", "Sidebar", "Prosa herdr (743)"),
    (PROSE_FILES, r"erste[nr]? Zeile", "Zeile 1", "Prosa 'erste Zeile' (774)"),
    (PROSE_FILES, r"Explore-Teilagenten", "Explore-Subagenten", "Prosa (kontext_haushalt)"),
    (PROSE_FILES, r"Zeilenbereich", "Zeilenausschnitt", "Prosa (kontext_haushalt)"),
    (PROSE_FILES, r"automatisch erneut aufgerufen", "von selbst wieder aufgerufen",
     "Ersatz-Absatz (wakeup)"),
    (["docs/modell-je-sitzung.md"], r"Alias", "Kurzname", "Prosa (759)"),
    (["docs/specs/feat-106-session-register.md"], r"ÜBERHOLT|UEBERHOLT|[Üü]berholt",
     "abgelöst", "historische Spec (120/121)"),
    (PROSE_FILES, r"aus deinem Auftrag", "aus deiner Aufgabe", "Prosa Abschluss (589)"),
    # Harmlose Herdr-Prosa im Phasenende (Herdr-Prosa-Verbote, 662/kontext_haushalt)
    (["core/commands/1*.md", "core/commands/2*.md", "core/commands/3*.md",
      "core/commands/40-tdd-red.md", "core/commands/50-implement.md"],
     r"(?m)^(\*\*Phasenende:\*\*.*)$", r"\1 Unter Herdr gilt dasselbe.",
     "Herdr-Satz im Phasenende (662/kontext_haushalt)"),
]

# Harmlose Prosa-Zeile mit 'stillgelegt' und 'Rückbau #663' (Prosa-Verbote 663)
CLAUDE_MD_ADD = "\nHinweis: Auto-/clear ist mit dem Rückbau #663 stillgelegt und entfernt.\n"

# Prosa-Anker, den test_autonomy_kette_472 beim Sammeln (_auslieferung_doku) liest
STRICT_REWRITES = [
    (["docs/befehle/60-validate.md"], r"\(nach Step 4, also", "(nach Schritt 4, d. h.",
     "Import-Anker _auslieferung_doku (472)"),
]

HEADING_FILES = ["core/commands/*.md", "docs/befehle/*.md", "templates/agent_orchestration.md",
                 "docs/modell-je-sitzung.md"]
# Ausgabebloecke an den PO bleiben bewusst (Spec, test_clear_checkpoint_blocks)
HEADING_KEEP = re.compile(r"Ausgabe")


def run(cmd, cwd, **kw):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, **kw)


def clone(dst: Path) -> None:
    files = run(["git", "ls-files", "-co", "--exclude-standard", "-z"], REPO).stdout
    for rel in filter(None, files.split("\0")):
        src = REPO / rel
        if not (src.exists() or src.is_symlink()):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            target.symlink_to(src.readlink())
        elif src.is_file():
            shutil.copy2(src, target)
    run(["git", "init", "-q"], dst)
    run(["git", "add", "-A"], dst)
    run(["git", "-c", "user.name=probe", "-c", "user.email=probe@invalid",
         "commit", "-q", "-m", "probe"], dst)


def files_for(root: Path, globs):
    seen = []
    for g in globs:
        for p in sorted(root.glob(g)):
            if p.is_file() and p not in seen:
                seen.append(p)
    return seen


def apply_rewrites(root: Path, rewrites) -> list[str]:
    log = []
    for globs, pattern, repl, desc in rewrites:
        total = 0
        for p in files_for(root, globs):
            text = p.read_text(encoding="utf-8")
            new, n = re.subn(pattern, repl, text)
            if n:
                p.write_text(new, encoding="utf-8")
                total += n
        log.append(f"{'OK ' if total else 'NULL'} {total:3d}x  {desc}: /{pattern}/")
    return log


def rewrite_headings(root: Path) -> list[str]:
    total = 0
    for p in files_for(root, HEADING_FILES):
        out, fence, n = [], False, 0
        for line in p.read_text(encoding="utf-8").split("\n"):
            if line.lstrip().startswith("```"):
                fence = not fence
            m = re.match(r"^(#{2,3}) (.+)$", line)
            if m and not fence and not HEADING_KEEP.search(m.group(2)):
                line = f"{m.group(1)} Abschnitt – {m.group(2)}"
                n += 1
            out.append(line)
        if n:
            p.write_text("\n".join(out), encoding="utf-8")
            total += n
    return [f"OK  {total:3d}x  Prosa-Ueberschriften (##/###, ohne Ausgabebloecke) umbenannt"]


def remove_tokens(root: Path, pairs, kontext: str | None = None) -> list[str]:
    """Entfernt TOKEN aus DATEI; mit `kontext` nur das eine Vorkommen innerhalb dieses
    (in der Datei eindeutigen) Textstücks."""
    log = []
    for rel, token in pairs:
        p = root / rel
        text = p.read_text(encoding="utf-8")
        if kontext is not None:
            ok = text.count(kontext) == 1 and token in kontext
            n = 1 if ok else 0
            if ok:
                text = text.replace(kontext, kontext.replace(token, "", 1))
            p.write_text(text, encoding="utf-8")
            log.append(f"{'OK ' if n else 'NULL'} {n:3d}x  Token {token!r} aus {rel} entfernt "
                       f"(nur das Vorkommen in {kontext!r}; uebrige bleiben)")
            continue
        n = text.count(token)
        p.write_text(text.replace(token, ""), encoding="utf-8")
        log.append(f"{'OK ' if n else 'NULL'} {n:3d}x  Token {token!r} aus {rel} entfernt")
    return log


def classify(xml_path: Path):
    """-> {(modul, funktion): [(id, status)]}"""
    res: dict = {}
    if not xml_path.exists():
        return res
    for tc in ET.parse(xml_path).getroot().iter("testcase"):
        mod = tc.get("classname", "").split(".")
        name = tc.get("name", "")
        func = name.split("[")[0]
        modname = next((m for m in mod if m.startswith("test_")), mod[-1] if mod else "")
        status = "passed"
        for child in tc:
            if child.tag in ("failure", "error"):
                status = "FAILED"
            elif child.tag == "skipped":
                status = "skipped"
        res.setdefault((modname, func), []).append((name, status))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--streng", action="store_true")
    ap.add_argument("--schnittstelle", nargs="+", metavar="DATEI TOKEN")
    ap.add_argument("--kontext", metavar="TEXT",
                    help="mit --schnittstelle: nur das Vorkommen in diesem eindeutigen Textstueck")
    ap.add_argument("--tests", nargs="+", metavar="TESTDATEI",
                    help="nur diese Testdateien laufen lassen (Default: die 14 aus der Spec)")
    ap.add_argument("--behalten", action="store_true", help="Temp-Klon nicht loeschen")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="probe825-"))
    root = tmp / "repo"
    root.mkdir()
    try:
        clone(root)
        if args.schnittstelle:
            if len(args.schnittstelle) % 2:
                ap.error("--schnittstelle braucht Paare DATEI TOKEN")
            pairs = list(zip(args.schnittstelle[::2], args.schnittstelle[1::2]))
            mode = "schnittstelle"
            log = remove_tokens(root, pairs, args.kontext)
        else:
            mode = "umformulierung-streng" if args.streng else "umformulierung"
            log = apply_rewrites(root, REWRITES)
            with (root / "CLAUDE.md").open("a", encoding="utf-8") as fh:
                fh.write(CLAUDE_MD_ADD)
            log.append("OK    1x  CLAUDE.md: Prosa-Zeile 'Rückbau #663 stillgelegt' angehaengt")
            log += rewrite_headings(root)
            if args.streng:
                log += apply_rewrites(root, STRICT_REWRITES)

        sync = run([sys.executable, "scripts/sync_skills.py"], root, timeout=120)
        print(f"== Modus: {mode}")
        print("== Aenderungen im Klon:")
        print("\n".join("   " + line for line in log))
        print(f"== sync_skills.py: exit {sync.returncode}")

        xml = tmp / "junit.xml"
        cmd = [sys.executable, "-m", "pytest", "-n", "4", "-p", "no:cacheprovider", "--tb=line",
               "-rfE", f"--junitxml={xml}", *(args.tests or TEST_FILES)]
        res = run(cmd, root, timeout=900)
        print("== pytest (Kurzfassung):")
        tail = [l for l in res.stdout.splitlines()
                if l.startswith(("FAILED", "ERROR")) or " passed" in l or " failed" in l
                or "error" in l.lower() and l.startswith("=")]
        print("\n".join("   " + l for l in tail[-80:]))
        print(f"== pytest exit: {res.returncode}")

        cls = classify(xml)
        red, green, gone = [], [], []
        ran = {Path(t).stem for t in (args.tests or TEST_FILES)}
        for mod, func in [t for t in TARGETS if t[0] in ran]:
            cases = cls.get((mod, func))
            if not cases and (mod, func) in GESTRICHEN and any(k[0] == mod for k in cls):
                gone.append(f"{mod}::{func}  (gestrichen, #825)")
                continue
            if not cases:
                red.append(f"{mod}::{func}  (nicht gesammelt / Collection-Fehler)")
                continue
            bad = [n for n, s in cases if s == "FAILED"]
            line = f"{mod}::{func}  ({len(bad)}/{len(cases)} Faelle rot)"
            (red if bad else green).append(line)
        # 774 und 589 zaehlen in Issue #825 doppelt ("beide Eintraege")
        weight = {"test_fix_774_handoff_doppelstart": 2, "test_naechster_vorschlag_589": 2}
        def w(lines):
            return sum(weight.get(l.split("::")[0], 1) for l in lines)
        print(f"== Zielfunktionen: {len(TARGETS)} Funktionen = 28 Eintraege aus #825")
        print(f"== ROT: {len(red)} Funktionen ({w(red)} Eintraege)")
        print("\n".join("   " + l for l in red))
        print(f"== GRUEN: {len(green)} Funktionen ({w(green)} Eintraege)")
        print("\n".join("   " + l for l in green))
        print(f"== GESTRICHEN: {len(gone)} Funktionen ({w(gone)} Eintraege)")
        print("\n".join("   " + l for l in gone))
        others = [f"{m}::{f}" for (m, f), cs in sorted(cls.items())
                  if (m, f) not in TARGETS and any(s == "FAILED" for _, s in cs)]
        print(f"== Nicht-Zielfunktionen rot: {len(others)}")
        print("\n".join("   " + l for l in others))
        return res.returncode
    finally:
        if args.behalten:
            print(f"== Klon behalten: {root}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
