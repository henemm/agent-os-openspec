---
entity_id: fix-728-handoff-plugin
type: bugfix
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: fix-728-handoff-plugin
tags: [handoff, herdr, plugin, enabledPlugins, plan-pane, cleanup, epic-649]
---

# Übergabe-Sitzung startet mit freigeschaltetem Plugin (Issue #728)

## Approval

- [ ] Approved

## Purpose

Übergabe-Sitzungen (`workflow.py handoff --same --start` und `handoff --start`) starten in einem Ordner, in dem das Plugin agent-os-openspec nicht freigeschaltet ist; dann fehlen Plan-Pane, Aufräumen der Vorgängerin (#694) und alle Gates. Neu schaltet `start_session` das Plugin vor dem Start im Zielordner ein (nur lokaler, unversionierter Scope), wenn dort und im Benutzer-Scope nichts darüber entschieden ist.

## Source

- **File:** `core/hooks/herdr_bridge.py`
- **Identifier:** `ensure_plugin_enabled(cwd)` (neu), `_plugin_key()` (neu), Aufruf in `start_session`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `herdr_bridge.start_session` | function | einziger Startpunkt beider Übergabe-Wege (Tab create und pane split); `_ss_done` schreibt die Log-Zeile `handoff: …` in `.claude/herdr_plan_pane.log` |
| `workflow._handoff_same_start`, `workflow.cmd_handoff` | function | Aufrufer von `start_session` (cwd = Worktree-Wurzel bzw. Projekt-Root); bleiben unverändert |
| `~/.claude/plugins/installed_plugins.json` | file | Registry, liefert Schlüssel `agent-os-openspec@<marketplace>` und `installPath` |
| `~/.claude/settings.json`, `<cwd>/.claude/settings.json`, `<cwd>/.claude/settings.local.json` | file | Orte, an denen `enabledPlugins` schon entschieden sein kann; Ziel des Schreibens ist nur `settings.local.json` |
| `hook_utils.atomic_write_text` | function | atomares Schreiben der Einstellungsdatei |
| `tests/test_handoff_tab_694.py`, `test_feat_696_handoff_same.py`, `test_handoff_667.py`, `test_handoff_668.py` | tests | rufen `start_session`; müssen `HOME` isolieren, damit nie das echte `~/.claude` berührt wird |
| docs/context/fix-728-handoff-plugin.md | doc | belegte Ursache und Variantenvergleich (A gewählt) |

## Scope

- **Affected Files:**
  - `core/hooks/herdr_bridge.py` (MODIFY: `ensure_plugin_enabled`, `_plugin_key`, Aufruf in `start_session`)
  - `tests/test_fix_728_handoff_plugin.py` (CREATE)
  - `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (MODIFY: Version 4.32.3)
- **Estimated Changes:** ~60 LoC Produktivcode, ~200 LoC Tests
- `workflow.py` und `session_banner.py` bleiben unverändert.

## Implementation Details

`ensure_plugin_enabled(cwd) -> str` wirft nie und liefert den Grund (für das Log):

1. Plugin-Schlüssel ermitteln (`_plugin_key()`): Einträge in `~/.claude/plugins/installed_plugins.json`, deren Schlüssel mit `agent-os-openspec@` beginnt. Bevorzugt der Eintrag, dessen `installPath` der aufgelösten Plugin-Wurzel dieser Datei (`Path(__file__).parents[2]`) entspricht; sonst der einzige vorhandene Schlüssel; mehrere verschiedene ohne Treffer, keine Registry oder kein Eintrag (Kopier-Modus) bedeutet: nichts tun.
2. Steht der Schlüssel in `~/.claude/settings.json`, `<cwd>/.claude/settings.json` oder `<cwd>/.claude/settings.local.json` unter `enabledPlugins` (true oder false), nichts tun. Das respektiert bewusstes Abschalten und vermeidet doppelte Einträge.
3. Sonst `enabledPlugins[key] = true` in `<cwd>/.claude/settings.local.json` mergen (andere Schlüssel, besonders `env.OPENSPEC_ACTIVE_WORKFLOW`, bleiben), atomar schreiben. Fehlt die Datei, wird sie samt Ordner neu angelegt. Ist eine vorhandene Datei kein gültiges JSON-Objekt, nicht überschreiben.
4. Jede Ausführung schreibt eine Zeile `handoff: Plugin im Zielordner eingeschaltet (<key>)` bzw. den Grund des Auslassens nach `.claude/herdr_plan_pane.log`.

`start_session` ruft `ensure_plugin_enabled(cwd)` vor `tab create` und vor `pane split` auf, jeweils mit dem cwd, in dem die neue Sitzung läuft. Jede Ausnahme darin wird abgefangen; der Start läuft weiter.

Verworfen: Variante B (Plan-Pane nur im neuen Tab mitöffnen, ohne Gates und Cleanup) und Variante C (Plugin im User-Scope einschalten, wirkt in Projekten, die es bewusst nicht nutzen).

## Expected Behavior

- **Input:** Zielordner `cwd` einer Übergabe-Sitzung.
- **Output:** Plugin ist im Zielordner eingeschaltet, sofern nirgends entschieden; Rückgabe ist ein kurzer Grund-Text.
- **Side effects:** höchstens ein Merge in `<cwd>/.claude/settings.local.json` und eine Log-Zeile; keine Änderung versionierter Dateien.

## Known Limitations

- Meditationstimer auf dem iMac ist out of scope: Dort ist das Plugin in keinem Scope installiert (Kopier-Modus); die Ursache ist dort die fehlende Einrichtung, nicht die Übergabe. Der Fix wirkt dort automatisch, sobald das Plugin installiert ist. Die Einrichtung (Umstieg vom Kopier-Modus aufs Plugin) läuft in henemm/Meditationstimer#204.
- Ein Schlüssel, der nur in einer Projekt-Scope-Registry steht, wird über die User-Registry erkannt; weitere Registry-Orte werden nicht gelesen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine Übergabe-Sitzung in einem Worktree ohne Plugin-Freischaltung lädt das Plugin: Plan-Pane öffnet sich und das Aufräumen der Vorgängerin läuft
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1 (Einschalten):** Given gefälschtes HOME mit Registry-Eintrag `agent-os-openspec@m` und ein leerer Zielordner ohne `enabledPlugins` an den drei Orten / When `ensure_plugin_enabled(cwd)` läuft / Then enthält `<cwd>/.claude/settings.local.json` `enabledPlugins["agent-os-openspec@m"] == true`.
  - Test: tests/test_fix_728_handoff_plugin.py::test_enables_in_empty_target
- **AC-2 (Merge):** Given `settings.local.json` mit `env.OPENSPEC_ACTIVE_WORKFLOW="x"` und weiterem Schlüssel / When `ensure_plugin_enabled` läuft / Then bleiben `env.OPENSPEC_ACTIVE_WORKFLOW` und alle anderen Schlüssel unverändert und `enabledPlugins[key]` ist true.
  - Test: tests/test_fix_728_handoff_plugin.py::test_merge_preserves_existing_keys
- **AC-3 (ausdrückliches false):** Given `enabledPlugins[key] == false` in genau einem der drei Orte (`~/.claude/settings.json`, `<cwd>/.claude/settings.json`, `<cwd>/.claude/settings.local.json`; je ein Testfall) / When `ensure_plugin_enabled` läuft / Then bleibt der Wert false und keine Datei wird verändert.
  - Test: tests/test_fix_728_handoff_plugin.py::test_explicit_false_is_respected (parametrisiert über die drei Orte)
- **AC-4 (bereits true):** Given `enabledPlugins[key] == true` an einem der drei Orte / When `ensure_plugin_enabled` läuft / Then wird keine Datei verändert (Inhalt und Änderungszeit gleich) und keine neue `settings.local.json` angelegt.
  - Test: tests/test_fix_728_handoff_plugin.py::test_already_true_no_change
- **AC-5 (keine Registry / kein Eintrag):** Given keine `installed_plugins.json` oder eine ohne `agent-os-openspec@`-Schlüssel / When `ensure_plugin_enabled` läuft / Then wird nichts geschrieben und der Aufruf wirft nicht.
  - Test: tests/test_fix_728_handoff_plugin.py::test_no_registry_or_entry_writes_nothing
- **AC-6 (mehrdeutig):** Given zwei verschiedene `agent-os-openspec@…`-Schlüssel, von denen keiner einen `installPath` gleich der Plugin-Wurzel hat / When `ensure_plugin_enabled` läuft / Then wird nichts geschrieben; hat dagegen genau einer den passenden `installPath`, wird dieser Schlüssel gewählt.
  - Test: tests/test_fix_728_handoff_plugin.py::test_ambiguous_keys_do_nothing_and_installpath_wins
- **AC-7 (kaputtes JSON):** Given `<cwd>/.claude/settings.local.json` enthält ungültiges JSON oder ein JSON, das kein Objekt ist (z. B. Liste) / When `ensure_plugin_enabled` läuft / Then bleibt die Datei byte-identisch und der Aufruf wirft nicht.
  - Test: tests/test_fix_728_handoff_plugin.py::test_broken_json_left_untouched
- **AC-8 (wirft nie):** Given ein Fehler beim Lesen oder Schreiben (z. B. Zielordner nicht beschreibbar, Registry unlesbar) / When `ensure_plugin_enabled` läuft und `start_session` es aufruft / Then wird keine Ausnahme nach außen gereicht und `start_session` startet die Sitzung trotzdem (herdr-Aufruf `pane run` erfolgt).
  - Test: tests/test_fix_728_handoff_plugin.py::test_never_raises_and_start_continues
- **AC-9 (Aufruf in start_session):** Given gefälschtes herdr und gefälschtes HOME / When `start_session` den Tab-Weg (`tab create --cwd X`) bzw. den Split-Weg (`pane split --cwd Y`) nimmt / Then wird `ensure_plugin_enabled` jeweils vor dem herdr-Aufruf mit genau diesem cwd (X bzw. Y) aufgerufen.
  - Test: tests/test_fix_728_handoff_plugin.py::test_start_session_calls_ensure_for_tab_and_split
- **AC-10 (Log):** Given AC-1-Vorbedingung / When `start_session` läuft / Then steht in `.claude/herdr_plan_pane.log` eine Zeile, die mit `handoff:` beginnt und das Einschalten (bzw. den Grund des Auslassens) nennt.
  - Test: tests/test_fix_728_handoff_plugin.py::test_log_line_written
- **AC-11 (Isolation):** Given der Testlauf der neuen Datei / When die Tests laufen / Then ist `HOME` auf ein tmp-Verzeichnis gesetzt und das echte `~/.claude` wird weder gelesen noch geschrieben (Prüfung, dass Pfade unter dem tmp-HOME liegen).
  - Test: tests/test_fix_728_handoff_plugin.py::test_home_is_isolated
- **AC-12 (Echtbeleg):** Given ein Worktree ohne Plugin-Freischaltung und ein Registry-Eintrag für das Plugin / When die Übergabe mit dem Fix einen Zielordner vorbereitet / Then zeigt `claude plugin list` in diesem Ordner das Plugin als eingeschaltet (ersatzweise belegt die Einstellungsdatei `enabledPlugins[key] == true`); der Beleg wird als Log-Artefakt im Workflow registriert.
  - Test: tests/test_fix_728_handoff_plugin.py::test_real_enabled_state_in_settings_file (automatisch: Einstellungsdatei); Echtlauf `claude plugin list` als Artefakt in phase7
- **AC-13 (Echtbeleg herdr, Plan-Pane und Aufräumen):** Given der iMac (Plugin dort im Projekt-Scope, also der gemeldete Fall) und ein frischer Wegwerf-Worktree eines Konsumenten-Projekts ohne Plugin-Freischaltung / When `ensure_plugin_enabled` aus der neuen Fassung für diesen Worktree läuft und danach eine echte Übergabe per `herdr_bridge.start_session` in einen neuen herdr-Tab mit diesem Worktree als Zielordner erfolgt / Then zeigt `claude plugin list` dort das Plugin als eingeschaltet, `.claude/herdr_plan_pane.log` enthält für die Nachfolgerin eine Zeile `plan-pane: … geoeffnet` und eine Zeile `handoff-cleanup: …`; die Gegenprobe ohne den Fix (gleicher Ablauf ohne `ensure_plugin_enabled`) zeigt keine dieser Zeilen. Wegwerf-Worktree und Test-Tabs werden danach entfernt.
  - Test: Echtlauf in phase7 (per `ssh imac`), Log-Auszug und `claude plugin list`-Ausgabe als Artefakt im Workflow registriert; nach der Veröffentlichung einmal mit der installierten neuen Fassung wiederholt, bevor das Issue geschlossen wird

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), alle mit isoliertem HOME und tmp-Zielordnern, herdr gefälscht:
- `pytest tests/test_fix_728_handoff_plugin.py`
- Regression: `pytest tests/test_handoff_tab_694.py tests/test_feat_696_handoff_same.py tests/test_handoff_667.py tests/test_handoff_668.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kleiner Bugfix in einer bestehenden Funktion; Variantenvergleich (A/B/C) steht im Kontextdokument, keine neue Architekturlinie.

## Changelog

- 2026-12-05: Initial spec created
- 2026-12-05: AC-13 ergänzt (Echtbeleg im echten herdr auf dem iMac mit Plan-Pane und Aufräumen, wie im Issue verlangt); Meditationstimer-Einrichtung als eigenes Issue
