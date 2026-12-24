# Adversary Dialog — py-testdateien-gate-1519
Spec: docs/specs/fast/fix-1519-python-testdateien-gate.md
Datum: 2026-12-24 07:45

## Checkliste
- [x] **AC-1:** `test_parser.py` und `pkg/personal/test_x.py` sowie `pkg/x_test.py` gelten als Testdatei und sind nicht gated.
- [x] **AC-2:** `modules/ios-swiftui/hooks/test_lock_guard.py` und `core/hooks/x_test.py` bleiben gated Code.
- [x] **AC-3:** `contest.py`, `latest.py`, `testing.py` bleiben gated Code; bestehende Go/JS-Fälle bleiben grün.

## Dialog

### Runde 1
**Adversary:** 21 Pfadvarianten gegen is_colocated_test_file (Code reference: core/hooks/hook_utils.py:1633). Testdatei: test_parser.py, pkg/personal/test_x.py, pkg/x_test.py. Code bleibt: modules/ios-swiftui/hooks/test_lock_guard.py, core/hooks/x_test.py, Backslash-Pfad, hooks.py, contest.py, latest.py, testing.py, test_.py, _test.py, TEST_x.py.
**Implementierer:** Hook-Ordner-Ausnahme komponentenweise (hook_utils.py:1633); Muster verlangen test_ plus Zeichen, case-sensitiv (Code reference: tests/test_test_file_patterns_335.py).

### Runde 2
**Adversary:** Kann test_*.py in core/hooks oder .claude/hooks Gate-Code ändern?
**Implementierer:** Nein. Infrastruktur-Prüfung (Code reference: core/hooks/edit_gate.py:1106) läuft vor der Testdatei-Freigabe (Code reference: core/hooks/edit_gate.py:1130); .claude/hooks/test_x.py liefert BLOCKED. F001 (LOW): Schreibweise `Hooks` ist case-sensitiv, in der Infrastruktur-Prüfung schon vorher so; nicht blockierend, außerhalb Scope.

Code reference: core/hooks/hook_utils.py:1627
Code reference: core/hooks/edit_gate.py:1130

## Herkunft der Vorbedingungen

Nicht anwendbar: reine Namensmuster-Prüfung ohne Vorbedingungen aus Fremdsystemen.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:061220d0382a083a16fd8b05895ff22e46bf44c1d12c1cc17cd0e3395641b02c  core/hooks/edit_gate.py
- sha256:9d5240dd0e21cdf02af9545def0647c79ca97dfd6b9b698f09ddb2d7958acd67  core/hooks/hook_utils.py

## Prüfbasis

- base: 06498b10c848cd8aa9757142e9b74c601b685056
- blob:53cee03ddbe32ee86828430eb5610096d5e0a307  core/hooks/edit_gate.py
- blob:c791d0396862cd33a57cd63a54e1e56f19e011fc  core/hooks/hook_utils.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/edit_gate.py
- fp:1260650bef1ec20da786af2169b8516f999893ae6a9729cb3f9942039b4c4493  core/hooks/hook_utils.py
