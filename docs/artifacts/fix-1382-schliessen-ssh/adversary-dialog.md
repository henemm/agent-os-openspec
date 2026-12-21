# Adversary Dialog — fix-1382-schliessen-ssh
Spec: docs/specs/fast/fix-1382-schliessen-ssh.md
Datum: 2026-12-21 12:43

## Checkliste
- [x] **AC-1:** Der Schließ-Befehl des Fernstarts enthält weder `HERDR_ENV` noch `HERDR_BIN_PATH`, sondern den absoluten `hc`-Pfad des Quell-Rechners als `OPENSPEC_HC_BIN`.
- [x] **AC-2:** Mit dieser Befehlsumgebung, ohne `HC_TERMINAL_ID` und ohne `hc` im `PATH`, beendet `handoff --close-prev <Terminal>` eine ruhende, belegte Vorgängerin per `hc kill` und meldet `CLOSED=yes`.
- [x] **AC-3:** Ohne Übergabe-Beleg wird auch auf diesem Weg nichts geschlossen; der Befehl meldet `CLOSED=no` mit dem Grund `kein Beleg`.
- [x] **AC-4:** Ohne `OPENSPEC_HC_BIN` oder mit unbrauchbarem Wert (relativ, anderer Programmname, nicht ausführbar) bleibt die Antwort `CLOSED=no` wie bisher.
- [x] **AC-5:** Beide Aufrufstellen (`_handoff_start_mac` und `_handoff_try_remote`) übergeben in den Startauftrag den Schließ-Befehl mit `OPENSPEC_HC_BIN` und ohne alte herdr-Variablen; je ein Test belegt das.
- [x] **AC-6:** Echter Lauf: eine selbst angelegte Wegwerf-Sitzung dient als belegte Vorgängerin auf einem Rechner, der erzeugte Befehl schließt sie per ssh vom anderen Rechner aus (`CLOSED=yes`, nicht mehr in `hc ls`); Befehl und Ausgabe stehen als Kommentar in #1382.

## Dialog

### Runde 1
**Adversary:** Zeig je AC den Codeweg und einen Lauf. Vollsuite selbst ausgeführt.
**Implementierer (Beleg aus Code und Lauf):** Vollsuite `pytest tests/ -n 4`: 8788 passed, 39 skipped, 0 failed (test-run-output.txt). Gezielt 1382 + 706 + 1116: 61 passed. RED-Stand (red.txt): 5 failed, 4 passed (AC-4 war schon vorher erfüllt, wie von der Spec erwartet). Einziger Aufrufer von `_handoff_start_mac` ist `_handoff_try_remote`, das nur `workflow.py handoff --start` ruft.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:8345
  Evidence: env-Liste enthält nur noch OPENSPEC_HC_BIN=<abspath(hc_binary())> und CLAUDE_PROJECT_DIR; test_ac1 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:2114
  Evidence: ohne App-Sitzung wird (hc, None) gewählt; `_app_modul` leitet über den Namen `hc` auf herdr_app (get/kill). test_ac2 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:2123
  Evidence: die Beleg-Prüfung `_hc_marker_for` liegt hinter der Binary-Wahl und gilt unverändert; test_ac3 grün, kein kill.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:2093
  Evidence: `_hc_bin_env` liefert None für leer, Leerzeichen, "hc", "./hc", "/tmp", "/usr/bin/hc/", fehlende Datei (direkt aufgerufen); 4 AC-4-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:8707
  Evidence: beide Aufrufstellen (8707, 8750) nutzen `_handoff_close_ssh`; je ein test_ac5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:8345
  Evidence: Kommentar in #1382 (21.12.2026): Befehl mit OPENSPEC_HC_BIN=/home/hem/.local/bin/hc, Quelle Server, Aufruf vom MacBook, ohne Beleg `CLOSED=no`, mit Beleg `CLOSED=yes`, t3w nicht mehr in `hc ls` (letzteres als Aussage, ohne Listenausgabe). Befehlsform passt zum heutigen Code. Nicht selbst wiederholt (keine echten Sitzungen).
  Status: CONFIRMED

