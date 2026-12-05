# Adversary Dialog — fix-593-kurztitel
Spec: docs/specs/fix-593-kurztitel.md
Datum: 2026-12-05 11:47

## Checkliste
- [x] **Input:** Issue-Titel mit Markern, Slash-Befehlen oder Git-Wörtern; offene PRs mit Querverweisen im Body.
- [x] **Output:** Kurztitel ohne Marker und ohne führende Slash-Befehle, Git-Wörter in Alltagssprache; Ausschluss nur bei Titel-Nummer, Branch-Nummer oder Schließwort.
- [x] **Side effects:** keine.
- [x] **AC-1 (F001):** Given ein Titel mit Markern „❗ Du:“, „✅“, „⏳“, „‼️“, „ℹ️“, „⚙“ / When `short_title` läuft / Then enthält das Ergebnis keines dieser Zeichen und weder U+FE0F noch U+200D.
- [x] **AC-2 (F001):** Given ein Titel mit „/50-implement“ oder „/clear“ am Wortanfang sowie ein Pfad „core/hooks“ / When `short_title` läuft / Then beginnt kein Wort mit `/` vor Buchstabe oder Ziffer und der Pfad bleibt unverändert.
- [x] **AC-3 (F002):** Given ein Titel „Branch mergen und Worktree aufräumen“ / When `short_title` läuft / Then stehen dort Ersatzwörter aus der Tabelle (z. B. „Arbeitsstand“, „Arbeitsordner“) statt einer Lücke.
- [x] **AC-4 (F002):** Given jedes Ersatzwort der Tabelle und ein Git-Wort ohne Tabelleneintrag / When `klartext_gate.MUSTER` bzw. `_git_free` prüft / Then trifft `MUSTER` kein Ersatzwort, das unbekannte Wort entfällt, und bei nicht importierbarem `klartext_gate` bleibt der Text unverändert.
- [x] **AC-5 (F003):** Given ein offener PR mit Body „Folge zu #589, siehe auch #12“ ohne Schließwort / When `_open_pr_numbers` läuft / Then kommen 589 und 12 nicht im Ergebnis vor.
- [x] **AC-6 (F003):** Given offene PRs mit Body „closes #5“, „Fixes: #6“, „RESOLVED #7“, Titel „fix(#8): x“ und Branch „feat-9-x“ / When `_open_pr_numbers` läuft / Then enthält das Ergebnis 5, 6, 7, 8 und 9.
- [x] **AC-7 (Zeilenform):** Given ein Titel, der nach der Bereinigung leer ist (nur Marker), und ein sehr langer Titel / When die Zeile gebaut wird / Then erscheint für den leeren Titel „Aufgabe #N“, der lange Titel hat höchstens 60 Zeichen, und die ✅-Zeile bleibt eine einzige Zeile.
- [x] **AC-8 (Regression):** Given der bestehende Testsatz zu #589 / When er läuft / Then ist er unverändert grün.
- [x] **AC-9 (Version):** Given der Patch / When `CHANGELOG.md`, `.claude-plugin/plugin.json` und `CLAUDE.md` geprüft werden / Then nennen alle Version 4.32.4 und das CHANGELOG führt Issue #593.

## Dialog

### Runde 1
**Adversary:** Tests selbst gelaufen: 26 passed (test_kurztitel_593 + test_naechster_vorschlag_589). Probe per Skript: "/clear" -> "clear"; "❗ Du: ✅" -> "Du:"; "a‼️b" -> "a b"; Pfad "Wort/Wort", "a/b" unveraendert; "\"/clear\" und `/x`" -> Slash entfernt; "Pull   Request  oeffnen" -> "Aenderungsvorschlag oeffnen"; "BRANCH Merge" -> "Arbeitsstand Zusammenfuehrung"; "main-Zweig" -> "Hauptstand".
**Implementierer:** Code reference: core/hooks/next_suggestion.py:231 (_ohne_marker, Kategorie So + _MARKER_EXTRA U+203C/2049/2139/FE0F/200D), core/hooks/next_suggestion.py:53 (_SLASH_CMD_RE, Lookbehind schuetzt Pfade), core/hooks/next_suggestion.py:57 (_GIT_ERSATZ), core/hooks/next_suggestion.py:218 (_git_free fail-open bei ImportError, unbekannter Treffer -> '').

