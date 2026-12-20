---
entity_id: feat-1310-ticket-verlauf
type: feature
created: 2026-12-20
updated: 2026-12-20
status: draft
version: "1.0"
tags: [herdr-app, leitstand, cockpit]
---

# Ticket-Verlauf: Zurück und Vorwärts in der Ticket-Leiste (#1310)

## Approval

- [ ] Approved

## Purpose

Die Ticket-Leiste (#1278) zeigt immer das Ticket der gerade gewählten Sitzung. Wer kurz eine andere Sitzung anklickt, findet das
vorher gelesene Ticket nicht wieder. Die Leiste bekommt einen Verlauf wie ein Browser: Zurück, Vorwärts, und solange man
zurückgeblättert hat, folgt sie der Sitzungswahl nicht mehr.

Grundlage ist die PO-Entscheidung vom 20.12.2026 für **Variante A** (Entwurf `docs/artifacts/ticket-verlauf-1310/entwurf.png`,
Wortlaut im Entscheidungskommentar von #1310). Variante B (Pfeile rechts, Hinweis im Titel, Knopf „Aktuell“) ist verworfen.

## Source

- **File:** `core/herdr-app/openspec-cockpit/issue.js`, `core/herdr-app/openspec-cockpit/main.js`
- **Identifier:** `OpenspecCockpit.ticketSeite`, `gewaehlteSitzung`, neue reine Funktionen `verlaufNeu`, `verlaufErfassen`, `verlaufSpringen`, `verlaufZeigt`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| #1278 (Ticket-Leiste, `ticketSeite`, `waehlen`, `issueLaden`) | vorhanden | wird erweitert, nicht ersetzt |
| #1317 (Hineinzoomen im Cockpit) | davor | ändert dieselbe Datei `main.js`; Bau erst, wenn #1317 ausgeliefert ist |

## Scope

- **Affected Files:** `core/herdr-app/openspec-cockpit/issue.js`, `core/herdr-app/openspec-cockpit/main.js`,
  `tests/test_herdr_app_ticketverlauf_1310.py` (neu), `docs/bedienung.md`
- **Estimated Changes:** rund 90 Zeilen App-Code in 2 Dateien
- **Nicht im Scope:** Sitzungsliste und andere Ansichten, ein Verlauf über App-Neustarts hinweg, Verlauf für die Ansicht „Entscheidungen“,
  Maus-Zurück-Tasten.

## Implementation Details

1. **Verlauf (`issue.js`, rein, ohne Zugriff auf die App):** Zustand `{ liste: [eintrag], pos: n }`; ein Eintrag hält, was `issueVon` und
   `ticketProjekt` brauchen (Repo, Ticketnummer, Projekt), plus den Schlüssel des Issues.
   - `verlaufErfassen(v, eintrag)`: hängt nur an, wenn der Schlüssel vom Eintrag an `pos` abweicht (Doppelte direkt hintereinander zählen einmal);
     steht `pos` nicht am Ende, fällt der Teil dahinter weg (wie im Browser). Höchstens 50 Einträge, die ältesten fallen zuerst heraus.
     Einträge ohne Ticket werden nicht erfasst.
   - `verlaufSpringen(v, schritt)`: verschiebt `pos` um −1 oder +1, nie über die Enden hinaus.
   - `verlaufZeigt(v)`: `{ zurueck, vor, aelter, nr, von }`; `aelter` ist wahr, wenn `pos` nicht am Ende steht, `nr` ist `pos + 1`, `von` die Länge.
2. **Erfassen (`main.js`):** `waehlen` erfasst das Ticket der gewählten Sitzung, **nur wenn nicht zurückgeblättert** ist (`aelter` falsch).
   Das Erfassen ist an den Wechsel des gezeigten Tickets gebunden, nicht an jeden 500-ms-Takt.
3. **Mitfolgen:** Ist `aelter` wahr, gibt `ticketSeite` und `issueLaden` nicht die gewählte Sitzung, sondern den Eintrag an `pos` vor. Die
   Sitzungswahl wird weiter beobachtet, ändert aber die Anzeige nicht und fügt nichts hinzu. „Zur aktuellen Sitzung“ setzt `pos` ans Ende
   und holt das Mitfolgen zurück; ebenso, wer mit „Vorwärts“ ganz nach vorn blättert.
4. **Kopfzeile (Variante A):** links zwei runde Knöpfe `←` (Beschriftung „Zurück“) und `→` („Vorwärts“) vor dem Titel „Ticket dieser Sitzung“;
   ausgegraut und ohne Wirkung, wenn es nichts gibt. Zwischen Kopf und Inhalt erscheint bei `aelter` ein gelbes Band mit
   „Älteres Ticket (N von M)“ und dem Knopf „Zur aktuellen Sitzung“.
5. **Tasten:** Die Leiste bekommt eine fokussierbare Fläche (eigener Fokus-Handle wie `this.h` der Bühne), die ein Klick in die Leiste
   fokussiert. Nur mit diesem Fokus wirken Pfeil links = Zurück und Pfeil rechts = Vorwärts. Die Leiste nimmt der Sitzung nie von sich aus die
   Tastatur; `befehl()` bleibt für den Teil `ticket` unverändert.
6. **Laden:** Takte und Fristen von `issueLaden` bleiben (höchstens einmal je Minute, nach Fehler 15 Sekunden); ein älteres Ticket wird über denselben Schlüssel geladen.

**Verworfene Alternative:** Variante B (PO 20.12.2026). Keine ADR ist betroffen.

## Neue sichtbare Texte (wörtlich, vom PO freigegeben)

„Älteres Ticket (2 von 3)“ (Zahlen je nach Stand), „Zur aktuellen Sitzung“; Beschriftungen der Pfeile „Zurück“ und „Vorwärts“.

## Expected Behavior

- **Input:** Sitzungswahl, Klick auf die Pfeile oder das Band, Pfeil links/rechts bei Fokus in der Leiste
- **Output:** Die Leiste zeigt das Ticket an der Verlaufsstelle; bei einem älteren Ticket das gelbe Band
- **Side effects:** Keine neuen Speicherschlüssel. Der Verlauf lebt nur im Arbeitsspeicher der Leiste.

## Known Limitations

- Der Verlauf beginnt mit jedem Neustart der App leer.

## Test Plan

- Reine Logik über node: `tests/test_herdr_app_ticketverlauf_1310.py` (Erfassen, Doppelte, Abschneiden, Grenzen, Anzeigezustand).
- Vorhandene Tests zu #1278 bleiben grün.
- Durchspielen in einer abgetrennten App mit erfundenen Daten, hell, mit echten Klicks und Tasten; Bild je Zustand (Ende des Verlaufs,
  zurückgeblättert) als Beleg im Issue (`herdr-app check`, `herdr-app shot`).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test oder den automatisierten Durchlauf belegt
- [ ] Die Leiste ist veröffentlicht und eingeschaltet, `docs/bedienung.md` beschreibt Verlauf und Tasten
- [ ] Keine bestehende Funktion ist kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given der PO wählt nacheinander Sitzungen mit drei verschiedenen Tickets / When er in der Leiste „Zurück“ klickt / Then zeigt sie das vorherige Ticket und „Vorwärts“ wird aktiv; am Ende des Verlaufs ist „Vorwärts“, am Anfang „Zurück“ ausgegraut und wirkungslos.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_zurueck_vorwaerts_grenzen`, Durchlauf Bild „Ende des Verlaufs“
- **AC-2:** Given dasselbe Ticket wird direkt nacheinander erneut gezeigt / When der Verlauf erfasst / Then steht es nur einmal darin; Sitzungen ohne Ticket kommen nicht hinein.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_doppelte_und_leere`
- **AC-3:** Given der PO ist zurückgeblättert / When er eine andere Sitzung anklickt / Then bleibt die Leiste beim älteren Ticket, ein gelbes Band zeigt „Älteres Ticket (N von M)“, und die Sitzungswahl fügt dem Verlauf nichts hinzu.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_kein_mitfolgen_beim_zurueckblaettern`, Durchlauf Bild „zurückgeblättert“
- **AC-4:** Given das Band ist sichtbar / When der PO „Zur aktuellen Sitzung“ klickt oder ganz nach vorn blättert / Then verschwindet das Band und die Leiste folgt wieder der gewählten Sitzung.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_zur_aktuellen_sitzung`
- **AC-5:** Given die Leiste hat den Fokus / When der PO Pfeil links oder rechts drückt / Then blättert sie wie die Knöpfe; ohne Fokus in der Leiste wirken die Tasten dort nicht, und die Sitzung behält ihre Tastatur.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_tasten_nur_mit_fokus` (Quelltext-Vertrag), Durchlauf mit echten Tasten
- **AC-6:** Given ein Ticket wird erfasst, während `pos` nicht am Ende steht / When erfasst wird / Then fällt der Teil hinter `pos` weg; der Verlauf hält höchstens 50 Einträge.
  - Test: `tests/test_herdr_app_ticketverlauf_1310.py::test_abschneiden_und_grenze`
