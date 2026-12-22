---
spec_file: docs/specs/fast/fix-1480-cockpit-entscheidungen.md
spec_sha256: cce4a4de84f2e585349f3469c113bfbab9f2fad7d4b571cae778fa1dd9de3cc5
spec_frozen_sha256: 05b83b1fa4100cba04b2b7d0ef295d816526215cb76645573e2fdb9a19541d1e
---

# PO-Briefing: fix-1480-cockpit-entscheidungen

- **Spec:** docs/specs/fast/fix-1480-cockpit-entscheidungen.md
- **Issue:** #1480
- **Erstellt:** 2026-12-22

## Was gebaut wird

Das Cockpit zeigt unter „Entscheidungen“ nur noch Fragen, die wirklich offen sind, nicht mehr beantwortete oder doppelte.

## Sichtbare Änderung

- **Heute:** Die Zahl bei „Entscheidungen“ enthält Karten, obwohl Sie schon geantwortet haben, etwa die Karte des iMac-Leitstands.
- **Danach:** Verweist ein Leitstand nur auf eine laufende Arbeitssitzung zum selben Ticket, bekommt er keine eigene Karte. Nach Ihrem „approved“ und der Übergabe verschwindet die Karte ebenso.
- **Was wegfällt oder schlechter wird:** Nichts, außer den überholten Karten. Fragt eine Arbeitssitzung selbst, behält sie ihre Karte.

## Definition of Done

Auf dem MacBook Pro zeigt das Cockpit im selben Zustand keine Karte des iMac-Leitstands mehr, nur wirklich offene Fragen.

## Wie geprüft wird

Automatische Tests mit nachgebildeten Bildschirmen und erfundenen Daten decken die drei Ursachen ab; der echte Zustand auf dem MacBook Pro wird zusätzlich von Hand geprüft.

## Kritische Anmerkungen

- Der Zustand von 22:30 ist nicht mehr vorhanden; nur der iMac-Fall ist echt, die übrigen fünf sind nachgebildet.
- Dass sich Sitzungen nach der Übergabe nicht schließen, ist laut Spec gewollt und bleibt unverändert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
