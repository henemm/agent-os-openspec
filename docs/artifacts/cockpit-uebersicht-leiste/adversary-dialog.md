# Adversary Dialog — cockpit-uebersicht-leiste
Spec: docs/specs/fast/cockpit-uebersicht-1334.md
Datum: 2026-12-20 16:22

## Checkliste
- [x] **AC-1:** `beauftragt(terminals)` liefert aus lebenden Terminals mit `openspec.rolle` und `openspec.stand` (Zahl oder Liste) bzw. `openspec.dirigent=<Repo>#<Epic>` die beauftragten Nummern samt Projekt/Repo; Terminals mit `state` ungleich `live` und solche mit leerer Rolle zählen nicht.
- [x] **AC-2:** `cockpit()` setzt je Epic-Zeile `beauftragt` (Epic selbst oder offenes Teil führend) und `sitzungenAnzahl` (laufende Sitzungen des Epics samt Unter-Epics); beauftragte Epics stehen im Projekt zuerst, Projekte mit beauftragtem Epic vor den übrigen.
- [x] **AC-3:** Die Kopfzeile der Landkarte zählt „N Epics beauftragt, an N wird gearbeitet“ aus denselben Daten wie die Zeilen (Varianten für 0 und 1 wörtlich).
- [x] **AC-4:** Das Modell liefert die Leiste „Jetzt gerade“ je Auswahl (alle / Projekt / Epic): Fragen, laufende Sitzungen, Nächstes, Heute fertig und die „Anderswo“-Zählung außerhalb der Auswahl; Summe innerhalb plus außerhalb ist die Gesamtzahl, keine Frage und keine Sitzung geht verloren (auch Sitzungen ohne Epic).
- [x] **AC-5:** `main.js` zeichnet Landkarte und Leiste mit den wörtlichen Texten oben; die Leiste ist auch bei offener Auswahl und schmalem Fenster da; Zahlenkacheln und Schublade entfallen; Esc und „‹ Zurück · esc“ gehen eine Stufe zurück.
- [x] **AC-6:** Nachweis ohne Fenster (der iMac-Bildschirm wird nicht entsperrt, keine Maus- oder Tastensteuerung, ein Fensternachweis durch den Leitstand ist nicht zugesagt): Der Zeichenweg von `main.js` läuft mit nachgebildetem `cx` und erfundenen Daten wirklich durch und wird geprüft für die Zustände alle, Projekt, Epic, schmal und leer (Texte, Zahlen, Reihenfolge, Hell und Dunkel von der Sitzung selbst). Was nur im echten Fenster prüfbar bleibt (Aussehen, Abstände, Klicks), steht im Issue als offen. Nach der Auslieferung Plugin und Cockpit auf dem MacBook Pro einrichten, alle neuen Dateien kopiert und per Vergleich geprüft; auf dem MacBook Pro wird kein Fenster geöffnet.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-4 mit node-Proben und erfundenen Daten belegt: nur lebende Terminals zählen, `openspec.stand` als Liste, Dirigent-Label, Summe innerhalb plus außerhalb gleich Gesamtzahl.
Code reference: core/herdr-app/openspec-cockpit/modell.js:196.
Code reference: core/herdr-app/openspec-cockpit/modell.js:226
AC-5 und AC-6: Zeichenweg für alle, Projekt, Epic, schmal, leer, Hell und Dunkel gleich; keine festen Farben.
Code reference: core/herdr-app/openspec-cockpit/leiste.js:90.
Code reference: core/herdr-app/openspec-cockpit/main.js:1022
Befund F001 (MEDIUM): Auftrag ohne Projekt gilt in allen Projekten,
Code reference: core/herdr-app/openspec-cockpit/modell.js:175
F002 (LOW): „alle zeigen ›“ merkt die Auswahl dauerhaft,
Code reference: core/herdr-app/openspec-cockpit/leiste.js:92
Verdict Runde 1: AMBIGUOUS (als BROKEN geführt).
**Implementierer:** F001 behoben: Auftrag ohne Projekt und Repo gilt nur in der ersten Gruppe mit der Epic-Nummer (`hatNummer`, Map `erste`), neuer Test rot dann grün. F002 als LOW akzeptiert.

### Runde 2
**Adversary:** Fix mit node-Proben angegriffen (Nummer ohne Gruppe, offenes Teil, mehrere Aufträge, Auftrag mit Repo/Projekt unverändert, Reihenfolge, null): kein Bruch, AC-1 bis AC-4 weiter erfüllt, 43 Tests grün.
Code reference: core/herdr-app/openspec-cockpit/modell.js:196
F003 (LOW): Unter-Epic-Nummer ohne Projekt wird nicht markiert, Landkarte unberührt. Verdict: VERIFIED.
**Implementierer:** F003 als LOW akzeptiert, kein Fix.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:941b7d767c6a34f3bf484c9fde63c610b3e86f66810e29105b64c4b3efe60503  core/herdr-app/openspec-cockpit/leiste.js
- sha256:707f7c37bdb6120233f84d7284931d3587713a3ab1e1367d8bf1eb68b087160c  core/herdr-app/openspec-cockpit/main.js
- sha256:3c3d2d550056514c97b322b78bff799a8d8131790b52cd98e07aa45e85034e3a  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: bbbbd577d1586858a41028363c453c024674f3bc
- blob:4689080dc4c990d5a2b64500b60e3adb9be8f186  core/herdr-app/openspec-cockpit/leiste.js
- blob:86d6dd48048a25c75123cc8064f2da6eece1178d  core/herdr-app/openspec-cockpit/main.js
- blob:f2255eadf050f1d8b31c32ed91c87234d08a2297  core/herdr-app/openspec-cockpit/modell.js
- fp:1ac00be5aa50f775ecd48f9d6cc86bdf42eec2a1ed9d5ad4bbead563a9e08a93  core/herdr-app/openspec-cockpit/leiste.js
- fp:8097b22739a69b0ee91168bc42cb10cfe2c8df324ed070a98c2361652b17113e  core/herdr-app/openspec-cockpit/main.js
- fp:51df80d87dc7c6d47eb1e73dc8b0a9c0471ff0044cab871173364eb460a7372f  core/herdr-app/openspec-cockpit/modell.js
