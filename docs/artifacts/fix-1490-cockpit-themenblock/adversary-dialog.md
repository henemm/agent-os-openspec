# Adversary Dialog — fix-1490-cockpit-themenblock
Spec: docs/specs/fast/cockpit-themenblock-1490.md
Datum: 2026-12-23 07:35

## Checkliste
- [x] **AC-1:** Given der Themenblock in `core/herdr-app/openspec-cockpit/main.js` (`themenBloecke`) / When er gezeichnet wird / Then ist er ein Scrollbereich mit `overflow_y_scroll()` und Höchsthöhe 440, ohne `overflow_y_scrollbar()`: er ist nur so hoch wie seine Einträge, reicht der Platz nicht, rollt er innerhalb von 440 Punkt. Ein Test prüft das am Quelltext und ist mit dem bisherigen Aufbau rot.
- [x] **AC-2:** Given ein offenes Thema / When der Leitstand `entscheidung.py schliessen --ticket … --thema … --satz … --von leitstand` aufruft / Then steht im Thema zusätzlich `entschieden_von: "Leitstand"`; ohne `--von` oder mit `--von po` steht `entschieden_von: "PO"`. Ein anderer Wert für `--von` ist ein Fehler, nichts wird geschrieben und nichts am Ticket kommentiert.
- [x] **AC-3:** Given entschiedene Themen / When die Übersicht „Für dich entschieden“ berechnet wird (`themen.js zeilen`) / Then erscheint ein Thema nur, wenn `entschieden_von` gleich „Leitstand“ ist und die Entscheidung höchstens 24 Stunden zurückliegt; höchstens 5, neueste zuerst. Themen ohne `entschieden_von` (alle bisherigen) und Entscheidungen des PO erscheinen nie.
- [x] **AC-4:** Given `core/agents/leitstand.md` (und die generierte Kopie `.claude/agents/leitstand.md`) / Then sagt die Anleitung: Hat der PO entschieden, `schliessen` ohne `--von`; hat der Leitstand selbst für den PO entschieden, `schliessen … --von leitstand`. `docs/bedienung.md` nennt bei „Für dich entschieden“ die neue Regel (nur Entscheidungen des Leitstands, letzte 24 Stunden).
- [x] (Auslieferungsnachweis, nicht Teil der Gegenprüfung; Beleg folgt in /60-validate und im Issue) **AC-5:** Given die echte App (Herdr, Ansicht „Cockpit“, Sandbox-Fenster mit erfundenen Themen) / When `herdr-app shot` in drei Zuständen aufgenommen wird (nur Entschiedenes, nur Offenes, gar nichts) / Then sind auf allen drei Bildern Projektzeilen der Übersicht zu sehen; die Bilder stehen im Issue.
- [x] (Auslieferungsschritt nach Merge; Beleg im Issue) **AC-6:** Given die Auslieferung / Then ist das Cockpit auf dem MacBook Pro und dem iMac mit `scripts/herdr_app_cockpit.py einrichten` eingerichtet.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-4 einzeln angegriffen.
- AC-1 PROVEN. Code reference: core/herdr-app/openspec-cockpit/main.js:877 (`max_h(440)`, `overflow_y_scroll()`, kein scrollbar).
- AC-2 PROVEN. Code reference: scripts/entscheidung.py:345 (Prüfung von `--von` vor gh-Kommentar Zeile 356 und Schreiben Zeile 366). Real mit Temp-Ordner und gh-Attrappe: fehlt/po/PO → PO; leitstand/LEITSTAND → Leitstand; admin, `po/leitstand`, nur Leerzeichen → Exit 1, Thema offen, 0 gh-Aufrufe.
- AC-3 PROVEN. Code reference: core/herdr-app/openspec-cockpit/themen.js:32 (nur „Leitstand“, ≤ 24 h) und :41 (max. 5, neueste zuerst). Mit node: genau 24 h erscheint, 24 h + 1 min nicht; PO, fehlendes Feld, null, leer nie.
- AC-4 PROVEN. Code reference: core/agents/leitstand.md (`--von leitstand`), Kopie .claude/agents/leitstand.md nur Generat-Kopf anders; docs/bedienung.md nennt „nur Entscheidungen des Leitstands“ und „letzten 24 Stunden“.
**Implementierer:** Tests 229 grün (gezielt), Adversary-Lauf 39 grün.

