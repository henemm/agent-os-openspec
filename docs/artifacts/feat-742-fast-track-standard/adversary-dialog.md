# Adversary Dialog — feat-742-fast-track-standard
Spec: docs/specs/feat-742-fast-track-standard.md
Datum: 2026-12-06 11:58

## Checkliste
- [x] **Input:** Aufruf von `/00-intake` bzw. `/60-validate`; Aufruf `workflow.py process-mode`; Config mit oder ohne `intake.track_rule` / `validate.agents`.
- [x] **Output:** `process-mode` druckt `INTAKE_RULE=…` und `VALIDATE_AGENTS=…`. Ohne Einstellung: `risk` und `slim`.
- [x] **Side effects:** Keine. Das Kommando liest nur und verändert weder Workflow-State noch Config.
- [x] **AC-1:** Given der Befehlstext `core/commands/00-intake.md` und der Skill `skills/00-intake/SKILL.md` / When der Text auf die Track-Entscheidung geprüft wird / Then nennen beide die drei Risikofragen (Datenverlust, Sicherheit, Kundenwirkung) mit je einem Beispiel „voller Prozess“ und „Fast Track“ sowie den Satz „Fast Track ist Standard“
- [x] **AC-2:** Given der Befehlstext von `/00-intake` (Befehl und Skill) / When er geprüft wird / Then enthält er den Aufruf `workflow.py process-mode` und die Rückfallregel für `INTAKE_RULE=score` („Fast Track nur bei Summe 0“) sowie je Risikofrage eine Zeile im Ausgabeformat
- [x] **AC-3:** Given der Befehlstext `core/commands/60-validate.md` (und Skill) / When Step 1 geprüft wird / Then steht dort genau ein Agent-Start (`SPEC UND SCOPE CHECK`, Haiku, `run_in_background=false`), der Testlauf `qa_gate.py --run` im Hauptkontext, und keine der Beschreibungen TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK
- [x] **AC-4:** Given `docs/befehle/60-validate.md` / When der Abschnitt „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“ gelesen wird / Then enthält er die vier alten Agenten (TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK), und der Befehlstext verweist für `full` dorthin
- [x] **AC-5:** Given eine Config ohne `intake` und `validate` (oder ein Projekt ohne Config-Datei) / When `workflow.py process-mode` läuft / Then druckt es genau `INTAKE_RULE=risk` und `VALIDATE_AGENTS=slim` bei Exit 0
- [x] **AC-6:** Given eine Config mit `intake.track_rule: score` und `validate.agents: full` / When `process-mode` läuft / Then druckt es `INTAKE_RULE=score` und `VALIDATE_AGENTS=full`; jeder Schlüssel wirkt einzeln
- [x] **AC-7:** Given kaputte Werte (`Score`, `" score"`, `true`, `1`, Liste), Abschnitte, die kein dict sind, eine unlesbare Config oder ein Fehler in `trusted_config()` / When `process-mode` läuft / Then gilt der Standard `risk`/`slim`, der Exit-Code ist 0 und es wird nichts geworfen
- [x] **AC-8:** Given die geänderten Befehlstexte / When `python3 scripts/sync_skills.py --check` läuft / Then sind alle Skills synchron zu `core/commands`
- [x] **AC-9:** Given die gekürzten und neuen Befehlstexte / When die bestehenden Struktur- und Budget-Tests laufen / Then bleiben sie grün (Regression: Byte-Budgets, zwei Start-Blöcke, Ankersatz „Fast Track ist Standard“, ein Prüf-Agent im Vordergrund)
- [x] **AC-10:** Given der Stand nach der Änderung / When die Root-`config.yaml` mit `origin/main` verglichen wird / Then ist sie unverändert

## Dialog

### Runde 1
**Adversary:** Änderungsmenge gelesen (32 Dateien, +215/-115; `config.yaml`, Spec und Gates unverändert). Gezielter Testlauf über 10 Dateien: 125 passed. `sync_skills.py --check`: synchron (15). 26 Angriffsfälle auf `workflow.py process-mode` in Wegwerf-Projekten (ohne Config, leere Datei, leere Abschnitte, exakte Werte einzeln und zusammen, Groß/Klein, Leerzeichen, `true`, `1`, Listen, Abschnitt kein dict, kaputtes YAML, Top-Level-Liste/-Skalar, Binärdaten, unsichere YAML-Tags, Zusatzargumente): Exit immer 0, genau zwei Zeilen, stderr leer, SHA-256 aller Dateien vorher/nachher gleich. Alle 13 Checklistenpunkte PASS. Findings F001 (MEDIUM, Modellwahl Opus auch für großen Fast Track, außerhalb der Spec), F002 bis F006 (LOW). Fragen: Ist F001 gewollt? Wird der `process-mode`-Aufruf als Imperativ vorgezogen (F003)? Kommt die Einschränkung der Config-Erkennung in die Doku (F004)?
**Implementierer:** F001 behoben: Fast Track bleibt bei Sonnet unabhängig von der Summe, Opus nur im vollen Prozess bei Summe 4–6 (Befehlstext und Modell-Tabelle der Hintergrund-Doku). F003 behoben: `process-mode` steht in beiden Befehlstexten als „Zuerst … ausführen“ vor der Entscheidung. F004 dokumentiert in beiden Hintergrund-Dokus und im CHANGELOG 4.39.0; `PLUGIN_CONFIG_KEYS` bewusst nicht erweitert (außerhalb der Spec). F006: Sicherheits-Beispiel präzisiert. F002: Kommentar im Test. F005: bewusst laut Spec, `full` bleibt als Rückfall. Volle Suite danach: 4529 passed, 1 skipped.

