---
spec_file: docs/specs/fast/spawn-gate-timeout-1656.md
spec_sha256: 9fdc24e99e551b2abcd649c7802d94194a0e658862aaa1b051e4b41cf073ba3b
spec_frozen_sha256: a52393050a3398c76d465d0fe0e31244c5888741c3627f0e933c147e38f3a1bf
---

# PO-Briefing: fix-1656-spawn-gate-timeout

- **Spec:** docs/specs/fast/spawn-gate-timeout-1656.md
- **Issue:** #1656
- **Erstellt:** 2026-12-26

## Was gebaut wird

Teilagenten, etwa die unabhängige Gegenprüfung, sollen auch auf einem stark ausgelasteten Rechner starten.

## Sichtbare Änderung

- **Heute:** Unter hoher Last dauert die Startprüfung länger als 5 Sekunden, und der Start wird verweigert.
- **Danach:** Die Prüfung darf 30 Sekunden dauern; braucht sie wie gemessen 6 Sekunden, startet die Gegenprüfung.
- **Was wegfällt oder schlechter wird:** Nichts fällt weg; eine hängende Prüfung kann den Start aber bis zu 30 Sekunden aufhalten.

## Definition of Done

Tests sind grün, eine Lastmessung zeigt den Durchlauf innerhalb von 30 Sekunden, und die Änderung ist veröffentlicht.

## Wie geprüft wird

Tests belegen die Zeitgrenzen, eine Lastnachstellung den Durchlauf; das Verhalten bei echter Last 50 ist damit nicht bewiesen.

## Kritische Anmerkungen

- Prüfung wird nicht schlanker als im Issue vorgeschlagen; vom Tech Lead technisch entschieden und begründet.
- Die höhere Grenze schafft nur Luft: Bei noch stärkerer Last kann der Start weiterhin scheitern.
- Die wahlweise vorgeschlagene Ausnahme für Zwischenstände entfällt, weil das Plugin eingefroren ist.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