### Runde 2
**Adversary:** Frühe Einigkeit wird angegriffen: Quoting, falsches Arbeitsverzeichnis, arbeitende Vorgängerin, fehlender Socket, Kill-Switch, Güte der Tests (Mutanten).
**Implementierer (Beleg):** Erzeugte Zeile über `/bin/sh -c` mit der Attrappe ausgeführt: Projektpfad mit Leerzeichen und Apostroph -> CLOSED=yes, kill t4; cwd außerhalb des Projekts ohne Beleg -> `kein Beleg`, kein kill; Vorgängerin arbeitet -> `Frist um, Zustand working`, kein kill; schon weg -> CLOSED=yes ohne kill (wie bisher); HC_TERMINAL_SOCKET auf fehlenden Pfad -> `unreadable`, kein falsches yes. `prev == me` entfällt per ssh (me=None) laut Spec gewollt; auf dem Quell-Rechner in der App gewinnt `_app_target()` und der Eigenschutz bleibt. Kill-Switch `herdr.enabled: false`: auf der Quelle liefert `_handoff_own_pane` dann nichts, es entsteht kein Befehl. Ohne `hc` im PATH der Quelle fehlt die Variable und das Ergebnis ist `CLOSED=no` (sicher). Regression: die angepasste Zusicherung in test_fix_706 entspricht AC-1.

Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/herdr_bridge.py:2096
  Description: Die AC-4-Tests prüfen nur `CLOSED=no`. Drei Mutanten (ohne isabs-, ohne Namens-, ohne Ausführbar-Prüfung) bleiben alle grün (je 4 passed), weil der unbrauchbare Wert auch ohne Prüfung scheitert.
  Spec requirement: AC-4 — unbrauchbarer Wert wird nicht benutzt
  Conflict: Kein Fehler im Code (Verhalten direkt geprüft), aber die Tests sichern die drei Bedingungen nicht ab.
  Remediation: in test_ac4 zusätzlich `REASON=kein herdr auf diesem Rechner` verlangen oder `_hc_bin_env()` direkt testen; für "relativ" eine ausführbare `hc` ins cwd legen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 8788 passed, 0 failed, 39 übersprungen
Edge cases: geprüft, keiner gebrochen
Regressions: None found
Checklist: 6/6 points proven
Offen (nicht blockierend): F001 (LOW, Testschärfe AC-4)

## Geprüfte Dateien

- sha256:0b4ec593abeebaf9583f40f0a06eef05f00f158e883e770db7f47366a69a7c8b  core/hooks/herdr_bridge.py
- sha256:7b24c7a739960c2d18a14d3eaa038fd58b4253d49e9a33156fb6da01729ab659  core/hooks/workflow.py

## Prüfbasis

- base: 84b495362ce94dbbc8c3da345b2cf54c391d2627
- blob:a1a576c1e984f75f32ae145a925090ac300ba39e  core/hooks/herdr_bridge.py
- blob:e584c446d02b4ce240274b667117dd76ed972eea  core/hooks/workflow.py
- fp:dc79213f2da853d8d3894aff17c8b8c83247a4c9e6dc16561562ab3587b05610  core/hooks/herdr_bridge.py
- fp:26ba9703944aa0adbe7e7defd947f4448766dfdea5020167f82590b021819342  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:0b4ec593abeebaf9583f40f0a06eef05f00f158e883e770db7f47366a69a7c8b  core/hooks/herdr_bridge.py
- sha256:7b24c7a739960c2d18a14d3eaa038fd58b4253d49e9a33156fb6da01729ab659  core/hooks/workflow.py

## Prüfbasis

- base: 84b495362ce94dbbc8c3da345b2cf54c391d2627
- blob:a1a576c1e984f75f32ae145a925090ac300ba39e  core/hooks/herdr_bridge.py
- blob:e584c446d02b4ce240274b667117dd76ed972eea  core/hooks/workflow.py
- fp:dc79213f2da853d8d3894aff17c8b8c83247a4c9e6dc16561562ab3587b05610  core/hooks/herdr_bridge.py
- fp:26ba9703944aa0adbe7e7defd947f4448766dfdea5020167f82590b021819342  core/hooks/workflow.py
