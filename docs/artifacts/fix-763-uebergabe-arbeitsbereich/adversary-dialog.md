# Adversary Dialog — fix-763-uebergabe-arbeitsbereich
Spec: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
Datum: 2026-12-06 15:23

## Checkliste
- [x] **AC-1:** Given `handoff --same --start` im Weg herdr, When die Sitzung gestartet wird, Then entsteht genau ein `workspace create` mit Titel `#N Titel` und kein `tab create`; scheitert es, folgt Tab, dann Split.
- [x] **AC-2:** Given drei aufeinanderfolgende Phasenübergaben, When die Aufräum-Läufe fertig sind, Then bleibt genau ein Arbeitsbereich mit einem Tab und einer Sitzung.
- [x] **AC-3:** Given ein Aufruf von `chain` oder `handoff --start` aus einem Teilagenten (Hook-Eingabe mit `agent_id`), When er ausgeführt wird, Then wird er von der Bash-Prüfung blockiert (Exit 2, Meldung wie #756); ohne `agent_id` startet er wie bisher.
- [x] **AC-4:** Given ein zweiter Aufruf für dieselbe Phase und denselben Folgebefehl, When er läuft, Then lautet die Ausgabe `already` und es gibt kein zweites `workspace create`.
- [x] **AC-5:** Given eine Auftragskopie `herdr-<alt>` mit totem Besitzer-Prozess und eine Sitzung in neuem Arbeitsbereich ohne eigene Kopie, When sie den Auftrag liest (`queue`, `NEXT`), Then übernimmt sie die verwaiste herdr-Kopie; eine herdr-Kopie mit lebendem Besitzer bleibt unberührt.

## Dialog

### Runde 1
**Adversary:** Beweise je AC gefordert und selbst gelesen/gelaufen (venv-pytest, 99 passed in den betroffenen Dateien).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:7055
  Evidence: `start_session(..., workspace=True)`; herdr_bridge.start_session (core/hooks/herdr_bridge.py:902-908) macht workspace create, danach Tab, dann Split. Tests test_three_same_handoffs_leave_one_workspace (Label `#547 Phasenwechsel`, kein tab create) und test_same_start_workspace_failure_falls_back gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:906
  Evidence: test_three_same_handoffs_leave_one_workspace: je Lauf workspace close nur des Vorgaenger-Arbeitsbereichs, am Ende ein Arbeitsbereich/Tab/Sitzung; test_chain_two_handoffs_then_next_issue_starts (756) schliesst nie eigene Sitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7031
  Evidence: Sperre kommt aus #756 (bash_gate); test_subagent_chain_or_handoff_start_starts_nothing (4 Faelle: Exit 2, Meldung) und test_main_session_chain_or_handoff_unchanged (ohne agent_id nicht geblockt) gruen. Auskunftsaufrufe (status, handoff --same) bleiben erlaubt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:7052
  Evidence: test_second_same_start_is_already_without_second_workspace: zweiter Aufruf STARTED=already, genau ein workspace create.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:3088
  Evidence: `_session_files` liest `*.json`; `_owner_process_alive` entscheidet ueber verwaist (hook_utils.py:3099). test_orphaned_herdr_copy_is_adopted_by_new_workspace (QUEUE=548) und test_live_herdr_copy_stays_untouched (unveraendert, QUEUE=none) gruen.
  Status: CONFIRMED

Angriffsversuche Runde 1:
- Lebende herdr-Kopie: wird nicht verschoben (Test + `_owner_process_alive`, hook_utils.py:3099).
- Regression `/clear`-Vorgaenger: `_auftrag_predecessor` filtert jetzt explizit `session-*` (hook_utils.py:3136), herdr-Kopien mit gleicher PID werden nicht faelschlich als Vorgaenger genommen. Eigener Probelauf (Scratchpad test_probe763.py::test_session_predecessor_unchanged): herdr-Kopie mit PID der Sitzung, session-Sitzung bekommt QUEUE=none, OWNER=session-new. Bestanden.
- Verwaiste herdr-Kopie bei mehreren lebenden Sitzungen: Probelauf test_orphan_multi_live: keine Uebernahme (`_other_live_session`, hook_utils.py:3205), nur Hinweis ALTAUFTRAG=548 mit Verweis auf `queue claim`. Bestanden.
- Stale herdr-Kopien alter Tage werden jetzt von der einzigen lebenden Sitzung uebernommen (frueher nur session-*). Entspricht Spec; siehe F001.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/hook_utils.py:3148
  Description: `_auftrag_orphans` zieht nun alle `herdr-*`-Kopien mit totem Besitzer als Kandidaten; bei einer einzigen lebenden Sitzung wird die neueste uebernommen, auch wenn sie von einer ganz anderen frueheren Aufgabe stammt.
  Spec requirement: AC-5 — verwaiste herdr-Kopie wird uebernommen
  Conflict: Kein Widerspruch; gleiche Semantik wie bei session-* (neueste zuerst). Nur Hinweis.
  Remediation: Keine noetig; kuenftig ggf. Alter begrenzen.

**Implementierer:** F001 ist beabsichtigt (Spec: "wie bisher session-*").

### Runde 2
**Adversary:** Gegenbeweis zu F001: Uebernahme erfolgt nur ohne eigene Kopie und ohne andere lebende Sitzung (hook_utils.py:3205, `_auftrag_source` hook_utils.py:3216); damit kein Eingriff in laufende Arbeit, die Altlast verhielt sich bei session-* identisch. Zusaetzlich: Testanpassungen in test_fix_756_kette.py setzen lebenden Besitzer (pid) fuer Fremdkopien, was die neue Semantik korrekt abbildet und AC-5 (lebend bleibt unberuehrt) mitprueft; keine Test-Abschwaechung gefunden. Doku/Version (4.42.0) nicht Gegenstand. Kein weiterer Befund.
**Implementierer:** Kein Aenderungsbedarf.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:705a8bb37bb64b839bc3e6b26168401abff2c41f15175923251447b0d9e7564e  core/hooks/herdr_bridge.py
- sha256:ac8bbbe2891af348c8461ddaaca54b7885709c30cd13c4393e8098f219aa328a  core/hooks/hook_utils.py
- sha256:896b0c9e5d9564a549b78bb292d7376cb784bd20e1c7d45e84d60583ae1f6dee  core/hooks/workflow.py

## Prüfbasis

- base: 36636427c6b2a6ef9682e491589a600835fa8a13
- blob:bf93485590974df645c1e88b3ad21a15a8aad1d4  core/hooks/herdr_bridge.py
- blob:93d78a8be66b0b1d7e8f275801a9c391fb4fdfab  core/hooks/hook_utils.py
- blob:c6195419f3269ed2610123876361121d8940f5bd  core/hooks/workflow.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_bridge.py
- fp:fdcf5066a99a36e170bb0e49bcdf8860d618479cea74571d6c742ab998777608  core/hooks/hook_utils.py
- fp:5c9a6723586a3c7d40ecf44844a8cbdf5855b0fc2b5ded8bc0e776b9c2b32cb7  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:705a8bb37bb64b839bc3e6b26168401abff2c41f15175923251447b0d9e7564e  core/hooks/herdr_bridge.py
- sha256:ac8bbbe2891af348c8461ddaaca54b7885709c30cd13c4393e8098f219aa328a  core/hooks/hook_utils.py
- sha256:896b0c9e5d9564a549b78bb292d7376cb784bd20e1c7d45e84d60583ae1f6dee  core/hooks/workflow.py

## Prüfbasis

- base: 36636427c6b2a6ef9682e491589a600835fa8a13
- blob:bf93485590974df645c1e88b3ad21a15a8aad1d4  core/hooks/herdr_bridge.py
- blob:93d78a8be66b0b1d7e8f275801a9c391fb4fdfab  core/hooks/hook_utils.py
- blob:c6195419f3269ed2610123876361121d8940f5bd  core/hooks/workflow.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_bridge.py
- fp:fdcf5066a99a36e170bb0e49bcdf8860d618479cea74571d6c742ab998777608  core/hooks/hook_utils.py
- fp:5c9a6723586a3c7d40ecf44844a8cbdf5855b0fc2b5ded8bc0e776b9c2b32cb7  core/hooks/workflow.py
