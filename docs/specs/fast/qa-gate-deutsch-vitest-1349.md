# Spec: qa_gate erkennt deutsche Zusammenfassungen und Vitest (#1349, #878)

## Ziel

`qa_gate.validate_test_output` (und damit `auto-green`) wertet auch Testläufer mit deutscher
Schlusszeile (`Selbsttest: 14 ok, 0 Fehler`, `41 Prüfungen bestanden, 0 fehlgeschlagen`) und
Vitest-Zusammenfassungen (`Test Files  52 passed | 1 skipped (53)`, `Tests  208 passed`) richtig aus.
Gleiche Ursache: eine Zusammenfassungszeile ohne bekanntes Muster ergibt „Could not determine" bzw.
„Doesn't look like test output".

## Lösung

Ein kleiner Zusatzzweig `_evaluate_summary(content)` in `core/hooks/qa_gate.py`, Regeln statt Modell:
Zählt Fehlschläge aus `N fehlgeschlagen|Fehler|failed` (Vitest nur in den Zeilen `Test Files`/`Tests`)
und Erfolge aus `N bestanden|ok|passed`. Rot gewinnt immer und wird früh zurückgegeben; grün nur,
wenn mindestens eine Erfolgszahl > 0 UND eine ausdrückliche Fehlerzahl 0 vorkommt (deutsch) bzw.
Vitest ohne `failed`. Der Exit-Code gilt weiter im `--run`-Modus (Exit ≠ 0 = BROKEN).

## Acceptance Criteria

- **AC-1:** Eine Ausgabe mit `Selbsttest: 14 ok, 0 Fehler` bzw. `41 Prüfungen bestanden, 0 fehlgeschlagen` gilt als grün.
- **AC-2:** Deutsche Ausgabe mit `2 fehlgeschlagen` oder `3 Fehler` (Zahl > 0) gilt nie als grün, auch neben einer grünen Zeile.
- **AC-3:** Vitest `Test Files  52 passed | 1 skipped (53)` / `Tests  208 passed | 1 skipped (209)` gilt als grün; `Test Files  1 failed | 2 passed` oder `Tests  2 failed` als rot.
- **AC-4:** Im `--run`-Modus bleibt ein Lauf mit Exit-Code ≠ 0 rot, auch bei grüner deutscher Schlusszeile.
- **AC-5:** Steht in der registrierten Testausgabe selbst eine Zeile `exit N` mit N ungleich 0, gilt die Ausgabe nie als grün, auch neben grüner Schlusszeile; `exit 0` allein macht nichts grün.
- **AC-6:** Bestehendes Verhalten bleibt: pytest, unittest, node, go, cargo, Swift unverändert; Text ohne Ergebniszeile bleibt „nicht erkannt".

## Test Plan

Datei `tests/test_qa_gate_deutsch_vitest_1349.py`, vor der Änderung rot:

- AC-1: `test_deutsch_gruen` (beide Beispielzeilen aus #1349).
- AC-2: `test_deutsch_rot` (`2 fehlgeschlagen`, `3 Fehler`, gemischt grün+rot) und `test_deutsch_ohne_fehlerzahl_nicht_gruen`.
- AC-3: `test_vitest_gruen`, `test_vitest_rot` (Dateien und Tests rot).
- AC-4: `test_run_exit_ungleich_null_bleibt_rot` (`_judge_run` mit Exit 1 → BROKEN, Exit 0 → VERIFIED).
- AC-5: `test_exit_zeile_ungleich_null_rot`, `test_exit_null_allein_nicht_gruen`.
- AC-6: `test_text_ohne_ergebnis_bleibt_unerkannt` plus die bestehenden Dateien `tests/test_qa_gate*.py` und `tests/test_auto_green*.py`.
