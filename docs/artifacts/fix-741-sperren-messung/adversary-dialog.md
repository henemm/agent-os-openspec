# Adversary Dialog — fix-741-sperren-messung
Spec: docs/specs/fast/fix-741-sperren-messung.md
Datum: 2026-12-06 13:00

## Checkliste
- [x] **AC-1:** Jede protokollierte Sperre aus einem Worktree steht zusätzlich im Protokoll des Haupt-Ordners; fremde Projektordner bleiben ausgenommen.
- [x] **AC-2:** Eine Sperre durch `agent_spawn_gate.py` erzeugt vor dem Abbruch einen Protokolleintrag mit dem Namen der Prüfung.
- [x] **AC-3:** Im Haupt-Ordner sind `workflow.py`-Aufrufe mit den Unterbefehlen queue, claim, status, context, resume, waiting, handoff, endstate, chain, start erlaubt, sofern keine Shell-Sonderzeichen vorkommen; alles andere bleibt gesperrt.
- [x] **AC-4:** `scripts/gate_audit.py` dedupliziert Ereignisse aus Haupt- und Worktree-Protokoll und gibt eine Tabelle „Rückbau-Kandidaten“ aus.

## Dialog

### Runde 1
**Adversary:** 23 Angriffsvarianten gegen die Haupt-Ordner-Ausnahme (`;`, `&&`, `|`, `&`, `>`, Backtick, Zeilenumbruch, Backslash, `python3 -c`, `-m pdb`, `VAR=x`, Unterbefehle `phase`/`complete`, Edit-Tool): alle blockiert. Erlaubt sind nur harmlose Argumente an das echte workflow.py (Glob, Tilde, Quotes). Code reference: core/hooks/session_singleton_guard.py:292
**Implementierer:** Metazeichen-Set plus `\r` und `$` reicht, Unterbefehlsliste fest (`_MAIN_WORKFLOW_SUBCOMMANDS`); Schreibwege je Wurzel in try/except. Code reference: core/hooks/hook_utils.py:1166, core/hooks/agent_spawn_gate.py:151

### Runde 2
**Adversary:** Deduplizierung nur mit Sekundenauflösung (F001, LOW, akzeptabel); Spawn-Gate-Eintrag steht vor `return 2` und ändert die Entscheidung nie; #295-Schutz: nur Projekte des Repos erreichen das Haupt-Protokoll. Code reference: scripts/gate_audit.py:66, tests/test_gate_event_log_worktree_280.py:1
**Implementierer:** F001 akzeptiert, Sitzungs-ID ist Teil des Schlüssels.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict

VERDICT: VERIFIED

## Belege
Code reference: core/hooks/hook_utils.py:1166
Code reference: core/hooks/agent_spawn_gate.py:151
Code reference: core/hooks/session_singleton_guard.py:292

## Geprüfte Dateien

- sha256:7f688c082028545133bf22e7a911a037495db89e353d49a9a056301962c6a044  core/hooks/agent_spawn_gate.py
- sha256:7354f27bc213743f1b468bfaaf5235492458097d9626bc12e7f0444b2efb9f94  core/hooks/hook_utils.py
- sha256:3e7c52819af85ec4e72f752ba0f4824e6a6bfbe726f227e8fbc84e6d469fc9af  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: e227cdcb47068b2507aad2a9a2eb62cc7553f4e6
- blob:ebeac3b22159237789d3ecbdd9f7a068719fed9b  core/hooks/agent_spawn_gate.py
- blob:cff5af8173efb0703288eee949b43550769616d3  core/hooks/hook_utils.py
- blob:7ebec9c8922bd0ddd527e58e08d4995b99ee7c1a  core/hooks/session_singleton_guard.py
- fp:0b2a5a7cc0dde290098d8f0d7c1091c7b36529ac5030b63ac7d061b5c72d0f30  core/hooks/agent_spawn_gate.py
- fp:b6808a8b0c1512b677ca841a22878b42664876ce67142576f28aa2ba6307049d  core/hooks/hook_utils.py
- fp:a5f6cbcad30727c70a2eb2970aef7f6faa85385a82a4b1f0d66026ff2ab439e6  core/hooks/session_singleton_guard.py
