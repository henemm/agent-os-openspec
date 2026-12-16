---
entity_id: fix-1006-nachpruefung-neuer-hauptstand
type: bugfix
created: 2026-12-16
updated: 2026-12-16
status: draft
workflow: fix-1006-nachpruefung-neuer-hauptstand
version: "1.0"
tags: [adversary, rebase, agent-spawn-gate, endstate, issue-1006, epic-431]
---

# Nachprüfung nach neuem Hauptstand (#1006)

## Approval

- [ ] Approved

## Purpose

Wird nach VERIFIED auf einen neuen Hauptstand aufgesetzt und dabei eine geprüfte Datei angepasst, ist der
Nachweis ungültig (#289), ein neuer Prüferstart aber gesperrt (#578). Diese Änderung öffnet genau für diesen
Fall eine Nachprüfung ohne Override, und `endstate` nennt sie als nächsten Schritt, den Claude selbst ausführt.

## Source

- **File:** `core/hooks/adversary_dialog.py`
- **Identifier:** `def recheck_due` (neu), `def _review_base`
- **File:** `core/hooks/agent_spawn_gate.py`
- **Identifier:** `def limit_reached`, `def decide`
- **File:** `core/hooks/workflow.py`
- **Identifier:** `def next_step`, `def _end_state_open`, `def _end_state_final`, `def _status_note_base`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `adversary_dialog._own_change_survived_rebase` (#289) | function | Entscheidet, ob ein Nachweis das Aufsetzen überlebt |
| `adversary_dialog.find_dialog_artifact`, `_parse_examined_files_section`, `_parse_review_base_section` | functions | Geprüfte Dateien und Prüfbasis lesen |
| `hook_utils.resolve_active_workflow` | function | Nachprüfung nur für den eigenen aktiven Workflow |
| `bash_gate` MERGE_HEAD-Regel (#355, #875) | convention | MERGE_HEAD zählt nur, wenn er aus dem Basiszweig stammt |
| `scripts/ci_adversary_gate.py` (#325) | script | Prüft jeden Dialog im PR; ein veralteter zweiter Dialog macht die CI rot (bleibt unverändert) |
| `herdr_bridge` | module | Liest einen mit „Auto-“ beginnenden Freitext-Schritt als `next=auto` (bleibt unverändert) |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/adversary_dialog.py` | MODIFY | `recheck_due`; `_review_base` berücksichtigt MERGE_HEAD |
| `core/hooks/agent_spawn_gate.py` | MODIFY | VERIFIED-Sperrgrund entfällt, wenn die Nachprüfung fällig ist |
| `core/hooks/workflow.py` | MODIFY | Schritt „Auto-Nachprüfung“ in `next_step`, Endzustand, Statusvermerk; Eskalation in phase7 |
| `core/commands/50-implement.md` | MODIFY | Abschnitt „Nachprüfung nach neuem Hauptstand“ |
| `skills/50-implement/SKILL.md` | MODIFY | Generat (`scripts/sync_skills.py`) |
| `core/agents/implementation-validator.md` | MODIFY | Ein im Auftrag genannter Dialog-Pfad gilt vor dem Standardpfad |
| `.claude/agents/implementation-validator.md` | MODIFY | Generat (`scripts/sync_cloud_agents.py`) |
| `tests/test_adversary_nachpruefung_1006.py` | CREATE | Tests zu allen ACs |
| `CHANGELOG.md` | MODIFY | Eintrag |
| `.claude-plugin/plugin.json`, `README.md`, `CLAUDE.md` | MODIFY | Versionsnummer 4.48.95 (`release_check` verlangt die Versionszeile in allen drei) |

### Estimated Changes

- Code ohne Tests: ca. +140/-10 LoC (Grenze 250), Funktionen höchstens 50 Zeilen
- Doku und Generate: ca. +40 Zeilen

## Implementation Details

### 1. Wann die Nachprüfung fällig ist (`adversary_dialog.recheck_due(wf) -> bool`)

Fällig, wenn main eine geprüfte Datei seit dem Stempel geändert hat und ihr Nachweis #289 nicht überlebt.
Reine Nacharbeit an Dateien, die main nicht angefasst hat, öffnet nichts. Bedingungen, in dieser Reihenfolge
(billig vor teuer):

1. `wf["name"]` ist der eigene aktive Workflow.
2. Das registrierte Dialog-Artefakt hat einen Block „Geprüfte Dateien“ und einen Block „Prüfbasis“.
3. Mindestens eine geprüfte Datei weicht vom gestempelten Hash ab oder ist nicht mehr lesbar. Ohne
   Abweichung läuft kein Git-Aufruf.
4. Kein ungelöster Zustand: `git ls-files -u` ist leer und es läuft kein Rebase
   (`rebase-merge`, `rebase-apply`).
5. Für mindestens eine dieser Dateien gilt: alte Basis ist echter Vorfahre der neuen, der Inhalt der Datei
   unterscheidet sich zwischen beiden Basen (auch Löschung oder Umbenennung durch main), und
   `_own_change_survived_rebase` ist falsch. Alle Einträge werden geprüft, nicht nur die erste Abweichung.

Jeder Fehler ergibt `False`. `recheck_due` sagt nichts über die Verdict-Historie; die prüfen die Aufrufer.

### 2. Offener Merge (`_review_base`)

Liegt `MERGE_HEAD` vor und ist er Vorfahre von `refs/remotes/<Basiszweig>`, ist er die neue Basis (auch für
den Stempel). Sonst wie bisher `merge-base(Basiszweig, HEAD)`.

### 3. Gate (`agent_spawn_gate`)

Endet die Historie mit VERIFIED, wird `recheck_due` gefragt (nur dann). Ist die Nachprüfung fällig, entfällt
allein dieser Sperrgrund; `broken >= 2` wird weiter geprüft. Ein Fehler beim Fragen lässt die Sperre stehen.
Die Ausnahme gilt in jeder Phase. Nach dem neuen Stempel passen die Hashes wieder, das Gate sperrt von selbst.

### 4. Nächster Schritt (`workflow.py`)

- Neue Konstante `RECHECK_STEP`, Text beginnt mit „Auto-Nachprüfung“ und enthält keinen Slash-Befehl.
- Ein gemeinsamer Helfer meldet „Nachprüfung offen“: letztes Ergebnis VERIFIED, weniger als zwei BROKEN,
  `recheck_due`.
- `next_step`: in `phase6_implement`, `phase6b_adversary` und `phase7_validate` vor `step_override`;
  `no_build_reason` (/99-reset) behält Vorrang.
- `_end_state_open`: ⏳ „Claude führt die Nachprüfung selbst aus“, unabhängig vom Autonomie-Modus.
- `_status_note_base`: Schritt selbst ausführen (Abschnitt „Nachprüfung“ in `/50-implement`), ohne Du-Zeile.
- `_second_broken` wirkt zusätzlich in `phase7_validate`, aber nur, wenn die Historie auch ein VERIFIED
  enthält. Damit bleibt der bestehende Vertrag aus #794 (zwei BROKEN ohne VERIFIED → `/60-validate`) erhalten.

**Entscheidung zur Anzeige in phase8 (Befund 9):** angezeigt wird die Nachprüfung in `phase8_complete` nur,
solange `ship_status` `open` oder `failed` ist. Dann steht der Commit noch aus oder ist am neuen Hauptstand
gescheitert, und die bisherige Zeile wäre falsch (bei `failed` sogar „❗ Du“). In allen anderen Fällen
(läuft, ausgeliefert, ohne Marker, archiviert) bleibt die Ausgabe unverändert. `next_step` und
Statusvermerk bleiben in phase8 leer.

### 5. Ablauf der Nachprüfung (`50-implement.md`)

1. Konflikte lösen, Merge oder Rebase ohne ungelöste Dateien.
2. Gerüst in eine **neue** Datei `docs/artifacts/<wf>/adversary-dialog-nachpruefung.md` schreiben. Der alte
   Dialog bleibt unangetastet, sonst hebt das Überschreiben die Ausnahme vor dem Prüferstart auf.
3. `implementation-validator` starten und ihm diesen Pfad nennen.
4. Bei VERIFIED: die neue Datei über den alten Dialog verschieben (`mv` auf `adversary-dialog.md`), danach
   wie Schritt 8c (`add-artifact`, `stamp`) und 8d (`qa_gate --checklist`). So bleibt genau ein Dialog unter
   dem versionierten Namen; ein zweiter, veralteter Dialog würde die CI-Prüfung rot machen.
5. Bei BROKEN: `set-verdict BROKEN…`, zurück zu `phase6_implement`, normales Kontingent (#259, #794).
6. Danach Phase beibehalten (phase7, phase8) bzw. aus phase6/6b nach `phase7_validate`.

## Expected Behavior

Eingabe ist der Workflow-State samt gestempeltem Dialog und Git-Stand. Ausgabe sind die Gate-Entscheidung
beim Prüferstart und der angezeigte nächste Schritt. `recheck_due` schreibt nichts.

## Known Limitations

- Hat main eine geprüfte Datei geändert, lässt sich eigene Nacharbeit an derselben Datei nicht von nötiger
  Anpassung (etwa Umnummerieren) unterscheiden: die Nachprüfung ist dann fällig. Gleiches gilt, wenn neben
  einer solchen Datei weitere Dateien eigene Nacharbeit tragen. Bewusst so (Variante B, Leitlinie #734).
- Fehlt dem Dialog der Block „Prüfbasis“ (alter Stempel, kein Git), bleibt die Sperre; Ausweg ist wie bisher
  der Override.
- Nach zwei BROKEN gibt es keine automatische Nachprüfung; der PO entscheidet wie bisher.
- Der Fall #979 ist in seiner Phase nicht belegt; die Regel deckt deshalb phase6, 6b und 7 ab.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Nach einem neuen Hauptstand mit Anpassung an einer geprüften Datei startet die Nachprüfung ohne
      „override“, und die Fußzeile nennt sie mit ⏳
- [ ] Ohne diesen Anlass bleibt die Sperre nach VERIFIED bestehen
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere #289, #578, #794)

## Acceptance Criteria

Alle Tests liegen in `tests/test_adversary_nachpruefung_1006.py` und arbeiten mit echten Git-Repos.

- **AC-1:** Given letztes Ergebnis VERIFIED und ein gestempelter Dialog, main hat eine geprüfte Datei an derselben Stelle geändert und der Konflikt ist gelöst / When der Prüf-Agent gestartet wird / Then lässt das Gate den Start ohne Override-Token durch (Exit 0).
  - Test: tests/test_adversary_nachpruefung_1006.py::test_konflikt_in_gepruefter_datei_oeffnet_nachpruefung
- **AC-2:** Given VERIFIED und eigene Nacharbeit nur an einer Datei, die main nicht geändert hat (mit und ohne vorgerückte Basis) / When der Prüf-Agent gestartet wird / Then bleibt er gesperrt (Exit 2).
  - Test: tests/test_adversary_nachpruefung_1006.py::test_reine_nacharbeit_bleibt_gesperrt
- **AC-3:** Given VERIFIED und ein Aufsetzen, nach dem der Nachweis laut #289 weiter gilt / When der Prüf-Agent gestartet wird / Then bleibt er gesperrt.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_konfliktfreies_aufsetzen_bleibt_gesperrt
- **AC-4:** Given main hat eine geprüfte Datei gelöscht oder umbenannt, oder die erste abweichende Datei ist reine Nacharbeit und erst eine spätere wurde von main geändert / When `recheck_due` fragt / Then ist die Nachprüfung fällig.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_loeschung_und_spaeterer_eintrag_zaehlen
- **AC-5:** Given ein Merge mit ungelösten Dateien oder ein laufender Rebase / When `recheck_due` fragt / Then ist die Nachprüfung noch nicht fällig.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_ungeloester_zustand_noch_nicht_faellig
- **AC-6:** Given ein gelöster, noch nicht committeter Merge aus dem Basiszweig / When `recheck_due` fragt, neu gestempelt und dann committet wird / Then ist sie vor dem Stempel fällig, der Stempel nennt MERGE_HEAD als Basis, und nach dem Commit ist der Nachweis gültig und nichts fällig.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_offener_merge_nutzt_merge_head
- **AC-7:** Given ein offener Merge, dessen MERGE_HEAD nicht aus dem Basiszweig stammt / When die Prüfbasis bestimmt wird / Then bleibt sie `merge-base(Basiszweig, HEAD)` und es öffnet sich keine Nachprüfung.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_fremder_merge_head_zaehlt_nicht
- **AC-8:** Given eine fällige Nachprüfung / When das Gerüst in die neue Datei geschrieben wird / Then lässt das Gate weiter durch; und When die neue Datei den alten Dialog ersetzt und gestempelt ist / Then sperrt es wieder.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_neue_datei_haelt_offen_stempel_sperrt
- **AC-9:** Given eine nach diesem Ablauf abgeschlossene Nachprüfung im Commit / When `ci_adversary_gate.py` läuft / Then findet es genau einen Dialog und gibt Exit 0.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_ci_gate_akzeptiert_nach_nachpruefung
- **AC-10:** Given eine fällige Nachprüfung bei zwei BROKEN und danach VERIFIED / When der Prüf-Agent gestartet oder der nächste Schritt gefragt wird / Then ist der Start gesperrt und es wird keine Auto-Nachprüfung angezeigt.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_zwei_broken_bleiben_gesperrt
- **AC-11:** Given ein Workflow, der nicht der eigene aktive ist, ein Dialog ohne Prüfbasis oder ein Git-Fehler / When `recheck_due` oder das Gate fragt / Then ist nichts fällig und die VERIFIED-Sperre bleibt.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_zweifel_und_fremder_workflow_sperren
- **AC-12:** Given alle Hashes passen oder das letzte Ergebnis ist nicht VERIFIED / When Gate oder `next_step` laufen / Then startet `recheck_due` keinen Git-Aufruf.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_ohne_abweichung_kein_git
- **AC-13:** Given eine fällige Nachprüfung in phase6, 6b oder 7, auch mit `step_override` `/50-implement` / When `next_step` fragt / Then liefert es `RECHECK_STEP`; mit `no_build_reason` bleibt es bei `/99-reset`.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_next_step_nennt_nachpruefung
- **AC-14:** Given eine fällige Nachprüfung, mit und ohne Auto-Modus / When `workflow.py endstate` läuft und der Statusvermerk erzeugt wird / Then steht dort ⏳ mit „Nachprüfung“, ohne „❗ Du“, ohne `/50-implement` und ohne „override“, und das Herdr-Token `next` ist `auto`.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_endstate_zeigt_nachpruefung_als_laufend
- **AC-15:** Given phase8 mit fälliger Nachprüfung und `ship_status` `open` oder `failed` / When `endstate` läuft / Then zeigt es ⏳ Nachprüfung; bei anderem oder fehlendem `ship_status` und bei archiviertem Workflow bleibt die Zeile wie bisher.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_phase8_nur_bei_offener_auslieferung
- **AC-16:** Given phase7 mit der Historie BROKEN, VERIFIED, BROKEN / When `next_step` fragt / Then liefert es `ESCALATION_STEP`; mit BROKEN, BROKEN ohne VERIFIED bleibt es `/60-validate`.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_phase7_zweites_broken_nach_nachpruefung
- **AC-17:** Given die geänderten Quellen von `50-implement` und `implementation-validator` / When die Sync-Skripte im Prüfmodus laufen / Then sind die Generate aktuell, und beide Quellen erlauben den abweichenden Dialog-Pfad der Nachprüfung.
  - Test: tests/test_adversary_nachpruefung_1006.py::test_anleitung_und_generate_aktuell

## Test Plan

Automatische Tests, erst rot, dann grün:

- `pytest tests/test_adversary_nachpruefung_1006.py`
- Regression: `tests/test_adversary_rebase_289.py`, `tests/test_agent_spawn_gate_578.py`,
  `tests/test_adversary_eskalation_794.py`, `tests/test_ci_adversary_gate.py`, danach der Gesamtlauf mit `-n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Eng begrenzte Ausnahme innerhalb der bestehenden Regeln aus #289 und #578; kein neuer Hook,
  kein neues State-Feld, kein neues Format und keine Härtung gegen Umgehung (#734).

## Changelog

- 2026-12-16: Initial spec created
