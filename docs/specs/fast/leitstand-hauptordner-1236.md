# Fast Track: Leitstand-Sitzungen im Hauptordner von der Worktree-Pflicht ausnehmen (#1236)

## Problem

Die Worktree-Regel (`core/hooks/session_singleton_guard.py`) kennt die Rolle Leitstand nicht. Eine Leitstand-Sitzung (Agent `leitstand`, #1208) im Hauptordner wird bei jedem Bash-Befehl gesperrt, auch bei reinem Nachsehen (`hc ls`). EnterWorktree fehlt dem Agenten absichtlich. Einziger Ausweg war ein Override des PO.

Gemessen (claude -p, PreToolUse-Hook): Bei `claude --agents <json> --agent leitstand` trägt die Hook-Eingabe `agent_type = "leitstand"` und keine `agent_id`; eine normale Sitzung hat beides nicht. Teilagenten tragen laut Hook-Doku eine `agent_id`; Plugin-Agenten heißen `agent-os-openspec:leitstand`.

Das ist ein Rückbau einer Sperre im Sinne von „Flow vor Abwehr“ (#734), keine neue Sperre.

## Scope

- `core/hooks/session_singleton_guard.py`: in `_do_guard` direkt nach der Cloud-Ausnahme beenden mit Exit 0, wenn `agent_type` exakt `leitstand` ist und `agent_id` fehlt oder leer ist.
- `tests/test_session_singleton_guard.py`: Tests für die Ausnahme und die weiter geltende Sperre.
- `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md`: Ausnahme beschreiben; CHANGELOG; Versions-Bump.
- **Nicht enthalten:** Herdr-Label als Erkennung (verworfen: wird erst per Bash gesetzt, das ist gesperrt); Teilagenten-Erkennung über den Namen.

## Definition of Done

Eine Leitstand-Sitzung im Hauptordner führt `hc ls` und `gh issue create` ohne Override aus. Eine normale Sitzung im Hauptordner wird weiter auf einen Worktree verwiesen. Version veröffentlicht und auf dem MacBook Pro aktiv.

## Acceptance Criteria

- **AC-1:** Given eine Hook-Eingabe mit `agent_type` `leitstand` und ohne `agent_id` im Hauptordner, When das Werkzeug Bash mit `hc ls` oder `gh issue create` aufgerufen wird, Then beendet der Guard mit Exit 0 ohne Override-Token.
- **AC-2:** Given eine Hook-Eingabe ohne `agent_type` im Hauptordner, When Bash, Edit oder Write aufgerufen wird, Then bleibt der Guard bei Exit 2 mit der Worktree-Meldung.
- **AC-3:** Given ein anderer `agent_type` (etwa `developer-agent` oder `agent-os-openspec:leitstand`) oder `leitstand` mit gesetzter `agent_id` (Teilagent), When im Hauptordner geschrieben wird, Then bleibt der Guard bei Exit 2.
- **AC-4:** Given eine Leitstand-Sitzung, When der Guard läuft, Then wird der Heartbeat der Sitzung weiterhin vor der Ausnahme geschrieben, damit die Sitzung in der Registrierung sichtbar bleibt.

## Test Plan

Automatisierte Tests in `tests/test_session_singleton_guard.py` über `_run_guard` (Hauptordner-Fixture wie bei den bestehenden Sperr-Tests): Leitstand + `hc ls` und `gh issue create` → Exit 0 (AC-1); ohne `agent_type` Bash/Edit/Write → Exit 2 (AC-2); `developer-agent`, `agent-os-openspec:leitstand`, `leitstand` mit `agent_id` → Exit 2 (AC-3); Heartbeat-Datei der Sitzung existiert nach dem Leitstand-Lauf (AC-4). Zuerst rot, dann grün; danach `pytest -n 4` über die Hook-Tests.
