# Adversary Dialog — feat-585-imac-ort
Spec: docs/specs/fast/feat-585-imac-ort.md
Datum: 2026-12-06 15:47

## Checkliste
- [x] AC-1: Der Ortswahl-Parser liefert für `ZIEL=iMac` mit absolutem `ORDNER=` das Paar (iMac, Ordner); für Server, keins, unlesbare Ausgabe, Exit ≠ 0 und Zeitüberschreitung liefert er None.
- [x] AC-2: `start_session_remote` ruft `herdr --machine iMac workspace create … --no-focus`, dann `pane run … taskpolicy -b claude …`, dann `pane get`; scheitert ein Schritt, wird der neue Arbeitsbereich dort geschlossen und das Ergebnis ist False.
- [x] AC-3: `handoff --start` mit Einstellung `handoff_ort` und Starter-Antwort iMac startet die Sitzung auf dem iMac und vermerkt den Start; Starter-Antwort Server oder ein Fehler führt zum bisherigen lokalen Start.
- [x] AC-4: Ohne Einstellung, auf macOS und bei `handoff --same` wird der Starter nie aufgerufen.
- [x] AC-5: Der Startauftrag für den anderen Rechner enthält `queue add …` mit repo-relativem Hook-Pfad (sonst `~/…`) und keinen absoluten Pfad des Quell-Rechners; er enthält keinen Schließ-Befehl für eine Pane des Quell-Rechners (Pane-Kennungen gelten nur im herdr des eigenen Rechners). Das Schließen der Vorgängerin über Rechner hinweg ist ein Folge-Issue.
- [x] AC-6: Auf macOS läuft `test_run_herdr_generic_detached_no_shell` grün; nur die `/proc`-Prüfung wird ohne `/proc` übersprungen.

## Dialog

### Runde 1
**Adversary:** Testlauf: tests/test_handoff_ort_585.py 16 passed. Gesamtsuite 4597 passed, 26 failed, 3 skipped; alle 26 Fehler liegen in den bekannten Dateien (qa_gate_run_345, qa_run_require_404, qa_stamp_forgery_404, agent_spawn_gate_578, bash_gate_erkennung_299), 0 weitere. Die 3 skipped sind /proc-Test und Vorbestand, nicht der neue Code.
Probe-Skript (Scratchpad p.py): Shell-Quoting des Auftrags mit `"`, `'`, `$HOME`, Backtick, `$(touch /tmp/zz585)`, Zeilenumbruch: shlex.split(command)[-1] == prompt (True), /tmp/zz585 nicht entstanden. ORDNER mit `..`/CRLF/doppelter Schluessel getestet (Parser wirft nie).

Befunde:
- F001 (LOW): `_handoff_queue_add` laesst jedes Argument mit Praefix `~/` unquotiert (workflow.py:6837). Eine Notiz `--note "~/x"` wird auf dem Zielrechner zu `/Users/hem/x`. Nur Tilde-Expansion, keine Injektion (Rest bleibt quotiert, belegt im Probe-Skript), aber nicht auf den Hook-Pfad begrenzt.

**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** Zweiter Blick auf Fehlerpfade: `_handoff_try_remote` faengt alle Ausnahmen (workflow.py:7094-7112) und liefert (False, ""), danach laeuft start_session lokal (workflow.py:7269). Starter-Zeitlimit: subprocess.run mit timeout ohne Shell (workflow.py:7050). `handoff --same` erreicht `_handoff_try_remote` nie (Aufruf nur im Zweig `route == "herdr"` von --start; test_same_no_starter belegt es). Darwin-Pruefung steht in workflow.py:7098 vor dem Starter-Aufruf. Remote-Prompt entsteht mit route=None und pane=None, enthaelt daher keinen handoff-cleanup (belegt durch test_handoff_starts_remote_and_marks). Ungueltiger Maschinenname wird per MODEL_NAME_RE abgelehnt, bevor herdr laeuft. Keine weiteren Brueche gefunden; Restrisiko: `pane get` Exit 0 beweist nicht, dass claude auf dem iMac laeuft (gleiche Schwaeche wie lokaler Start, nicht Spec-Umfang).
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Neues Feld/Vermerk wird nicht eingefuehrt; der Start-Vermerk `handoff` wird ueber das bestehende `_handoff_mark` gesetzt, nur nach ok des Starts (workflow.py:7270-7274, Test test_handoff_starts_remote_and_marks).

