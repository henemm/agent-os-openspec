---
entity_id: feat-1048-worktree-pflicht-abschaltbar
type: feature
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
workflow: feat-1048-worktree-pflicht-abschaltbar
tags: [worktree, config, session-guard]
---

# Worktree-Pflicht je Projekt abschaltbar (#1048)

## Approval

- [ ] Approved

## Purpose

Heute darf jede Sitzung im Hauptordner eines Git-Projekts nur lesen und muss für Änderungen in einen Worktree (eine eigene Arbeitskopie) wechseln. Ein Projekt, dessen Ablauf im Hauptordner stattfindet, kann diese Pflicht künftig mit `worktree: required: false` in seiner Konfigurationsdatei abschalten; ohne diesen Eintrag ändert sich nichts.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** `def worktree_required(cwd)` (neu, neben `framework_disabled()`)
- **Aufrufer:** `core/hooks/session_singleton_guard.py::_do_guard`, `core/hooks/session_banner.py::main` und `build_output`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/config_loader.py::find_config_file` | function | Bestimmt die wirksame Projekt-Konfigurationsdatei |
| `core/hooks/config_loader.py::PLUGIN_CONFIG_KEYS` | constant | Der Block `worktree` macht eine Root-`config.yaml` zur Plugin-Konfiguration und damit wirksam und schreibgeschützt |
| `core/hooks/hook_utils.py::find_project_root` | function | Projekt-Wurzel (ein Worktree wird auf den Hauptordner aufgelöst) |
| PyYAML | library | Liest die Konfigurationsdatei; fehlt es, bleibt die Pflicht an |
| `hooks/hooks.json` | config | Ruft Guard und Banner bereits auf, bleibt unverändert |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/hook_utils.py` | MODIFY | Neue Funktion `worktree_required(cwd)` |
| `core/hooks/session_singleton_guard.py` | MODIFY | Ausstieg vor der Override-Prüfung; Sperrmeldung nennt die Einstellung |
| `core/hooks/config_loader.py` | MODIFY | `worktree` in `PLUGIN_CONFIG_KEYS` |
| `core/hooks/session_banner.py` | MODIFY | Starthinweis, auch bei abgeschaltetem Framework |
| `tests/test_worktree_required.py` | CREATE | Tests für Schalter, Guard und Konfig-Schutz |
| `tests/test_session_banner.py` | MODIFY | Tests für den Starthinweis |
| `docs/WORKFLOW_GUIDE.md` | MODIFY | Einstellung und Risiken im Abschnitt „Konfiguration" |
| `CHANGELOG.md` | MODIFY | Eintrag zur neuen Einstellung |
| `.claude-plugin/plugin.json`, `README.md`, `CLAUDE.md` | MODIFY | Versionsangabe (Minor-Sprung) |
| `skills/*/SKILL.md`, `.claude/commands/*.md` | MODIFY | Generierte Versionsstempel (per Sync-Skript, nicht von Hand) |

### Estimated Changes

- Files: 9 handgepflegte plus generierte Versionsstempel
- LoC: ca. +60 Produktiv, ca. +180 Tests

## Implementation Details

### `worktree_required(cwd) -> bool`

Gibt nur dann `False` zurück, wenn alle Bedingungen erfüllt sind; in jedem anderen Fall und bei jedem Fehler `True`. Wirft nie.

1. Projekt-Wurzel über `find_project_root()`, Datei über `config_loader.find_config_file(wurzel)`.
2. Die Datei wird direkt mit `yaml.safe_load` gelesen. **Nicht** `load_config()`: dort wird `settings.local.json` darübergemischt; diese Datei liegt nicht im Repository, eine Sitzung könnte den Schutz sonst lokal selbst abschalten.
3. Der Wert zählt nur, wenn `worktree` ein Mapping ist und `worktree.required is False`.
4. Die Git-Wurzel des `cwd` (erster Elternordner mit `.git`) ist, aufgelöst, dieselbe wie die Projekt-Wurzel. Sonst gäbe `false` in einem Projekt auch den Hauptordner eines fremden Repositorys frei.

Es gibt keine Umgebungsvariable für diese Einstellung.

### Guard (`_do_guard`)

