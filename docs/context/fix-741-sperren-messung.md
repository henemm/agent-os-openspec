# Kontext: #741 Sperren-Messung vervollständigen (Epic #734, C)

## Befunde aus der Code- und Datenlage (2026-12-06)

1. **Fast alle Sperren protokollieren bereits.** `hook_utils.block()` ruft `_log_gate_event_for_block`; `edit_gate`, `bash_gate`, `tdd_enforcement`, `klartext_gate`, `footer_gate`, `mention_guard`, `skill_gate` laufen darüber. Die Annahme im Issue („edit_gate/bash_gate-Kernprüfungen fehlen“) stimmt nicht.
2. **Echte Lücke Nr. 1: Speicherort.** `_gate_events_root()` (hook_utils.py ~1143) schreibt in den eigenen Worktree. Worktrees werden nach der Arbeit entfernt, das Protokoll geht mit. `gate_audit.py` auf die Haupt-Ordner-Logs: 142 Blockaden (agent-os-openspec + gregor_zwanzig). Auf die noch vorhandenen Worktrees mitgerechnet: **721** — die Messung sieht nur einen Bruchteil. Verteilung (721): bash_gate 469, session_singleton_guard 139, edit_gate 67, secret_egress_guard 39, klartext_gate 6, secrets_guard 1.
3. **Echte Lücke Nr. 2: `agent_spawn_gate.py`** (Adversary-Limit) beendet mit `return 2` und `print`, ohne Protokoll (Zeile ~152). Weitere Exit-2-Pfade mit eigener Ausgabe: `secret_egress_guard` (549, 591, loggt selbst), `worktree_write_guard` (loggt selbst), `workflow.py` ~2597 (loggt selbst), `session_singleton_guard` (loggt selbst).
4. **Worktree-Pflicht (139 Blockaden, 128 Sitzungen):** `_do_guard` lässt nur `EnterWorktree` und exakt `session_singleton_guard.py sync-main` durch. Alles andere im Haupt-Ordner (Bash/Edit/Write/Task/Agent) ist gesperrt, auch `python3 …/workflow.py queue add …` (Beispiel: diese Sitzung beim Start; Stichprobe 5.12.: `queue add 3760`). Das ist der Befund aus dem Issue-Titel. `workflow.py queue add/claim/status/context/handoff` sind Framework-Befehle der Sitzungsverwaltung; sie schreiben nur Zustandsdateien, keinen Projektcode.
5. **Zweitgrößte Quelle: `bash_gate` „Direct state file manipulation“ (296)** und „Branch hinter main“ (50), „Adversary-Dialog nicht versioniert“ (48): Rückbau-Kandidaten, brauchen Einstufung „zu Recht / Fehlalarm“.

## Betroffene Dateien
- `core/hooks/hook_utils.py` (`_gate_events_root`, `log_gate_event`)
- `core/hooks/agent_spawn_gate.py`
- `core/hooks/session_singleton_guard.py` (`_do_guard`, Ausnahmen)
- `scripts/gate_audit.py` (Auswertung je Prüfung, Tabelle je Rückbau-Kandidat)
- Tests: `tests/` (bestehende `test_*gate_event*`/singleton-Tests)

## Ähnliche Lösungen
- Ausnahme `sync-main` in `_is_sync_main_command` (exakter Befehl, kein Präfix-Match, keine Shell-Metazeichen): Vorlage für eine enge Ausnahme für `workflow.py`.
- `post_implementation_gate`, `claude_md_protection` loggen mit `log_gate_event(hook=…)`.

## Risiken
- Worktree-Pflicht ist Sicherheits-/Isolations-Gate: Ausnahme darf kein Schreiben von Projektcode im Haupt-Ordner erlauben (nur feste Unterbefehle von `workflow.py`, keine Metazeichen, Skript nur aus Plugin-/Hook-Ordner).
- Protokoll im Haupt-Ordner: parallele Schreiber (kurze Zeilen, `O_APPEND`, atomar genug); Tests mit `tmp_path`-Projekt dürfen das echte Log nicht verfälschen (#295 bleibt).
- Teil 3 des Issues (Tabelle je Rückbau-Kandidat als Kommentar an #734) ist Auswertung, kein Code: aus den gesammelten Worktree-Logs mit `gate_audit.py`.

## Analysis (2026-12-06)

Ansatz (Fast Track, drei Änderungen + Auswertung):
1. **Speicherort:** `_gate_events_root()` schreibt zusätzlich (oder stattdessen) ins Haupt-Repo-Protokoll, damit Worktree-Entfernung keine Messdaten vernichtet. Empfehlung: Zeile weiter im Worktree-Log UND im Haupt-Ordner-Log anhängen (ein `open(..., "a")` je Zeile, kurze Zeilen → atomar genug). #295-Schutz (fremdes Projekt → nicht ins echte Log) bleibt: Haupt-Pfad nur, wenn Projekt zum Repo gehört.
2. **Lücke agent_spawn_gate:** vor `return 2` `log_gate_event(hook="agent_spawn_gate", …)`.
3. **Worktree-Pflicht-Ausnahme:** `_is_workflow_command()` analog `_is_sync_main_command`: Bash, keine Shell-Metazeichen, `python3 <…/workflow.py> <Unterbefehl>` mit fester Liste (queue, claim, status, context, resume, waiting, handoff, endstate, chain, start-lesend…), Skript muss Plugin-/Hook-Ordner-`workflow.py` sein. Keine freien Befehle.
4. **Auswertung:** `gate_audit.py` um Haupt-Ordner + Worktree-Logs und Tabelle je Rückbau-Kandidat erweitern; Ergebnis als Kommentar an #734 (Teil 3, kein Code in Produktion).

Risiko: Mittel-niedrig (Isolations-Gate berührt; Ausnahme eng, per Tests belegt: workflow.py-Unterbefehle erlaubt, `workflow.py x; rm`, fremdes Skript, Edit/Write weiter gesperrt).
Reihenfolge: Tests (1–3) → Umsetzung → gate_audit → Kommentar an #734. Plan-Agent bewusst weggelassen (Fast Track, Befund eindeutig).
