# Mini-Spec: Fix #815 — Übergabe startet nie eine zweite Nachfolgerin

## Ausgangslage
Am 08.12.2026 startete die Sitzung in herdr-Pane `w65:p1` (Workflow `fix-808-dev-folgelaeufe`) zwei frische
Sitzungen, 17 s nacheinander (Beleg: `.claude/herdr_plan_pane.log` im Worktree auf dem Server,
11:08:40 `w66:p1`, 11:08:57 `w67:p1`; `handed_over_panes` = `["w65:p1"]`; Verlauf der Sitzung `f40d8506`):

1. `workflow.py chain 40-tdd-red | head -2` startete die Übergabe (`CHAIN=handoff`, w66), die Sitzung las nur
   die ersten Zeilen und arbeitete weiter.
2. Im selben Befehl `workflow.py phase phase5_tdd_red`: jeder Phasenwechsel verwirft den Vermerk
   `handoff_same` (#700).
3. Danach `$WF handoff --same --start`: kein Vermerk, andere Phase → `_handoff_same_start` startete w67.
   Der Halt aus #774 (`bash_gate._handed_over_halt`) erkennt nur wörtliches `…workflow.py`, nicht den
   Aufruf über die Variable `$WF`, den alle Befehlstexte verwenden.

Ursache: `_handoff_same_start` prüft nur den phasengebundenen Vermerk, nicht den dauerhaften Beleg
`handed_over_panes`, dass diese Pane schon übergeben hat. Kein Rückfall-Pfad in herdr_bridge, kein Hook.

## Was ändert sich
- `workflow._handoff_same_start` (`core/hooks/workflow.py`): steht die eigene Pane in `handed_over_panes`
  des Workflows, gibt sie `("already", "")` zurück, ohne herdr zu rufen, unabhängig von Phase und Vermerk.
  Gilt damit für `handoff --same --start`, `chain` und `model-switch --start`.
- Ausnahme bleibt wie #774: die gestartete Nachfolgerin (Pane = `handoff_same.to`) darf weiter übergeben;
  sie steht nicht in `handed_over_panes`, bis sie selbst übergibt.
- CHANGELOG, Versionsnummer.

## Was darf sich nicht ändern
- Erste Übergabe einer Pane, Startwege in herdr_bridge (Arbeitsbereich → Tab → Split), Vermerk `handoff_same`
  und sein Verwerfen beim Phasenwechsel (#700), `handed_over_panes`-Pflege (#716).
- bash_gate/skill_gate: keine neue Härtung (Leitlinie #734).
- Ohne Herdr-Pane (Cloud, Terminal) unverändert.

## Test Plan
Automatisierte Tests in `tests/test_handoff_einmal_815.py`, herdr_bridge.start_session gemockt:
- [ ] Pane in `handed_over_panes`, kein Vermerk, andere Phase → `already`, kein Startaufruf (Nachstellung von fix-808)
- [ ] Pane nicht in `handed_over_panes`, kein Vermerk → Start wird aufgerufen (`yes`)
- [ ] Nachfolgerin (Pane = `to`) mit passendem Vermerk → darf starten (#774 unverändert)
- [ ] ohne Pane (kein `HERDR_PANE_ID`) → Verhalten unverändert, Start wird aufgerufen

## Scope
- `core/hooks/workflow.py` (`_handoff_same_start`, ca. 5 Zeilen), `tests/test_handoff_einmal_815.py`,
  `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Versionszeile).

## Acceptance Criteria
- AC-1: Eine Pane, die schon übergeben hat (steht in `handed_over_panes`), startet auch nach einem
  Phasenwechsel keine zweite Sitzung: `handoff --same --start` meldet `STARTED=already`.
- AC-2: Die erste Übergabe einer Pane startet wie bisher (`STARTED=yes`).
- AC-3: Die Nachfolgerin kann ihrerseits wieder übergeben (#774).
- AC-4: Ohne Herdr-Pane (Cloud, Terminal) bleibt das Startverhalten unverändert.

## Definition of Done
- Alle Tests des Test Plans grün, volle Suite grün, CI grün, Version veröffentlicht, #815 geschlossen.
