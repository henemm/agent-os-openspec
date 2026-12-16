---
entity_id: eskalation-nach-auslieferung
type: bugfix
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
workflow: fix-1038-eskalation-nach-auslieferung
tags: [ship, endstate, ship-sweep]
---

# Keine Eskalation nach der Auslieferung, liegen gebliebene Stände abschließen (#1038)

## Approval

- [ ] Approved

## Purpose

Nach einer fertigen Auslieferung (`ship_status: done`) fordert das Framework keine PO-Entscheidung
"nach zweitem BROKEN" mehr, denn es gibt nichts mehr zu entscheiden. Ausgelieferte Stände, die in
phase7 liegen geblieben sind und an denen nachweislich nichts mehr offen ist, werden automatisch
archiviert und dabei ehrlich als "ausgeliefert, nicht geprüft" verbucht.

**Ablösung:** Diese Spec löst den Ausschluss des automatischen Abschlusses aus
`docs/specs/fast/endstand-nach-auslieferung-1015.md` ab ("Out: automatischer Abschluss" und die
verworfene Alternative "automatisch abschließen"). Die Ablösung gilt nur unter den unten genannten
Schutzbedingungen: Bei geschlossenem Issue und gemergtem PR ist nichts mehr offen. Alle übrigen
Aussagen der #1015-Spec bleiben gültig.

## Source

- **File:** `core/hooks/workflow.py`
- **Identifier:** `next_step`, `cmd_ship_sweep` (neue eigene Kandidatenliste neben
  `_ship_sweep_candidates`)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `_second_broken`, `ESCALATION_STEP` | function, constant | Eskalation nach zweitem BROKEN (#794) |
| `_reconcile_issue_closed` | function | Issue geschlossen (`ja`, `nein`, `unbekannt`) |
| `_own_pr_state` | function | Zustand des in `ship_note` genannten PR |
| `_reconcile_pr_merged`, `_reconcile_unshipped_commits` | function | Ersatzprüfung ohne PR-Nummer |
| `_active_name_quiet` | function | Aktiven Workflow ausnehmen |
| `core/hooks/session_singleton_guard.py` | module | Lebende Sitzungs-Locks lesen |
| `_write_execution_log`, `_finalize_archive` | function | Log schreiben und archivieren |
| `core/hooks/session_banner.py` (`start_ship_sweep`) | module | Startet `ship-sweep`, bleibt unverändert |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/workflow.py` | MODIFY | Bedingung in `next_step`, Abschluss in `cmd_ship_sweep` |
| `tests/test_ship_sweep_1038.py` | CREATE | Abschluss und Schutzbedingungen über die CLI |
| `tests/test_ship_endstate_1015.py` | MODIFY | Eskalation nach und vor der Auslieferung |
| `CHANGELOG.md` | MODIFY | Eintrag |
| `.claude-plugin/plugin.json` | MODIFY | Patch-Version (übrige Versionsstellen und Generate wie beim Release üblich) |

### Estimated Changes

- App-Dateien: 1 (`core/hooks/workflow.py`)
- LoC App: ca. +60, dazu Tests

### Nicht Teil

- Warum bei #981 die vierte Adversary-Runde nicht eingetragen wurde.
- Änderungen an `endstate`, `_endstate_outcome`, `scripts/ship.py`, Gates.

## Implementation Details

### 1. Keine Eskalation nach der Auslieferung

`next_step` liefert den `ESCALATION_STEP` nicht, wenn `ship_status == "done"` ist. Es folgt der
Schritt, der ohne zweites BROKEN gelten würde. Plan, Seitenleiste und Fußzeilen-Prüfung nutzen
`next_step` und folgen ohne eigene Änderung. Vor der Auslieferung bleibt #794 unverändert. Ein
Rücksprung in eine frühere Phase entfernt die Auslieferungsfelder (#1021), damit gilt die Eskalation
wieder.

### 2. Abschluss liegen gebliebener Stände

Nur in `cmd_ship_sweep`, mit eigener Kandidatenliste. Nicht in `_endstate_outcome`, sonst könnte
`endstate` den eigenen Workflow archivieren.

Ein Stand wird nur abgeschlossen, wenn **alle** Bedingungen zutreffen:

1. Laufender (nicht archivierter) Workflow in `phase7_validate`.
2. `ship_status == "done"`.
3. Ruhefrist: Der jüngste Zeitpunkt aus `ship_at`, `last_updated`, `waiting_at` liegt mindestens
   24 h zurück (Zeiten mit und ohne Zeitzone über `_parse_time` vergleichen).
4. Nicht der aktive Workflow.
5. Kein lebender Sitzungs-Lock zum Workflow-Namen oder zur Issue-Nummer (auch als Teil einer
   Komma-Liste im Feld `issue`). Die Locks werden nur gelesen, nicht gelöscht.
6. Issue geschlossen.
7. PR gemergt: Nennt `ship_note` eine PR-Nummer (`PR <N>`), muss genau dieser PR gemergt sein. Ohne
   Nummer muss ein gemergter PR zur Issue-Nummer existieren **und** kein Commit mit `#N` im Betreff
   außerhalb `origin/main` liegen.

Jedes "unbekannt" (gh- oder git-Fehler, fehlende Issue-Nummer, unlesbare oder fehlende Zeit,
unlesbare Lock-Datei) führt dazu, dass nichts geschieht. Die lokalen Bedingungen 1 bis 5 werden vor
den Netzabfragen 6 und 7 geprüft.

Abschluss:

- Execution-Log mit Ausgang `shipped-unverified` schreiben, auch wenn für den Workflow schon ein Log
  existiert. Es gibt keine Buchung als `success`, solange die Prüfung offen ist.
- Über `_finalize_archive` archivieren, **ohne** `phase8_complete` zu setzen und ohne den
  Aktiv-Zeiger zu löschen.
- Wartevermerk (`waiting_on`, `waiting_until`, `waiting_at`) im archivierten Stand leeren, damit
  das Archiv nicht als wartend erscheint.
- Die Ausgabeform von `ship-sweep` bleibt (`done=`, `skipped=`, `open=`); ein abgeschlossener Stand
  zählt unter `done`. Fehler je Stand werden verschluckt, Exit 0.

## Expected Behavior

- **Input:** Workflow-Stände mit `ship_status: done`; Auskünfte aus gh, git und Sitzungs-Locks.
- **Output:** `endstate` nennt nach der Auslieferung keine PO-Entscheidung mehr; abgeschlossene
  Stände erscheinen wie andere archivierte, ausgelieferte Workflows.
- **Side effects:** Archivierung, Log `shipped-unverified`, Issue im Auftrag abgehakt,
  Übergabe-Datei entfernt.

## Known Limitations

- Die Fertig-Zeile eines so archivierten Stands unterscheidet sich nicht von einem geprüften
  Abschluss; die offene Prüfung ist nur im Log (`shipped-unverified`) ablesbar.
- Ein früher geschriebenes Log eines anderen Tages bleibt neben dem neuen Log liegen.
- Ohne PR-Nummer in `ship_note` kann ein alter lokaler Zweig mit `#N`-Commits (etwa nach
  Squash-Merge) den Abschluss dauerhaft verhindern. Das ist die sichere Richtung.
- Eine unlesbare Lock-Datei verhindert den Abschluss, bis sie weg ist.
- Ein `waiting --bis` mit Frist jenseits der 24 h verlängert die Ruhefrist nicht.
- Der Sweep läuft nur beim Sitzungsstart oder auf Aufruf, nicht exakt nach 24 h.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt (zuerst rot, dann grün)
- [ ] Nachweis an den Ständen #981 und #1011: nach Ablauf der 24 h an den echten Ständen oder an
      Kopien mit zurückdatierter Zeit, jeweils über die echte CLI. Die Originale werden vor diesem
      Nachweis nicht von Hand verändert.
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)
- [ ] CHANGELOG und Patch-Version im selben PR, Version veröffentlicht, Issue #1038 geschlossen