### Runde 2
**Adversary:** Fixes am Arbeitsbaum nachgeprüft: F001 geschlossen (`core/commands/00-intake.md:66`, `docs/befehle/00-intake.md:115`), F002 geschlossen (`tests/test_commands_slim_740.py:191`), F003 geschlossen (`core/commands/00-intake.md:9`, `core/commands/60-validate.md:19`), F004 geschlossen (`docs/befehle/00-intake.md:21`, `docs/befehle/60-validate.md:297`, CHANGELOG), F006 geschlossen (`core/commands/00-intake.md:13`), F005 zur Kenntnis. Gezielte Tests erneut: 125 passed; Skills synchron; Befehlstexte 47.130 von 50.000 Bytes; `core/hooks/workflow.py` gegenüber Runde 1 unverändert. Neues Finding F007 (LOW): Step 2b nennt im Auto-Modus nur die Risikofragen, nicht `INTAKE_RULE`; kein Blocker, Zeile 9 regelt den Vorrang.
**Implementierer:** Keine Gegenrede. F007 bleibt als LOW stehen (nach VERIFIED kein weiterer Fix-Zyklus).

## Befunde
Keine CRITICAL/HIGH offen; F001 (MEDIUM) in Runde 2 geschlossen.
Finding:
  ID: F007
  Severity: LOW
  Category: edge_case
  Code reference: core/commands/00-intake.md:69
  Description: Step 2b sagt bei AUTONOMY=auto "Track nach den Risikofragen, im Zweifel Ja" und nennt INTAKE_RULE=score nicht erneut.
  Spec requirement: AC-2 (Rückfallregel für INTAKE_RULE=score)
  Conflict: keiner; Zeile 9 nennt "Zuerst" und den Vorrang der Regel
  Remediation: optional "(bzw. nach INTAKE_RULE)" ergänzen

## Bestaetigungen
Confirmation:
  AC: AC-5, AC-6, AC-7 (Input, Output, Side effects)
  Code reference: core/hooks/workflow.py:6219
  Evidence: cmd_process_mode Z.6219, _config_choice Z.2471, Registrierung Z.7509; 26 Angriffsfälle Exit 0, zwei Zeilen, keine Nebenwirkung; Tests grün
  Status: CONFIRMED
Confirmation:
  AC: AC-1, AC-2, AC-3, AC-4, AC-8, AC-9, AC-10
  Code reference: core/commands/00-intake.md:9
  Evidence: Risikotabelle Z.9-18, Step 1 in core/commands/60-validate.md:19, full-Abschnitt docs/befehle/60-validate.md:297; 125 gezielte Tests grün, Skills synchron, config.yaml unverändert gegenüber origin/main
  Status: CONFIRMED

Code reference: core/hooks/workflow.py:2471
Code reference: core/hooks/workflow.py:7509

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Implementierung hielt dem Angriff stand.
Tests: 4529 passed, 0 failed, 1 übersprungen (volle Suite); 125 passed gezielt
Edge cases: 26 Angriffsfälle auf process-mode geprüft, nichts gebrochen
Regressions: None found
Checklist: 13/13 bewiesen

## Geprüfte Dateien

- sha256:949f2e99e1c7f9dbd90f2ef08e8a179bfb1ad4d4d861e156c3a96a5b9036569d  core/commands/00-intake.md
- sha256:0ecf2eca3a6d1488d973aa556e836e7c01224b28278784f9ff602334b0cae880  core/hooks/workflow.py

## Prüfbasis

- base: 3b1e501567da1d653b3ca5529093baff8c3b3c6d
- blob:2ca6949f094ae33893ff0375139c4466ac60c976  core/commands/00-intake.md
- blob:91b90aa0cf8183da954d0c39233789252b807550  core/hooks/workflow.py
- fp:4c9737a850131edda5aebf974e7f49a47547dcf6eec029f059f2f77b1a4910d0  core/commands/00-intake.md
- fp:69a1481ee0a29d93f8e6003ffbb89f80cfc79b971357749dc9e23161c3dd4318  core/hooks/workflow.py
