# Context: fix-885-worktree-config (#885, Epic #1060, Schritt 1)

## Problem
In einer Worktree-Sitzung liest `config_loader.load_config()` die `openspec.yaml` aus dem
Haupt-Checkout (`core/hooks/config_loader.py:406-432`, Wurzel über `find_project_root()`).
Liegt der Haupt-Checkout auf altem Stand, fehlen neue Einstellungen. Folge z. B.
`qa_gate.py --run`: `Kein Testbefehl konfiguriert`, Commit gesperrt. Zwei Fälle belegt
(gregor_zwanzig #3852, playground-wild-poc#60).

## Reproduktion
Wegwerf-Repo, Worktree mit `qa_gate.test_command`, Haupt-Ordner ohne: `load_config()["qa_gate"]`
ist `None`.

## Frühere Entscheidungen (betroffen)
- #153 (3.26.1): Config bewusst aus dem Haupt-Ordner, damit eine Sitzung ihre Grenzen nicht
  ohne Merge anhebt. Nur Hinweistext `config_source_note()` (`config_loader.py:364-404`).
- #292: einzige Ausnahme, `secrets_guard`-Muster aus dem Zweig, mit fester Untergrenze.
- #473: Schreibschutz der wirksamen Config (`protected_config_paths`, `edit_gate.py:647`).
- #734 (PO 2026-12-05): Gates sind Leitplanken gegen Versehen, keine Abwehr gegen Täuschung.

## Betroffene Stellen
- `core/hooks/config_loader.py`: `load_config`, `find_project_root`, `config_source_note`,
  `_worktree_secrets_section`, `_is_genuine_worktree_of`
- Eigene Leser neben `load_config`: `evidence_gate.py:43`, `hook_utils.py:~2531`,
  `workflow.py:2755` und `:6370`, `plugin_refresh.py:150`, `edit_gate.py:657`,
  `scripts/ci_spec_gate.py`, `scripts/ci_adversary_gate.py`
- `load_local_overrides` (`.claude/settings.local.json`, nicht versioniert): fehlt im Worktree
  meist, muss aus dem Haupt-Ordner bleiben
- Tests: `tests/test_loc_gate_config_source_153.py`, secrets-guard-Worktree-Tests (#292)

## Lösungsraum (Entscheidung in Phase 2)
1. Projektdatei aus dem Worktree, sonst Haupt-Ordner (Wunsch im Issue; kippt #153).
2. Projektdatei aus `origin/main` (frisch und nur gemergter Stand; braucht git-Aufruf je Hook,
   ohne Remote Rückfall nötig).

## Unverändert
Workflow-Zustand, Artefakt-Register und Freigaben bleiben im Haupt-Repo.

## Risiken
Sicherheit (Gate-Konfiguration) → voller Prozess. Laufzeit: `load_config` läuft in jedem Hook.

## Analysis

**Typ:** Bugfix, Risiko mittel (Gate-Konfiguration, läuft in jedem Hook). Fehler in einem
Wegwerf-Repo nachgestellt: `load_config()["qa_gate"]` ist im Worktree `None`.

### Varianten
| | A: Worktree-Datei zuerst | B: gemergter Stand (`origin/HEAD`), sonst Haupt-Ordner |
|---|---|---|
| #153 / Epic #1060 („Lockern nur mit override“) | kippt #153, Zweig lockert sich selbst | bleibt gültig |
| Schreibschutz #473 | müsste auf Worktree-Config ausgeweitet werden | unverändert stimmig |
| Laufzeit | ca. 0 ms | ca. 10 ms je Hook (gemessen, zwei git-Aufrufe) |
| Vorbild | keins | `_merged_deploy_autonomous` (#707) |

**Entscheidung (Tech Lead): B.** Deckt beide belegten Fälle ab (Config war jeweils gemergt).
Grenze: eine nur im Zweig geänderte Config wirkt weiterhin erst nach dem Merge (wie #153).

### Verhalten
- Nur in echten Worktree-Sitzungen (`_is_genuine_worktree_of`); Sitzung im Haupt-Ordner unverändert.
- Rückfall auf den Haupt-Ordner: kein `origin/HEAD`, git-Fehler/Timeout, keine Config in origin,
  oder eigene Änderung an einem Config-Kandidaten im Haupt-Ordner (uncommittet, untracked,
  committet aber nicht gemergt).
- `settings.local.json` weiter aus dem Haupt-Ordner.

### Umzustellen (eine gemeinsame Funktion in `config_loader.py`)
| Datei | Änderung | LoC ca. |
|---|---|---|
| `core/hooks/config_loader.py` | Funktion, `load_config`, `config_source_note` nennt Quelle | 90 |
| `core/hooks/workflow.py` | `trusted_config`; `_merged_deploy_autonomous` nutzt die Funktion | 40 |
| `core/hooks/evidence_gate.py` | prüft denselben Text wie `load_config` | 10 |
| `tests/test_worktree_config_885.py` | neu | Test |

Bewusst unverändert: `hook_utils` `worktree.required` (betrifft Sitzung im Haupt-Ordner),
`edit_gate`/`protected_config_paths` (schreibbare Datei im Haupt-Ordner), `plugin_refresh`.

### Randfälle für Spec und Tests
- Config fehlt im Haupt-Ordner, liegt aber in origin: origin gilt (Kandidaten per CONFIG_NAMES).
- `config.yaml` ohne Plugin-Block (#372): am origin-Text prüfen.
- Projekt im Unterordner: `ref:./pfad` statt Pfad ab Git-Wurzel.
- Voller Ref-Name `refs/remotes/origin/HEAD`; `GIT_DIR` u. ä. aus der Umgebung entfernen.
- Kein `git diff --merge-base` (braucht git 2.30): `git status --porcelain` plus
  `git diff origin/HEAD...HEAD`; Timeout höchstens 2 s.
- `secrets_guard`-Vergleich (#292): Grundmuster bleiben Untergrenze.
- `origin/HEAD` ohne fetch veraltet: höchstens so alt wie der letzte fetch, Quelle im Hinweis sichtbar.

### Offene Fragen
Keine.
