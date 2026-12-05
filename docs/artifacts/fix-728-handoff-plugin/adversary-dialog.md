# Adversary Dialog — fix-728-handoff-plugin
Spec: docs/specs/fix-728-handoff-plugin.md
Datum: 2026-12-05 09:07

## Checkliste
- [x] **Input:** Zielordner `cwd` einer Übergabe-Sitzung.
- [x] **Output:** Plugin ist im Zielordner eingeschaltet, sofern nirgends entschieden; Rückgabe ist ein kurzer Grund-Text.
- [x] **Side effects:** höchstens ein Merge in `<cwd>/.claude/settings.local.json` und eine Log-Zeile; keine Änderung versionierter Dateien.
- [x] **AC-1 (Einschalten):** Given gefälschtes HOME mit Registry-Eintrag `agent-os-openspec@m` und ein leerer Zielordner ohne `enabledPlugins` an den drei Orten / When `ensure_plugin_enabled(cwd)` läuft / Then enthält `<cwd>/.claude/settings.local.json` `enabledPlugins["agent-os-openspec@m"] == true`.
- [x] **AC-2 (Merge):** Given `settings.local.json` mit `env.OPENSPEC_ACTIVE_WORKFLOW="x"` und weiterem Schlüssel / When `ensure_plugin_enabled` läuft / Then bleiben `env.OPENSPEC_ACTIVE_WORKFLOW` und alle anderen Schlüssel unverändert und `enabledPlugins[key]` ist true.
- [x] **AC-3 (ausdrückliches false):** Given `enabledPlugins[key] == false` in genau einem der drei Orte (`~/.claude/settings.json`, `<cwd>/.claude/settings.json`, `<cwd>/.claude/settings.local.json`; je ein Testfall) / When `ensure_plugin_enabled` läuft / Then bleibt der Wert false und keine Datei wird verändert.
- [x] **AC-4 (bereits true):** Given `enabledPlugins[key] == true` an einem der drei Orte / When `ensure_plugin_enabled` läuft / Then wird keine Datei verändert (Inhalt und Änderungszeit gleich) und keine neue `settings.local.json` angelegt.
- [x] **AC-5 (keine Registry / kein Eintrag):** Given keine `installed_plugins.json` oder eine ohne `agent-os-openspec@`-Schlüssel / When `ensure_plugin_enabled` läuft / Then wird nichts geschrieben und der Aufruf wirft nicht.
- [x] **AC-6 (mehrdeutig):** Given zwei verschiedene `agent-os-openspec@…`-Schlüssel, von denen keiner einen `installPath` gleich der Plugin-Wurzel hat / When `ensure_plugin_enabled` läuft / Then wird nichts geschrieben; hat dagegen genau einer den passenden `installPath`, wird dieser Schlüssel gewählt.
- [x] **AC-7 (kaputtes JSON):** Given `<cwd>/.claude/settings.local.json` enthält ungültiges JSON oder ein JSON, das kein Objekt ist (z. B. Liste) / When `ensure_plugin_enabled` läuft / Then bleibt die Datei byte-identisch und der Aufruf wirft nicht.
- [x] **AC-8 (wirft nie):** Given ein Fehler beim Lesen oder Schreiben (z. B. Zielordner nicht beschreibbar, Registry unlesbar) / When `ensure_plugin_enabled` läuft und `start_session` es aufruft / Then wird keine Ausnahme nach außen gereicht und `start_session` startet die Sitzung trotzdem (herdr-Aufruf `pane run` erfolgt).
- [x] **AC-9 (Aufruf in start_session):** Given gefälschtes herdr und gefälschtes HOME / When `start_session` den Tab-Weg (`tab create --cwd X`) bzw. den Split-Weg (`pane split --cwd Y`) nimmt / Then wird `ensure_plugin_enabled` jeweils vor dem herdr-Aufruf mit genau diesem cwd (X bzw. Y) aufgerufen.
- [x] **AC-10 (Log):** Given AC-1-Vorbedingung / When `start_session` läuft / Then steht in `.claude/herdr_plan_pane.log` eine Zeile, die mit `handoff:` beginnt und das Einschalten (bzw. den Grund des Auslassens) nennt.
- [x] **AC-11 (Isolation):** Given der Testlauf der neuen Datei / When die Tests laufen / Then ist `HOME` auf ein tmp-Verzeichnis gesetzt und das echte `~/.claude` wird weder gelesen noch geschrieben (Prüfung, dass Pfade unter dem tmp-HOME liegen).
- [x] **AC-12 (Echtbeleg):** Given ein Worktree ohne Plugin-Freischaltung und ein Registry-Eintrag für das Plugin / When die Übergabe mit dem Fix einen Zielordner vorbereitet / Then zeigt `claude plugin list` in diesem Ordner das Plugin als eingeschaltet (ersatzweise belegt die Einstellungsdatei `enabledPlugins[key] == true`); der Beleg wird als Log-Artefakt im Workflow registriert.
- [x] **AC-13 (Echtbeleg herdr, Plan-Pane und Aufräumen):** Given der iMac (Plugin dort im Projekt-Scope, also der gemeldete Fall) und ein frischer Wegwerf-Worktree eines Konsumenten-Projekts ohne Plugin-Freischaltung / When `ensure_plugin_enabled` aus der neuen Fassung für diesen Worktree läuft und danach eine echte Übergabe per `herdr_bridge.start_session` in einen neuen herdr-Tab mit diesem Worktree als Zielordner erfolgt / Then zeigt `claude plugin list` dort das Plugin als eingeschaltet, `.claude/herdr_plan_pane.log` enthält für die Nachfolgerin eine Zeile `plan-pane: … geoeffnet` und eine Zeile `handoff-cleanup: …`; die Gegenprobe ohne den Fix (gleicher Ablauf ohne `ensure_plugin_enabled`) zeigt keine dieser Zeilen. Wegwerf-Worktree und Test-Tabs werden danach entfernt.

