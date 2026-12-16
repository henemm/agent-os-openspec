# Mini-Spec: Dirigent-Seitenleiste (#962)

Umsetzung im Repo henemm/henemm-infra (`scripts/seitenleiste.py`, ggf. `scripts/unteraufgaben-seitenleiste.sh`,
`tests/test_unteraufgaben_seitenleiste.py`), Auslieferung dort. Gestaltung: freigegebener Entwurf A
(PO 2026-12-16, Issue #962, Vorschau `docs/artifacts/dirigent-seitenleiste-962/`). Reine Regeln, nur lesend.

## Scope
- Betroffen: `scripts/seitenleiste.py` (höchstens 250 Zeilen App-Code), ggf. `scripts/unteraufgaben-seitenleiste.sh`; Tests in `tests/test_unteraufgaben_seitenleiste.py`.
- Neue Datei: Merkdatei der Leiste (Dauer), im Dirigent-Ordner; keine neue Abhängigkeit, keine neue Berechtigung.
- Nicht Teil: Dienst-Aufruf der Leiste (seit #936 entfallen), Änderung von `rechner.json` (gehört #963).

## Definition of Done
- [ ] Alle ACs mit Tests belegt, Tests grün (rot zuerst), Bestand grün.
- [ ] Echte Leiste auf dem Server im Issue belegt, infra#670 und #714 geschlossen.
- [ ] Auslieferung in henemm-infra per PR, Doku und Issues aktualisiert.

## Test Plan
- Unit-Tests mit gestellten herdr-/gh-Antworten und Testdateien (`wartet.json`, `stand.json`, `rechner.json`) je AC-1 bis AC-8, inkl. Randfälle (Eintrag ohne Rechner, kaputte Datei, nicht erreichbarer Rechner, Statuswechsel).
- Lauf der echten Leiste auf dem Server für AC-9.

## Acceptance Criteria
- **AC-1:** Given Einträge in `wartet.json` (Grund `abnahme_po`, `epic_po` oder keiner, `rechner` auch null) oder eine Sitzung mit herdr-Status blocked / When die Leiste ausgegeben wird / Then steht direkt unter dem Kopf der Block „Braucht dich (N)“ mit je einer Zeile ❗ <Titel> und dem Grund („Abnahme“, „Epic-Abnahme“, sonst „Sitzung wartet“); ohne Einträge entfällt der Block ganz.
- **AC-2:** Given ein Eintrag im Block „Braucht dich“ oder eine Sitzung im Zustand „steht“ / When die Leiste ausgegeben wird / Then zeigt die Zeile darunter „wartet seit <Dauer>“ bzw. „steht seit <Dauer> (<Phase>)“ (Dauer „12 Min“ oder „1 Std 10 Min“); die Dauer kommt aus einer kleinen Merkdatei der Leiste (Schlüssel Pane/Issue + Status, erster Sichtzeitpunkt), wechselt der Status, beginnt sie neu; beim ersten Sehen steht „gerade erst bemerkt“.
- **AC-3:** Given Issues mit Titel aus der GitHub-Abfrage / When eine Zeile für ein Issue ausgegeben wird / Then steht dort „#<N> <Titel>“ (Titel auf höchstens 32 Zeichen gekürzt mit „…“) statt nur der Nummer; fehlt der Titel, bleibt „#<N>“.
- **AC-4:** Given Rechner mit Kapazität aus `scripts/rechner.json` (Feld `plaetze`; fehlt die Datei: iMac 5, Server 2, MacBook Pro 4, MacBook Air 0) und laufenden Sitzungen / When die Rechnergruppen ausgegeben werden / Then steht hinter dem Rechnernamen „· <frei> von <Plätze> Plätzen frei“ (frei = Plätze minus arbeitende Sitzungen, nie unter 0); ein nicht erreichbarer Rechner zeigt „0 von <Plätze> Plätzen frei“ und weiter „nicht erreichbar“; es gibt keine zweite Zahlentabelle neben `rechner.json`.
- **AC-5:** Given `stand.json` des Dirigenten (`zeitpunkt`, Unix-Zeit) / When die Leiste ausgegeben wird / Then zeigt die Zeile unter dem Kopf „Dirigent lebt · Stand HH:MM MEZ/MESZ“; ist der Stand älter als 15 Minuten oder unlesbar, steht rot „Dirigent: kein aktueller Stand (HH:MM)“ bzw. „Dirigent: Stand nicht lesbar“ (Wortlaut wie `lage.py`); fehlt der Ordner, entfällt die Zeile.
- **AC-6:** Given fertige und offene Issues gemischt / When die Leiste ausgegeben wird / Then erscheinen offene Aufgaben ohne Sitzung unter „Als Nächstes“ (○ erste, · weitere) und alle fertigen ohne wartende Sitzung nur als eine Zeile „Fertig (N) – eingeklappt“ nach den Rechnern; ein geschlossenes Issue mit wartender Sitzung bleibt sichtbar (infra#737).
- **AC-7:** Given `OPENSPEC_DIRIGENT_DIR` gesetzt oder nicht / When die Leiste `wartet.json` und `stand.json` sucht / Then nutzt sie `OPENSPEC_DIRIGENT_DIR`, sonst `~/.openspec/dirigent/`, und übernimmt `OPENSPEC_DIRIGENT_WARTET` nicht mehr (seit #936 vom Dienst nicht übergeben); fehlende oder kaputte Dateien lassen die Leiste mit einer Fehlerzeile weiterlaufen, nie abstürzen.
- **AC-8:** Given alle Issues fertig und keine wartende Sitzung / When `unteraufgaben-seitenleiste.sh` die Leiste prüft / Then schreibt die Leiste weiter „fertig“ in die Statusdatei und der Bereich schließt sich wie bisher (infra#719); Einträge in „Braucht dich“ zählen als nicht fertig.
- **AC-9:** Given die echte Leiste eines laufenden Epics auf dem Server / When sie nach der Auslieferung ausgegeben wird / Then zeigt sie alle Punkte aus AC-1 bis AC-6 (Beleg als Ausgabe im Issue), und henemm-infra#670 sowie #714 sind geschlossen.

## Was darf sich nicht ändern
- Leiste liest nur und tippt in keine Sitzung; Aufruf `seitenleiste.py 'repo #N[:Kuerzel]' … [--epic 'repo #N']` bleibt gleich.
- Legende, Modell-/Phasenzeile je Sitzung, Rechnergruppen-Reihenfolge, Ausblenden von „MacBook Air“ bei Nichterreichbarkeit.
- Schließen des Bereichs bei allem fertig (infra#719) und Sichtbarkeit wartender Sitzungen geschlossener Issues (infra#737).

## Manuelle Test-Schritte
1. `seitenleiste.py` mit gestellten herdr-/gh-Antworten und Testdateien für `wartet.json`, `stand.json`, `rechner.json` ausführen.
2. Lauf auf dem Server mit einem echten Epic, Ausgabe ins Issue.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test für Block „Braucht dich“ mit Grund, auch Eintrag ohne Rechner
- [ ] Test für Dauer-Format und Merkdatei (neu, unverändert, Statuswechsel)
- [ ] Test für Titelkürzung, freie Plätze, Stand des Dirigenten, Eingeklapptes und Statusdatei
