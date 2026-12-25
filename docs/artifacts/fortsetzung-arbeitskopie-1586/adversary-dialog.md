# Adversary Dialog — fortsetzung-arbeitskopie-1586
Spec: docs/specs/fast/fortsetzung-arbeitskopie-1586.md
Datum: 2026-12-25 01:09

## Checkliste
- [x] **AC-1:** Given ein aktiver Workflow, dessen Sitzung in einer Arbeitskopie läuft / When `handoff_clear_prompt` den Fortsetzungsauftrag erzeugt / Then ist Schritt 1 der Wechsel per `EnterWorktree` mit dem Pfad der Arbeitskopie, vor dem Lesen des Stands mit `workflow.py resume`.
- [x] **AC-2:** Given ein Workflow im Hauptordner (keine Arbeitskopie) / When der Auftrag erzeugt wird / Then bleibt er wortgleich wie bisher, ohne `EnterWorktree`-Schritt.
- [x] **AC-3:** Given `handoff_same_prompt` ohne `worktree`-Argument (alle bisherigen Aufrufer) / When er aufgerufen wird / Then ist die Ausgabe unverändert.

## Dialog

### Runde 1
**Adversary:** Prüft AC-1 bis AC-3 und Randfälle von `_clear_worktree_path`.
- AC-1 bewiesen.
Code reference: core/hooks/workflow.py:8607 (`steps.insert(0, ...)` setzt EnterWorktree vor `resume`), core/hooks/workflow.py:9012 (`worktree=_clear_worktree_path()`).
- AC-2 bewiesen.
Code reference: core/hooks/workflow.py:8992 (Hauptordner ergibt None, `if worktree:` fügt nichts ein).
- AC-3 bewiesen.
Code reference: core/hooks/workflow.py:8590 (Default None; Aufrufer 8971 und 9140 unverändert).
- Randfälle: git-Fehler ergibt None.
Code reference: core/hooks/workflow.py:8584.
- Befund LOW: Arbeitskopie außerhalb von `.claude/worktrees/` bekommt keinen Schritt; im Scope der Spec.
**Implementierer:** 120 Tests bestanden; Befund LOW im Scope, keine Änderung.

### Runde 2
**Adversary:** (Bericht des implementation-validator, echter Aufruf ohne gepatchte Helfer) Schritt 1 des echten Prompts im Worktree lautet EnterWorktree mit dem Pfad der Arbeitskopie, danach `waiting --clear`, `resume`, nächster Befehl. Hauptordner: `_clear_worktree_path()` liefert None; `handoff_same_prompt(..., worktree=None)` und Aufruf ohne Parameter sind wortgleich. Pfad mit Leerzeichen bleibt unverändert. Fehlerfälle werfen nie, es fehlt nur der EnterWorktree-Schritt.
Code reference: core/hooks/workflow.py:8606
Code reference: core/hooks/workflow.py:9013
Code reference: core/hooks/workflow.py:8992
Nicht Ende-zu-Ende erzeugt: voller Hauptordner-Prompt (kein aktiver Workflow im Temp-Repo); Wortgleichheit über Parametervergleich belegt.
**Implementierer:** Keine Änderung nötig.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:f81c0dafc1ae26d195c6c48a3b5141b390f0ef369c8acc28980df9a8541f4d84  core/hooks/workflow.py

## Prüfbasis

- base: c56c09520d54af8f54bebc3425e2b55ccbf1b448
- blob:707469d395d5c76800f154f928b714b99d53ad2a  core/hooks/workflow.py
- fp:47d5079b6ba651a5c52a722899a4c3cf2404cd7360ec3cb38f772e65df8d4498  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:f81c0dafc1ae26d195c6c48a3b5141b390f0ef369c8acc28980df9a8541f4d84  core/hooks/workflow.py

## Prüfbasis

- base: c56c09520d54af8f54bebc3425e2b55ccbf1b448
- blob:707469d395d5c76800f154f928b714b99d53ad2a  core/hooks/workflow.py
- fp:47d5079b6ba651a5c52a722899a4c3cf2404cd7360ec3cb38f772e65df8d4498  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:f81c0dafc1ae26d195c6c48a3b5141b390f0ef369c8acc28980df9a8541f4d84  core/hooks/workflow.py

## Prüfbasis

- base: c56c09520d54af8f54bebc3425e2b55ccbf1b448
- blob:707469d395d5c76800f154f928b714b99d53ad2a  core/hooks/workflow.py
- fp:47d5079b6ba651a5c52a722899a4c3cf2404cd7360ec3cb38f772e65df8d4498  core/hooks/workflow.py