### Runde 2
**Adversary:** Gegenprobe Regression: #1380-Tests grün, offene Themen, Karten, „Anders machen“, leerer Block, Kommentar und Label-Entfernung unverändert. F001 (LOW): `--von ""` wird still als PO akzeptiert. F002 (LOW): Zeitpunkt in der Zukunft erscheint wie neuestes Thema, bestand schon vorher. Kein Bruch.
**Implementierer:** F001/F002 sind Auslegung ohne Wirkung auf die Spec (leerer Wert = „ohne `--von`“); keine Änderung (Tech-Lead-Klarstellung).

### Belege (Code reference)
Code reference: core/herdr-app/openspec-cockpit/main.js:877
Code reference: core/herdr-app/openspec-cockpit/themen.js:32
Code reference: scripts/entscheidung.py:345

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen; Fixtures im Temp-Ordner.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:5a1fc4615295f9d2b70f86620989c207ae28600b4e7121542c37668013eeb7d2  core/herdr-app/openspec-cockpit/main.js
- sha256:11b072e70e9f41baa45369bc07d394e1b88636323ab10590245270441942da68  core/herdr-app/openspec-cockpit/themen.js
- sha256:6c93aba151867d62662dce8b1c52e52c339410d41f5f5b6d88b8ff298b915318  scripts/entscheidung.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:023298d0bb6ff4a9d24566e60d3cb765dead1fdd  core/herdr-app/openspec-cockpit/main.js
- blob:f3033fe659db48ddea7c1c46ecbfffcf4e4ca390  core/herdr-app/openspec-cockpit/themen.js
- blob:607a8d101b3b487d5490a11d04b28bb52ddb020f  scripts/entscheidung.py
- fp:21f876a2c92369ad04b14099e2aa23c1bd799f6d17b3eebdba93231747341585  core/herdr-app/openspec-cockpit/main.js
- fp:910b8753e78a858452dcd2c23bfc1f36706b6ad9b9f7af9251de3e07f8ab865b  core/herdr-app/openspec-cockpit/themen.js
- fp:96e97142582b18c5aee530422b40fe4129eb6a833734f7717463919857c16fec  scripts/entscheidung.py

## Geprüfte Dateien

- sha256:5a1fc4615295f9d2b70f86620989c207ae28600b4e7121542c37668013eeb7d2  core/herdr-app/openspec-cockpit/main.js
- sha256:11b072e70e9f41baa45369bc07d394e1b88636323ab10590245270441942da68  core/herdr-app/openspec-cockpit/themen.js
- sha256:6c93aba151867d62662dce8b1c52e52c339410d41f5f5b6d88b8ff298b915318  scripts/entscheidung.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:023298d0bb6ff4a9d24566e60d3cb765dead1fdd  core/herdr-app/openspec-cockpit/main.js
- blob:f3033fe659db48ddea7c1c46ecbfffcf4e4ca390  core/herdr-app/openspec-cockpit/themen.js
- blob:607a8d101b3b487d5490a11d04b28bb52ddb020f  scripts/entscheidung.py
- fp:21f876a2c92369ad04b14099e2aa23c1bd799f6d17b3eebdba93231747341585  core/herdr-app/openspec-cockpit/main.js
- fp:910b8753e78a858452dcd2c23bfc1f36706b6ad9b9f7af9251de3e07f8ab865b  core/herdr-app/openspec-cockpit/themen.js
- fp:96e97142582b18c5aee530422b40fe4129eb6a833734f7717463919857c16fec  scripts/entscheidung.py
