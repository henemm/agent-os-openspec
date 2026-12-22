# Adversary Dialog — qa-gate-traceback-1457
Spec: docs/specs/fast/qa-gate-traceback-1457.md
Datum: 2026-12-22

## Checkliste
- [x] **AC-1:** Punktezeile + Traceback + `5 passed in 1.00s`, trusted → gültig (VERIFIED).
- [x] **AC-2:** Dieselbe Ausgabe mit `1 failed, 4 passed in 1.00s` → rot.
- [x] **AC-3:** Traceback ohne pytest-Schlusszeile bleibt rot; Traceback mit Schlusszeile ohne trusted bleibt rot.
- [x] **AC-4:** `_judge_run` mit Exit 1 bleibt BROKEN, auch bei grüner Schlusszeile und Traceback.

## Dialog

### Runde 1
**Adversary:** Angriff mit trusted/untrusted-Ausgaben: Traceback plus 5 passed, 1 failed, 1 error, 0 passed, `nicht bestanden`, `exit 1`, Executed-Zeilen, unittest/node/Vitest/Swift-Rot, Traceback ohne Schlusszeile, zitierte Schlusszeile. Alle rot außer dem gewollten Fall. Finding F001 LOW (edge_case): go-FAIL/cargo-FAILED plus pytest-Schlusszeile plus Traceback, trusted, Exit 0 wird grün, weil die pytest-Zeile vor dem go/cargo-Zweig entscheidet. Code reference: core/hooks/qa_gate.py:495 — Vorbestand der Reihenfolge, nur mit zwei Runnern und Exit 0 erreichbar.
**Implementierer:** F001 bewusst nicht behoben: ohne Traceback war das Verhalten schon vorher so, außerhalb des Scopes (Spec Out).

### Runde 2
**Adversary:** Nachweis AC-1 bis AC-4. Code reference: core/hooks/qa_gate.py:455 (tb_red), core/hooks/qa_gate.py:408 (Traceback übersprungen), core/hooks/qa_gate.py:495 (pytest-Auswertung), core/hooks/qa_gate.py:734 (Exit ≠ 0 → BROKEN). 43 neue und #1349-Tests grün, 159 qa_gate-Tests grün.
**Implementierer:** Kenntnis genommen.

Code reference: core/hooks/qa_gate.py:455
Code reference: core/hooks/qa_gate.py:408
Code reference: core/hooks/qa_gate.py:495
Code reference: core/hooks/qa_gate.py:734

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert; einziges neues Feld `traceback_red`, Bedingung: trusted und echte pytest-Schlusszeile (Tests test_ac1, test_ac3).

## Verdict
**VERIFIED**
Offene Punkte: 0 / 4

## Geprüfte Dateien

- sha256:0b1fecedf2b35c3220c6048c2a4217c9f3e0a5b39a20ea5dada389c2f6c8fcaa  core/hooks/qa_gate.py

## Prüfbasis

- base: 5e598cb0a3b67b8e28a0c0238d4b787faacfffbe
- blob:04ffedb3e06f91d9b33d92e408d14857221ac093  core/hooks/qa_gate.py
- fp:1b92b94e84b44b58a65cfcdcabd9fe74a7f8c144e49d10967302749aab9b21ec  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:0b1fecedf2b35c3220c6048c2a4217c9f3e0a5b39a20ea5dada389c2f6c8fcaa  core/hooks/qa_gate.py

## Prüfbasis

- base: 5e598cb0a3b67b8e28a0c0238d4b787faacfffbe
- blob:04ffedb3e06f91d9b33d92e408d14857221ac093  core/hooks/qa_gate.py
- fp:1b92b94e84b44b58a65cfcdcabd9fe74a7f8c144e49d10967302749aab9b21ec  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:0b1fecedf2b35c3220c6048c2a4217c9f3e0a5b39a20ea5dada389c2f6c8fcaa  core/hooks/qa_gate.py

## Prüfbasis

- base: 5e598cb0a3b67b8e28a0c0238d4b787faacfffbe
- blob:04ffedb3e06f91d9b33d92e408d14857221ac093  core/hooks/qa_gate.py
- fp:1b92b94e84b44b58a65cfcdcabd9fe74a7f8c144e49d10967302749aab9b21ec  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:0b1fecedf2b35c3220c6048c2a4217c9f3e0a5b39a20ea5dada389c2f6c8fcaa  core/hooks/qa_gate.py

## Prüfbasis

- base: 5e598cb0a3b67b8e28a0c0238d4b787faacfffbe
- blob:04ffedb3e06f91d9b33d92e408d14857221ac093  core/hooks/qa_gate.py
- fp:1b92b94e84b44b58a65cfcdcabd9fe74a7f8c144e49d10967302749aab9b21ec  core/hooks/qa_gate.py
