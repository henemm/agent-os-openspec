# Context: feat-325-ci-adversary-gate

## Request Summary

Issue #325 (aus #299 Teil C): Ein serverseitiges CI-Gate analog `scripts/ci_spec_gate.py`,
das für jeden PR mit Code-Änderung einen gestempelten Adversary-Nachweis verlangt
(Verdict VERIFIED bzw. AMBIGUOUS mit dokumentierter Freigabe; Hash-Block bindet jede
Code-Datei der Änderungsmenge und passt zum PR-Stand). Ausnahmeweg per Commit-Trailer
`Adversary-Gate: skip <Grund>`. Installation in Konsumenten-Projekte via `setup.py` +
`.github/workflows/`. Abhängigkeit #289 (Rebase entwertet Nachweis) ist geschlossen.

## Related Files

| Datei | Rolle |
|-------|-------|
| `scripts/ci_spec_gate.py` (400 Z.) | Vorbild: lädt Hook-Module aus `core/hooks` bzw. `.claude/hooks` (`_load_hook_module`), `_config()`, `_changed_files_from_git`, `_commit_messages`, Trailer-Regex, Exit 0/1, Kill-Switch `ci_spec_gate.enabled: false` |
| `core/hooks/adversary_dialog.py` (1534 Z.) | Regeln: `validate_dialog_artifact_ex` (Checkliste, Runden, Verdict, Hash-Identität, Circuit Breaker), `dialog_verdict`, `_parse_examined_files_section`, `_verify_examined_file_hashes`, `_uncovered_files`, `stamp_dialog_artifact`, #289-Rebase-Logik (`_review_base_block`, `_own_change_survived_rebase`, `_merge3`), `required_rounds`, `is_gated_code_path`-Nutzung über `code_files` |
| `core/hooks/hook_utils.py:1570` | `is_gated_code_path` — Code-Definition des TDD-Gates (config `strict_code_gate`) |
| `core/hooks/bash_gate.py:2257ff` | Commit-Gate: 5b Rebase-Pflicht (`git rebase origin/main`), 5c Dialog-Nachweis via `check_dialog_evidence` |
| `.github/workflows/ci.yml` | Job `spec-gate` (nur `pull_request`, fetch-depth 0) — Vorlage für neuen Job |
| `templates/ci_spec_gate.yml` | Konsumenten-Action, installiert von `setup.py install_ci_gate` als `.github/workflows/spec-gate.yml` (nie überschrieben) |
| `setup.py:418-445` | `install_ci_gate` kopiert `ci_spec_gate.py`, `ship.py` nach `.claude/scripts/` |
| `setup.py:766`, `.gitignore:48` | `docs/artifacts/*` ist **gitignored** (Framework und Konsumenten) |
| `core/hooks/config_loader.py:44`, `scripts/ci_spec_gate.py:91` | Liste bekannter Config-Abschnitte (neuer Abschnitt muss dort rein) |
| `tests/test_ci_spec_gate.py` | Testmuster für das CI-Gate (Subprozess mit `--changed-files`/`--commit-message`) |

## Existing Patterns

- **Eine Regel, zwei Aufrufer:** CI-Gate importiert die Hook-Funktionen statt sie zu kopieren.
- **Escape als sichtbarer Commit-Trailer**, Kill-Switch in der Projekt-Config.
- **Fast-Track-Ausnahme:** `ci_spec_gate` verlangt bei `docs/specs/fast/` kein Briefing; Fast Track hat lokal ebenfalls keinen Adversary.
- **Hash-Bindung #131/#259/#289:** Stempel = sha256 je Datei + `## Prüfbasis` (merge-base + lokaler Git-Blob via `hash-object -w`).

## Dependencies / Dependents

- Abhängig von: `adversary_dialog.py` (Parser/Validator), `hook_utils.is_gated_code_path`, `config_loader`.
- Betroffen: `.github/workflows/ci.yml`, `templates/`, `setup.py`, `.gitignore` (Framework + Konsumenten-Vorlage), `scripts/ship.py` (falls Nachweis beim Ausliefern mitcommittet werden muss), Befehlstexte `/50-implement` bzw. `/70-deploy`/Auslieferung.

## Existing Specs

- `docs/specs/fix-131-adversary-dialog-hash-binding.md`, `fix-253-adversary-evidence-gate.md`,
  `fix-259-adversary-diff-binding.md`, `fix-299-bash-gate-erkennung(-teil-c).md`.

## Risks (Kernbefunde für die Analyse)

