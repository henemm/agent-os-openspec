# Adversary Dialog — feat-1210-rechte-spalte-projekt
Spec: docs/specs/fast/rechte-spalte-projekt-1210.md
Datum: 2026-12-18 20:14

## Checkliste
- [x] **AC-1:** Given die Leiste „Projekte“ zeigt Projekte mit Sitzungen / When der Nutzer auf einen Projektkopf klickt / Then setzt die Leiste per `setShared("openspec.auswahl", {projekt, adressen})` den Projektnamen und die Adressen aller Sitzungen dieses Projekts, und der Kopf ist als gewählt markiert.
- [x] **AC-2:** Given ein Projekt ist gewählt / When der Nutzer erneut auf denselben Projektkopf klickt / Then wird die Auswahl aufgehoben (Wert `null`) und die Markierung verschwindet; ein Klick auf ein anderes Projekt ersetzt die Auswahl.
- [x] **AC-3:** Given eine Sitzungszeile in der Leiste / When der Nutzer sie anklickt / Then holt sie wie bisher die Sitzung nach vorn und wählt zusätzlich das Projekt dieser Sitzung (ohne es abzuwählen).
- [x] **AC-4:** Given `openspec.auswahl` enthält Projekt und Adressen / When die Ticket-Spalte zeichnet / Then zeigen die Gruppen „Claude arbeitet“, „Wartet, nicht auf dich“ und „Ohne Ticket“ nur Karten, deren Adresse in `adressen` steht; Gruppen ohne verbleibende Karten entfallen.
- [x] **AC-5:** Given eine Auswahl ist gesetzt / When die Ticket-Spalte zeichnet / Then bleibt die Gruppe „Du bist dran“ (Fragen-Karten) vollständig und oben, unabhängig vom gewählten Projekt.
- [x] **AC-6:** Given kein Wert, `null` oder ein unlesbarer/ungültiger Wert in `openspec.auswahl` / When die Ticket-Spalte zeichnet / Then erscheinen alle Karten wie heute (Epic-Kürzung aus #1118 unverändert, sie wirkt auf das Ergebnis der Auswahl).
- [x] **AC-7:** Given ein Wechsel des Projekts in der Leiste / When die Auswahl sich ändert / Then stellt die Ticket-Spalte ohne Neustart und ohne Warten auf den 30-Sekunden-Takt um.
- [x] **AC-8:** Given die Mods laufen / When `herdr-app check` auf beide Mod-Ordner läuft / Then ist es grün; Farben kommen nur aus `theme()`, keine neuen Befehle außer `setShared` (Leiste, lesen/schreiben des einen Werts) und dem Lesen des Werts (Ticket-Spalte).

## Dialog

### Runde 1
**Adversary:** Befund-Suche. Testlauf tests/test_herdr_app_*: 237 passed, 0 failed. Keine Hex-Farben in beiden Mods (grep leer). setShared nur in openspec-projekte/main.js, ticket-Mod nutzt nur shared().
- AC-1 CONFIRMED
  Code reference: core/herdr-app/openspec-projekte/main.js:76 (Kopf-Klick setShared) und core/herdr-app/openspec-projekte/modell.js:105 (auswahlWechsel liefert {projekt, adressen aller Sitzungen}); Markierung main.js:86 + :73 (bg selected). CONFIRMED.
- AC-2 CONFIRMED
  Code reference: core/herdr-app/openspec-projekte/modell.js:106 (gleicher Name -> null, anderer ersetzt). CONFIRMED.
- AC-3 CONFIRMED
  Code reference: core/herdr-app/openspec-projekte/main.js:57 (auswahlWechsel(null,p) waehlt immer, nie Abwahl; danach pane.focus/terminal.peek unveraendert). CONFIRMED.
- AC-4 CONFIRMED
  Code reference: core/herdr-app/openspec-tickets/modell.js:79 (Filter nach Adressen, leere Gruppen entfallen). CONFIRMED.
- AC-5 CONFIRMED
  Code reference: core/herdr-app/openspec-tickets/modell.js:83 (g.id==="du" unveraendert). Auch bei leeren adressen bleibt "du" (Test test_ac5_du_bleibt_auch_bei_leerer_auswahl). CONFIRMED.
- AC-6 CONFIRMED
  Code reference: core/herdr-app/openspec-tickets/modell.js:80 (null/Nicht-Objekt/fehlendes projekt/adressen kein Array -> gruppen unveraendert); Epic-Kuerzung teile() core/herdr-app/openspec-tickets/main.js:116 laeuft auf dem Ergebnis von nachAuswahl (main.js:112). CONFIRMED.
- AC-7 CONFIRMED
  Code reference: core/herdr-app/openspec-tickets/main.js:112 (shared() im render, kein Takt-Abhaengigkeit). Echtes Neuzeichnen durch die App ist nur im MacBook-Lauf pruefbar (Annahme laut Kommentar). Statisch CONFIRMED.
- AC-8 CONFIRMED
  Code reference: core/herdr-app/openspec-projekte/main.js:3 (Import nur shared, setShared neu) und core/herdr-app/openspec-tickets/main.js:4 (nur shared neu); Tests test_ac8_herdr_app_check_gruen gruen. CONFIRMED.

**Implementierer:** (keine Antwort, Pruefung ohne Rueckfrage)

### Runde 2
**Adversary:** Gegenproben.
- Leere Sitzungsliste: gliedern liefert leer, keine Koepfe, keine Klicks; shared bleibt unberuehrt. OK.
- Ungueltige Auswahl (String, Array ohne projekt, adressen kein Array): modell.js:80 faengt ab. adressen mit Nicht-String-Elementen: harmlos (Set). OK.
- shared(AUSWAHL)?.projekt in main.js:86 ist null-sicher. OK.
- Epic-Kuerzung: bezug (main.js:113) wird aus der gefilterten Liste gebildet; ist die zuletzt fokussierte Karte ausgefiltert (Auswahl per Kopfklick auf anderes Projekt), entfaellt der Epic-Bezug. Spec: Kuerzung "wirkt auf das Ergebnis der Auswahl", also konform; Sitzungsklick waehlt das eigene Projekt, daher selten.
- Sitzungsklick ruft setShared vor run(); wirft setShared, unterbleibt der Fokus. Nur theoretisch.

Finding F001:
  id: F001
  severity: LOW
  category: edge_case
  description: Auswahl ist Schnappschuss der Adressen. Startet ein neues Agent-Fenster im gewaehlten Projekt oder endet das Projekt (Kopf verschwindet), bleibt die Auswahl stehen; neue Sitzungen fehlen in der Ticket-Spalte bis zum erneuten Klick, bei verschwundenem Kopf gibt es keinen Weg zur Abwahl ausser Klick auf Sitzung eines anderen Projekts.
  Code reference: core/herdr-app/openspec-projekte/modell.js:105
  evidence: (adressen werden nur beim Klick berechnet)
  remediation: Auswahl in der Leiste beim Zeichnen mit den aktuellen Adressen abgleichen/zuruecksetzen; von der Spec aber so vorgegeben (Adressen im Wert), daher kein Blocker.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 237 passed, 0 failed, 0 uebersprungen. Checklist 8/8. Befund F001 LOW (nicht blockierend).

Code reference: core/herdr-app/openspec-tickets/modell.js:79
Code reference: core/herdr-app/openspec-tickets/main.js:112
Code reference: core/herdr-app/openspec-projekte/main.js:76

## Geprüfte Dateien

- sha256:b6373a28ea14657c0f192bcb9ed8f97be21ff606122fd2cdff4e746d1cfe3d2b  core/herdr-app/openspec-projekte/main.js
- sha256:3c388e834eae9fbe5c6b1afb8860c16a1723499d5fc85c609d253a5cc5aeaead  core/herdr-app/openspec-projekte/modell.js
- sha256:847988a25b8ab3be4ed3e4b8c8bdbf9b86de48cda32e4d7258f3a1dced1d36dc  core/herdr-app/openspec-tickets/main.js
- sha256:5bc4d7e2e3f57b0e3a8d4579dce6f8ace8f5e831a039fc79a70acb7a6afa1bf1  core/herdr-app/openspec-tickets/modell.js

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:8c05f50d1a1afcb32fbd8d32062b333f5ce0198d  core/herdr-app/openspec-projekte/main.js
- blob:24bd41fedec8bfffa38c5d1b12894e2288bc8c62  core/herdr-app/openspec-projekte/modell.js
- blob:5c761438facbf673397bfc2d8b77c84ac3ad298c  core/herdr-app/openspec-tickets/main.js
- blob:786ca28ae44bfa74feb1f500a4aa2660b55b5299  core/herdr-app/openspec-tickets/modell.js
- fp:258dc28e3e9317d152397f290e6682d70ffe4c9b14e028586bf658f4da8b3f8e  core/herdr-app/openspec-projekte/main.js
- fp:c9700d5a3b87d867260a21cdfc3621bd93ff8e1f05634cffc8bd39fd2dacc5f3  core/herdr-app/openspec-projekte/modell.js
- fp:47216e895e97604dd83aa13ccdac52bfdaf0b47f3f18a34807dedfb62e5eb9b3  core/herdr-app/openspec-tickets/main.js
- fp:f0d9420ff4c736cb9ff47793bfecfee2aa1f498e1e48116b0475943f21d288e9  core/herdr-app/openspec-tickets/modell.js

## Geprüfte Dateien

- sha256:b6373a28ea14657c0f192bcb9ed8f97be21ff606122fd2cdff4e746d1cfe3d2b  core/herdr-app/openspec-projekte/main.js
- sha256:3c388e834eae9fbe5c6b1afb8860c16a1723499d5fc85c609d253a5cc5aeaead  core/herdr-app/openspec-projekte/modell.js
- sha256:847988a25b8ab3be4ed3e4b8c8bdbf9b86de48cda32e4d7258f3a1dced1d36dc  core/herdr-app/openspec-tickets/main.js
- sha256:5bc4d7e2e3f57b0e3a8d4579dce6f8ace8f5e831a039fc79a70acb7a6afa1bf1  core/herdr-app/openspec-tickets/modell.js

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:8c05f50d1a1afcb32fbd8d32062b333f5ce0198d  core/herdr-app/openspec-projekte/main.js
- blob:24bd41fedec8bfffa38c5d1b12894e2288bc8c62  core/herdr-app/openspec-projekte/modell.js
- blob:5c761438facbf673397bfc2d8b77c84ac3ad298c  core/herdr-app/openspec-tickets/main.js
- blob:786ca28ae44bfa74feb1f500a4aa2660b55b5299  core/herdr-app/openspec-tickets/modell.js
- fp:258dc28e3e9317d152397f290e6682d70ffe4c9b14e028586bf658f4da8b3f8e  core/herdr-app/openspec-projekte/main.js
- fp:c9700d5a3b87d867260a21cdfc3621bd93ff8e1f05634cffc8bd39fd2dacc5f3  core/herdr-app/openspec-projekte/modell.js
- fp:47216e895e97604dd83aa13ccdac52bfdaf0b47f3f18a34807dedfb62e5eb9b3  core/herdr-app/openspec-tickets/main.js
- fp:f0d9420ff4c736cb9ff47793bfecfee2aa1f498e1e48116b0475943f21d288e9  core/herdr-app/openspec-tickets/modell.js
