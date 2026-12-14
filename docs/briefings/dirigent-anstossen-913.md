---
spec_file: docs/specs/fast/dirigent-anstossen-913.md
spec_sha256: 1a995fbc28cb2b403b15831380f3b43b49ca1417331bb18cc369523f60fb3149
spec_frozen_sha256: 9983f9e475899a9a89af601c4f0da2343b44fac6b65b948b1bc3506e3425662f
---

# PO-Briefing: dirigent-anstossen-913

- **Spec:** docs/specs/fast/dirigent-anstossen-913.md
- **Issue:** #913
- **Erstellt:** 2026-12-14

## Was gebaut wird

Der Dienst stößt eine seit fünf Minuten stehende Sitzung mit eingetragenem nächsten Schritt genau einmal selbst an.

## Definition of Done

Eine stehende Sitzung wird nach fünf Minuten angestoßen, bei weiterem Stillstand folgt eine Störungsmeldung, und der Echtlauf ist im Server-Protokoll belegt.

## Wie geprüft wird

Tests mit Attrappen belegen Anstoß, Wartefälle und Einmaligkeit; das echte Verhalten auf dem Server zeigt erst der Protokoll-Beleg nach Veröffentlichung.

## Kritische Anmerkungen

- Zusatz: Neues Merkmal "wartet" in den Sitzungsberichten, im Ticket nicht genannt, aber nötig, um echtes Warten zu erkennen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
