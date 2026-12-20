# Adversary Dialog — cockpit-auslastung
Spec: docs/specs/fast/cockpit-auslastung-1262.md
Datum: 2026-12-20 08:21

## Checkliste
- [x] **AC-1:** `auslastung()` liefert je Rechner Plätze, Prozent (load/kerne), Speicherdruck, Erreichbarkeit und Sperre; ein Rechner mit Load >= Kerne oder Druck kritisch ist gesperrt.
- [x] **AC-2:** Das Skript antwortet mit den Zahlen von `dirigent_rechner.sperren`; Anzeige und `sitzung-starten.sh --ort` sperren denselben Rechner, belegt im Echtvergleich.
- [x] **AC-3:** `zeilen()` zählt Belegt, arbeitend, wartend und ruhend je Rechner aus den Sitzungen und setzt den Zustand nach der Reihenfolge aus, ausgelastet, voll, frei.
- [x] **AC-4:** Ein nicht erreichbarer Rechner erscheint als graue Zeile mit dem letzten Stand und dem Alter in Minuten; ein Messfehler lässt die Tabelle nicht verschwinden.
- [x] **AC-5:** Fällt das Skript aus oder fehlt der Pfad, bleibt das Cockpit benutzbar und zeigt die bisherigen Rechnerzahlen statt der Tabelle.
- [x] **AC-6:** Die Tabelle erscheint im Cockpit mit den Texten aus dem PO-Beschluss, hell und dunkel, und nutzt `main.js` nur für die Einbindung.

## Dialog

### Runde 1
**Adversary:** BROKEN. F001: NaN/inf in load/kerne verschluckt die ganze Tabelle. F003: die Messung blockiert rechnerLaden.
**Implementierer:** F001 behoben (core/hooks/dirigent_auslastung.py:17, nur endliche Zahlen), F003 behoben (eigene Messung mit Sperre und Timeout, main.js). Tests ergänzt.

### Runde 2
**Adversary:** VERIFIED. 48 Tests grün; NaN, inf, None, -4, "8", True ergeben gültiges JSON, die übrigen Rechner bleiben. Messung läuft getrennt von rechnerLaden, Fehler bei fehlendem Skript, Hängen oder Exit≠0 werden gefangen, die alten Rechnerzahlen bleiben sichtbar. AC-1 bis AC-6 belegt.
Code reference: core/hooks/dirigent_auslastung.py:32
**Implementierer:** Nebenbeobachtungen (negativer load, fehlender Hinweis bei inf, Timeout-Abbruch von exec ohne App unprüfbar) sind nicht blockierend, kein Fix.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:76c090896f2562f5d369f2e638fb6d72e268f8366aaccf8e13334617ce2d1364  core/hooks/dirigent_auslastung.py

## Prüfbasis

- base: 9d7962b0d6e654d3b674dd495843c189a5d6b204
- blob:2f0c16c153a8e9ccc678fad5de2ee3693515adab  core/hooks/dirigent_auslastung.py
- fp:192a21402e72c3d857d0d6a1b8813413fcfa85325bd8c21f1ac69d1acb274498  core/hooks/dirigent_auslastung.py

## Geprüfte Dateien

- sha256:76c090896f2562f5d369f2e638fb6d72e268f8366aaccf8e13334617ce2d1364  core/hooks/dirigent_auslastung.py

## Prüfbasis

- base: 9d7962b0d6e654d3b674dd495843c189a5d6b204
- blob:2f0c16c153a8e9ccc678fad5de2ee3693515adab  core/hooks/dirigent_auslastung.py
- fp:192a21402e72c3d857d0d6a1b8813413fcfa85325bd8c21f1ac69d1acb274498  core/hooks/dirigent_auslastung.py
