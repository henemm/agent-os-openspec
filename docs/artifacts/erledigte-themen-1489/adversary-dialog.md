# Adversary Dialog — erledigte-themen-1489
Spec: docs/specs/fast/erledigte-themen-1489.md
Datum: 2026-12-23 07:31

## Checkliste
- [x] **AC-1:** Given ein offenes Thema, dessen Ticket (`<repo>#<nr>`, ohne Eigentümer als `henemm/<repo>`) in GitHub geschlossen ist / When `entscheidung.py pruefen` läuft (auch der Takt von `leitstand_warten.py` ruft es auf) / Then steht das Thema auf `zustand: erledigt` mit `erledigt.wo = "Ticket geschlossen"` und Zeit, und die Labels der Grundlage sind weg; ein offenes Ticket oder ein nicht lesbarer Zustand (gh-Fehler, Zeitüberschreitung) lässt das Thema unverändert offen.
- [x] **AC-2:** Given Themen mit Zustand `offen` / When die Übersicht „Mit dir zu klären“ berechnet wird (`themen.js zeilen`) / Then erscheint ein Thema nur, wenn seine letzte Prüfung (`geprueft`, ohne Feld `abgelegt`) höchstens 4 Stunden zurückliegt; ältere sind nicht in `offen`, bleiben aber auf der Platte offen. Erledigt-Themen erscheinen nie als offene Karte.
- [x] **AC-3:** Given eine neue oder ersetzte Frage / When `entscheidung.py ablegen` das Thema schreibt / Then setzt es `geprueft` auf die aktuelle Zeit (Karte sofort sichtbar); `entscheidung.py geprueft <schlüssel>` setzt es erneut für ein noch offenes Thema (unbekannt oder nicht offen: Fehler, nichts geschrieben).
- [x] **AC-4:** Given ein offenes Thema mit `geprueft` älter als 4 Stunden / When der Takt von `leitstand_warten.py` läuft / Then nennt die Wartemeldung es genau einmal je Prüfstand („Thema … seit über 4 Stunden nicht geprüft: gegen Ticket und Verlauf prüfen; erledigt → schliessen, noch offen → geprueft“); derselbe Prüfstand wird nicht erneut gemeldet.
- [x] **AC-5:** Given `entscheidung.py ablegen` / When eine neue Frage abgelegt wird / Then läuft vorher dieselbe Ticketprüfung wie in AC-1 über alle offenen Themen (Abgleich vor jeder neuen Frage); ein Fehler dort verhindert das Ablegen nie.
- [x] **AC-6:** Given `core/agents/leitstand.md` (und die generierte Kopie `.claude/agents/leitstand.md`) / Then schreibt die Anleitung dem Leitstand vor, bei Start (auch nach `/clear`), nach jeder Wartemeldung und vor jedem `ablegen` `entscheidung.py pruefen` auszuführen, Erledigtes zu schließen und Geprüftes mit `geprueft` zu bestätigen.
- [x] **AC-7:** Given der echte Fall (drei Themen zum selben Ticket, erfundene Inhalte, ohne `fuer`, Ticket geschlossen) / When `pruefen` läuft / Then sind alle drei erledigt und `themen.js` zeigt keine offene Karte.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-7 mit Attrappen-GH und Temp-Ablage belegt: pruefen erledigt drei Themen am geschlossenen Ticket (eine gh-Abfrage), `repo#5` -> `henemm/repo`, offenes Ticket, kaputtes JSON, gh-Fehler, 30-s-Hänger (nach 20 s abgebrochen) lassen das Thema offen; themen.js: genau 4 h sichtbar, 4 h + 1 s nicht, erledigt nie; geprueft-Befehl lehnt unbekannt, `../x` und nicht offene Themen ab; Mahnung einmal je Prüfstand. 1379-AC-8 unverändert. Befunde: F001 MEDIUM `ablegen` 54 statt <= 50 Zeilen; F002 LOW gh-Abfrage je Takt und Ticket (Spec verlangt Takt, fail-open bleibt); F003 LOW gemahnt vor Meldung (passt zu "genau einmal"); F004 LOW Repo-Name mit führendem `-` (ohne Wirkung).
**Implementierer:** F001 behoben: Abgleich samt #1401-Aufräumen in `_abgleich_still` ausgelagert, `ablegen` jetzt 48 Zeilen, 143 Tests grün. F002 bewusst nicht gedrosselt (Spec: Takt), als Folge-Beobachtung. F003/F004 ohne Änderung.

### Runde 2
**Adversary:** Nachprüfung per ast: Funktionen ticket_geschlossen 13, tickets_pruefen 18, geprueft 12, _mahnen 14, themen_erledigen 26 Zeilen; zweiter pruefen-Lauf ohne Nebenwirkung; Fixture-Änderung in test_leitstand_themen_1379.py setzt nur eine GH-Attrappe. Code reference: core/herdr-app/openspec-cockpit/themen.js:39
Code reference: core/hooks/leitstand_warten.py:270
Code reference: scripts/entscheidung.py:425
**Implementierer:** F001-Fix bestätigt (48 Zeilen); Regression 1379/1401/1489 143 von 143 grün.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED (nach F001-Fix; Adversary meldete AMBIGUOUS allein wegen der 50-Zeilen-Grenze, Fix nachgewiesen)

## Geprüfte Dateien

- sha256:7aa71ba046072c1a5f0c771c4b81f44260eb7a8b4842b68f7e172f15c4c081dd  core/hooks/leitstand_warten.py
- sha256:2ffa4a41c1a65f40c7226de93f0a0c296b4742a8e2aa55e84a2091398d688b05  scripts/entscheidung.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:cc4cffcd7f4c6de96aa3183732d740c42b81b4c5  core/hooks/leitstand_warten.py
- blob:79cb916d7d8e683257675dfb2e3d7110f6ba61c1  scripts/entscheidung.py
- fp:f58f09aaf46106d6d17822c76e9b6f809b0fc8ae3887cdacebb59e4830c88aac  core/hooks/leitstand_warten.py
- fp:9d19ae083823bec98f2ae404b3073901164b0ec8d9e32b7a263ce997467e550e  scripts/entscheidung.py
