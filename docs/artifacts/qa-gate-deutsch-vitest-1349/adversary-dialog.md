# Adversary Dialog — qa-gate-deutsch-vitest-1349
Spec: docs/specs/fast/qa-gate-deutsch-vitest-1349.md
Datum: 2026-12-21 22:00

## Checkliste
- [x] **AC-1:** Eine Ausgabe mit `Selbsttest: 14 ok, 0 Fehler` bzw. `41 Prüfungen bestanden, 0 fehlgeschlagen` gilt als grün.
- [x] **AC-2:** Deutsche Ausgabe mit `2 fehlgeschlagen` oder `3 Fehler` (Zahl > 0) gilt nie als grün, auch neben einer grünen Zeile.
- [x] **AC-3:** Vitest `Test Files  52 passed | 1 skipped (53)` / `Tests  208 passed | 1 skipped (209)` gilt als grün; `Test Files  1 failed | 2 passed` oder `Tests  2 failed` als rot.
- [x] **AC-4:** Im `--run`-Modus bleibt ein Lauf mit Exit-Code ≠ 0 rot, auch bei grüner deutscher Schlusszeile.
- [x] **AC-5:** Steht in der registrierten Testausgabe selbst eine Zeile `exit N` mit N ungleich 0, gilt die Ausgabe nie als grün, auch neben grüner Schlusszeile; `exit 0` allein macht nichts grün.
- [x] **AC-6:** Bestehendes Verhalten bleibt: pytest, unittest, node, go, cargo, Swift unverändert; Text ohne Ergebniszeile bleibt „nicht erkannt".

## Dialog

### Runde 1
**Adversary:** BROKEN. F001 HIGH (AC-2): `Fehler: 3`, `2 Tests fehlgeschlagen`, `3 nicht ok`, `Traceback` neben `14 ok, 0 Fehler` gelten als grün. F002 HIGH (AC-5): `exit status 1`, `[exit 1]`, `Exit-Code: 1` bleiben grün. F003 MEDIUM: Vitest-Regex nur mit 2 Leerzeichen, `Errors  2` ignoriert. F004 MEDIUM: Freitext ohne Testwort wird grün.
Code reference: core/hooks/qa_gate.py:380-404
**Implementierer:** `_evaluate_summary` neu: exit-Muster ohne Zeilenanker (exit/exit code/status/returncode/rc), Fehler-Label und Zahl-Varianten, `nicht ok/bestanden`, Traceback, FAILED-Zeile, Vitest `\s+` und Errors/Unhandled; Grün nur in den letzten 3 nichtleeren Zeilen mit Testwort. Tests erweitert.

### Runde 2
**Adversary:** VERIFIED. F001-F004 behoben, Regression gegen main bei pytest/go/cargo/Text ohne Befund; Rest-Risiken LOW (z. B. `Segmentation fault` ohne Zahl). Code reference: core/hooks/qa_gate.py:380-410
**Implementierer:** Danach zusätzlich `Fehler 3` und `exit_code`/`rc`/`returncode` als Rotformen aufgenommen (Tests 182 grün); englisches `N failed` bewusst nicht (bestehende Tests zitieren es außerhalb der Summary).

### Nachtrag nach VERIFIED (kein neuer Adversary-Lauf, Limit)
**Implementierer:** Volllauf (9181 Tests) deckte zwei Meldungstexte bestehender pytest-Tests auf; die FAILED-Zeilen-Regel wurde entfernt, `failed: N` bleibt rot. Code reference: core/hooks/qa_gate.py:380-410. Alle 182 qa_gate/auto-green-Tests und der Volllauf grün.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:a99ee9d9976b63ba9887cd0dd1dda9def86e469b4e7f774a0c0ef3da6c817c74  core/hooks/qa_gate.py

## Prüfbasis

- base: a0bda7a5a03bfedbba18fd7a5c6497bf8816984a
- blob:85ae3ed7b078504a8323b83df456e4a3d07cfc54  core/hooks/qa_gate.py
- fp:db08ff3dc71c59d8cfb0ff86cfc5368b77dddc4d075866654e600f5ad0ca2fe8  core/hooks/qa_gate.py

## Geprüfte Dateien

- sha256:5ba55dbe0266cf0c92937ce36008ea3e2da307192f56b741b4a116cec47220f7  core/hooks/qa_gate.py

## Prüfbasis

- base: 64d9b1598fb26abaaa26129abf15c20e4c56a066
- blob:1826718325ff5ea1707e895d936b08c3c7bb7396  core/hooks/qa_gate.py
- fp:e7b707ad95e1f92fdc6fb5b6609bcb5eab7d82e3bc411feeed7862b520f97da1  core/hooks/qa_gate.py