### Runde 2
**Adversary:** PR-Body-Probe: "Fix: #5" ->{5}; "fixes#5" ->{5}; "prefix #5" -> leer (korrekt); "Closes\n#7" ->{7}; "closed: #3" ->{3}; "Fixed #4"; "Fixes #59300" ->{59300} (nicht 593, korrekt). Titel "fix(#8)" und Branch feat-9 per Tests. Randfaelle: Titel nur aus Marker -> '' -> Fallback "Aufgabe #N" (Zeilen 276, 334); Laenge TITLE_MAX=60.
**Implementierer:** Code reference: core/hooks/next_suggestion.py:50 (_CLOSE_RE mit \b, Doppelpunkt optional), core/hooks/next_suggestion.py:150 (_open_pr_numbers: Titel #N, Body nur Schliesswort, Branch), core/hooks/next_suggestion.py:238 (short_title), core/hooks/next_suggestion.py:37 (TITLE_MAX).

Findings (alle LOW, nicht blockierend):
Finding F001: Severity LOW, Category edge_case. Code reference: core/hooks/next_suggestion.py:231. Description: So-Zeichen wie (c) und Grad (Preis 5 Grad) werden aus normalen Titeln entfernt ("Preis 5° © Test" -> "Preis 5 Test"). Spec requirement: AC-1 — Marker entfernen. Conflict: Kosmetisch; per Spec-Entscheidung (Kategorie So) akzeptabel. Remediation: keine noetig.
Finding F002: Severity LOW, Category edge_case. Code reference: core/hooks/next_suggestion.py:53. Description: absoluter Pfad "/home/x" im Titel verliert den fuehrenden Slash ("home/x"). Spec requirement: AC-2. Conflict: Spec nimmt Wortanfang-Slash bewusst aus. Remediation: keine.

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

## Confirmations

Confirmation:
  AC: Input
  Code reference: core/hooks/next_suggestion.py:150
  Evidence: verarbeitet Titel, Body, Branch
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/next_suggestion.py:238
  Evidence: short_title Pipeline
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/next_suggestion.py:218
  Evidence: reine Funktionen, keine Schreibzugriffe
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/next_suggestion.py:231
  Evidence: Probe '❗ Du: ✅' -> 'Du:'
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/next_suggestion.py:53
  Evidence: Probe Slash/Pfad
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:57
  Evidence: Probe Ersatzwoerter
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/next_suggestion.py:218
  Evidence: Tests gruen, fail-open Zeile 224
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/next_suggestion.py:150
  Evidence: prefix #5 -> leer; Body ohne Schliesswort ausgeschlossen
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/next_suggestion.py:50
  Evidence: Probe 5,6,7,8,9 per Tests
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/next_suggestion.py:276
  Evidence: Fallback Aufgabe #N, 60 Zeichen
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/next_suggestion.py:150
  Evidence: 26 passed
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/next_suggestion.py:37
  Evidence: CHANGELOG, plugin.json, CLAUDE.md nennen 4.32.4 und #593
  Status: CONFIRMED

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 26 passed, 0 failed, 0 übersprungen
Edge cases: All checked, only two LOW cosmetic notes
Regressions: None found
Checklist: 12/12 points proven

## Geprüfte Dateien

- sha256:fa76c7045bb8867d5436afa221b6110638834ab14c6c786e0ac4439e7fe498f5  core/hooks/next_suggestion.py

## Prüfbasis

- base: 032e1d537fef84767172672c4f56bf4e99a34de0
- blob:a5211a9d01e29dac14baf2cc3da10591edd92149  core/hooks/next_suggestion.py
- fp:aab48d759c81e1308cba40987a76c9de07db51d520e2d3620f35162507e47cfb  core/hooks/next_suggestion.py

## Geprüfte Dateien

- sha256:fa76c7045bb8867d5436afa221b6110638834ab14c6c786e0ac4439e7fe498f5  core/hooks/next_suggestion.py

## Prüfbasis

- base: 032e1d537fef84767172672c4f56bf4e99a34de0
- blob:a5211a9d01e29dac14baf2cc3da10591edd92149  core/hooks/next_suggestion.py
- fp:aab48d759c81e1308cba40987a76c9de07db51d520e2d3620f35162507e47cfb  core/hooks/next_suggestion.py
