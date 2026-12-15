# Adversary Dialog — fusszeile-phase8-ohne-pr-947
Spec: docs/specs/fast/fusszeile-phase8-ohne-pr-947.md
Datum: 2026-12-15 20:30

## Checkliste
- [x] **AC-1:** Issue geschlossen, `gh pr list --state all` ohne Treffer zur Nummer, kein unausgelieferter Commit: `endstate` liefert ENDSTATE=done, eine `FOOTER=`-Zeile, die mit „✅ Erledigt“ beginnt (kein ⏳, kein ❗), und `SHIP_STATUS=skipped`, für `open`, `running` und `failed`, im Auto- und im manuellen Modus.
- [x] **AC-2:** Mit offenem PR zur Nummer (Titel oder Text nennt `#N`) bleibt der Stand `open`/`running`/`failed` mit unveränderter Fußzeile.
- [x] **AC-3:** Issue offen oder `gh` scheitert (Exit 1): Stand und Fußzeile unverändert.
- [x] **AC-4:** Gibt es einen nicht in `origin/main` liegenden Commit mit `#N` im Betreff, gilt der Auftrag nicht als erledigt: Stand bleibt unverändert.
- [x] **AC-5:** Gemergter PR und geschlossenes Issue: weiterhin `ship_status: done` (#927).
- [x] **AC-6:** `docs/befehle/60-validate.md` nennt `skipped` und den Abgleich für Analyse- und Betriebsaufträge ohne PR.

## Dialog

### Runde 1
**Adversary:** Angriffe selbst ausgefuehrt. (a) Praefix: `git log --grep=#94` trifft `#9470`; Wegwerf-Repo bestaetigt, dass der Python-Filter `(?!\d)` (workflow.py:5385) das abfaengt: N=94 trifft nur `#94`, N=947 trifft `#9470` nicht. (b) Zweig geloescht ohne Merge: kein Treffer, "nein" (unerreichbarer Code, nicht pruefbar). (c) Squash-gemergter Zweig: gemergter PR -> `done` in `_endstate_outcome` (6216) vor der Zweigpruefung; ohne PR-Treffer jedoch (Suche jenseits `--limit 30`) wuerde ein squash-gemergter Zweig mit Commit `#N` auf dem Zweig als "ja" unausgeliefert gelten -> Stand bleibt (sicher). (d) Kein `origin/main`: `rev-parse` Exit != 0 -> unbekannt -> unveraendert (5372-5375). (e) gh scheitert/Timeout/kaputtes JSON in `_reconcile_pr_any`: unbekannt -> None (5341-5360). (f) Ausnahmen in `_endstate_reconcile`: `except (Exception, SystemExit)` liefert unveraenderten Stand. (g) Alter PR jenseits `--limit 30` bei `--state all`: Suche nach Nummer liefert max. 30 Treffer nach Relevanz; ein vorhandener PR koennte verfehlt werden -> falsches `skipped`. Gleiche Schwaeche existiert in #927 (`merged`), aber nur der neue Pfad schreibt bei "nein" ein Ergebnis. Abmilderung: Zweigpruefung greift zusaetzlich. (h) Regression #927: `test_endstate_abgleich_927.py` gruen (12 passed zusammen mit #947-Tests).
**Implementierer:** (nicht beteiligt, Kontextisolation)

### Runde 2
**Adversary:** Nachpruefung eigener Zweifel. Zu (g): Das Risiko ist real, aber begrenzt: noetig sind Issue zu, `--state all` Treffer ausserhalb der Top 30 und keinerlei `#N`-Commit ausserhalb origin/main; ein gemergter PR waere dann aber fuer `merged` ebenso unsichtbar (identisches Limit/Suche), sodass der Zustand nur bei wirklich unsichtbarem PR kippt. Folge: `skipped` statt `done`, kein Code-Verlust. LOW. Zu veraltetem lokalem `origin/main` (nicht gefetcht): Commit gilt als unausgeliefert -> Stand bleibt, sicher. Testluecke: Tests nutzen Issue 9470, kein Test fuer Praefix (#94 vs #947), fehlendes `origin/main` oder `pr list --state all` allein fehlschlagend; Verhalten per Code und Wegwerf-Repo bestaetigt. LOW. Gesamtlauf: 5708 passed, 10 skipped, 0 failed (test-run-output.txt).
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict


Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:5341
  Description: `gh pr list --search N --state all --limit 30` kann einen vorhandenen PR bei sehr vielen Treffern verfehlen; dann "nein".
  Spec requirement: AC-2 — offener PR zur Nummer haelt den Stand unveraendert
  Conflict: Nur bei >30 relevanteren Suchtreffern und gleichzeitig fehlendem Zweig-Commit; analoge Schwaeche in #927.
  Remediation: Optional Treffer-Anzahl == Limit als unbekannt werten.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:5365
  Description: Keine Tests fuer Nummern-Praefix, fehlendes origin/main, getrenntes Scheitern von `pr list --state all`; Code korrekt (manuell belegt).
  Spec requirement: AC-4 — unausgelieferter Commit blockiert
  Conflict: Testluecke, kein Fehlverhalten.
  Remediation: Tests ergaenzen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:6224
  Evidence: `_endstate_outcome` liefert skipped bei closed+merged nein+any nein+commits nein; Test ac1 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5360
  Evidence: PR-Treffer (jeder State) -> "ja" -> None; Test ac2 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:6214
  Evidence: Issue nicht "ja" oder gh-Fehler -> None; Test ac3 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5385
  Evidence: Commit `#N` ausserhalb origin/main -> "ja" -> None; Praefix per Regex abgefangen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6217
  Evidence: merged == ja -> done vor jeder neuen Pruefung; #927-Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:6224
  Evidence: docs/befehle/60-validate.md:154 nennt skipped, Abgleich und Bedingungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:6227
  Evidence: `_endstate_reconcile` schreibt Outcome, finalisiert, fail-open bei Exception.
  Status: CONFIRMED

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 5708 passed, 0 failed, 10 uebersprungen
Edge cases: geprueft, nur LOW-Befunde F001/F002
Regressions: keine
Checklist: 6/6

## Geprüfte Dateien

- sha256:3b1f129b63718614849f880ecf4cb33512eb63e82513c1797f8368022f399dda  core/hooks/workflow.py

## Prüfbasis

- base: 2043bde3e76c66e68414face4205f0fd8c122771
- blob:fdaf9899072c9e9270ed39aea1a296216df866ee  core/hooks/workflow.py
- fp:224a6e61a21633f0d438bce87470817a305485a278764df226ea4bc488fa0590  core/hooks/workflow.py
