# Adversary Dialog — fix-763-uebergabe-arbeitsbereich
Spec: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
Datum: 2026-12-06 14:16

## Checkliste
- [x] **AC-1:** Given `handoff --same --start` im Weg herdr, When die Sitzung gestartet wird, Then entsteht genau ein `workspace create` mit Titel `#N Titel` und kein `tab create`; scheitert es, folgt Tab, dann Split.
- [x] **AC-2:** Given drei aufeinanderfolgende Phasenübergaben, When die Aufräum-Läufe fertig sind, Then bleibt genau ein Arbeitsbereich mit einem Tab und einer Sitzung.
- [x] **AC-3:** Given ein Aufruf von `chain` oder `handoff --start` aus einem Teilagenten (Hook-Eingabe mit `agent_id`), When er ausgeführt wird, Then startet nichts (`STARTED=no`, `REASON=Teilagent`); ohne `agent_id` startet er wie bisher.
- [x] **AC-4:** Given ein zweiter Aufruf für dieselbe Phase und denselben Folgebefehl, When er läuft, Then lautet die Ausgabe `already` und es gibt kein zweites `workspace create`.

## Dialog

### Runde 1
**Adversary:** Testlauf 75 passed, 0 failed, 0 skipped (fix_763, handoff_workspace_743, feat_696, feat_739). Regex-Proben: Doppel-Leerzeichen, Tab, Subshell-Pfad, && Ketten werden erkannt.
Finding F001: Severity LOW, Category edge_case, 
  Code reference: core/hooks/bash_gate.py:2230
  Detail: — Regex ist umgehbar per Variable (`W=/p/workflow.py; python3 $W chain`) oder `python3 -c`; laut Leitlinie Flow vor Abwehr bewusst nicht gehaertet. Remediation: keine.
Finding F002: Severity LOW, Category edge_case, 
  Code reference: core/hooks/bash_gate.py:2230
  Detail: — Falschtreffer nur fuer Teilagenten: `workflow.py resume chain`, `echo 'workflow.py chain'`. Hauptsitzung nie betroffen (agent_id fehlt -> fail-open, Zeile 2240). Remediation: optional Wortgrenze nach chain/Subkommando-Position.
**Implementierer:**
**Implementierer:**

### Runde 2
**Adversary:** Aufraeumen (core/hooks/herdr_bridge.py:1298-1376, unveraendert): nie bei Marke ❗/‼ (_hc_handed_over), nie eigenes Pane/eigener Arbeitsbereich (`me not in everyone`, own != theirs), nur Vorgaengerin + Plan-Panes; Fremd-Panes bleiben. Fallback workspace->Tab->Split in herdr_bridge.py:902-928, Test test_same_start_workspace_failure_falls_back gruen.
Confirmation: AC-1 
  Code reference: core/hooks/workflow.py:7055
  Detail: Evidence: start_session(..., workspace=True), Test gruen. Status: CONFIRMED
Confirmation: AC-2 
  Code reference: core/hooks/workflow.py:7055
  Detail: Evidence: test_three_same_handoffs_leave_one_workspace gruen. Status: CONFIRMED
Confirmation: AC-3 
  Code reference: core/hooks/bash_gate.py:2278
  Detail: Evidence: Block mit STARTED=no/REASON=Teilagent bei agent_id, ohne agent_id Exit 0 (Tests STARTING x4). Status: CONFIRMED
Confirmation: AC-4 
  Code reference: core/hooks/workflow.py:7049
  Detail: Evidence: Vermerk gibt "already", Test test_second_same_start_is_already... gruen. Status: CONFIRMED
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 75 passed, 0 failed, 0 übersprungen. Checklist: 4/4 proven. Nur LOW-Findings F001/F002.

## Geprüfte Dateien

- sha256:93b2776909d4e8039f37270679f3042824b70c4e1e3f7f2af9cf42539448e266  core/hooks/bash_gate.py
- sha256:896b0c9e5d9564a549b78bb292d7376cb784bd20e1c7d45e84d60583ae1f6dee  core/hooks/workflow.py

## Prüfbasis

- base: 08a028961a1259bee7f12bf3fd1aebb931692708
- blob:5149433c601f63ec751972e0de3d978989398fe3  core/hooks/bash_gate.py
- blob:c6195419f3269ed2610123876361121d8940f5bd  core/hooks/workflow.py
- fp:e2a0ba9169809846f65e548d27203cbcc8941efbb7d0962123447bc841450569  core/hooks/bash_gate.py
- fp:5c9a6723586a3c7d40ecf44844a8cbdf5855b0fc2b5ded8bc0e776b9c2b32cb7  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:93b2776909d4e8039f37270679f3042824b70c4e1e3f7f2af9cf42539448e266  core/hooks/bash_gate.py
- sha256:896b0c9e5d9564a549b78bb292d7376cb784bd20e1c7d45e84d60583ae1f6dee  core/hooks/workflow.py

## Prüfbasis

- base: 08a028961a1259bee7f12bf3fd1aebb931692708
- blob:5149433c601f63ec751972e0de3d978989398fe3  core/hooks/bash_gate.py
- blob:c6195419f3269ed2610123876361121d8940f5bd  core/hooks/workflow.py
- fp:e2a0ba9169809846f65e548d27203cbcc8941efbb7d0962123447bc841450569  core/hooks/bash_gate.py
- fp:5c9a6723586a3c7d40ecf44844a8cbdf5855b0fc2b5ded8bc0e776b9c2b32cb7  core/hooks/workflow.py
