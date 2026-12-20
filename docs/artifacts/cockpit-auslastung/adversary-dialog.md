# Adversary Dialog — cockpit-auslastung
Spec: docs/specs/fast/cockpit-auslastung-1262.md
Datum: 2026-12-20 08:21

## Checkliste
- [ ] **AC-1:** `auslastung()` liefert je Rechner Plätze, Prozent (load/kerne), Speicherdruck, Erreichbarkeit und Sperre; ein Rechner mit Load >= Kerne oder Druck kritisch ist gesperrt.
- [ ] **AC-2:** Das Skript antwortet mit den Zahlen von `dirigent_rechner.sperren`; Anzeige und `sitzung-starten.sh --ort` sperren denselben Rechner, belegt im Echtvergleich.
- [ ] **AC-3:** `zeilen()` zählt Belegt, arbeitend, wartend und ruhend je Rechner aus den Sitzungen und setzt den Zustand nach der Reihenfolge aus, ausgelastet, voll, frei.
- [ ] **AC-4:** Ein nicht erreichbarer Rechner erscheint als graue Zeile mit dem letzten Stand und dem Alter in Minuten; ein Messfehler lässt die Tabelle nicht verschwinden.
- [ ] **AC-5:** Fällt das Skript aus oder fehlt der Pfad, bleibt das Cockpit benutzbar und zeigt die bisherigen Rechnerzahlen statt der Tabelle.
- [ ] **AC-6:** Die Tabelle erscheint im Cockpit mit den Texten aus dem PO-Beschluss, hell und dunkel, und nutzt `main.js` nur für die Einbindung.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
