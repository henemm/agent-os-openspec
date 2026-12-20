#!/usr/bin/env python3
"""Vorbedingungen fuer ein Release pruefen (Issue #93).

Dieses Repo ist gleichzeitig Arbeitsordner und Auslieferungsquelle. Wer einen
Katalog mit `source: "directory"` auf den Arbeitsordner registriert, liefert
maschinenweit aus, was gerade ausgecheckt ist — inklusive Arbeitsbranch und
unversionierter Dateien. Ausgeliefert werden dabei die Gates, die in JEDEM
Projekt jeden Commit pruefen; eine unfertige Fassung blockiert entweder
legitime Arbeit oder laesst Fehlerhaftes durch, und beides faellt erst in der
naechsten Sitzung auf ("restart required to apply").

Der eigentliche Schutz ist ein Katalog mit Ref-Pin (siehe README, Abschnitt
"Ausliefern"). Dieses Skript ist die zweite Verteidigungslinie: Es bricht ab,
bevor ein Tag auf einen Stand gesetzt wird, der nicht dem entspricht, was auf
main veroeffentlicht ist.

    python3 scripts/release_check.py            # pruefen
    python3 scripts/release_check.py --no-tests # ohne Testlauf (schneller)
    python3 scripts/release_check.py --notes    # CHANGELOG-Abschnitt ausgeben
    python3 scripts/release_check.py --tag      # Tag-Namen ausgeben
    python3 scripts/release_check.py --tested-proof <sha>  # PROOF=yes|no (#633)

Exit-Code 0 = alle Pruefungen bestanden, 1 = mindestens eine gescheitert.

Wird ueblicherweise nicht von Hand aufgerufen, sondern von
.github/workflows/release.yml beim Push auf main.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_JSON = REPO_ROOT / ".claude-plugin" / "plugin.json"
CHANGELOG = REPO_ROOT / "CHANGELOG.md"
README = REPO_ROOT / "README.md"
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
RELEASE_BRANCH = "main"

# Tag-Konvention: die Form, die Claude Code fuer Plugin-Abhaengigkeiten
# versteht ({plugin-name}--v{version}).
TAG_TEMPLATE = "{name}--v{version}"

# Erste Ueberschrift der Form "## [3.11.4] - 2026-08-10"
_CHANGELOG_VERSION_RE = re.compile(r"^##\s*\[([^\]]+)\]", re.MULTILINE)

# Versionszeile des README: "**Version**: 3.27.2 · [Changelog](CHANGELOG.md)".
# Bewusst an den Marker gebunden und nicht an "die erste Zahl im Dokument" —
# sonst gewinnt eine Versionsnummer aus einem Beispielblock (Issue #195).
_README_VERSION_RE = re.compile(
    r"^\*\*Version\*\*:\s*(\d+(?:\.\d+)*)", re.MULTILINE
)


def _git(*args: str) -> "subprocess.CompletedProcess":
    return subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                          capture_output=True, text=True)


def plugin_manifest() -> dict:
    """Name und Version aus plugin.json — die Quelle, aus der Claude Code die
    Version liest (plugin.json gewinnt immer gegen den Marketplace-Eintrag)."""
    return json.loads(PLUGIN_JSON.read_text())


def latest_changelog_version(text: str) -> "str | None":
    """Version des obersten Eintrags im CHANGELOG, oder None.

    Ein GEFUELLTER 'Unreleased'-Abschnitt zaehlt bewusst NICHT als Version: ein
    Release aus einem Stand mit offenem Unreleased-Block waere unvollstaendig
    dokumentiert. Ein LEERER 'Unreleased'-Abschnitt dagegen wird uebersprungen
    (Issue #204): nach jedem Release traegt Keep-a-Changelog-Konvention genau
    so einen Platzhalter fuer die naechste Arbeit ein — dessen blosse Anwesenheit
    blockierte bislang faelschlich jedes weitere Release (3.27.1, 3.27.2 nie
    getaggt, obwohl `main` laengst weiter war).
    """
    headings = list(_CHANGELOG_VERSION_RE.finditer(text))
    for index, match in enumerate(headings):
        version = match.group(1).strip()
        if version.lower() == "unreleased":
            start = text.find("\n", match.end())
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            body = text[start:end] if start >= 0 else ""
            if body.strip():
                return None
            continue
        return version
    return None


def changelog_section(text: str, version: str) -> str:
    """Fliesstext des CHANGELOG-Abschnitts zu `version` — ohne dessen eigene
    Ueberschrift, bis zur naechsten Versions-Ueberschrift.

    Wird als Text des GitHub-Releases verwendet, damit die Release-Notiz und
    der CHANGELOG nicht auseinanderlaufen koennen: es gibt nur eine Quelle.
    """
    headings = list(_CHANGELOG_VERSION_RE.finditer(text))
    for index, match in enumerate(headings):
        if match.group(1).strip() != version:
            continue
        start = text.find("\n", match.end())
        if start < 0:
            return ""
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        return text[start:end].strip()
    return ""


def check_branch() -> "tuple[bool, str]":
    result = _git("rev-parse", "--abbrev-ref", "HEAD")
    branch = result.stdout.strip()
    if branch != RELEASE_BRANCH:
        return False, f"Branch ist '{branch}', erwartet '{RELEASE_BRANCH}'"
    return True, f"Branch '{branch}'"


def check_clean_tree() -> "tuple[bool, str]":
    # --untracked-files=all: ohne das fasst git ein unversioniertes Verzeichnis
    # zu einer Zeile zusammen ('?? .claude/') und die Meldung nennt die
    # eigentliche Datei nicht — gerade bei .claude/pending_validation_*.json
    # ist aber genau der Dateiname die brauchbare Information.
    result = _git("status", "--porcelain", "--untracked-files=all")
    dirty = [line for line in result.stdout.splitlines() if line.strip()]
    if dirty:
        preview = ", ".join(line[3:] for line in dirty[:5])
        more = f" (+{len(dirty) - 5} weitere)" if len(dirty) > 5 else ""
        return False, f"{len(dirty)} nicht committete/unversionierte Datei(en): {preview}{more}"
    return True, "Arbeitsbaum sauber"


def check_in_sync() -> "tuple[bool, str]":
    """Weder vor noch hinter origin/main — sonst weicht der getaggte Stand von
    dem ab, was andere per Katalog ziehen."""
    fetch = _git("fetch", "origin", RELEASE_BRANCH, "--quiet")
    if fetch.returncode != 0:
        return False, f"'git fetch origin {RELEASE_BRANCH}' fehlgeschlagen — kein Netz?"
    counts = _git("rev-list", "--left-right", "--count",
                  f"HEAD...origin/{RELEASE_BRANCH}")
    if counts.returncode != 0:
        return False, "Abgleich mit origin nicht moeglich"
    try:
        ahead, behind = (int(x) for x in counts.stdout.split())
    except ValueError:
        return False, f"Unerwartete rev-list-Ausgabe: {counts.stdout!r}"
    if ahead or behind:
        return False, f"{ahead} Commit(s) vor, {behind} hinter origin/{RELEASE_BRANCH}"
    return True, f"synchron mit origin/{RELEASE_BRANCH}"


def check_version_match(manifest_version: str, changelog_version: "str | None") -> "tuple[bool, str]":
    if changelog_version is None:
        return False, "Oberster CHANGELOG-Eintrag ist 'Unreleased' oder fehlt"
    if manifest_version != changelog_version:
        return False, (f"plugin.json sagt {manifest_version}, "
                       f"oberster CHANGELOG-Eintrag {changelog_version}")
    return True, f"Version {manifest_version} in plugin.json und CHANGELOG"


def readme_version(text: str) -> "str | None":
    """Version aus der Marker-Zeile des README, oder None."""
    match = _README_VERSION_RE.search(text)
    return match.group(1) if match else None


def check_readme_version(manifest_version: str, readme_text: str) -> "tuple[bool, str]":
    """README-Version gegen plugin.json (Issue #195).

    Das README nannte ueber Monate 3.9.0, waehrend 3.27.x ausgeliefert wurde —
    weil nichts es geprueft hat. Es ist die Datei, die ein Fremder zuerst
    liest; eine falsche Zahl dort ist teurer als in jeder internen Datei.
    """
    found = readme_version(readme_text)
    if found is None:
        return False, "Keine '**Version**:'-Zeile im README gefunden"
    if found != manifest_version:
        return False, (f"README sagt {found}, plugin.json {manifest_version}")
    return True, f"Version {manifest_version} auch im README"


def check_claude_md_version(manifest_version: str, claude_md_text: str) -> "tuple[bool, str]":
    """Versions-Header der CLAUDE.md gegen plugin.json (#279, Befund 2 / #257).

    Dieselbe Marker-Zeile wie im README. Beim Release 3.32.0 zog das README mit,
    die CLAUDE.md blieb stehen — gepflegt wurde sie bis dahin nur von Hand.
    """
    found = readme_version(claude_md_text)
    if found is None:
        return False, "Keine '**Version**:'-Zeile in CLAUDE.md gefunden"
    if found != manifest_version:
        return False, (f"CLAUDE.md sagt {found}, plugin.json {manifest_version}")
    return True, f"Version {manifest_version} auch in CLAUDE.md"


def check_tag_free(tag: str) -> "tuple[bool, str]":
    _git("fetch", "origin", "--tags", "--quiet")
    result = _git("tag", "--list", tag)
    if result.stdout.strip():
        return False, f"Tag '{tag}' existiert bereits — Version bumpen"
    return True, f"Tag '{tag}' noch frei"


def check_skills_sync() -> "tuple[bool, str]":
    """skills/ muss exakt dem Generat aus core/commands entsprechen.

    Das Plugin liefert nur skills/ aus; eine Aenderung, die nur in
    core/commands steht, erreicht keinen Nutzer (3.18–3.22 so passiert).
    """
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import sync_skills

    drift = sync_skills.check()
    if drift:
        return False, (f"Skills weichen von core/commands ab ({', '.join(drift)}) — "
                       "python3 scripts/sync_skills.py ausführen")
    return True, "skills/ synchron mit core/commands"


def check_cloud_hooks(root: "Path | None" = None) -> "tuple[bool, str]":
    """hooks-Block der .claude/settings.json muss dem Generat aus hooks/hooks.json
    entsprechen (#520).

    Cloud-Sitzungen laden keine Plugins; dort laufen nur die Projekt-Hooks.
    Ein neuer Hook, der nur in hooks/hooks.json steht, fehlte in der Cloud still.

    Default wie bei check_skills_sync: das Repo, aus dem die Skripte stammen
    (sync_cloud_hooks.REPO_ROOT) — nicht das umbiegbare REPO_ROOT der
    Git-Pruefungen; geprueft wird, was ausgeliefert wird.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sync_cloud_hooks

    return sync_cloud_hooks.check(Path(root) if root is not None else sync_cloud_hooks.REPO_ROOT)


def check_cloud_agents(root: "Path | None" = None) -> "tuple[bool, str]":
    """.claude/agents muss dem Generat aus core/agents entsprechen (#577).

    Cloud-Sitzungen laden keine Plugin-Agenten; dort gelten nur die
    Projekt-Agenten. Default wie bei check_cloud_hooks: das Repo, aus dem die
    Skripte stammen (sync_cloud_agents.REPO_ROOT).
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sync_cloud_agents

    return sync_cloud_agents.check(Path(root) if root is not None
                                   else sync_cloud_agents.REPO_ROOT)


def xdist_available() -> bool:
    """True, wenn das Plugin pytest-xdist importierbar ist (#640)."""
    import importlib.util
    try:
        return importlib.util.find_spec("xdist") is not None
    except (ImportError, ValueError):
        return False


def build_suite_command(xdist: bool) -> "list[str]":
    """Kommando der Rueckfall-Suite; mit xdist parallel auf allen Kernen (#640)."""
    command = [sys.executable, "-m", "pytest", "tests/", "-q"]
    if xdist:
        command += ["-n", "auto"]
    return command


def check_tests() -> "tuple[bool, str]":
    result = subprocess.run(build_suite_command(xdist_available()),
                            cwd=str(REPO_ROOT), capture_output=True, text=True)
    if result.returncode != 0:
        tail = result.stdout.strip().splitlines()[-1:] or ["(keine Ausgabe)"]
        return False, f"Testsuite rot: {tail[0]}"
    summary = result.stdout.strip().splitlines()[-1:] or [""]
    return True, f"Testsuite gruen — {summary[0]}"


# Name des Check-Runs aus .github/workflows/ci.yml, der als Nachweis dient (#633).
TESTED_CHECK_NAME = "tests"


def decide_tested_proof(sha, prs, check_runs, head_tree, merge_tree) -> "tuple[bool, str]":
    """Pure Entscheidung, ob der Baum von `sha` im PR schon gruen getestet ist (#633).

    yes nur, wenn genau ein gemergter PR `sha` als Merge-Commit hat, jeder
    Check-Run `tests` auf dessen Head abgeschlossen und erfolgreich ist (und es
    mindestens einen gibt) und die Baeume von Head und Merge-Commit gleich und
    nicht leer sind. Kennt weder Netz noch Git; fail-closed.
    """
    matching = [pr for pr in (prs or []) if isinstance(pr, dict)
                and pr.get("merged_at") and pr.get("merge_commit_sha") == sha]
    if not matching:
        return False, f"kein gemergter PR mit Merge-Commit {str(sha)[:7]}"
    if len(matching) > 1:
        numbers = ", ".join(f"#{pr.get('number')}" for pr in matching)
        return False, f"mehrere gemergte PRs mit diesem Merge-Commit ({numbers})"
    pr = matching[0]
    number = pr.get("number")
    head_sha = (pr.get("head") or {}).get("sha") or ""
    if not head_sha:
        return False, f"PR #{number} nennt keinen Head-Commit"
    runs = [r for r in (check_runs or []) if isinstance(r, dict)
            and r.get("name") == TESTED_CHECK_NAME and r.get("head_sha") == head_sha]
    if not runs:
        return False, f"kein Check-Run '{TESTED_CHECK_NAME}' auf {head_sha[:7]} (PR #{number})"
    bad = [r for r in runs
           if r.get("status") != "completed" or r.get("conclusion") != "success"]
    if bad:
        states = ", ".join(f"{r.get('status')}/{r.get('conclusion')}" for r in bad)
        return False, f"Check-Run '{TESTED_CHECK_NAME}' auf {head_sha[:7]} nicht gruen ({states})"
    if not head_tree or not merge_tree:
        return False, "Baum von Head oder Merge-Commit unbekannt"
    if head_tree != merge_tree:
        return False, (f"Baum von Merge-Commit {str(sha)[:7]} weicht vom getesteten "
                       f"Head {head_sha[:7]} ab (PR #{number})")
    return True, f"PR #{number}, {TESTED_CHECK_NAME} gruen auf {head_sha[:7]}, Baum identisch"


def _gh_api_json(path: str):
    """`gh api <path>` als JSON; wirft RuntimeError mit Grund bei jedem Fehler."""
    try:
        result = subprocess.run(["gh", "api", path], cwd=str(REPO_ROOT),
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"gh api nicht ausfuehrbar ({type(exc).__name__})")
    if result.returncode != 0:
        detail = (result.stderr.strip().splitlines() or ["ohne Meldung"])[-1]
        raise RuntimeError(f"gh api {path} fehlgeschlagen: {detail[:200]}")
    try:
        return json.loads(result.stdout)
    except ValueError:
        raise RuntimeError(f"gh api {path}: Antwort ist kein JSON")


def _tree_of(rev: str) -> str:
    result = _git("rev-parse", "--verify", "--quiet", f"{rev}^{{tree}}")
    if result.returncode != 0:
        raise RuntimeError(f"Baum von {rev[:7]} nicht lesbar")
    return result.stdout.strip()


def fetch_tested_proof_inputs(sha: str) -> "tuple[dict | None, str]":
    """Rohdaten fuer `decide_tested_proof` holen: (Eingaben, '') oder (None, Grund).

    PR-Liste und Check-Runs per `gh api`, Head des PR per
    `git fetch origin refs/pull/<N>/head`, Baum-SHAs per `git rev-parse`.
    Jeder Fehler wird als Grund zurueckgegeben, nie als Ausnahme.
    """
    try:
        if not shutil.which("gh"):
            return None, "gh (GitHub CLI) nicht gefunden"
        if not (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")):
            return None, "kein Token (GH_TOKEN/GITHUB_TOKEN) gesetzt"
        repo = os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"
        prs = _gh_api_json(f"repos/{repo}/commits/{sha}/pulls")
        if not isinstance(prs, list):
            return None, "PR-Liste der API ist keine Liste"
        inputs = {"prs": prs, "check_runs": [], "head_tree": "", "merge_tree": ""}
        matching = [pr for pr in prs if isinstance(pr, dict)
                    and pr.get("merged_at") and pr.get("merge_commit_sha") == sha]
        if len(matching) != 1:
            return inputs, ""  # die Entscheidung nennt den Grund
        number = matching[0].get("number")
        head_sha = str((matching[0].get("head") or {}).get("sha") or "")
        if not isinstance(number, int) or not re.fullmatch(r"[0-9a-f]{40}", head_sha):
            return None, "PR-Nummer oder Head-Commit der API unbrauchbar"
        checks = _gh_api_json(f"repos/{repo}/commits/{head_sha}/check-runs"
                              f"?check_name={TESTED_CHECK_NAME}&per_page=100")
        runs = checks.get("check_runs") if isinstance(checks, dict) else None
        if not isinstance(runs, list):
            return None, "Check-Runs der API ohne Liste 'check_runs'"
        if isinstance(checks.get("total_count"), int) and checks["total_count"] > len(runs):
            return None, "Check-Runs der API unvollstaendig"
        inputs["check_runs"] = runs
        fetch = _git("fetch", "--quiet", "origin", f"refs/pull/{number}/head")
        if fetch.returncode != 0:
            return None, f"git fetch origin refs/pull/{number}/head fehlgeschlagen"
        inputs["head_tree"] = _tree_of(head_sha)
        inputs["merge_tree"] = _tree_of(sha)
        # Geprueft wird der ausgecheckte Stand (release.yml checkt main aus);
        # weicht sein Baum von dem des Commits ab, gilt der Nachweis nicht.
        if _tree_of("HEAD") != inputs["merge_tree"]:
            return None, f"ausgecheckter Stand weicht ab: Baum von HEAD ist nicht der von {sha[:7]}"
        return inputs, ""
    except Exception as exc:  # fail-closed: jede Unsicherheit ist ein Nein
        return None, str(exc) or type(exc).__name__


def run_tested_proof(sha: str) -> int:
    """Modus `--tested-proof`: genau `PROOF=yes|no` und `REASON=...`, Exit immer 0."""
    try:
        inputs, error = fetch_tested_proof_inputs(sha)
        if inputs is None:
            ok, reason = False, error
        else:
            ok, reason = decide_tested_proof(sha, inputs["prs"], inputs["check_runs"],
                                             inputs["head_tree"], inputs["merge_tree"])
    except Exception as exc:
        ok, reason = False, f"Nachweis fehlgeschlagen ({type(exc).__name__})"
    reason = " ".join(str(reason).split()) or "ohne Grund"
    print(f"PROOF={'yes' if ok else 'no'}")
    print(f"REASON={reason}")
    return 0


def base_plugin_version(base_ref: str) -> "str | None":
    """Version aus `plugin.json` am Basis-Ref, oder None (Ref/Datei fehlt)."""
    result = _git("show", f"{base_ref}:.claude-plugin/plugin.json")
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout).get("version")
    except Exception:
        return None


def pr_notes(base_ref: str) -> "list[str] | None":
    """Notizdateien, die dieser PR gegenueber `base_ref` hinzufuegt/aendert, oder None."""
    result = _git("diff", "--name-only", "--diff-filter=AM", f"{base_ref}...HEAD", "--", "changes/")
    if result.returncode != 0:
        return None
    return [line.strip() for line in result.stdout.splitlines()
            if line.strip() and Path(line.strip()).name != "README.md"]


def check_notes(base_ref: str, bumped: bool) -> int:
    """Notizformat und Konflikt Notiz + Versions-Bump pruefen; Anzahl Fehler (#1326).

    Die Notizen werden erst hier gelesen (REPO_ROOT zur Aufrufzeit).
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import release_notes

    errors = release_notes.validate_notes(REPO_ROOT)
    if bumped:
        own = pr_notes(base_ref)
        if own is None:
            own = [f"changes/{p.name}" for p in release_notes.note_paths(REPO_ROOT)]
        errors += [(name, "Notiz und eigener Versions-Bump in plugin.json im selben PR; "
                          "Version entsteht erst bei der Veroeffentlichung")
                   for name in own]
    for name, reason in errors:
        print(f"  FAIL  Notiz        {name}: {reason}")
    if errors:
        print(f"ABBRUCH: {len(errors)} Notiz-Fehler (Format siehe changes/README.md).",
              file=sys.stderr)
    return len(errors)


def run_pr_gate(base_ref: str) -> int:
    """Release-Bereitschaft schon im PR pruefen (Issue #204).

    Ein stiller Fehlschlag von `release_check.py` NACH dem Merge (in
    `release.yml`) hat 3.27.1 und 3.27.2 nie ausgeliefert — niemand schaut
    nach dem Merge in die Actions. Dieser Modus laeuft deshalb schon im PR.

    Er greift bewusst NUR, wenn dieser PR die Version in `plugin.json`
    gegenueber `base_ref` aendert. Ein gefuellter 'Unreleased'-Abschnitt ohne
    Versions-Bump ist der Normalzustand fast jedes PRs (die Version wird erst
    beim naechsten Release-Schnitt erhoeht) und darf nicht rot werden. Die
    drei Pruefungen, die nur auf `main` selbst Sinn ergeben (Branch, sauberer
    Arbeitsbaum, Abgleich mit origin — auf einem Feature-Branch immer "davor"),
    entfallen hier bewusst.
    """
    manifest = plugin_manifest()
    version = manifest.get("version", "")
    name = manifest.get("name", "")
    base_version = base_plugin_version(base_ref)

    # Notizdateien (#1326): Format pruefen; Notiz plus eigener Versions-Bump ist rot.
    notes_failed = check_notes(base_ref, bumped=base_version != version)
    if notes_failed:
        return 1

    if base_version == version:
        print(f"Kein Versions-Bump in plugin.json gegenueber {base_ref} "
              "— Release-Gate uebersprungen.")
        return 0

    print(f"Versions-Bump erkannt: {base_version or '(keine Basis-Version)'} -> {version}. "
          "Pruefe Release-Bereitschaft...")
    tag = TAG_TEMPLATE.format(name=name, version=version)
    checks = [
        ("Version", check_version_match(version, latest_changelog_version(CHANGELOG.read_text()))),
        ("README", check_readme_version(version, README.read_text())),
        ("CLAUDE.md", check_claude_md_version(version, CLAUDE_MD.read_text())),
        ("Tag", check_tag_free(tag)),
        ("Skills", check_skills_sync()),
        ("Cloud-Hooks", check_cloud_hooks()),
        ("Cloud-Agenten", check_cloud_agents()),
    ]

    failed = 0
    for label, (ok, detail) in checks:
        print(f"  {'OK  ' if ok else 'FAIL'}  {label:12} {detail}")
        if not ok:
            failed += 1

    print()
    if failed:
        print(f"ABBRUCH: {failed} Pruefung(en) gescheitert — dieser Versions-Bump "
              "wuerde das Release nach dem Merge blockieren.", file=sys.stderr)
        return 1
    print(f"Versions-Bump {version} bereit fuer Release nach dem Merge. Tag: {tag}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-tests", action="store_true",
                        help="Testlauf ueberspringen")
    parser.add_argument("--notes", action="store_true",
                        help="CHANGELOG-Abschnitt der aktuellen Version ausgeben und beenden")
    parser.add_argument("--tag", action="store_true",
                        help="Tag-Namen der aktuellen Version ausgeben und beenden")
    parser.add_argument("--pr-gate", action="store_true",
                        help="Nur pruefen, ob ein Versions-Bump gegenueber --base "
                             "release-bereit waere (fuer CI auf pull_request, Issue #204)")
    parser.add_argument("--base", help="Basis-Ref fuer --pr-gate, z.B. origin/main")
    parser.add_argument("--tested-proof", metavar="SHA",
                        help="Nachweis, dass der Baum von SHA im PR gruen getestet ist; "
                             "druckt PROOF=yes|no und REASON=, Exit immer 0 (Issue #633)")
    args = parser.parse_args()

    if args.tested_proof is not None:
        return run_tested_proof(args.tested_proof)

    if args.pr_gate:
        if not args.base:
            print("--pr-gate braucht --base <ref>", file=sys.stderr)
            return 1
        return run_pr_gate(args.base)

    manifest = plugin_manifest()
    version = manifest.get("version", "")
    name = manifest.get("name", "")
    tag = TAG_TEMPLATE.format(name=name, version=version)

    if args.tag:
        print(tag)
        return 0
    if args.notes:
        print(changelog_section(CHANGELOG.read_text(), version))
        return 0

    checks = [
        ("Branch", check_branch()),
        ("Arbeitsbaum", check_clean_tree()),
        ("Abgleich", check_in_sync()),
        ("Version", check_version_match(version, latest_changelog_version(CHANGELOG.read_text()))),
        ("README", check_readme_version(version, README.read_text())),
        ("CLAUDE.md", check_claude_md_version(version, CLAUDE_MD.read_text())),
        ("Tag", check_tag_free(tag)),
        ("Skills", check_skills_sync()),
        ("Cloud-Hooks", check_cloud_hooks()),
        ("Cloud-Agenten", check_cloud_agents()),
    ]
    if not args.no_tests:
        checks.append(("Tests", check_tests()))

    failed = 0
    for label, (ok, detail) in checks:
        print(f"  {'OK  ' if ok else 'FAIL'}  {label:12} {detail}")
        if not ok:
            failed += 1

    print()
    if failed:
        print(f"ABBRUCH: {failed} Pruefung(en) gescheitert — kein Release aus diesem Stand.",
              file=sys.stderr)
        return 1
    print(f"Bereit fuer Release {version}. Tag: {tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