## Acceptance Criteria

Alle Tests rufen `core/hooks/workflow.py` als Unterprozess auf (echte CLI) in einem Wegwerf-Repo mit
ersetztem `gh`. Fixtures enthalten nur erfundene Namen.

- **AC-1:** Given ein Workflow in phase7 mit zwei BROKEN (letztes Ergebnis BROKEN, davor ein VERIFIED) und `ship_status: done` / When `endstate` und die Planansicht laufen / Then nennen beide `/60-validate #N` mit dem Hinweis "ausgeliefert" und keine "PO-Entscheidung nach zweitem BROKEN".
  - Test: `tests/test_ship_endstate_1015.py::test_1038_shipped_phase7_has_no_escalation`
- **AC-2:** Given derselbe ausgelieferte Stand mit zwei BROKEN in phase6 oder phase6b / When `endstate` läuft / Then erscheint keine Eskalation, sondern die #1015-Zeile "ausgeliefert, nicht abgeschlossen".
  - Test: `tests/test_ship_endstate_1015.py::test_1038_shipped_earlier_phases_have_no_escalation`
- **AC-3:** Given zwei BROKEN ohne Auslieferung oder mit `ship_status` `open`, `running`, `failed` oder `skipped` in phase6 / When `endstate` läuft / Then bleibt die Ausgabe wie vor dieser Änderung; ohne Auslieferung steht dort die Eskalation (#794 unverändert).
  - Test: `tests/test_ship_endstate_1015.py::test_1038_escalation_unchanged_before_ship`
- **AC-4:** Given ein ausgelieferter Stand mit zwei BROKEN, der in eine frühere Phase zurückgesetzt wird / When `endstate` läuft / Then erscheint die Eskalation wieder.
  - Test: `tests/test_ship_endstate_1015.py::test_1038_phase_reset_restores_escalation`
- **AC-5:** Given ein nicht aktiver Workflow in phase7, `done`, alle Zeiten älter als 24 h, ohne Lock, Issue geschlossen und der in `ship_note` genannte PR gemergt / When `ship-sweep` läuft / Then liegt der Stand im Archiv, die Arbeitsdatei ist weg, `current_phase` bleibt `phase7_validate`, ein alter Wartevermerk ist geleert und das Log nennt `outcome: shipped-unverified`, auch wenn vorher ein `success`-Log desselben Tages existierte.
  - Test: `tests/test_ship_sweep_1038.py::test_closes_stale_shipped_workflow`
- **AC-6:** Given derselbe Stand ohne PR-Nummer in `ship_note`, mit gemergtem PR zur Issue-Nummer und ohne `#N`-Commits außerhalb `origin/main` / When `ship-sweep` läuft / Then wird er ebenso abgeschlossen.
  - Test: `tests/test_ship_sweep_1038.py::test_closes_without_pr_number`
- **AC-7:** Given sonst abschließbare Stände, bei denen `ship_at`, `last_updated` oder `waiting_at` jeweils jünger als 24 h, unlesbar oder gar keine Zeit vorhanden ist / When `ship-sweep` läuft / Then bleibt jeder unverändert.
  - Test: `tests/test_ship_sweep_1038.py::test_quiet_period_protects`
- **AC-8:** Given ein sonst abschließbarer Stand mit offenem Issue, fehlgeschlagener Issue-Abfrage oder ohne Issue-Nummer / When `ship-sweep` läuft / Then bleibt er unverändert.
  - Test: `tests/test_ship_sweep_1038.py::test_issue_not_closed_protects`
- **AC-9:** Given ein Stand mit PR-Nummer, deren PR offen, ungemergt geschlossen oder nicht abfragbar ist, obwohl ein anderer PR zum Issue gemergt ist / When `ship-sweep` läuft / Then bleibt er unverändert.
  - Test: `tests/test_ship_sweep_1038.py::test_own_pr_not_merged_protects`
- **AC-10:** Given ein Stand ohne PR-Nummer, bei dem kein gemergter PR existiert, die PR- oder Git-Abfrage scheitert oder ein `#N`-Commit außerhalb `origin/main` liegt / When `ship-sweep` läuft / Then bleibt er unverändert.
  - Test: `tests/test_ship_sweep_1038.py::test_fallback_pr_check_protects`
- **AC-11:** Given ein sonst abschließbarer Stand, der der aktive Workflow ist, zu dessen Name oder Issue-Nummer ein lebender Sitzungs-Lock besteht oder neben dem eine unlesbare Lock-Datei liegt / When `ship-sweep` läuft / Then bleibt er unverändert; ein toter Lock verhindert den Abschluss dagegen nicht.
  - Test: `tests/test_ship_sweep_1038.py::test_active_or_locked_protects`
- **AC-12:** Given Stände in einer anderen Phase als `phase7_validate` oder mit `ship_status` ungleich `done` / When `ship-sweep` läuft / Then schließt die neue Regel keinen davon ab.
  - Test: `tests/test_ship_sweep_1038.py::test_other_phase_or_status_untouched`
- **AC-13:** Given ein abschließbarer Stand / When `endstate` für diesen Workflow läuft / Then wird er nicht archiviert; erst `ship-sweep` schließt ihn ab, und ein zweiter Lauf ändert nichts mehr.
  - Test: `tests/test_ship_sweep_1038.py::test_only_sweep_closes_and_is_idempotent`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), alle über die echte CLI. Zuerst rot, dann grün.

- `tests/test_ship_endstate_1015.py` (AC-1 bis AC-4)
- `tests/test_ship_sweep_1038.py` (AC-5 bis AC-13), Helfer und `gh`-Ersatz nach dem Vorbild von
  `tests/test_ship_sweep_984.py`; Zeiten werden im Fixture zurückdatiert
- Regression: `tests/test_ship_sweep_947.py`, `tests/test_ship_sweep_984.py`,
  `tests/test_endstate_abgleich_927.py`, `tests/test_adversary_eskalation_794.py`, danach die
  gesamte Suite mit `-n 4`
- Keine manuellen Schritte für den PO

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Eng begrenzte Erweiterung des bestehenden `ship-sweep`; die Ablösung der
  #1015-Festlegung ist in dieser Spec dokumentiert.

## Changelog

- 2026-12-16: Initial spec created
