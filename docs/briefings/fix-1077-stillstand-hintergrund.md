---
spec_file: docs/specs/fast/fix-1077-stillstand-hintergrund.md
spec_sha256: 627aad1202f1688980b4216921180e79ea10dc5b05d446b3e5c5b63a61f2c16f
spec_frozen_sha256: 29a33ba82430f1c9fc3ffb03f20a880c6fa1b57a65eba0a64325d53e7d7e7a30
---

# PO-Briefing: fix-1077-stillstand-hintergrund

- **Spec:** docs/specs/fast/fix-1077-stillstand-hintergrund.md
- **Issue:** #1077
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent meldet keinen falschen Stillstand mehr, solange eine Sitzung erkennbar noch wartet.

## Definition of Done

Wartende Sitzungen bleiben innerhalb der Grenzen ungemeldet; untätige werden weiterhin nach 15 Minuten gemeldet.

## Wie geprüft wird

Automatische Tests prüfen alle sechs Kriterien an der Stillstandserkennung, nicht im laufenden Betrieb.

## Kritische Anmerkungen

- Letzter Schritt: auch bei Warten auf dich kein Stillstand; Ersatzmeldung dort nicht belegt, ungetestet.
- Eine künftige Wartefrist gilt ohne 180-Minuten-Grenze, selbst wenn ein Befehl hängt.
- Hängende Befehle oder Wartevermerke fallen im letzten Schritt erst nach gut drei Stunden auf.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
