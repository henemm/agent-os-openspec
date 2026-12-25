# Adversary Dialog — staging-ac-nachgelagert
Spec: docs/specs/fast/staging-ac-nachgelagert.md
Datum: 2026-12-25 12:32

## Checkliste
- [x] **AC-1:** Given ein offener Dialog-Punkt ohne Nachgelagert-Markierung / When der Validator prüft / Then nennt die Sperrmeldung den Weg `(nachgelagert)` und `workflow.py nachweis`.
- [x] **AC-2:** Given eine Spec mit `- **AC-3 (nachgelagert):**` und mindestens einem bewiesenen Punkt / When der Validator prüft / Then bleibt die Meldung „nachgelagert offen“ ohne Fehler (unverändert, Regression).
- [x] **AC-3:** Given /30-write-spec und der spec-writer-Agent / When ein AC erst nach Deploy belegbar ist / Then weisen beide an, das Label `(nachgelagert)` zu setzen und den AC nie ohne Beleg abzuhaken.
- [x] **AC-4:** Given Phase 8 / When ein nachgelagerter AC ohne Nachweis offen ist / Then blockt der Abschluss weiter (unverändert, Regression).

## Dialog

### Runde 1
**Adversary:** Greift Meldungstext, Tests und generierte Dateien an. Code reference: core/hooks/adversary_dialog.py:575. Kein Test prüft den alten Meldungstext (tests/test_ci_nachweis_444.py:1139 prüft nur "noch offen"); Phase-8-Sperre unverändert (core/hooks/workflow.py:3967); generierte Kopien konsistent. AC-1 bis AC-4 bewiesen, 88 Tests grün.
**Implementierer:** Bestätigt, keine Änderung nötig.

### Runde 2
**Adversary:** Befund F001 (HOCH, regression): core/commands/30-write-spec.md 5619 Byte über Budget 5500 (tests/test_commands_slim_674.py:24). Code reference: core/commands/30-write-spec.md:15.
**Implementierer:** Absatz auf eine Zeile gekürzt, 5496 Byte, sync_skills.py gelaufen; 93 Tests grün. Enge Nachprüfung: VERIFIED, `sync_skills.py --check` synchron.

Code reference: core/hooks/adversary_dialog.py:575
Code reference: core/commands/30-write-spec.md:15

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert, keine Vorbedingungen aus Fremdquellen.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:4fd923baef813d09558d619ed6566e12995fc5af05faa381a881c17cc91fbcad  core/commands/30-write-spec.md
- sha256:0a6d59e2b787f1708e5af9057083cf7fb82b028bf148e0aa56ae46a9f4d39b4a  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 3a35c9eb76ed0013e1179244fa0a74e0b2bc3619
- blob:78b6ec960c798b7feaa2cdc5e39fe70d26debbc6  core/commands/30-write-spec.md
- blob:5e0da86d0a2f2461a3996dcb310c5babb50de509  core/hooks/adversary_dialog.py
- fp:6befac9e70f30c82723818cda8709842e4c7dd7af491c79c28304d92c1b972d8  core/commands/30-write-spec.md
- fp:4443228ce5fdfdd51861b0860b6e5d7d339d60102a0620fa7f2a6b2d05d2e39a  core/hooks/adversary_dialog.py