## Dialog

### Runde 1
**Adversary:** Diff gelesen (103 Zeilen, nur herdr_bridge.py). Testlauf: 63 passed, 0 failed (test-run-output.txt). Angriffe auf `_plugin_key` mit Schnipseln in tmp-HOME: mehrere Eintraege unter einem Schluessel, installPath mit Symlink und abschliessendem Slash -> Schluessel korrekt gewaehlt; zwei Schluessel, einer passt per Symlink -> der passende; beide passen -> None; kein Treffer und zwei Schluessel -> None; Eintraege Muell (str/None/int) oder dict statt Liste, plugins als Liste, Wurzel als Liste, Praefix `agent-os-openspec-fork@` -> kein Absturz, None bzw. einziger Schluessel. Keine Registry -> None. `start_session` ohne Pane/Binary -> (False, 'kein Herdr-Pane'), ensure wird nicht aufgerufen (Spec verlangt Aufruf nur vor tab create/pane split). Code: ensure_plugin_enabled faengt alles, Log-Fehler ebenfalls; Aufruf in start_session zusaetzlich in try.
**Implementierer:** (Code-Review ohne Rueckfrage) Schreibziel ist fest `target/<Ordner>/<lokale Einstellungsdatei>`; `atomic_write_text(root=target)` geht ueber `_walk_state_dirs` (O_NOFOLLOW, #422), folgt also keinem Symlink in `.claude`/Datei und wirft dann, was ensure schluckt. `.claude` als Datei -> Ordnerkette scheitert -> Ausnahme geschluckt. Kein Pfad im Code beruehrt die versionierte Projekt-Einstellungsdatei (nur gelesen in `_plugin_decided`).

### Runde 2
**Adversary:** Nachbohren: enabledPlugins als Liste/String oder Wert kein bool: `_plugin_decided` zaehlt nur dict mit Schluessel (Wert egal, auch None/"yes" gilt als entschieden), sonst wird in der lokalen Datei ein Nicht-dict durch {} ersetzt und der Schluessel gesetzt (Code Z.1019-1024); Merge erhaelt alle anderen Schluessel inkl. env (json-Roundtrip der kompletten Daten). Kaputtes JSON/Liste -> `_read_json_object` None -> keine Schreibung (AC-7). Zielordner Symlink: target.absolute() folgt nicht, is_dir folgt -> Schreiben im aufgeloesten Ordner, harmlos. Datei-Modus: tempfile 0600 -> neue Datei 0600, bestehender Modus wird nicht uebernommen (kosmetisch). Einschraenkung: Der Prober-Schreibweg (Symlink-/Rechte-/env-Faelle mit echten Dateien) konnte ich nicht live ausfuehren: der Bash-Schutz der Umgebung blockierte Schnipsel, die die geschuetzte lokale Einstellungsdatei beschreiben; diese Faelle sind durch Code-Lesung plus die Tests test_merge_preserves_existing_keys, test_broken_json_left_untouched, test_explicit_false_is_respected, test_already_true_no_change belegt.
**Implementierer:** Keine Gegenrede; keine versionierten Dateien schreibbar. Randnotiz (LOW): ein einziger Registry-Schluessel ohne passenden installPath wird trotzdem eingeschaltet - spec-konform (Spec Schritt 1).

## Befunde
Keine CRITICAL/HIGH/MEDIUM.
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1020
  Description: Eine neu geschriebene lokale Einstellungsdatei entsteht ueber tempfile mit Modus 0600; bestehende Datei verliert ihre alten Rechte (z. B. 0644). Zudem ist sie nur dann unversioniert, wenn das Zielprojekt sie ignoriert (Claude Code legt dafuer normalerweise eine Ignore-Regel an).
  Spec requirement: Side effects - keine Aenderung versionierter Dateien
  Conflict: kosmetisch, kein Verstoss
  Remediation: optional Modus der Vorlage uebernehmen

## Bestaetigungen
Confirmation:
  AC: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-10, AC-11, AC-12 (automatisch)
  Code reference: core/hooks/herdr_bridge.py:1000
  Evidence: _plugin_enable_reason Z.1002-1026 (Schluessel, entschieden, Merge, atomares Schreiben); Tests gruen
  Status: CONFIRMED
Confirmation:
  AC: AC-8, AC-9
  Code reference: core/hooks/herdr_bridge.py:869
  Evidence: Aufruf vor _ss_tab/_ss_split in try/except; ensure_plugin_enabled wirft nie (Z.1029ff); test_never_raises_and_start_continues, test_start_session_calls_ensure_for_tab_and_split gruen
  Status: CONFIRMED
Confirmation:
  AC: AC-13
  Code reference: core/hooks/herdr_bridge.py:1029
  Evidence: Echtlauf iMac durch Orchestrator nachgereicht (docs/artifacts/fix-728-handoff-plugin/ac13-echtlauf-imac.txt): Wegwerf-Worktree vorher disabled, nach start_session enabled; Log der Nachfolgerin mit "plan-pane: wS:p3 geoeffnet" und "handoff-cleanup: ..."; Gegenprobe realer Fall ohne Fix: 4 Uebergaben ohne diese Zeilen. Testaufbau entfernt.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Implementierung hielt dem Angriff stand.
Tests: 63 passed, 0 failed, 0 übersprungen
Edge cases: geprueft, nichts gebrochen (Schreib-Faelle mit echten Dateien nur per Code-Lesung und vorhandene Tests, siehe Runde 2)
Regressions: None found
Checklist: alle Punkte bewiesen (AC-13 per Echtlauf iMac nachgereicht)

## Geprüfte Dateien

- sha256:6974f93e5127ba4680ab1019ac0c9efbba7725b31ecfdd62ee50e52bd97a83a9  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 3c7c9396df0a3780fa424d6cbb68897fb5789172
- blob:bae111f5c6fc14bc2c775524c1afefb07b85872f  core/hooks/herdr_bridge.py
- fp:a8fbd8ddb5ef10e5efddf82710c84bdda48d336c622ac48c198483f8183abadf  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:6974f93e5127ba4680ab1019ac0c9efbba7725b31ecfdd62ee50e52bd97a83a9  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 3c7c9396df0a3780fa424d6cbb68897fb5789172
- blob:bae111f5c6fc14bc2c775524c1afefb07b85872f  core/hooks/herdr_bridge.py
- fp:a8fbd8ddb5ef10e5efddf82710c84bdda48d336c622ac48c198483f8183abadf  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:6974f93e5127ba4680ab1019ac0c9efbba7725b31ecfdd62ee50e52bd97a83a9  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 3c7c9396df0a3780fa424d6cbb68897fb5789172
- blob:bae111f5c6fc14bc2c775524c1afefb07b85872f  core/hooks/herdr_bridge.py
- fp:a8fbd8ddb5ef10e5efddf82710c84bdda48d336c622ac48c198483f8183abadf  core/hooks/herdr_bridge.py
