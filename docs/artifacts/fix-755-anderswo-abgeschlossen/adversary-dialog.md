# Adversary Dialog — fix-755-anderswo-abgeschlossen
Spec: docs/specs/fast/fix-755-anderswo-abgeschlossen.md
Datum: 2026-12-09 16:25

## Checkliste
- [x] **AC-1:** `reconcile` gibt bei geschlossenem Issue und gemergtem PR `ISSUE_CLOSED=ja` und `SUGGEST_COMMAND=workflow.py closed-elsewhere` aus und lässt den State unverändert (ohne `--apply`).
- [x] **AC-2:** `reconcile` gibt bei offenem Issue oder ohne gemergten PR keine `SUGGEST_COMMAND`-Zeile aus und schlägt weiter die bisherige Phase/den bisherigen Schritt vor; bei gh-Fehler steht `ISSUE_CLOSED=unbekannt`.
- [x] **AC-3:** `closed-elsewhere` archiviert bei geschlossenem Issue und gemergtem PR den aktiven Workflow mit `status: completed_elsewhere`, entfernt State-Datei und aktiven Verweis und gibt den Claim frei.
- [x] **AC-4:** `closed-elsewhere` bricht bei offenem Issue, fehlendem gemergtem PR oder unbekanntem Ergebnis mit `BLOCKED:` und Exit 1 ab; der Workflow bleibt aktiv und unverändert.
- [x] **AC-5:** `abandon` verhält sich unverändert (Status `abandoned`, Begründung Pflicht).

## Dialog

### Runde 1
**Adversary:** Tests: tests/test_closed_elsewhere_755.py + test_reconcile_514.py + test_workflow_abandon_82.py im venv: 22 passed. Echter Durchlauf im Wegwerf-Projekt (git init, `workflow.py start fix-77-demo`, gh per PATH-Stub, GH_MODE=closed|open|nopr|fail):
- reconcile (closed): ISSUE_CLOSED=ja, PR_MERGED=ja, SUGGEST_STEP=-, SUGGEST_COMMAND=workflow.py closed-elsewhere, rc 0, State-Hash unveraendert (AC-1).
- reconcile (open): ISSUE_CLOSED=nein, SUGGEST_STEP=/10-context, keine SUGGEST_COMMAND; (fail): ISSUE_CLOSED=unbekannt, PR_MERGED=unbekannt, alte Phase/Schritt (AC-2).
- closed-elsewhere bei open / nopr / fail: `BLOCKED: ... Nichts veraendert.` auf stderr, rc=1, State-Hash identisch, .active-Symlink bleibt (AC-4).
- closed-elsewhere bei closed: Ausgabe "anderswo abgeschlossen", rc 0; State-Datei weg, .active weg, Archiv `_archive/fix-77-demo.json` mit status `completed_elsewhere` + `completed_elsewhere_at` (AC-3). Claim: Wegwerf-Projekt ohne Claim, `_claim_release` ist fail-open und laeuft im Helfer (Code reference unten).
- Zweiter Aufruf nach Archivierung: FATAL "no matching workflow file", kein Doppel-Archiv (idempotent genug).
- gh fehlt (PATH ohne gh, `_reconcile_issue_closed` direkt): `unbekannt` (FileNotFoundError durch `except Exception`), ebenso ohne Issue-Nummer; also BLOCKED. Timeout teilt denselben Pfad (`subprocess.TimeoutExpired` ist Exception).
**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** Regressionen: `abandon` -> Reihenfolge vorher: status setzen, `_claim_release`, archivieren, State/Link loeschen, `_persist_env(None)`, `_herdr("clear")`, dann Ausgabe; jetzt identisch im Helfer `_release_and_archive`, Ausgabe nachher. Nutzungsfehler ohne Reason bricht weiter vor `_read_active`. Test AC-5 + test_workflow_abandon_82 gruen. Befehlstabelle: `"closed-elsewhere": cmd_closed_elsewhere` und Usage-Zeile vorhanden; Aufruf real funktioniert. Beim Blockieren wird vor jedem Schreiben beendet (sys.exit(1) vor Statusaenderung), keine Teilmutation. Reihenfolge-Risiko: Status wird auf dem In-Memory-Dict gesetzt, bei Fehler im Helfer (z.B. Archiv nicht schreibbar) bleibt die Datei auf Platte unveraendert, da erst geschrieben wird nach Archiv; abandon hat dasselbe Verhalten wie zuvor.
Beobachtungen (kein Verstoss): (1) Archiv-Status `completed_elsewhere` wird in Statistik/Retro (workflow.py:6302) wie regulaer abgeschlossen behandelt, nicht als abgebrochen -> spec-konform. (2) Pruefung `_reconcile_pr_merged` ist Textsuche `#N` in PR-Titel/Body (bestehende Logik, Out of Scope; ein PR, der nur `#77` erwaehnt, genuegt). Das schwaecht den Nachweis marginal, ist aber ererbtes, in #514 bereits akzeptiertes Verhalten. (3) Mein erster Probelauf mit /usr/bin/python3 (Python 3.9) scheiterte an `str | None`: Umgebungsartefakt, vorhandener Code, nicht aus dem Diff.
**Implementierer:** (nicht beteiligt)

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:5243
  Evidence: issue_closed==ja und pr==ja setzt suggest_command; cmd_reconcile gibt ISSUE_CLOSED und SUGGEST_COMMAND aus (5270, 5274); Realdurchlauf bestaetigt, State unveraendert.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5198
  Evidence: `_reconcile_issue_closed` liefert unbekannt bei fehlendem Issue/gh-Fehler/Timeout/Exception; else-Zweig (5247) behaelt Phase/Schritt; Realdurchlauf open/fail ohne SUGGEST_COMMAND.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:5529
  Evidence: status completed_elsewhere, `_release_and_archive` (5496) ruft _claim_release, schreibt Archiv, loescht State + Symlink; Realdurchlauf belegt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5523
  Evidence: Bedingung issue_closed != ja or pr != ja -> BLOCKED auf stderr, sys.exit(1) vor jeder Mutation; Realdurchlauf open/nopr/fail: rc=1, Hash gleich, Symlink bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:5487
  Evidence: abandon setzt weiter status abandoned, Pflicht-Reason (5481), identische Seiteneffekt-Reihenfolge im Helfer; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: Geaenderte Datei (required-files)
  Code reference: core/hooks/workflow.py:8140
  Evidence: Befehlstabelle enthaelt closed-elsewhere, Usage-Zeile bei Zeile 30.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)


## Verdict

VERDICT: VERIFIED
Tests: 22 passed, 0 failed, 0 uebersprungen (gezielte Auswahl)

## Geprüfte Dateien

- sha256:b036041d53bc186614a2dfca9dc5eb2fd5789da02de9b5927b9064f1c2e27eef  core/hooks/workflow.py

## Prüfbasis

- base: 68ae997e8cec01387fea684c816ab145ec6b77e2
- blob:388e048257db993d376e17485405ac81909920f2  core/hooks/workflow.py
- fp:2fc3eb0d892bc1e5e31bcd0ed65d396b07643e43ae4edd4b4222eef97064e730  core/hooks/workflow.py
