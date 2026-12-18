# Adversary Dialog — fix-1214-selbst-schliessen
Spec: docs/specs/fast/fix-1214-selbst-schliessen.md
Datum: 2026-12-18

## Checkliste
- [x] AC-1 .. AC-6 (Belege unten)

## Dialog

### Runde 1
**Adversary:** Suite: tests/test_herdr_selbst_schliessen_1214.py 59 passed; breiterer Lauf (-k herdr/hook) 805 passed, 7 skipped, 0 failed (test-run-output.txt). `qa_gate.py --run` nicht nutzbar (kein qa_gate.test_command konfiguriert). Probe erledigt(): Zitat, Codeblock, nicht geschlossener Zaun, 4-Leerzeichen-Einzug, "Läuft noch" danach, "❗ Du:" danach, None -> alle False; "✅ Erledigt" als letzte Fußzeile -> True.
**Implementierer:** n/a (Code gelesen).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_selbst_schliessen.py:200
  Evidence: schliessen wartet auf done/idle (204), Pause (208), prüft unter Sperre Marke+Zustand (210), kill+rm (212), bestätigt per hc get (215). Tests test_ac1_*.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_selbst_schliessen.py:182
  Evidence: Start nur bei erledigt() (43-53, Zitat/Code ausgefiltert), nummern nicht leer, workflow_fertig, issues_geschlossen (82-96, jedes Issue CLOSED, Fehler->False). Tests test_ac2_*.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_selbst_schliessen.py:196
  Evidence: Jedes Ereignis setzt neue Marke (181, unter flock); _gueltig vergleicht Marke (197) in der Warteschleife (205) und unter Sperre vor kill (210). Race Marke/kill: kill läuft unter derselben Sperre, UserPromptSubmit blockiert bis dahin, danach ist es zu spät – Fenster nur Millisekunden, vertretbar.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_selbst_schliessen.py:155
  Evidence: _ziel gibt None bei OPENSPEC_SELBST_SCHLIESSEN=0, fehlender App (herdr_bridge._app_target), Framework aus, nicht interaktiv (geraet); main fängt alles, sys.exit(0) (220-228), keine Ausgabe.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_selbst_schliessen.py:189
  Evidence: _hc/hc_status/gh-Fehler -> False/None, nichts entfernt; kill-Fehler verhindert rm (212); BaseException wird verschluckt (226).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_selbst_schliessen.py:179
  Evidence: Terminal-ID stammt aus herdr_bridge._app_target (HC_TERMINAL_ID via herdr_env.hc_terminal), nicht aus Payload; kill/rm/get nur mit dieser ID (212, 215); test_ac6_terminal_from_env_not_payload.
  Status: CONFIRMED

Confirmation:
  AC: Registrierung
  Code reference: hooks/hooks.json:197
  Evidence: Stop (197-201) und UserPromptSubmit (228-232) registriert.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: hooks/hooks.json:200
  Description: Stop-Hook hat timeout 5 s, issues_geschlossen ruft gh je Issue mit bis zu 3 s (herdr_selbst_schliessen.py:91). Bei vielen Issues/langsamem gh kann Claude Code den Hook abbrechen, bevor der Schließer startet.
  Spec requirement: AC-1/AC-5 — Fehler führen nie zur Sperre
  Conflict: Folge ist nur, dass das Terminal NICHT schließt (fail-safe), kein Fehlverhalten; reduziert Zuverlässigkeit bei Aufträgen mit mehreren Issues.
  Remediation: Stop-Timeout auf 15 s anheben wie bei UserPromptSubmit.

### Runde 2
**Adversary:** Gegenprobe Marke: Stop setzt auch selbst eine Marke und gibt sie dem Schließer mit (186), ein späterer Stop ohne Erledigt invalidiert ihn (182 return nach Setzen). Pfad-Sanitizing (101-103) verhindert Traversal. Schließer läuft per start_new_session (169), überlebt das Beenden des Terminals für hc rm. Kein Bruch gefunden außer F001 (LOW).
**Implementierer:** n/a.

### Nachtrag F001
F001 behoben wie empfohlen: Stop-Hook-Timeout in hooks/hooks.json von 5 auf 15 s (hooks.json:200); sonst keine Änderung (git diff geprüft). Prüfstand neu gestempelt.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Tabelle angehängt.

## Verdict

VERDICT: VERIFIED
Tests: 59 gezielt + 805 breiter Lauf bestanden, 0 failed (7 übersprungen im breiteren Lauf, nicht im Zieltest)
Edge cases: geprüft, nur F001 (LOW, fail-safe)
Regressions: keine gefunden
Checklist: 6/6 points proven

Code reference: core/hooks/herdr_selbst_schliessen.py:200
Code reference: hooks/hooks.json:197

## Geprüfte Dateien

- sha256:b4f38b35942a67a63e39cd23552164ce9f229fae8027dcee029f39c51710fe44  core/hooks/herdr_selbst_schliessen.py
- sha256:a86c643e8c2394d3f42dd4317bb231a4f28a1828eb7989977f0b0dc1abb6f3da  hooks/hooks.json

## Prüfbasis

- base: 66d12a309933831e57e6b4ffe56ab451c85d939c
- blob:e240372b2543b6fd2c025c76175f9281f144f427  core/hooks/herdr_selbst_schliessen.py
- blob:c388a60a81502e51130f04fdb2a234a6bbf495cf  hooks/hooks.json
- fp:30b6722cdee53951d26855f6273ad45028f837504c8620c2df7109765407da3f  core/hooks/herdr_selbst_schliessen.py
- fp:5e6d8abb55708c4d3e0fcd79c25c5237cb106b0686fddd3a39b4f67a5e4f7c33  hooks/hooks.json

## Geprüfte Dateien

- sha256:b4f38b35942a67a63e39cd23552164ce9f229fae8027dcee029f39c51710fe44  core/hooks/herdr_selbst_schliessen.py
- sha256:6a72dc61443b3e6c66e50152b93aa04f3c4521724d13493631d35f377a14412c  hooks/hooks.json

## Prüfbasis

- base: 66d12a309933831e57e6b4ffe56ab451c85d939c
- blob:e240372b2543b6fd2c025c76175f9281f144f427  core/hooks/herdr_selbst_schliessen.py
- blob:7ece4bde76bdfe9519cea47093d2617a28189287  hooks/hooks.json
- fp:30b6722cdee53951d26855f6273ad45028f837504c8620c2df7109765407da3f  core/hooks/herdr_selbst_schliessen.py
- fp:bbaaf0c80e196785993e43ff2193df2a8ff665e668dc78aa8e844b06a3c8c3a4  hooks/hooks.json
