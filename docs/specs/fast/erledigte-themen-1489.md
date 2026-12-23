# Mini-Spec: Erledigte Themen verschwinden aus „Mit dir zu klären“ (#1489)

Problem: Offene Themen (`~/.openspec/themen/<schlüssel>/thema.json`) bleiben als Karte stehen, auch wenn das Ticket längst geschlossen oder die Frage entschieden ist, weil der Leitstand `schliessen` nicht aufrief. Regeln statt Modell: Ticketzustand und Alter sind deterministisch prüfbar.

## Acceptance Criteria
- **AC-1:** Given ein offenes Thema, dessen Ticket (`<repo>#<nr>`, ohne Eigentümer als `henemm/<repo>`) in GitHub geschlossen ist / When `entscheidung.py pruefen` läuft (auch der Takt von `leitstand_warten.py` ruft es auf) / Then steht das Thema auf `zustand: erledigt` mit `erledigt.wo = "Ticket geschlossen"` und Zeit, und die Labels der Grundlage sind weg; ein offenes Ticket oder ein nicht lesbarer Zustand (gh-Fehler, Zeitüberschreitung) lässt das Thema unverändert offen.
- **AC-2:** Given Themen mit Zustand `offen` / When die Übersicht „Mit dir zu klären“ berechnet wird (`themen.js zeilen`) / Then erscheint ein Thema nur, wenn seine letzte Prüfung (`geprueft`, ohne Feld `abgelegt`) höchstens 4 Stunden zurückliegt; ältere sind nicht in `offen`, bleiben aber auf der Platte offen. Erledigt-Themen erscheinen nie als offene Karte.
- **AC-3:** Given eine neue oder ersetzte Frage / When `entscheidung.py ablegen` das Thema schreibt / Then setzt es `geprueft` auf die aktuelle Zeit (Karte sofort sichtbar); `entscheidung.py geprueft <schlüssel>` setzt es erneut für ein noch offenes Thema (unbekannt oder nicht offen: Fehler, nichts geschrieben).
- **AC-4:** Given ein offenes Thema mit `geprueft` älter als 4 Stunden / When der Takt von `leitstand_warten.py` läuft / Then nennt die Wartemeldung es genau einmal je Prüfstand („Thema … seit über 4 Stunden nicht geprüft: gegen Ticket und Verlauf prüfen; erledigt → schliessen, noch offen → geprueft“); derselbe Prüfstand wird nicht erneut gemeldet.
- **AC-5:** Given `entscheidung.py ablegen` / When eine neue Frage abgelegt wird / Then läuft vorher dieselbe Ticketprüfung wie in AC-1 über alle offenen Themen (Abgleich vor jeder neuen Frage); ein Fehler dort verhindert das Ablegen nie.
- **AC-6:** Given `core/agents/leitstand.md` (und die generierte Kopie `.claude/agents/leitstand.md`) / Then schreibt die Anleitung dem Leitstand vor, bei Start (auch nach `/clear`), nach jeder Wartemeldung und vor jedem `ablegen` `entscheidung.py pruefen` auszuführen, Erledigtes zu schließen und Geprüftes mit `geprueft` zu bestätigen.
- **AC-7:** Given der echte Fall (drei Themen zum selben Ticket, erfundene Inhalte, ohne `fuer`, Ticket geschlossen) / When `pruefen` läuft / Then sind alle drei erledigt und `themen.js` zeigt keine offene Karte.

## Was darf sich nicht ändern
- Aussehen der Karten, Gesprächsansicht, „Für dich entschieden“ (nur `entschieden`-Themen) bleiben unverändert.
- Der Freigabe-Abgleich (`fuer`, #1379 AC-8) bleibt; alle neuen Prüfungen sind fail-open (Fehler = Thema bleibt wie es ist).
- Ablage von Themen ohne `geprueft` (ältere): `abgelegt` gilt als Zeitpunkt der Prüfung.

## Außerdem
- `docs/bedienung.md`: ein Satz bei „Mit dir zu klären“ (4-Stunden-Regel, Ticket zu → Karte weg).
- Nicht dabei: Änderung am Aussehen, Modellprüfung des Satzinhalts im Ticket (Leitstand prüft nach Meldung selbst).
- Alternative (verworfen): Ticketprüfung im Cockpit (JS) per `gh`; würde die Schnittstelle je Rechner verdoppeln. Kippt, wenn ADR zur reinen Anzeige-Schicht das verlangt.

## Manuelle Test-Schritte
1. Keine.

## Scope
- **Affected Files:** `scripts/entscheidung.py`, `core/hooks/leitstand_warten.py`, `core/herdr-app/openspec-cockpit/themen.js`, `core/agents/leitstand.md` (+ `.claude/agents/leitstand.md`), `docs/bedienung.md`, `tests/test_leitstand_erledigt_1489.py`, `changes/1489-erledigte-themen.md`
- **Estimated Changes:** ~70 Zeilen App-Code

## Definition of Done
- [ ] Jede AC durch automatischen Test belegt (gh per Attrappe `GH`)
- [ ] Bestehende Themen-Tests (1379, 1380, 1394, 1401) grün

## Test Plan
- `pytest tests/test_leitstand_erledigt_1489.py` (neu, je AC mindestens ein Test, zuerst rot; `GH`-Attrappe, `OPENSPEC_THEMEN_DIR` im Temp-Ordner; `themen.js` per `node`)
- `pytest tests/test_leitstand_themen_1379.py tests/test_leitstand_themen_1401.py tests/test_herdr_app_uebersicht_1380.py` (Regression)
