# Mini-Spec: Nachprüfung auch für Altdialoge ohne Prüfbasis (#1598)

Befund: Der Fix aus 4.118.8 stempelt die `## Prüfbasis` je Datei-Repo, wirkt aber nur für neu
gestempelte Dialoge. Ein vor dem Fix gestempelter Dialog hat keinen `## Prüfbasis`-Block;
`adversary_dialog._deviating_entries` gibt dann `([], None)` zurück und `_recheck_due` sagt
„ohne Pruefbasis nie“. `validate` meldet die Abweichung („Re-run dialog“), der
`agent_spawn_gate` sperrt den neuen Dialog (Limit #578): Sackgasse.

Lösung: Fehlt die Prüfbasis, aber der Dialog hat einen Hash-Block, werden die abweichenden
Prüflinge trotzdem berechnet. Mit genau einem VERIFIED und mindestens einer Abweichung ist die
Nachprüfung fällig (Hauptstand und Eigenänderung lassen sich ohne Basis nicht trennen).

## Acceptance Criteria
- **AC-1:** Given ein Dialog mit Hash-Block, aber ohne `## Prüfbasis`, genau einem VERIFIED und
  einem Prüfling, dessen Hash abweicht / When `recheck_due` läuft / Then liefert es True und der
  `agent_spawn_gate` lässt den neuen Dialog zu.
- **AC-2:** Given derselbe Altdialog, aber alle Hashes stimmen / When `recheck_due` läuft / Then
  False (kein Eigen-Fall ohne Abweichung öffnet ohne Prüfbasis etwas).
- **AC-3:** Given ein Altdialog ohne Prüfbasis mit Abweichung und zwei VERIFIED / When
  `recheck_due` läuft / Then False (Limit #578 bleibt).
- **AC-4:** Given ein Dialog mit Prüfbasis / When `recheck_due` läuft / Then unverändertes
  Verhalten (#1006, #1081, #1598 Fremdrepo).

## Was darf sich nicht aendern
- `validate` bleibt fail-closed; `_deviating_entries` liefert für Dialoge ohne Hash-Block und
  ohne Artefakt weiter `([], None)`.
- Zweifel (kein aktiver Workflow, Fremd-Workflow, Fehler) ergibt weiter False.

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_adversary_nachpruefung_1006.py` (Fall „nobase“ neu
   gefasst) und `tests/test_adversary_fremdrepo_1598.py`.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] Altdialog ohne Prüfbasis + Abweichung + ein VERIFIED: `recheck_due` True, Gate offen
- [ ] Altdialog ohne Abweichung oder mit zwei VERIFIED: False, Gate gesperrt

## Scope
- `core/hooks/adversary_dialog.py` (`_deviating_entries`, `_recheck_due`), ca. 8 Zeilen.
- Tests: `tests/test_adversary_nachpruefung_1006.py`, `tests/test_adversary_fremdrepo_1598.py`.

## Definition of Done
- [ ] AC-1 bis AC-4 durch Tests belegt, Suite der Adversary-Tests grün
- [ ] Notizdatei `changes/1598-altdialog-ohne-pruefbasis.md`

## Test Plan
- Unit: Altdialog ohne Prüfbasis (Block abgeschnitten) mit Abweichung und einem VERIFIED →
  `recheck_due` True; ohne Abweichung oder mit zwei VERIFIED → False.