Nach den bestehenden Ausnahmen (Cloud, lesende Werkzeuge, Worktree, kein Git, EnterWorktree, sync-main, Workflow-Verwaltung) und **vor** der Override-Prüfung: `if not worktree_required(cwd): sys.exit(0)`. So wird in freigestellten Projekten kein Override-Token angefasst und kein Sperr-Ereignis protokolliert. Ein Importfehler lässt die Sperre bestehen (der Hook darf dabei nicht mit „erlaubt" abstürzen).

Die Sperrmeldung bekommt einen Zusatz: Die Pflicht lässt sich je Projekt mit `worktree: required: false` in `openspec.yaml` abschalten; diese Einstellung setzt nur der Projektinhaber, Claude nutzt weiterhin EnterWorktree.

### Starthinweis (`session_banner.py`)

Ist `worktree_required(cwd)` falsch, enthält die Ausgabe beim Sitzungsstart:

- eine sichtbare Zeile in einfacher Sprache: Worktree-Pflicht ist für dieses Projekt abgeschaltet, parallele Sitzungen teilen sich Dateien und Git-Stand;
- einen Kontext-Satz für Claude mit den Folgen (gemeinsamer Zweig, gemeinsamer Stop-Lock, LoC-Zählung über alle offenen Änderungen).

Der Hinweis erscheint bei jeder Start-Quelle, auch nach `clear` und `compact`. Ist das Framework abgeschaltet, gibt das Banner ausschließlich diesen Hinweis aus und startet keine seiner übrigen Aufgaben. Im Standardfall bleibt die Ausgabe wie bisher.

## Expected Behavior

- **Input:** Hook-Aufruf mit `cwd` und Werkzeugname; Projekt-Konfigurationsdatei im Hauptordner.
- **Output:** Guard erlaubt (Exit 0) oder sperrt (Exit 2); Banner mit oder ohne Hinweis.
- **Side effects:** keine neuen Dateien, keine Zustandsänderung.

## Known Limitations

### Kann eine Sitzung die Einstellung selbst setzen?

Ergebnis der Code-Prüfung (`edit_gate.py` Schritt 0a, `bash_gate.py` Schritte 1b und 1c): Die direkten Wege sind gesperrt, es gibt aber Umwege. Gemäß Leitlinie in `CLAUDE.md` (Gates sind Leitplanken gegen Versehen) wird dafür keine neue Härtung gebaut.

Gesperrt ohne Override-Token:

- Edit/Write/MultiEdit auf die wirksame Konfigurationsdatei im Hauptordner.
- Neuanlage einer vorrangigen Datei (`openspec.yaml`, `.claude/openspec.yaml` usw.), auch wenn noch gar keine Konfiguration existiert.
- Neuanlage oder Erweiterung einer Root-`config.yaml` um den Block `worktree` per Edit/Write (deshalb muss `worktree` in `PLUGIN_CONFIG_KEYS` stehen).
- Die üblichen Shell-Schreibformen (Umlenkung, `tee`, `sed -i`, `cp`, `mv`, `rm`, `git` usw.) auf eine geschützte Datei.
- `settings.local.json` wirkt für diese Einstellung nicht.

Nicht gesperrt (bekannt und hingenommen):

- **Regulärer Weg über Git:** Die Konfigurationsdatei in der Worktree-Kopie ist frei änderbar. Wird sie committet, gemergt und der Hauptordner nachgezogen (`sync-main` oder Nachziehen beim Start), ist der Schalter wirksam, ohne dass ein Override nötig war. Die Änderung steht dann sichtbar in der Git-Historie und wird beim Start angezeigt.
- **Shell-Schreibformen, die die Gates nicht erkennen** (z. B. ein Interpreter-Einzeiler aus einer Worktree-Sitzung mit Ziel im Hauptordner).
- **Root-`config.yaml` ohne bisherigen Plugin-Block per Shell:** `bash_gate` kennt den geschriebenen Inhalt nicht und führt diese Datei in Schritt 1b nicht als geschützt. Im Hauptordner sperrt der Guard solche Befehle ohnehin, solange die Pflicht an ist; aus dem Worktree greift Schritt 1c für erkannte Schreibformen.
- Ein vom Nutzer erteilter Override-Token öffnet den Konfig-Schutz wie bisher.

### Ohne Worktree nicht getrennt

- Arbeitsdateien und Git-Stand teilen sich alle Sitzungen im Hauptordner.
- `scripts/ship.py` schaltet den gemeinsamen Ordner auf den Feature-Zweig; parallele Sitzungen committen dann dorthin.
- Der Stop-Lock gilt für alle Sitzungen im Hauptordner.
- Das LoC-Gate zählt auch fremde offene Änderungen.
- Der aktive Workflow bleibt je Sitzung getrennt (#1031).

### Geltungsbereich

- Alle übrigen Gates (Workflow-Phasen, Secrets, Konfig-Schutz) bleiben unverändert.
- Aus einer Worktree-Sitzung in den Hauptordner schreiben bleibt gesperrt (`worktree_write_guard.py`, `bash_gate` 1c). Der Starthinweis erscheint dort nicht.
- Untermodule, eingebettete Repositories und ein Projektordner, der nur ein Unterordner des Git-Repositorys ist, bleiben gesperrt.
- YAML wertet auch `no` und `off` (ohne Anführungszeichen) als `false`; `"false"` in Anführungszeichen und `0` wirken nicht.
- Eine App-eigene Root-`config.yaml` mit einem Schlüssel `worktree` auf oberster Ebene zählt künftig als Plugin-Konfiguration. An der Pflicht ändert das ohne `required: false` nichts, die Datei wird dadurch aber schreibgeschützt und kann eine nachrangige Konfiguration verdecken.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] In einem Projekt mit `worktree: required: false` kann eine Sitzung im Hauptordner Dateien ändern und bekommt beim Start den Hinweis; in allen anderen Projekten verhält sich alles wie bisher
- [ ] Die Einstellung ist im Workflow-Guide und im CHANGELOG beschrieben, die neue Version ist veröffentlicht
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Git-Projekt, dessen Konfiguration keinen Eintrag, `required: true`, `"false"`, `0`, einen leeren Block oder kaputtes YAML enthält / When im Hauptordner ein Edit versucht wird / Then sperrt der Guard wie bisher (Exit 2)
  - Test: `tests/test_worktree_required.py::test_guard_stays_locked_without_explicit_false`
- **AC-2:** Given `worktree: required: false` in der `openspec.yaml` des Hauptordners / When im Hauptordner oder einem Unterordner Edit, Write oder Bash ausgeführt wird / Then erlaubt der Guard den Aufruf (Exit 0), ohne den Override-Token zu prüfen oder ein Sperr-Ereignis zu protokollieren
  - Test: `tests/test_worktree_required.py::test_guard_allows_main_folder_when_disabled`
- **AC-3:** Given `required: false` steht nur in `.claude/settings.local.json` oder nur in der Konfiguration einer Worktree-Kopie / When im Hauptordner ein Edit versucht wird / Then bleibt er gesperrt
  - Test: `tests/test_worktree_required.py::test_local_settings_and_worktree_copy_have_no_effect`
- **AC-4:** Given das Projekt hat `required: false` und `cwd` liegt in einem anderen Git-Repository / When dort ein Edit versucht wird / Then bleibt er gesperrt
  - Test: `tests/test_worktree_required.py::test_foreign_repo_stays_locked`
- **AC-5:** Given die einzige Konfiguration ist eine Root-`config.yaml`, die nur den Block `worktree` mit `required: false` enthält / When im Hauptordner ein Edit versucht wird / Then wirkt die Einstellung (Exit 0)
  - Test: `tests/test_worktree_required.py::test_config_yaml_with_only_worktree_block_counts`
- **AC-6:** Given die Konfiguration lässt sich nicht lesen oder die Auswertung wirft einen Fehler / When der Guard im Hauptordner läuft / Then bleibt die Sperre bestehen
  - Test: `tests/test_worktree_required.py::test_evaluation_error_keeps_lock`
- **AC-7:** Given die Pflicht ist an / When der Guard sperrt / Then nennt die Meldung die Einstellung `worktree: required: false`, sagt, dass nur der Projektinhaber sie setzt, und fordert weiterhin EnterWorktree
  - Test: `tests/test_worktree_required.py::test_block_message_names_setting`
- **AC-8:** Given ein Projekt ohne wirksame Konfiguration / When eine Sitzung ohne Override-Token per Write eine `openspec.yaml` oder eine `config.yaml` mit dem Block `worktree` im Hauptordner anlegt / Then sperrt `edit_gate.py` den Schreibzugriff
  - Test: `tests/test_worktree_required.py::test_edit_gate_blocks_creating_config_with_worktree_block`
- **AC-9:** Given eine wirksame Konfiguration im Hauptordner / When ein Bash-Befehl ohne Override-Token per Umlenkung `required: false` hineinschreibt / Then sperrt `bash_gate.py` den Befehl
  - Test: `tests/test_worktree_required.py::test_bash_gate_blocks_redirect_into_effective_config`
- **AC-10:** Given `required: false` und eine Sitzung im Hauptordner / When die Sitzung startet, auch nach `clear` oder `compact` / Then enthält die sichtbare Meldung den Hinweis zur abgeschalteten Pflicht und der Kontext für Claude die Folgen
  - Test: `tests/test_session_banner.py::test_worktree_disabled_notice_shown`
- **AC-11:** Given `required: false` und zugleich ein abgeschaltetes Framework (Konfiguration oder `OPENSPEC_FRAMEWORK=off`) / When die Sitzung startet / Then erscheint ausschließlich der Worktree-Hinweis
  - Test: `tests/test_session_banner.py::test_worktree_notice_survives_framework_off`
- **AC-12:** Given ein Projekt ohne die Einstellung / When die Sitzung startet / Then enthält die Ausgabe keinen Worktree-Hinweis, und bei abgeschaltetem Framework bleibt sie leer
  - Test: `tests/test_session_banner.py::test_no_worktree_notice_by_default`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), alle mit temporären Projektordnern und neutralen Namen:

- `pytest tests/test_worktree_required.py tests/test_session_banner.py tests/test_session_singleton_guard.py -n 4`
- Regression: gesamte Testsuite mit `pytest -n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Ein einzelner Projekt-Schalter mit sicherem Standard nach dem Muster von `framework: enabled: false`; keine neue Mechanik und kein Architekturwechsel. Die Entscheidung, direkt die Projekt-Datei statt `load_config()` zu lesen, ist hier und im Code-Kommentar festgehalten.

## Changelog

- 2026-12-16: Initial spec created
