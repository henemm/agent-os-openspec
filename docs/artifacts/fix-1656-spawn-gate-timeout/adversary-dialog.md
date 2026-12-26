# Adversary Dialog — fix-1656-spawn-gate-timeout
Spec: docs/specs/fast/spawn-gate-timeout-1656.md
Datum: 2026-12-26 09:28

## Checkliste
- [x] **AC-1:** Given die Hook-Registrierung in `hooks/hooks.json` / When der Eintrag für `agent_spawn_gate.py` gelesen wird / Then beträgt seine Zeitgrenze 30 Sekunden. — Beleg: "timeout": 30 am einzigen Eintrag für agent_spawn_gate.py
- [x] **AC-2:** Given die interne Kappe `RECORD_TIMEOUT_S` des Zähl-Unterprozesses / When sie mit der Zeitgrenze des Hooks verglichen wird / Then bleiben nach der Kappe mindestens 20 Sekunden Reserve für Start und Prüfung des Hooks. — Beleg: RECORD_TIMEOUT_S = 3, Reserve 30 - 3 = 27 s

## Dialog

### Runde 1
**Adversary:** Beweise, dass der Eintrag von agent_spawn_gate.py 30 s hat (AC-1), dass nach der Zählkappe mindestens 20 s bleiben (AC-2) und dass die Tests bei falschen Werten rot werden.
**Implementierer:** hooks/hooks.json: Matcher Agent|Task, timeout 30, genau ein Eintrag (jq über alle PreToolUse-Einträge). RECORD_TIMEOUT_S = 3, Reserve 27 s. Volllauf über qa_gate.py --run --timeout 1500: 8882 passed, 4 skipped. Mutationen: Kappe 11 macht AC-2 rot; Kappe 10 (Reserve genau 20) bleibt grün; Zeitgrenze 29 bei Kappe 10 macht AC-1 und AC-2 rot. Die Mutationen liefen wegen eines gescheiterten cd versehentlich im Worktree und wurden per git checkout zurückgesetzt; der gültige Volllauf startete danach.
Confirmation:
  AC: AC-1
  Code reference: hooks/hooks.json:137
  Evidence: "timeout": 30 am einzigen Eintrag für agent_spawn_gate.py; tests/test_spawn_gate_timeout_1656.py grün, bei 29 rot.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/agent_spawn_gate.py:48
  Evidence: RECORD_TIMEOUT_S = 3, Reserve 30 - 3 = 27 s (mindestens 20); Test bei Kappe 11 rot, bei 10 grün.
  Status: CONFIRMED
Code reference: tests/test_spawn_gate_timeout_1656.py:27

### Runde 2
**Adversary:** Zweiter Angriff: Hält die Grenze unter Last wirklich, ist die Cloud-Registrierung gleich, bleibt das Zählverhalten, und läuft ein anderer Hook beim Agentenstart weiter in 5 s?
**Implementierer:** load_measure.py selbst wiederholt (ein Kern, bis 64 Schleifen): höchstens 7,24 s, Exit 0, weit unter 30 s; ab 32 Schleifen über der alten Grenze. Am Hook-Code keine Änderung (git diff). .claude/settings.json ebenfalls 30, Gleichheit verlangt tests/test_cloud_hooks_520.py:73 (im Volllauf grün). Gemessen wurde nur der Start eines developer-agent, nicht der Prüfer-Start mit Nachprüfungs-Abfrage.
Code reference: .claude/settings.json:147
Code reference: changes/1656-spawn-gate-timeout.md:4
Code reference: tests/test_cloud_hooks_520.py:73

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: hooks/hooks.json:57
  Description: secret_egress_guard.py gilt für jedes Werkzeug, auch Agent, und hat weiter 5 s. Gemessen auf einem Kern neben 64 Endlosschleifen: 5,02 s (48 Schleifen: 3,63 s); session_singleton_guard.py guard: 3,98 s.
  Spec requirement: außerhalb AC-1/AC-2 (Scope nennt nur agent_spawn_gate.py)
  Conflict: Kein Bruch der Spec; bei extremer Last kann ein Start weiter an einem anderen 5-s-Hook scheitern.
  Remediation: Eigenes Issue für die Zeitgrenzen der Hooks ohne Matcher.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/agent_spawn_gate.py:132
  Description: Ab 24 Schleifen reißt der Zähl-Unterprozess die 3-s-Kappe; der Start läuft durch, wird aber nicht gezählt (Spalte gezaehlt: nein).
  Spec requirement: "Zählverhalten unverändert"
  Conflict: Bestehendes Verhalten, nicht durch diese Änderung verursacht.
  Remediation: Kein Handlungsbedarf in diesem Issue.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1 und AC-2 belegt, 8882 passed, 4 skipped, 0 failed. F001 und F002 liegen außerhalb der Spec und blockieren nicht.

## Geprüfte Dateien

- sha256:0de6c324fa3f3a9ff76537968042d1132d36b9de063139ca4399e6de82576d50  .claude/settings.json
- sha256:eb87753e03fbd366dfcbecfaf21f83f62b5788448f75a9bddce8b257b902b0c4  changes/1656-spawn-gate-timeout.md
- sha256:b418f28684509bc468b732a5c155a378557b7aec66fc8c3d3ae318e443f9f473  core/hooks/agent_spawn_gate.py
- sha256:616d0d6d70affe2ba8d2cb9b388fd6977e758246e10847b0fbe8dbbba26a7d70  hooks/hooks.json
- sha256:c8c5d89b2323f35a4ffd96fb3ccb5e26c1fd054a9ca8a956d3ecf7bc485db557  tests/test_cloud_hooks_520.py
- sha256:f284bd53d34e6f8df8f9d7722f56372f579dfa04d261987e618ea3b95ba2df9e  tests/test_spawn_gate_timeout_1656.py

## Prüfbasis

- base: dda7b25a205f38e4065fd1da8dd78c20ec11f331
- blob:d1c19990e305352831b3e53bd89a5170c24ec3c2  .claude/settings.json
- blob:e540d922ceb726c2e4628785434491c17d74b77a  changes/1656-spawn-gate-timeout.md
- blob:71a8275a7f1428a1519136d2dc218398757f4d5b  core/hooks/agent_spawn_gate.py
- blob:c93dfffe6443ea421e326b9c66f2a73cc2ac23e1  hooks/hooks.json
- blob:104380363580334e394a5e0af4130c28a55e2354  tests/test_cloud_hooks_520.py
- blob:65f60a10bb4c53ce5ff86663dd05b40bf6f807aa  tests/test_spawn_gate_timeout_1656.py
- fp:694cf04923b4b88cc6edce98cbd50f04833d0c67c786bfb633f320f139af2ada  .claude/settings.json
- fp:fcfa448a6a4e654b19869393f470ff35cd8bdb5b3859b5776e0d40bd3a06f93c  changes/1656-spawn-gate-timeout.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/agent_spawn_gate.py
- fp:694cf04923b4b88cc6edce98cbd50f04833d0c67c786bfb633f320f139af2ada  hooks/hooks.json
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  tests/test_cloud_hooks_520.py
- fp:ab8093fd3b26a2cce5bc2c3cd0bd642b79045a445a83f17a79f7a1907cd4baf3  tests/test_spawn_gate_timeout_1656.py
