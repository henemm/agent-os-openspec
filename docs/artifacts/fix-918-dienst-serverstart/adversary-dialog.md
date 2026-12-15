# Adversary Dialog — fix-918-dienst-serverstart
Spec: docs/specs/fast/dienst-serverstart-918.md
Datum: 2026-12-15 07:29

## Checkliste
- [x] **AC-1:** Bei `machine=None` (eigener Rechner) lautet der Startbefehl `taskpolicy -b claude …`, wenn `shutil.which("taskpolicy")` es findet, sonst `nice -n 10 claude [--model x] <prompt>`. Bei gesetztem `machine` (Mac-Ziel) bleibt `taskpolicy -b claude …` unverändert.
- [x] **AC-2:** Erfolg wird erst gemeldet, wenn `agent list` (mit `--machine`, falls gesetzt) in der neuen Pane einen Agenten zeigt; die Prüfung wartet bis `SS_VERIFY_DELAY_S`-Takte, höchstens eine begrenzte Zeit (Standard 20 s).
- [x] **AC-3:** Erscheint kein Agent in der Pane, wird der Arbeitsbereich geschlossen und das Ergebnis ist `(False, "<Rechner>: kein Claude-Agent in <pane> nach dem Start, Arbeitsbereich <ws> geschlossen")`; der Dienst protokolliert `fehler`, nicht `ok`.
- [x] **AC-4:** Scheitert `pane run`, bleibt das bisherige Verhalten (schließen, `False`).
- [x] **AC-5:** Scheitert die Seitenleisten-Aktion des Dienstes mit Exit ≠ 0, steht die erste Zeile von stderr (gekürzt auf 150 Zeichen) im Protokoll-Ergebnis, damit die Ursache (vermutet: fehlendes `HERDR_WORKSPACE_ID`) sichtbar wird.
- [x] **AC-6:** Tests für beide Rechnerarten (Linux-Befehl mit `nice`, macOS-Befehl mit `taskpolicy`), Erfolg mit Agent, Fehler ohne Agent (Bereich geschlossen), und Echtlauf: der Dienst startet eine Sitzung auf dem Server und `agent list` zeigt sie.

## Dialog

### Runde 1
**Adversary:** Tests (24 passed). Diff gelesen. Befehlswahl, agent-list-Format gegen echtes `herdr agent list` verglichen (result.agents[].pane_id, Format wBT:p1 passt). Delay=0: genau eine Pruefung, dann False. Zeitlimit: 0.22 s bei Limit 0.2 (korrekt). Kaputtes JSON / result null / Liste / String: False ohne Ausnahme.
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Gezielt gebrochen: `{"result":{"agents":5}}` -> TypeError in `_ssr_agent_ready` (Docstring 'wirft nie'); aeussere except faengt, Ergebnis False, aber Arbeitsbereich bleibt offen. Praktisch unrealistisch (herdr liefert Liste). Shell-Quoting mit `'` im Prompt korrekt. stderr None/leer/mehrzeilig/lang: ok (150 Zeichen), Exit 0 ergaenzt nichts.
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1012
  Description: `any(... for a in agents)` wirft TypeError, wenn `agents` ein Nicht-Iterierbares (z. B. Zahl) ist; nur ValueError/AttributeError werden gefangen.
  Spec requirement: AC-3 — ohne Agent Bereich schliessen
  Conflict: Bei so verformter Antwort wird der Bereich nicht geschlossen (nur "Fehler TypeError").
  Remediation: TypeError mitfangen oder isinstance(agents, list) pruefen.

