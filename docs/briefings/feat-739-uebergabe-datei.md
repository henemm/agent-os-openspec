---
spec_file: docs/specs/feat-739-uebergabe-datei.md
spec_sha256: 02fa65d1b7b27bfd9132a6bbaee82290a40c1538a9be64d4823f4e0701741eaa
spec_frozen_sha256: 4d290ddb59bc8426c66337f3bf1c93583b08342e8bde7a3cd08b06d47ffe0db3
---

# PO-Briefing: feat-739-uebergabe-datei

- **Spec:** docs/specs/feat-739-uebergabe-datei.md
- **Issue:** #739
- **Erstellt:** 2026-12-05

## Was gebaut wird

Bei jedem Phasenwechsel entsteht eine kurze Übergabe-Datei, mit der eine frische Sitzung nahtlos weiterarbeitet, und Übergabe-Fehler werden behoben.

## Definition of Done

Nach jedem Phasenwechsel liegt die Übergabe-Datei vor, frische Sitzungen starten damit, alte schliessen sich, und alle 25 Kriterien sind automatisch getestet.

## Wie geprüft wird

Automatische Tests mit Fake-herdr belegen jedes Kriterium; echtes herdr und die Token-Ersparnis sind nicht getestet, sondern werden nachträglich gemessen.

## Kritische Anmerkungen

- Abweichung: Wechsel erst ab 20000 Token Verlauf statt, wie im Ticket verlangt, an jeder Phasengrenze.
- Token-Ersparnis wird erst nach Auslieferung gemessen; kein Test belegt den Nutzen.

## Freigabe-Frage

Genügt dir der Wechsel erst ab 20000 Token Verlauf, oder soll es wie im Ticket an jeder Phasengrenze wechseln?

## Ampel

Ampel: rot
