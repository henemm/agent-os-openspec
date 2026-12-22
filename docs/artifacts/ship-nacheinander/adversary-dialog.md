# Adversary Dialog — ship-nacheinander
Spec: docs/specs/fast/ship-nacheinander-1426.md
Datum: 2026-12-22 07:06

## Checkliste
- [x] **AC-1:** Liegt der PR-Zweig hinter der Basis (`behind_by > 0`), ruft `ship.py --merge` vor dem Merge `gh pr update-branch <N>` auf und wartet danach erneut auf grüne CI.
- [x] **AC-2:** Liegt der Zweig nicht hinter der Basis, wird kein `update-branch` aufgerufen und der Ablauf bleibt wie bisher (kein zusätzlicher Wartezyklus).
- [x] **AC-3:** Wird die CI nach `update-branch` rot oder läuft in Zeitüberschreitung, wird nicht gemergt (`MERGED=no`, Exit 1).
- [x] **AC-4:** Nach höchstens 3 Aktualisierungsrunden ohne aufgeholten Stand wird nicht gemergt (`MERGED=no`), mit verständlicher Meldung.
- [x] **AC-5:** Ist `behind_by` nicht ermittelbar (API-Fehler), wird wie bisher gemergt; die Prüfung blockiert nie allein wegen eines Abfragefehlers.
- [x] **AC-6:** `UPDATED=<Runden>` erscheint in der Ausgabe, wenn mindestens eine Aktualisierung stattfand.
- [x] **AC-8:** Scheitert `gh pr update-branch` selbst (zum Beispiel Konflikt oder fehlende Rechte), wird nicht gemergt (`MERGED=no`, Exit 1); das ist PO-bestätigt (2026-12-22) und gilt auch für den Wiederholungsversuch nach abgelehntem Merge.
- [ ] **AC-7 (nachgelagert):** Nach Auslieferung steht `strict=true` im Branch-Schutz von `main` und der nächste Hilfszweig-Lauf zeigt `SCOPE=short`. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:**
- Endlosschleife? `bring_up_to_date` zaehlt `rounds` je update-branch und bricht bei `rounds >= UPDATE_ROUNDS` ab; `_wait_new_head` ist durch HEAD_WAIT_S begrenzt. Der Merge-Retry ruft `update_gate` genau einmal. Keine Endlosschleife.
  Code reference: scripts/ship.py:540-562
  Code reference: scripts/ship.py:819-824
- Merge trotz rotem CI nach update-branch? `wait_ci`-Ergebnis ausser green/none liefert (state, rounds, failed) und `update_gate` gibt MERGED=no, Exit 1 zurueck (AC-3).
  Code reference: scripts/ship.py:560-562
  Code reference: scripts/ship.py:576-584
- behind_by None/0/Text: `not behind_by(...)` behandelt None und 0 als ok (AC-5); nicht-numerische Ausgabe (auch "null") faengt `int()` per ValueError zu None ab. Fehlender Kopf/Basis liefert None.
  Code reference: scripts/ship.py:512-525
  Code reference: scripts/ship.py:548
- --no-wait/Basis!=Default/Draft: --no-wait kehrt vor dem Gate zurueck; `baseRefName` des PR ist die Compare-Basis; update-branch laeuft auch fuer Draft vor `merge_pr`, das erst dann ready setzt.
  Code reference: scripts/ship.py:790-795
  Code reference: scripts/ship.py:518
  Code reference: scripts/ship.py:818
- Wettlauf nach update-branch: CI wird erst nach neuem PR-Kopf abgewartet (`_wait_new_head`), die Schleife prueft danach erneut behind; zieht die Basis nach dem Gruen weiter, faengt es der einmalige Merge-Retry. Rest-Wettlauf (Basis bewegt sich nach dem Retry) bleibt, Merge lehnt dann ab und es kommt MERGED=no, kein falsches Gruen.
  Code reference: scripts/ship.py:528-537
  Code reference: scripts/ship.py:819
- update-branch scheitert: returncode != 0 gibt "update-failed", MERGED=no, Exit 1, auch im Retry-Pfad (return vor zweitem merge_pr) (AC-8).
  Code reference: scripts/ship.py:552-555
  Code reference: scripts/ship.py:821-823
- Befund F001 (LOW, anti_pattern): Bei CI-rot/Timeout nach Update gibt `update_gate` ein zweites `CI=<x>` aus, nachdem `main` schon `CI=green` ausgab; Auswerter, die die erste Zeile lesen, sehen gruen neben MERGED=no. Exit-Code und MERGED sind eindeutig, daher kein Bruch einer AC.
  Code reference: scripts/ship.py:579
- Befund F002 (LOW, edge_case): Im Retry-Pfad gibt ein zweiter `update_gate` ein zweites, nicht kumuliertes `UPDATED=<n>` aus.
  Code reference: scripts/ship.py:569
**Implementierer:** Beide Befunde LOW und ohne Wirkung auf Merge-Entscheidung; Tests (221 gruen in tests/test_ship_*.py) belegen AC-1 bis AC-6 und AC-8.

### Runde 2
**Adversary:** Nachpruefung der Rundenzaehlung: Bei 3 erfolgreichen Updates und weiter behind gibt `bring_up_to_date` ("behind", 3), `update_gate` druckt UPDATED=3 und MERGED=no mit Meldung (AC-4, AC-6). Grenze 0 Runden druckt kein UPDATED (AC-2). Kein weiterer Befund.
  Code reference: scripts/ship.py:548-551
  Code reference: scripts/ship.py:568-575
**Implementierer:** Kein Einwand.

## Herkunft der Vorbedingungen

Keine Vorbedingungen ausser gh und gesetzte Basis; kein Fremdinhalt zitiert.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:7c7da61a1145291d626aefb2e80e337908f7091243b9fcb966f4ef0f05ad304d  scripts/ship.py

## Prüfbasis

- base: 2ce41173a715ab1774deb4adedf5a7fc957aff90
- blob:1f1ea4069dda3006d024b87a3522e2c2a6c7717f  scripts/ship.py
- fp:9e637ca6b39365d54ffc9227cd2a968a5b1a5df8fc693c2a595b083def697b21  scripts/ship.py
