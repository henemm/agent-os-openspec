# Mini-Spec: Leitstand 5/6 – rechte Spalte folgt dem gewählten Projekt (#1210)

Teil von #1190. Betrifft die zwei Herdr-App-Mods `core/herdr-app/openspec-projekte` (Leiste links)
und `core/herdr-app/openspec-tickets` (Ticket-Spalte rechts). Gewählter Weg (Intake-Kommentar #1210):
die Leiste schreibt die Auswahl in den gemeinsamen Wert `openspec.auswahl`, die Ticket-Spalte liest
ihn und filtert; die Zuordnung Sitzung→Projekt wird nicht in der Ticket-Spalte nachgerechnet.

## Acceptance Criteria

- **AC-1:** Given die Leiste „Projekte“ zeigt Projekte mit Sitzungen / When der Nutzer auf einen
  Projektkopf klickt / Then setzt die Leiste per `setShared("openspec.auswahl", {projekt, adressen})`
  den Projektnamen und die Adressen aller Sitzungen dieses Projekts, und der Kopf ist als gewählt markiert.
- **AC-2:** Given ein Projekt ist gewählt / When der Nutzer erneut auf denselben Projektkopf klickt /
  Then wird die Auswahl aufgehoben (Wert `null`) und die Markierung verschwindet; ein Klick auf ein
  anderes Projekt ersetzt die Auswahl.
- **AC-3:** Given eine Sitzungszeile in der Leiste / When der Nutzer sie anklickt / Then holt sie wie
  bisher die Sitzung nach vorn und wählt zusätzlich das Projekt dieser Sitzung (ohne es abzuwählen).
- **AC-4:** Given `openspec.auswahl` enthält Projekt und Adressen / When die Ticket-Spalte zeichnet /
  Then zeigen die Gruppen „Claude arbeitet“, „Wartet, nicht auf dich“ und „Ohne Ticket“ nur Karten, deren
  Adresse in `adressen` steht; Gruppen ohne verbleibende Karten entfallen.
- **AC-5:** Given eine Auswahl ist gesetzt / When die Ticket-Spalte zeichnet / Then bleibt die Gruppe
  „Du bist dran“ (Fragen-Karten) vollständig und oben, unabhängig vom gewählten Projekt.
- **AC-6:** Given kein Wert, `null` oder ein unlesbarer/ungültiger Wert in `openspec.auswahl` / When die
  Ticket-Spalte zeichnet / Then erscheinen alle Karten wie heute (Epic-Kürzung aus #1118 unverändert,
  sie wirkt auf das Ergebnis der Auswahl).
- **AC-7:** Given ein Wechsel des Projekts in der Leiste / When die Auswahl sich ändert / Then
  stellt die Ticket-Spalte ohne Neustart und ohne Warten auf den 30-Sekunden-Takt um.
- **AC-8:** Given die Mods laufen / When `herdr-app check` auf beide Mod-Ordner läuft / Then ist es
  grün; Farben kommen nur aus `theme()`, keine neuen Befehle außer `setShared` (Leiste, lesen/schreiben
  des einen Werts) und dem Lesen des Werts (Ticket-Spalte).

## Was darf sich nicht ändern

- „Du bist dran“-Karten verschwinden nie wegen der Auswahl.
- Ohne Auswahl sieht die Ticket-Spalte exakt so aus wie heute; Reihenfolge, Texte, Farben, Klickziele der Karten.
- Die Leiste bleibt sonst unverändert (Gliederung, `+`-Knopf, Fokus per `pane.focus` / `terminal.peek`).
- Die reinen Funktionen in `modell.js` bleiben ohne App-Zugriff (testbar); keine Schreibzugriffe außer `setShared`.

## Umsetzung (Skizze)

- `openspec-projekte/modell.js`: reine Funktion `auswahlWechsel(aktuell, projekt)` → neuer Wert (Toggle/Ersetzen);
  `main.js`: Kopf klickbar, Markierung, `setShared`.
- `openspec-tickets/modell.js`: reine Funktion `nachAuswahl(gruppen, auswahl)`; `main.js` liest den Wert
  und wendet sie vor `teile()` an. Lese-API laut `herdr.d.ts` der App (MacBook) – dort prüfen.
- Bestehende Wächtertests (`setShared` verboten in 1117/1118/1207) auf genau diese zwei Stellen anpassen.

## Manuelle Test-Schritte

1. Beide Mods mit `herdr-app check` prüfen (grün).
2. Auf dem MacBook: Projekt A, dann Projekt B wählen; `herdr-app shot` hell und dunkel; zweiter Klick hebt auf.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `auswahlWechsel`: Toggle, Ersetzen, Projekt ohne Sitzungen.
- [ ] `nachAuswahl`: filtert nicht-„du“-Gruppen, lässt „du“ stehen, null/ungültig = alles, leere Gruppen entfallen.
- [ ] Mod-Wächter: erlaubte Aufrufe (`setShared` nur in der Leiste), `herdr-app check` grün.