## Bestaetigungen und Befunde

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:7035
  Evidence: `_parse_ort` verlangt ZIEL=iMac und absoluten ORDNER, sonst None; `_handoff_ort_query` (workflow.py:7050) liefert None bei Exit != 0, Zeitlimit, Fehler.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:933
  Evidence: workspace create (--no-focus), pane run `taskpolicy -b claude`, pane get, bei Fehler workspace close und False.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7269
  Evidence: Remote zuerst, bei not ok lokaler Start, Vermerk bei Erfolg.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:7098
  Evidence: cfg None oder darwin: kein Starter-Aufruf; --same ruft die Funktion nicht auf.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:7080
  Evidence: repo-relativer Hook-Pfad, sonst ~/..., kein Schliess-Befehl.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: tests/test_herdr_sidebar_466.py:595
  Evidence: test_run_herdr_generic_detached_no_shell laeuft auf macOS gruen, /proc-Teil separat uebersprungen.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6837
  Description: Jedes Argument mit Praefix `~/` wird unquotiert (Tilde-Expansion) ausgegeben, nicht nur der Hook-Pfad.
  Spec requirement: AC-5 - Hook-Pfad `~/...` aufloesbar
  Conflict: Notiz `~/x` wird auf dem Zielrechner zu /Users/hem/x veraendert. Keine Injektion.
  Remediation: Tilde nur fuer das Hook-Pfad-Argument (cmd[1]) ausnehmen.

## Verdict

VERDICT: VERIFIED
Tests: 4597 passed, 26 failed (alle bekannt, Issue #768), 3 uebersprungen; test_handoff_ort_585.py 16/16
Edge cases: geprueft; F001 LOW (nicht blockierend)
Regressions: keine
Checklist: 6/6 bewiesen

## Geprüfte Dateien

- sha256:87fd8f34e01c1e962698a03bb977fc0f15f8995d08a21c27c968b60525134e3f  core/hooks/herdr_bridge.py
- sha256:4e8d2baad91b75e16f312344b2c060b62f02e374c6b4a26f7a6901b9287ecff0  core/hooks/workflow.py
- sha256:92a275b93af8d18ddb2f3ff47f849eedc4e24252bbf51b07276f80a53b50ac07  tests/test_herdr_sidebar_466.py

## Prüfbasis

- base: 36636427c6b2a6ef9682e491589a600835fa8a13
- blob:22b0190592a5ec5bba770e760da32172d44b4697  core/hooks/herdr_bridge.py
- blob:072ee49f9b44db1170934d304dc9ed65cae4b9d9  core/hooks/workflow.py
- blob:7f891e29f68e57828196234ced256510dd156174  tests/test_herdr_sidebar_466.py
- fp:813144a46b10174643ae3f654a489321229fa680a99e7c4a2175ef478dcc67de  core/hooks/herdr_bridge.py
- fp:7fb96831cc7cd890a5642b2b90c189ffb2a6fb522197fb437b72e2848a2310b6  core/hooks/workflow.py
- fp:36100f3ee0993d9db20e291d54d45be61b15982a37788a2bb65bd6f329765ba9  tests/test_herdr_sidebar_466.py

## Geprüfte Dateien

- sha256:87fd8f34e01c1e962698a03bb977fc0f15f8995d08a21c27c968b60525134e3f  core/hooks/herdr_bridge.py
- sha256:4e8d2baad91b75e16f312344b2c060b62f02e374c6b4a26f7a6901b9287ecff0  core/hooks/workflow.py
- sha256:92a275b93af8d18ddb2f3ff47f849eedc4e24252bbf51b07276f80a53b50ac07  tests/test_herdr_sidebar_466.py

## Prüfbasis

- base: 36636427c6b2a6ef9682e491589a600835fa8a13
- blob:22b0190592a5ec5bba770e760da32172d44b4697  core/hooks/herdr_bridge.py
- blob:072ee49f9b44db1170934d304dc9ed65cae4b9d9  core/hooks/workflow.py
- blob:7f891e29f68e57828196234ced256510dd156174  tests/test_herdr_sidebar_466.py
- fp:813144a46b10174643ae3f654a489321229fa680a99e7c4a2175ef478dcc67de  core/hooks/herdr_bridge.py
- fp:7fb96831cc7cd890a5642b2b90c189ffb2a6fb522197fb437b72e2848a2310b6  core/hooks/workflow.py
- fp:36100f3ee0993d9db20e291d54d45be61b15982a37788a2bb65bd6f329765ba9  tests/test_herdr_sidebar_466.py