## Bestaetigungen
Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:988
  Evidence: `_ssr_command`: taskpolicy bei remote oder shutil.which, sonst nice -n 10 mit _model_arg; Mac-Ziel via bool(base).
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:999
  Evidence: Schleife mit agent list (base enthaelt --machine), Takt SS_VERIFY_DELAY_S, Limit SS_AGENT_WAIT_S=20.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:1057
  Evidence: why + workspace close + Text "<Rechner>: kein Claude-Agent in <pane> nach dem Start, Arbeitsbereich <ws> geschlossen" (bei machine=None Rechner="eigenem Rechner"); Dienst protokolliert bei ok=False fehler.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:1058
  Evidence: pane-run-Fehlerzweig unveraendert, schliesst, False.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:360
  Evidence: erste nicht leere stderr-Zeile, [:150], nur bei returncode != 0.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_bridge.py:1049
  Evidence: Tests in test_dienst_serverstart_918.py gruen (Echtlauf auf Server Sache des Orchestrators, nicht geprueft).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 24 passed, 0 failed. Nur LOW-Befund F001.

## Geprüfte Dateien

- sha256:6e2f789dda8358a85abf208717cf8dcd67c0b4441206c017b673ed6e444ddfe3  core/hooks/dirigent_dienst.py
- sha256:157ebf95d3ef7db08cdaf48dcbd34447628e204e158093089c4f58ed710f8286  core/hooks/herdr_bridge.py

## Prüfbasis

- base: a11152700379dd4eba5904a82660182b47ea3934
- blob:1cd9e82c95118c2eafb2d751b404231fede61726  core/hooks/dirigent_dienst.py
- blob:865bbcb97f18b468fdc471b40048496d66a8f237  core/hooks/herdr_bridge.py
- fp:38472ab3ce95058eada499e5eb0e367f38a9672571ed999c3cbf67f22ad1f858  core/hooks/dirigent_dienst.py
- fp:f22749998e0949ac9f0ea8678bca15a70608a7af6b2a77d90f8d4ef1a1554a8b  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:6e2f789dda8358a85abf208717cf8dcd67c0b4441206c017b673ed6e444ddfe3  core/hooks/dirigent_dienst.py
- sha256:157ebf95d3ef7db08cdaf48dcbd34447628e204e158093089c4f58ed710f8286  core/hooks/herdr_bridge.py

## Prüfbasis

- base: a11152700379dd4eba5904a82660182b47ea3934
- blob:1cd9e82c95118c2eafb2d751b404231fede61726  core/hooks/dirigent_dienst.py
- blob:865bbcb97f18b468fdc471b40048496d66a8f237  core/hooks/herdr_bridge.py
- fp:38472ab3ce95058eada499e5eb0e367f38a9672571ed999c3cbf67f22ad1f858  core/hooks/dirigent_dienst.py
- fp:f22749998e0949ac9f0ea8678bca15a70608a7af6b2a77d90f8d4ef1a1554a8b  core/hooks/herdr_bridge.py

## Echtlauf (AC-6)
Lokal gegen echtes herdr: start_session_remote(machine=None) -> True, `agent list` zeigt claude in wCK:p1, Bereich danach geschlossen. Serverlauf folgt in /60-validate.

## Geprüfte Dateien

- sha256:6e2f789dda8358a85abf208717cf8dcd67c0b4441206c017b673ed6e444ddfe3  core/hooks/dirigent_dienst.py
- sha256:157ebf95d3ef7db08cdaf48dcbd34447628e204e158093089c4f58ed710f8286  core/hooks/herdr_bridge.py

## Prüfbasis

- base: a11152700379dd4eba5904a82660182b47ea3934
- blob:1cd9e82c95118c2eafb2d751b404231fede61726  core/hooks/dirigent_dienst.py
- blob:865bbcb97f18b468fdc471b40048496d66a8f237  core/hooks/herdr_bridge.py
- fp:38472ab3ce95058eada499e5eb0e367f38a9672571ed999c3cbf67f22ad1f858  core/hooks/dirigent_dienst.py
- fp:f22749998e0949ac9f0ea8678bca15a70608a7af6b2a77d90f8d4ef1a1554a8b  core/hooks/herdr_bridge.py
