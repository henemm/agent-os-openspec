# Adversary Dialog — cockpit-rechts-epics-1314
Spec: docs/specs/fast/cockpit-rechts-epics-1314.md
Datum: 2026-12-20 07:21

## Checkliste
- [x] **AC-1:** `ausGithub()` liefert je Epic `ziel` aus „**Ziel:** …“ im Epic-Text, sonst leer; `cockpit()` reicht es an die Epic-Zeile durch.
- [x] **AC-2:** `sitzungSatz(s)` liefert für jeden Schritt exakt die Texte oben, `sitzungMeta(s, jetzt)` „#<Nr> · seit <Dauer> · <Rechner>“.
- [x] **AC-3:** `rechtsKopf(p)` und `rechtsFuss(p)` liefern die Texte oben; die Zahlen stimmen mit den Epic-Zeilen überein.
- [x] **AC-4:** `main.js` zeichnet die rechte Ansicht ohne „Alle Schritte“ und ohne Terminalausgabe; links entfallen „Läuft gerade“ und „Als Nächstes“ bei offener Schublade; alle wörtlichen Texte kommen in `main.js`/`modell.js` vor.
- [x] **AC-5:** Keine Frage und keine laufende Sitzung geht in der rechten Ansicht verloren (Epic-Karten plus „Ohne Epic“).
- [x] **AC-6:** Vor der Auslieferung Fensternachweis (hell und dunkel, erfundene Daten) für Teil 1 und 2 auf dem iMac durch die Leitstand-Sitzung; auf dem MacBook Pro wird kein Fenster geöffnet.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-4 belegt (Code reference: core/herdr-app/openspec-cockpit/modell.js:28, modell.js:88, modell.js:213, core/herdr-app/openspec-cockpit/main.js:667). F001 HIGH spec_violation (AC-5): Sitzungen und Fragen in Unter-Epics gehen verloren, Eltern-Epic bleibt Einzeilen-Zeile (Code reference: core/herdr-app/openspec-cockpit/main.js:667). F002/F003 LOW: rechtsFuss „ruhend“ = weder laufend noch Frage; sitzungMeta ohne Ticket lässt #Nr weg (Code reference: core/herdr-app/openspec-cockpit/modell.js:216). Verdict BROKEN.
**Implementierer:** F001 behoben in Commit 334b7bd8: Karte, wenn z.aktiv oder ein Unter-Epic aktiv; Fragen und Sitzungen der Unter-Epics in der Karte (Code reference: core/herdr-app/openspec-cockpit/main.js:673). Neuer Test rot dann grün, 78 gezielte Tests grün. F002/F003 bewusst so (Frage steht schon in der Ansicht; Ausweichfall ohne Ticket).

### Runde 2
**Adversary:** F001 behoben, auch bei Tiefe 2 per node-Lauf (jede Sitzung genau einmal, Kopfzahl = gezeigte Zahl); zuordnung in modell.js:93-98 verhindert Doppelzählung (Code reference: core/herdr-app/openspec-cockpit/modell.js:93). Keine Regression AC-1..4, keine neuen Befunde. Verdict VERIFIED.
**Implementierer:** keine weiteren Änderungen.

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus Fremdquellen; Eingaben sind erfundene Testdaten.

## Verdict

## Belege
Code reference: core/herdr-app/openspec-cockpit/main.js:673
Code reference: core/herdr-app/openspec-cockpit/modell.js:93

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:43c67e1998c1c48ed92ecb402f4646cbffb0ae14372b83d4dd34a064287be891  core/herdr-app/openspec-cockpit/main.js
- sha256:ee19c85607a008118d0471fa2ff459ce500b458dab365d2da134b1ffc3379e44  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 6387a58e115f6b2b412e49fefe04fc7238a0039d
- blob:c08baabe6a8ecc72b5992b452406a26eb5010731  core/herdr-app/openspec-cockpit/main.js
- blob:bd0cdfe267219c6202e19f7ecfb255ee3811a0a7  core/herdr-app/openspec-cockpit/modell.js
- fp:2e9ec0f6e6034379f15175ed3c68bdf2a4bd9bd380ad346898432884a92dabce  core/herdr-app/openspec-cockpit/main.js
- fp:31ef992e41b45f55427ceb1d89807f83bfb1f11f9e8d10ac42ae11231c470379  core/herdr-app/openspec-cockpit/modell.js
