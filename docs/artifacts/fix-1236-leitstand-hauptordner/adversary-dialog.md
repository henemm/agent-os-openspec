# Adversary Dialog — fix-1236-leitstand-hauptordner
Spec: docs/specs/fast/leitstand-hauptordner-1236.md
Datum: 2026-12-18

## Checkliste
- [x] **AC-1:** leitstand ohne agent_id im Hauptordner -> Exit 0 (PROVEN)
- [x] **AC-2:** ohne agent_type Bash/Edit/Write -> Exit 2 (PROVEN)
- [x] **AC-3:** anderer agent_type / Plugin-Name / leitstand mit agent_id -> Exit 2 (PROVEN)
- [x] **AC-4:** Heartbeat vor der Ausnahme (PROVEN)

## Dialog

### Runde 1
**Adversary:** Suite: `pytest -q tests/test_session_singleton_guard.py` = 126 passed. Tests 1750-1800 decken AC-1..AC-4 ab. Echter Hook-Aufruf (`session_singleton_guard.py guard`, stdin-JSON, frisches Git-Repo als cwd, isoliertes HOME, CLAUDE_CODE_REMOTE ungesetzt): leitstand ohne agent_id -> rc=0 fuer Bash, Edit und Write; gleiche Eingabe ohne agent_type -> rc=2 fuer alle drei.
**Implementierer:** Ausnahme steht in _do_guard nach Heartbeat und Cloud-Pruefung.

### Runde 2
**Adversary:** Randfaelle per stdin: "Leitstand" -> 2, " leitstand" -> 2, agent_type null -> 2, agent_type als Liste ["leitstand"] -> 2 (kein Absturz, kein Fail-open), leitstand+agent_id "" -> 0, agent_id null -> 0, agent_id "a1" -> 2. Alle wie spezifiziert. Reihenfolge: _heartbeat (Z.752) steht vor der Ausnahme (Z.763). Der Heartbeat-Test mockt _heartbeat; Dateischreiben im echten Lauf nicht separat belegt (Registry-Pfad im isolierten HOME nicht gefunden), Code-Reihenfolge ist eindeutig.
**Implementierer:** keine Einwaende.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/session_singleton_guard.py:763
  Evidence: exakt "leitstand" und kein/leeres agent_id -> sys.exit(0); echter Hook-Lauf rc=0
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/session_singleton_guard.py:763
  Evidence: ohne agent_type greift die Ausnahme nicht; echter Hook-Lauf Bash/Edit/Write rc=2
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/session_singleton_guard.py:763
  Evidence: Gleichheit exakt; Plugin-Name, Gross-/Leerzeichenvarianten, agent_id gesetzt -> rc=2
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/session_singleton_guard.py:752
  Evidence: _heartbeat vor Cloud- und Leitstand-Ausnahme; Test test_leitstand_heartbeat_written_before_exemption
  Status: CONFIRMED

## Verdict

VERDICT: VERIFIED
Kurzgrund: 126 Tests gruen, AC-1..4 durch Tests und echte Hook-Aufrufe belegt, Randfaelle sperren korrekt.

## Geprüfte Dateien

- sha256:d8c2b5b1b84d8e892cf545184eb4fc19621267ae5137f71751bcd6f94c15a67a  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 19ea8fd0f0f45df88eee38f939d06ead581e03f2
- blob:516766cc4332de83fa9481253d1f29ac6c232af5  core/hooks/session_singleton_guard.py
- fp:f2f4fe75cb6ba11a11a3405a7ec5ce612bf0f4debe54f480984ae3755ba0dbc8  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:d8c2b5b1b84d8e892cf545184eb4fc19621267ae5137f71751bcd6f94c15a67a  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 19ea8fd0f0f45df88eee38f939d06ead581e03f2
- blob:516766cc4332de83fa9481253d1f29ac6c232af5  core/hooks/session_singleton_guard.py
- fp:f2f4fe75cb6ba11a11a3405a7ec5ce612bf0f4debe54f480984ae3755ba0dbc8  core/hooks/session_singleton_guard.py