1. **Nachweis erreicht die CI heute nie:** `docs/artifacts/*` ist gitignored (hier und in Konsumenten). Ohne Änderung wäre das Gate sofort Dauerblocker. → Entscheidung: Artefakt bzw. ein abgeleiteter Nachweis muss versioniert werden (Ort, Größe, Inhalt).
2. **Rebase (#289) in der CI nicht nachvollziehbar:** Die #289-Lösung braucht den lokal per `hash-object -w` abgelegten Blob — der wird nie gepusht; `git rebase` (bash_gate 5b) vernichtet die Prüf-Commits. `workflow.py` wird von fast jedem PR berührt → Hash-Abweichung nach Rebase ist der Normalfall, nicht die Ausnahme. Kandidat: hash-freier „Änderungs-Fingerabdruck" (z. B. sha256 über `git diff -U0` ohne Hunk-Köpfe gegen merge-base) im Stempel, in der CI gegen merge-base(base, PR-Head) prüfbar.
3. **CI-Checkout:** `actions/checkout` auf `pull_request` holt den Merge-Commit (PR + Basis), nicht den PR-Head — Datei-Hashes passen dort nie, wenn main die Datei geändert hat. Prüfung muss gegen PR-Head laufen.
4. **Viele PRs ohne Workflow/Adversary:** Fast Track, Doku-/Test-only, „worktree …"-PRs, Release-PRs. Ausnahmen müssen präzise sein (Fast-Spec im PR, keine Code-Datei laut `is_gated_code_path`).
5. **Lokale Fortschreibung:** Commit-Gate 5c prüft lokal; der committete Nachweis muss zum committeten Code passen, also nach dem Stempel mitcommittet werden — Abläufe (`ship.py`, Befehlstexte) müssen das automatisch tun, sonst rote CI bei jeder Auslieferung.
6. **Hohe Risikostufe:** Gate-/Hook-Code und CI → Adversary mit 2 Runden.

## Analysis

**Type:** Feature (neues serverseitiges Gate), Risikostufe hoch (Gate-/Hook-Code, CI).

### Variantenvergleich (Bindung an den PR-Stand)

| | A: Hash-Block lokal fortschreiben | B: Änderungs-Fingerabdruck | C: nur Verdict/Runden/Abdeckung |
|---|---|---|---|
| LoC zusätzlich | ~40 + ~150 CI | ~60 + ~150 CI | ~130 CI |
| Dauerblocker-Risiko | mittel–hoch („Update branch", Merge von main entwertet erneut) | niedrig–mittel | niedrig |
| Bindung | ganze Datei | eigene Änderungszeilen | keine (Formalie) |

**Empirie B:** 7 echte Commits (#696, #700, #688, #691, #667, #679, #707) auf 3 ältere Basen umgepflanzt: Fingerabdruck (`git diff -U0` ohne `@@`/`diff`/`index`/`---`/`+++`) in **36/36** Fällen identisch.

**Entscheidung: B.**

### Technical Approach

1. **Fingerabdruck** in `adversary_dialog.py`: `change_fingerprint(path, base)` = sha256 über `git diff --no-color --no-ext-diff --no-renames --diff-algorithm=myers -U0 <base> -- <datei>` ohne Kopf-/Hunk-Zeilen. `stamp_dialog_artifact` schreibt im `## Prüfbasis`-Block je Datei `- fp:<sha256>  <pfad>` (Basis = merge-base origin/main). Lokale #289-Prüfung bleibt unverändert.
2. **Nachweis versionieren:** `.gitignore`-Negation `!docs/artifacts/*/` + `docs/artifacts/*/*` + `!docs/artifacts/*/adversary-dialog.md` (Framework); `setup.py` hängt sie idempotent an Konsumenten-`.gitignore` an. `ship.py` stagt registrierte Dialoge mit; Commit-Gate 5c meldet einen gültigen, aber nicht versionierten Dialog (kein Dateischreiben im Gate).
3. **`scripts/ci_adversary_gate.py`** (analog Spec-Gate, gleiche Hook-Module): Änderungsmenge gegen merge-base(origin/<base>, PR-Head); Code = `is_gated_code_path`; Ausnahmen: keine Code-Datei, Fast-Spec im PR, Trailer `Adversary-Gate: skip <Grund>` (Grund Pflicht), Kill-Switch `ci_adversary_gate.enabled: false`, `mode: warn|block`. Prüft je im PR enthaltenem Dialog `validate`-Regeln ohne Datei-Hash-Schritt (Verdict, Runden, Checkliste, Circuit Breaker), Vereinigung der Abdeckung; je Code-Datei: ganzer-Datei-sha256 ODER Fingerabdruck passt. AMBIGUOUS nur mit Freigabe-Abschnitt im Dialog (`override-ambiguous` schreibt ihn hinein). Config wird von der Basis gelesen (`git show origin/<base>:…`), damit ein PR sich nicht selbst freistellt.
4. **CI:** Job `adversary-gate` in `ci.yml` (Checkout PR-Head-SHA, fetch-depth 0), Modus `block` im Framework. Konsumenten-Vorlage `templates/ci_adversary_gate.yml` → `.github/workflows/adversary-gate.yml` (nie überschrieben), Default `warn` bis zur bewussten Umstellung.
5. Config-Abschnitt in `config_loader.py:44` und `ci_spec_gate.py:91` bekannt machen.

### Affected Files

MODIFY: `core/hooks/adversary_dialog.py`, `core/hooks/bash_gate.py` (5c-Hinweis), `core/hooks/workflow.py` (override-ambiguous → Dialog), `core/hooks/config_loader.py`, `scripts/ci_spec_gate.py` (Sektionsliste), `scripts/ship.py`, `setup.py`, `.gitignore`, `.github/workflows/ci.yml`, `CHANGELOG.md`, `.claude-plugin/plugin.json`.
CREATE: `scripts/ci_adversary_gate.py`, `templates/ci_adversary_gate.yml`, `tests/test_ci_adversary_gate.py`, `docs/specs/feat-325-ci-adversary-gate.md`.

### Grenzen (in die Spec)

- Das Gate prüft Form und Bindung, nicht die Echtheit: Eine Sitzung ohne Hooks kann einen Dialog fälschen; das Gate macht Umgehen sichtbar (Dialog/Trailer im PR) und teurer, nicht unmöglich.
- Gelöschte Dateien brauchen keine Bindung; neue Dateien: Fingerabdruck = ganzer Inhalt.
- Fork-PRs: Basis-Ref muss geholt werden; dokumentieren.

### Open Questions

Keine Produktfragen offen; alle Punkte technisch entschieden (Tech Lead).
