# Adversary Dialog — qa-gate-vorabpruefung
Spec: docs/specs/fast/qa-gate-vorabpruefung.md
Datum: 2026-12-25 10:02

## Checkliste
- [x] **AC-1:** Mit `--run --checklist` und einem Protokoll mit offenem Punkt bricht qa_gate mit Exit 1 und `CHECKLIST FAILED` ab, ohne dass der Testbefehl gestartet wird.
- [x] **AC-2:** Mit `--run --checklist` und einem Protokoll ohne erkennbares Verdict bricht qa_gate ebenso vor dem Testlauf ab (Exit 1, Testbefehl nicht gestartet).
- [x] **AC-3:** Mit `--run --screenshot` und fehlendem oder zu kleinem Screenshot bricht qa_gate vor dem Testlauf ab (Exit 1, Testbefehl nicht gestartet).
- [x] **AC-4:** Ein gültiges Protokoll startet den Testlauf wie bisher; die Prüfung nach dem Lauf läuft weiterhin, und das Verdict wird wie bisher gesetzt.
- [x] **AC-5:** Die Vorabprüfung ändert das gespeicherte adversary_verdict nicht; ohne `--run` (Dateimodus) bleibt das Verhalten unverändert.

## Dialog

### Runde 1
**Adversary:** Belege je AC, dass der Testbefehl bei ungültigem Protokoll/Screenshot nicht startet und das Verdict unverändert bleibt.
**Implementierer:** Aufruf vor `_run_mode`, Funktion `_precheck_run`.
Code reference: core/hooks/qa_gate.py:1009
Code reference: core/hooks/qa_gate.py:1060
Tests tests/test_qa_gate_vorabpruefung_1602.py: 5 grün, Marker-Datei fehlt bei AC-1 bis AC-3, Verdict leer (AC-5).

### Runde 2
**Adversary:** Angriffe: --no-visual, fehlendes Modul, ohne --checklist, Dateimodus, gültiges Protokoll.
**Implementierer:** Konsistent mit _finish (core/hooks/qa_gate.py:1082); gültiges Protokoll startet Lauf, Verdict VERIFIED (AC-4); 26 bzw. 36 gezielte Tests grün, Dateimodus unberührt.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
**VERIFIED**
Offene Punkte: 0 / 5

## Geprüfte Dateien

- sha256:69cc7abee4b10851d96a52347fbff04145bf558a70432cdf0a21e97b0cb6ae9b  core/hooks/qa_gate.py

## Prüfbasis

- base: 16c196007b35de87f78cff658f71e02736a0585e
- blob:4a74ce80a4a777c0dbe8f591bee7a3044f558ec6  core/hooks/qa_gate.py
- fp:22047a0b5f967449f314c441177a4b224780d04292a56d11368fd3fc6c7d5967  core/hooks/qa_gate.py
