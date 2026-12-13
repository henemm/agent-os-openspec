# Adversary Dialog — fernstart-projektordner-887
Spec: docs/specs/fast/fernstart-projektordner-887.md
Datum: 2026-12-13 13:48

## Checkliste
- [x] **AC-1:** Given ein Server-Pfad `/home/hem/<repo>` oder `/home/hem/<repo>/.claude/worktrees/x` / When `_start_session_remote` für einen Mac startet / Then wird `workspace create` mit `--cwd /Users/hem/Developer/<repo>` (Repo-Wurzel) aufgerufen, nie mit dem Server-Pfad.
- [x] **AC-2:** Given ein Pfad, der mit `/Users/` beginnt (z. B. der Ordner vom Starter) / When der Fernstart läuft / Then bleibt er unverändert; ein Pfad, der weder `/home/hem/<repo>` noch `/Users/…` ist, wird unverändert weitergereicht (Prüfung AC-3 fängt Fehler ab).
- [x] **AC-3:** Given `workspace create` ist durch und `pane get <neu>` meldet `result.pane.cwd` / When dieser cwd vom Ziel abweicht / Then wird vor `pane run` der Arbeitsbereich geschlossen und `(False, <Grund mit Soll und Ist>)` zurückgegeben; es wird nichts gestartet.
- [x] **AC-4:** Given `pane get` meldet den erwarteten cwd, oder meldet keinen cwd-Wert / When der Fernstart läuft / Then geht er wie bisher weiter (`pane run`, Nachprüfung, Erfolg).
- [x] **AC-5:** Given `pane get` vor dem Start scheitert / When der Fernstart läuft / Then wird der Arbeitsbereich geschlossen und der Start meldet Fehlschlag, nie ein stilles Starten.

## Dialog

### Runde 1
**Adversary:** Testlauf 56 passed (test_fernstart_cwd_887, test_handoff_ort_585, test_fix_706). remote_cwd gesondert geprobt: /home/hem -> unveraendert; /home/hem/ -> unveraendert; /home/hem//x -> unveraendert (leeres Segment, kein Treffer); /home/hem/r/ -> /Users/hem/Developer/r; Worktree-Pfad -> Repo-Wurzel; /home/hemx/r unveraendert; None/5/bytes -> str(), wirft nie. Randfaelle: /home/hem/.. -> /Users/hem/Developer/.. und Pfad mit Zeilenumbruch am Ende werden uebersetzt (Finding F001/F002, LOW). Nicht-JSON-Ausgabe von pane get -> except -> actual None -> weiter (AC-4 "kein cwd-Wert", aber auch bei kaputtem JSON: stilles Weiterstarten ohne Pruefung, F003 LOW/AMBIGUOUS).
**Implementierer:** (nicht beteiligt, Adversary-Lauf)

### Runde 2
**Adversary:** Fehlerpfade: pane get Exit!=0 oder Timeout -> _ssr_check_cwd schliesst Arbeitsbereich (herdr_bridge.py:1124) und liefert Grund, Aufrufer gibt (False, ...) vor pane run zurueck (:1003-1005). Abweichung -> Grund mit Soll und Ist. Trailing-Slash-Vergleich per rstrip("/"). Rueckgabeform (bool,str) und info["pane"|"workspace"] unveraendert (Tests 585 gruen). Lokaler start_session nicht beruehrt (Diff nur Remote-Zweig). Version 4.48.41 in plugin.json, CHANGELOG ergaenzt. Symlink-/Gross-Kleinschreibungs-Abweichungen auf dem Mac koennten Fehlalarm erzeugen (Pfad wird dann sicher abgelehnt, fail-closed, kein Schaden).
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

### Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:998
  Evidence: remote_cwd (Zeile 1091ff) uebersetzt /home/hem/<repo>[/...] auf /Users/hem/Developer/<repo>; workspace create erhaelt target; Test test_workspace_create_gets_translated_cwd gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:1099
  Evidence: nur Regex /home/hem/<repo> trifft; /Users/... und fremde Pfade bleiben str(cwd), live geprobt.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:1106
  Evidence: Abweichung -> workspace close + Grund mit Soll und Ist, False vor pane run; test_cwd_mismatch_closes_before_run gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:1117
  Evidence: gleicher oder fehlender cwd -> None -> pane run; Tests test_cwd_ok_runs, test_missing_cwd_value_still_runs gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:1124
  Evidence: pane get Fehler/Timeout -> close + Fehlschlag; test_pane_get_failure_before_run_closes gruen.
  Status: CONFIRMED

### Findings
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1099
  Description: /home/hem/.. wird zu /Users/hem/Developer/.. (Segment ".." als Repo-Name).
  Spec requirement: AC-2 — nicht passende Pfade unveraendert
  Conflict: Randfall ausserhalb realer Eingaben; AC-3-Pruefung faengt Abweichung ab.
  Remediation: Segmente "." und ".." ausschliessen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1099
  Description: "$" matcht vor abschliessendem Zeilenumbruch, "/home/hem/r\n" wird uebersetzt und der Umbruch geht verloren.
  Spec requirement: AC-2
  Conflict: theoretisch; Remediation: re.fullmatch statt match mit $.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1117
  Description: Unlesbares JSON von pane get (Exit 0) wird wie "kein cwd-Wert" behandelt, Start geht ohne Pruefung weiter.
  Spec requirement: AC-4 — fehlender cwd-Wert darf weitergehen; kaputtes JSON nicht explizit geregelt
  Conflict: Spec unklar, vertretbar (Rueckwaertskompatibilitaet).
  Remediation: Entscheidung dokumentieren.

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 56 passed, 0 failed, 0 uebersprungen
Edge cases: nur LOW-Funde (F001-F003), nichts gebrochen
Regressions: None found
Checklist: 5/5 points proven

## Geprüfte Dateien

- sha256:537a140d146117ea0724001fa58ae28b77be56f8d7985b645d4238b76a9fb3a1  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 3be46eeee6720e09dbf1a7ba35d0fa32241e6a46
- blob:08c110f15808fa40854da3e8408f8e49ea5967a4  core/hooks/herdr_bridge.py
- fp:4f2c7d3bec01cddb3cd939ca52fafc98b162c6137e80cfb1dc86dad756b26b82  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:537a140d146117ea0724001fa58ae28b77be56f8d7985b645d4238b76a9fb3a1  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 3be46eeee6720e09dbf1a7ba35d0fa32241e6a46
- blob:08c110f15808fa40854da3e8408f8e49ea5967a4  core/hooks/herdr_bridge.py
- fp:4f2c7d3bec01cddb3cd939ca52fafc98b162c6137e80cfb1dc86dad756b26b82  core/hooks/herdr_bridge.py
