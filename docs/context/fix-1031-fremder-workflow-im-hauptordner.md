# Context: #1031 Fremder Workflow im Haupt-Ordner

## Problem
Im Haupt-Ordner teilen sich alle Sitzungen den Zeiger auf den aktiven Workflow. Jede fremde Sitzung bekommt Pflicht-Schritt, Übergabe-Datei und herdr-Nummer eines anderen.

## Ursache (belegt)
- `core/hooks/hook_utils.py:2001` `resolve_active_workflow`: Haupt-Ordner-Zweig (2059–2074) liest `.claude/active_workflow`, dann `settings.local.json`, dann Env, ohne Besitzprüfung. #58 schützt nur Arbeitskopien.
- `core/hooks/workflow.py:2489` `_persist_env` (2515–2518) und `_set_active` (2475) schreiben in dieselben geteilten Dateien.
- Der Workflow-Zustand hat kein Besitzerfeld.
- Nachgestellt in der Intake-Sitzung am 2026-12-16 (Übergabe und Pflicht-Schritt von #1028).

## Betroffene Stellen
- Einblendung: `session_banner.py` (~509–591), `phase_listener.py` (345–353, 503–506, 555)
- Anzeige: `herdr_bridge.py` (361, 2097), `session_singleton_guard.py` (456–490)
- Gates (nutzen dieselbe Auflösung): edit_gate, bash_gate, tdd_enforcement, post_implementation_gate, agent_spawn_gate, qa_gate, post_bash
- Nachfolge: `handoff_file.py`, `workflow.py` cmd_handoff (8289, 8413), cmd_resume (6743)

## Vorhandene Bausteine
- `session_id` kommt bei Hooks im stdin-Payload an (`hook_utils.py:1008–1038`), in CLI-Aufrufen als `CLAUDE_CODE_SESSION_ID` (noch zu verifizieren).
- Registry `.claude/session-locks/<sid>.json`; Auftrags-Schlüssel `herdr-<WORKSPACE>` bzw. `session-<sid>` (`hook_utils.py:3093`, #613).

## Randbedingungen
- `/clear` wechselt die session_id; die Nachfolgerin muss den Workflow weiter bekommen (Akzeptanz 2), auch nach `handoff`.
- Sitzungen ohne session_id/herdr und Einzelsitzungs-Projekte dürfen nicht brechen.
- #58-Spec hat ein Besitzerfeld als YAGNI verworfen und Env als Priorität 3 im Haupt-Ordner behalten.

## Tests
`tests/test_workflow_resolution_consolidation.py` (kein Test mit zwei Sitzungen), dazu session_singleton_guard-, handoff_667-, feat_739-Tests.

## Nicht untersucht
Warum #1028 im Haupt-Ordner gestartet wurde; ob der Dirigent die falschen herdr-Angaben auswertet.

## Analysis

**Typ:** Bugfix, voller Prozess (Auflösung speist alle Gates). **Risiko:** mittel.

### Gemessen (2026-12-16)
- Hooks (SessionStart, UserPromptSubmit) erhalten `CLAUDE_CODE_SESSION_ID` und `CLAUDE_PID` im Environment, auch ohne herdr. `auftrag_owner_key()` (#613) ist damit in Hook und CLI gleich nutzbar.
- `settings.local.json` friert den fremden Namen zusätzlich als `OPENSPEC_ACTIVE_WORKFLOW` in jede neue Sitzung ein: auch Quelle 3 (env) ist verseucht, Datei-Schutz allein reicht nicht.
- `_handoff_same_start` (workflow.py:8194) schreibt den Vermerk `handed_over_panes` erst NACH `start_session`; der SessionStart der Nachfolgerin kann davor laufen. Nachfolgerin hat einen anderen Arbeitsbereich, also eine andere Kennung, kennt aber `OPENSPEC_HANDOFF_PREV_PANE`. Dieselbe Variable setzt auch das normale `handoff` (nächstes Issue), sie allein belegt also keine Weitergabe.

### Varianten
| | Weg | Bewertung |
|---|---|---|
| A (empfohlen) | Zeiger je Sitzung `.claude/active_workflows/<key>.json` (name, owner, pane), gemeinsamer Zeiger bleibt Rückfall mit Besitzprüfung | zwei Workflows im Haupt-Ordner stören sich nicht; Muster #613 |
| B | nur Besitzervermerk am gemeinsamen Zeiger | kleiner, aber zweiter `start` nimmt der ersten Sitzung ihren Workflow (Akzeptanz 2 verletzt) |
| C | `start` im Haupt-Ordner verbieten | bricht Einzelsitzungs-Projekte (#58-Zusage) |

A kippt die YAGNI-Entscheidung gegen ein Besitzerfeld aus der #58-Spec; die Worktree-Auflösung aus #58 bleibt unverändert.

### Auflösung im Haupt-Ordner (Variante A)
1. Eigener Zeiger (Kennung; sonst gleicher `CLAUDE_PID` = `/clear`), sofern der Workflow existiert.
2. Zeiger der Vorgängerin (`OPENSPEC_HANDOFF_PREV_PANE` = `pane` im Zeiger) nur mit Weitergabe-Vermerk, den `handoff --same --start` VOR dem Start setzt und bei Fehlstart zurücknimmt.
3. Bisherige Kette Datei → settings → env, je Kandidat geprüft: ohne Besitzer → gilt (Altbestand, export); Besitzer lebt und ist fremd → übersprungen; Besitzer tot → gilt nur ohne andere lebende Sitzung (wie #613).
4. Sitzung ohne Kennung: unverändert Kette wie heute.

Schreiben: `_persist_env` im Haupt-Ordner zusätzlich eigener Zeiger; Abschluss/Abbruch entfernt alle Zeiger auf diesen Namen und den gemeinsamen nur, wenn er diesen Namen trägt. `resume`/`switch` macht die Sitzung ausdrücklich zur Besitzerin.

### Umfang
`core/hooks/hook_utils.py`, `core/hooks/workflow.py`, `core/hooks/edit_gate.py` (Schutzliste), `setup.py` (Ignorierliste); ca. 150 Zeilen. Einblendung, herdr und Gates brauchen keine eigene Änderung, sie nutzen die Auflösung.

### Nachweis
Test mit echten Hook-Prozessen (`session_banner.py`, `phase_listener.py`, herdr-Attrappe) und zwei Sitzungskennungen im selben Ordner; danach echte Abnahmesitzung (Akzeptanz 4, erst nach Veröffentlichung).

### Gegenprüfung (Plan-Agent) und Entscheidungen
- Übernommen: Zeiger auf den archivierten Namen werden auch bei `clear_active=False` entfernt (`_finalize_archive`, workflow.py:5779). Gemeinsamer Zeiger wird an allen drei Räumstellen (5797, 5856, `_clear_shared_env` 2556) nur gelöscht, wenn er diesen Namen trägt.
- Übernommen: Neustart ohne herdr (neue Sitzungs- und Prozess-ID) bei anderer lebender Sitzung: kein automatischer Workflow, Wiedereinstieg über `resume` (wie #613). Gehört als Zusage in die Spec.
- Verworfen: gemeinsamen Zeiger bei vorhandener Kennung gar nicht mehr lesen. Spart Code, bricht aber Neustart in Einzelsitzungs-Projekten und den `export`-Weg.
- Verworfen: Existenzprüfung für jede Quelle. Ändert die heutige FATAL-Meldung und gehört nicht zum Fehler; sie gilt nur für den neuen eigenen Zeiger.
- Umfang korrigiert: ca. 200 Zeilen, Grenze 250; bei absehbarer Überschreitung anhalten.
- Offen für RED: Testaufrufe, die `start` mit einer Kennung und Hooks mit einer anderen aufrufen; `test_hook_budget_740.py`.
