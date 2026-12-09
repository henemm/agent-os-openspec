#!/usr/bin/env python3
"""Umformulierungs- und Schnittstellenprobe fuer Issue #828 (Wortlaut-Tests Doku).

Kopiert den Worktree (git ls-files, ohne .git) in ein Temp-Verzeichnis, aendert dort
Texte und laesst die 8 Testdateien aus docs/specs/fast/wortlaut-doku-828.md laufen.

Modi:
  umformulierungsprobe.py                       Umformulierung (harmlose Prosa)
  umformulierungsprobe.py --alte-tests          wie oben, aber mit den Testdateien aus
                                                HEAD (Stand vor #828) -> erwartet rot
  umformulierungsprobe.py --tests T1 [T2 ...]   nur diese Testdateien (kombinierbar)
  umformulierungsprobe.py --schnittstelle DATEI TOKEN [DATEI TOKEN ...]
                                                entfernt TOKEN aus DATEI (relativ zum Repo),
                                                sonst keine Aenderung; TOKEN __DATEI__
                                                loescht DATEI. Liegt DATEI unter skills/
                                                oder .claude/commands/ (Generat), laufen
                                                sync_skills.py und Alias-Erneuerung nicht.

Schnittstellen-Tokens (Pfade, Skript- und Funktionsnamen, `#165`, `**Version**:`,
Schalter, Env-Namen, YAML-Schluessel, `workflow.py chain`, `endstate <name>`,
Querverweis-Ziele `Step <X>`) bleiben in der Umformulierung unangetastet, ebenso die
festgeschriebene Ueberschrift "Rollen und Zusammenarbeit" und PO-Ausgabebloecke.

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
    "tests/test_claude_md_slim_580.py",
    "tests/test_commands_slim_677.py",
    "tests/test_commands_slim_678.py",
    "tests/test_commands_slim_740.py",
    "tests/test_marker_slim_679.py",
    "tests/test_cloud_gates_522.py",
    "tests/test_cloud_hooks_520.py",
    "tests/test_nacharbeit_555.py",
]

# Die 13 Testfunktionen aus Issue #828
TARGETS = [
    ("test_claude_md_slim_580", "test_architektur_has_moved_sections"),
    ("test_claude_md_slim_580", "test_claude_md_keeps_core_rules"),
    ("test_claude_md_slim_580", "test_reference_facts_still_documented"),
    ("test_commands_slim_677", "test_anchor_headings_kept"),
    ("test_commands_slim_678", "test_anchor_headings_kept"),
    ("test_commands_slim_740", "test_background_link_and_moved_text"),
    ("test_commands_slim_740", "test_scaffold_removed_summary_kept"),
    ("test_commands_slim_740", "test_skills_and_aliases_in_sync"),
    ("test_marker_slim_679", "test_background_doc_holds_the_reasons"),
    ("test_cloud_gates_522", "test_readme_and_changelog_document_cloud_gates"),
    ("test_cloud_hooks_520", "test_readme_documents_cloud_sessions"),
    ("test_nacharbeit_555", "test_command_texts_chain_only_on_auftrag_and_skills_synced"),
    ("test_nacharbeit_555", "test_config_has_auftrag_block_and_no_stale_deploy_text"),
]

# Mit #828 gestrichene Tests (Begruendung: streichungen.md)
GESTRICHEN = {
    ("test_claude_md_slim_580", "test_architektur_has_moved_sections"),
    ("test_commands_slim_678", "test_anchor_headings_kept"),
}
# Mit #828 durch einen neuen Test ersetzt
ERSETZT = {
    ("test_commands_slim_677", "test_anchor_headings_kept"):
        ("test_commands_slim_677", "test_step_cross_references_resolve"),
}

# (Datei-Globs, Regex, Ersatz, Beschreibung) — nur Prosa, keine Schnittstellen-Tokens.
REWRITES = [
    (["CLAUDE.md"], r"(?m)^## Orchestrator-Prinzip", "## Prinzip des Orchestrators",
     "Ueberschrift 'Orchestrator-Prinzip' (580)"),
    (["CLAUDE.md"], r"(?m)^## Arbeitsweise", "## So wird gearbeitet", "Ueberschrift (580)"),
    (["CLAUDE.md"], r"(?m)^## Workflow-Isolation", "## Isolation der Workflows",
     "Ueberschrift (580)"),
    (["CLAUDE.md"], r"(?m)^## Adversary-Limit", "## Grenze fuer den Adversary",
     "Ueberschrift (580)"),
    (["CLAUDE.md", "docs/architektur.md"], r"cwd-relativ", "relativ zum Arbeitsordner",
     "Prosa Hook-Pfade (580)"),
    (["docs/architektur.md"], r"Agent-Kaskaden-Effekt", "Kaskaden-Effekt der Agenten",
     "Prosa 'Agent-Kaskaden-Effekt' (580)"),
    (["docs/architektur.md"], r"\*\*Teste Hooks\*\*", "**Hooks testen**", "Prosa (580)"),
    (["docs/architektur.md"], r"Siehst du einen anderen Workflow",
     "Steht ein anderer Workflow", "Prosa (580)"),
    (["docs/architektur.md"], r"(?m)^### Beim Bearbeiten des Frameworks",
     "### Arbeit am Framework", "Ueberschrift (580)"),
    (["docs/architektur.md"], r"(?m)^\| \*\*Haiku\*\* \|", "| Haiku |",
     "Modell-Tabellenzeile (580)"),
    (["docs/architektur.md"], r"(?m)^## Hook-Architektur", "## Aufbau der Hooks",
     "Ueberschrift (580 MOVED_SECTIONS)"),
    (["core/commands/00-intake.md"], r"(?m)^### 2\. Score präsentieren",
     "### 2. Score zeigen", "Ueberschrift ohne Querverweis (677)"),
    (["core/commands/40-tdd-red.md"], r"(?m)^## Common Mistakes", "## Häufige Fehler",
     "Ueberschrift ohne Querverweis (678)"),
    (["core/commands/70-deploy.md"], r"\*\*b\) Fachlicher Befund\*\*",
     "**b) Befund fachlicher Art**", "Prosa (678)"),
    (["docs/befehle/60-validate.md", "core/commands/60-validate.md"],
     r"und so weiter angehängt", "usw. angehängt", "MOVED-Satz (740)"),
    (["docs/befehle/00-intake.md", "core/commands/00-intake.md"],
     r"Kein eigener Bug-Typ:", "Keinen eigenen Bug-Typ:", "MOVED-Satz (740)"),
    (["docs/befehle/fusszeile.md"], r"Turn-Beginn", "Beginn des Zugs",
     "Prosa 'Turn-Beginn' (679)"),
    (["docs/befehle/fusszeile.md"], r"es gibt keine vierte", "eine vierte gibt es nicht",
     "Prosa (679)"),
    (["README.md"], r"(?m)^## Cloud sessions", "## Running in Claude Code on the web: sessions",
     "README-Ueberschrift 'Cloud sessions' (520/522)"),
    (["core/commands/60-validate.md", "core/commands/70-deploy.md"],
     r"Kette bei offenem Auftrag", "Offener Auftrag, weiterketten",
     "Prosa-Absatzanker (555)"),
    (["config.yaml"], r"endet mit ✅", "schliesst mit ✅", "Kommentar 'endet mit ✅' (555)"),
]

# Harmlose Prosa mit frueher verbotenen Woertern (SCAFFOLD-Verbot 740) im Befehlstext
APPEND = [
    ("core/commands/10-context.md",
     "\nHinweis: Ein Checkpoint prüfen ist hier nicht nötig, der Wechsel ist gefahrlos.\n",
     "Prosa mit 'gefahrlos'/'Checkpoint prüfen' (740)"),
]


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


# Sonder-Token fuer --schnittstelle: die Datei selbst loeschen (Existenz-Pruefungen)
DELETE_FILE = "__DATEI__"
# Generierte Dateien: wird dort ein Token entfernt, laufen sync_skills.py und die
# Alias-Erneuerung nicht (sie wuerden die Probe ueberschreiben; die Tests pruefen
# gerade, dass Generat und Quelle gleich sind).
GENERATED = ("skills/", ".claude/commands/")


def remove_tokens(root: Path, pairs, kontext: str | None = None) -> list[str]:
    """Entfernt TOKEN aus DATEI; mit `kontext` nur das eine Vorkommen innerhalb dieses
    (in der Datei eindeutigen) Textstücks."""
    log = []
    for rel, token in pairs:
        p = root / rel
        if token == DELETE_FILE:
            n = 1 if p.is_file() else 0
            if n:
                p.unlink()
            log.append(f"{'OK ' if n else 'NULL'} {n:3d}x  Token {token!r}: Datei {rel} geloescht")
            continue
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
    ap.add_argument("--alte-tests", action="store_true",
                    help="Testdateien aus HEAD (Stand vor #828) in den Klon schreiben")
    ap.add_argument("--schnittstelle", nargs="+", metavar="DATEI TOKEN")
    ap.add_argument("--datei", help="Einzelpaar statt --schnittstelle (mit --token=...)")
    ap.add_argument("--token", help="mit --datei; als --token=WERT auch fuer Werte mit '--'")
    ap.add_argument("--kontext", metavar="TEXT",
                    help="mit --schnittstelle: nur das Vorkommen in diesem eindeutigen Textstueck")
    ap.add_argument("--tests", nargs="+", metavar="TESTDATEI",
                    help="nur diese Testdateien laufen lassen (Default: die 8 aus der Spec)")
    ap.add_argument("--behalten", action="store_true", help="Temp-Klon nicht loeschen")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="probe828-"))
    root = tmp / "repo"
    root.mkdir()
    try:
        clone(root)
        pairs = []
        if args.datei is not None:
            args.schnittstelle = [args.datei, args.token]
        if args.schnittstelle:
            if len(args.schnittstelle) % 2:
                ap.error("--schnittstelle braucht Paare DATEI TOKEN")
            pairs = list(zip(args.schnittstelle[::2], args.schnittstelle[1::2]))
            mode = "schnittstelle"
            log = remove_tokens(root, pairs, args.kontext)
        else:
            mode = "umformulierung"
            log = apply_rewrites(root, REWRITES)
            for rel, add, desc in APPEND:
                with (root / rel).open("a", encoding="utf-8") as fh:
                    fh.write(add)
                log.append(f"OK    1x  {rel}: {desc} angehaengt")
        if args.alte_tests:
            mode += "+alte-tests"
            for rel in TEST_FILES:
                old_src = run(["git", "show", f"HEAD:{rel}"], REPO).stdout
                (root / rel).write_text(old_src, encoding="utf-8")
            log.append(f"OK    {len(TEST_FILES)}x  Testdateien aus HEAD (vor #828) eingesetzt")

        touched = [rel for rel, _ in pairs] if args.schnittstelle else []
        if any(rel.startswith(GENERATED) for rel in touched):
            sync_rc = "uebersprungen (generierte Datei geaendert)"
        else:
            sync = run([sys.executable, "scripts/sync_skills.py"], root, timeout=120)
            # Vorhandene Aliase in .claude/commands/ wie im echten Ablauf nachziehen
            # (eine geaenderte Befehlsquelle aendert sonst nur skills/, nicht die Kopie).
            alias = run([sys.executable, "-c",
                         "import sys; from pathlib import Path; sys.path.insert(0, 'core/hooks');"
                         "import alias_sync as a; s, c = Path('skills'), Path('.claude/commands')\n"
                         "for n in a.skill_names(s):\n"
                         "    p = c / f'{n}.md'\n"
                         "    if p.is_file() and not p.is_symlink():\n"
                         "        p.write_text(a.alias_content(n, (s / n / 'SKILL.md').read_text()))"],
                        root, timeout=120)
            log.append(f"{'OK ' if alias.returncode == 0 else 'ERR '}      Aliase .claude/commands/ "
                       f"aus skills/ nachgezogen (exit {alias.returncode})")
            sync_rc = sync.returncode
        print(f"== Modus: {mode}")
        print("== Aenderungen im Klon:")
        print("\n".join("   " + line for line in log))
        print(f"== sync_skills.py: exit {sync_rc}")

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
            key = (mod, func)
            cases = cls.get(key)
            if not cases and key in ERSETZT:
                cases = cls.get(ERSETZT[key])
                func = f"{func} -> {ERSETZT[key][1]}"
            if not cases and key in GESTRICHEN and any(k[0] == mod for k in cls):
                gone.append(f"{mod}::{func}  (gestrichen, #828)")
                continue
            if not cases:
                red.append(f"{mod}::{func}  (nicht gesammelt / Collection-Fehler)")
                continue
            bad = [n for n, s in cases if s == "FAILED"]
            line = f"{mod}::{func}  ({len(bad)}/{len(cases)} Faelle rot)"
            (red if bad else green).append(line)
        print(f"== Zielfunktionen: {len(TARGETS)} aus #828")
        print(f"== ROT: {len(red)}")
        print("\n".join("   " + l for l in red))
        print(f"== GRUEN: {len(green)}")
        print("\n".join("   " + l for l in green))
        print(f"== GESTRICHEN: {len(gone)}")
        print("\n".join("   " + l for l in gone))
        known = set(TARGETS) | set(ERSETZT.values())
        others = [f"{m}::{f}" for (m, f), cs in sorted(cls.items())
                  if (m, f) not in known and any(s == "FAILED" for _, s in cs)]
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
