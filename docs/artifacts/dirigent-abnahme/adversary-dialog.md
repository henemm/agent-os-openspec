# Adversary Dialog — dirigent-abnahme
Spec: docs/specs/feat-1152-dirigent-abnahme.md
Datum: 2026-12-18 07:40

## Checkliste
- [x] **AC-1:** Given eine nach dem Stichtag geschlossene Aufgabe ohne Abnahme-Marker / When die Runde läuft / Then schreibt der Dirigent die Startmarke und startet genau eine Prüfsitzung mit Label `openspec.dirigent_pruefung` ohne `openspec.ticket`.
- [x] **AC-2:** Given vor dem Stichtag geschlossene oder als „nicht geplant“ geschlossene Aufgaben / When die Runde läuft / Then wird nie geprüft und die Aufgabe gilt als erledigt.
- [x] **AC-3:** Given das Urteil `Abnahme: erreicht` nach der Startmarke von einem Autor mit Schreibrecht / When die Runde läuft / Then gilt die Aufgabe als erledigt und die Prüfsitzung endet nach der Ruhe.
- [x] **AC-4:** Given das erste `Abnahme: nicht erreicht` / When die Runde läuft / Then wird die Registrierung freigegeben, `Abnahme: wieder geöffnet` kommentiert, das Issue geöffnet und `starts[n]` auf 0 gesetzt, sodass die Umsetzung erneut startet.
- [x] **AC-5:** Given das zweite `Abnahme: nicht erreicht` / When die Runde läuft / Then wird nicht wieder geöffnet, `Abnahme: PO entscheidet` kommentiert und „Needs you“ nennt den Grund in Alltagssprache; die Aufgabe startet nicht und das Epic endet nicht.
- [x] **AC-6:** Given der Stand `po` / When der PO `Abnahme: neu` ins Issue schreibt / Then beginnt ein neuer Anlauf mit zurückgesetztem Zähler; eine Zeile im Terminal des Dirigenten bewirkt das nicht.
- [x] **AC-7:** Given der PO schließt das Issue während einer Prüfung (`closedAt` nach der Startmarke oder `not_planned`) / When die Runde läuft / Then öffnet der Dirigent es nicht, fragt nicht, und die Prüfsitzung wird beendet; vor jedem Öffnen wird neu gelesen.
- [x] **AC-8:** Given `status:deferred` oder `Abnahme: zurückgestellt` / When die Runde läuft / Then gibt es keine Prüfsitzung und keine Frage; `Abnahme: neu` hebt die Zurückstellung auf.
- [x] **AC-9:** Given eine geschlossene Aufgabe mit ruhender Umsetzungssitzung / When die Runde läuft / Then endet die Umsetzungssitzung wie bisher, weil `abnahme` erst nach `_eigene_pruefen` angehängt wird.
- [x] **AC-10:** Given ein gh-Fehler oder ein Neustart des Dirigenten / When die Runde läuft / Then wird bei Fehlern nichts geöffnet oder gestartet, und nach einem Neustart ergibt sich der Stand allein aus den Kommentaren, ohne doppelte Prüfung.
- [x] **AC-11:** Given kein Urteil nach 30 Minuten ohne lebende Prüfsitzung / When die Runde läuft / Then erscheint ein Grund unter „Needs you“, und es wird weder geöffnet noch neu geprüft.
- [x] **AC-12:** Given der alte Dirigent und die bestehenden Tests zu `_1150` und `_1151` / When die Suite läuft / Then bleibt alles grün; `dirigent.py` und `dirigent_abnahme.py` sind unverändert.

## Dialog

### Runde 1
**Adversary:** Regelfunktion mit Randfällen geprüft (Gleichstand der Zeiten, Autor ohne Schreibrecht, Urteil vor Startmarke, zweites „nicht erreicht“, PO-Schließung während der Prüfung). Findings: F001 (MEDIUM) Stichtag aus lokaler Rechneruhr statt GitHub-Zeit, Code reference: core/hooks/dirigent_herdr_abnahme.py:106; F002 (LOW) Gleichstand Startmarke/closedAt, :83; F003 (LOW) Label status:deferred wird von `Abnahme: neu` nicht aufgehoben, :75; F004 (LOW) Gleichstand neu/zurückgestellt, :63; F005 (LOW) unvollständige gh-Antwort gilt als erledigt, :26; F006 (LOW) App-Code über Richtwert; F007 (LOW) conftest-Fixture ohne Wirkung, wenn core/hooks nicht im sys.path, tests/conftest.py:118.
**Implementierer:** F001, F002, F005 behoben; F003 als Tech-Lead-Entscheidung: Label wirkt bis zum Entfernen, `Abnahme: neu` hebt nur die Kommentar-Zurückstellung auf (docs/dirigent.md, Test); F004, F006, F007 akzeptiert (bedeutungslos bzw. Richtwert). Code reference: core/hooks/dirigent_herdr_abnahme.py:103

### Runde 2
**Adversary:** Doppelter Start nach Neustart (Startmarke vor hc run, Label hält Platz), #1068 (Regel 6, Neu-Lesen vor Öffnen), gh-Fehlerpfade, Epic-Ende in _planen (Code reference: core/hooks/dirigent_herdr.py:250), conftest-Autouse maskiert keine Fehler, AC-12 (dirigent.py, dirigent_abnahme.py unverändert). Alle 12 Punkte bestätigt, Code reference: core/hooks/dirigent_herdr.py:212, core/hooks/dirigent_herdr_abnahme.py:225. Gesamtsuite: 43 Fehler nur in tests/test_evidence_gate_447.py (git nicht im PATH); identisch auf unverändertem Hauptstand belegt (43 failed), nicht von #1152.
**Implementierer:** siehe Runde 1.

### Runde 3
**Adversary:** Nachprüfung der Fixes: F001 (:103), F002 `s >= zu` (:85), F005 (:26) behoben; Nacharbeit mit neuer Schließung nicht gebrochen (:80); F003 wie entschieden (:79). 130 Tests (1150/1151/1152) grün. Keine neuen Findings. VERDICT: VERIFIED.
**Implementierer:** keine Rückfragen.

Code reference: core/hooks/dirigent_herdr_abnahme.py:103
Code reference: core/hooks/dirigent_herdr_abnahme.py:225
Code reference: core/hooks/dirigent_herdr.py:212
Code reference: core/hooks/dirigent_herdr.py:250

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:a5094df4ca6054715c2856e7acf9dd4966be67f1a28c0ca380d485e2b6f253da  core/hooks/dirigent_herdr.py
- sha256:55f9b678ea440901d898d1d4a8088d17bc62d791bd39828c68d3db96d2bfefd9  core/hooks/dirigent_herdr_abnahme.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:b6df84d39004c4492516dc3df117c71fd0322f87  core/hooks/dirigent_herdr.py
- blob:2fa0b485825f5c77bcddee6dba5823d385414dfa  core/hooks/dirigent_herdr_abnahme.py
- fp:7f826fadd5e801d93f8a3dd8a32c7eb18ef3d9edf7dd553541c109984b48ab3a  core/hooks/dirigent_herdr.py
- fp:fb8444a244b1ebfea669908c82784d5d2f53e3d68abca3b00e20df19b7a17de0  core/hooks/dirigent_herdr_abnahme.py
