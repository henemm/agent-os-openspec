---
spec_file: docs/specs/fast/fix-792-token-phasen.md
spec_sha256: fe9091e7084869c25f9f4c6928928abfc34a8de5ec6bb8fe080a432d132f45c6
spec_frozen_sha256: bf2be8d5216406cde1966a8ac0a7ea3ad98b236ea30bb94a354bcee728742fb9
---

# PO-Briefing: fix-792-token-phasen

- **Spec:** docs/specs/fast/fix-792-token-phasen.md
- **Issue:** #792
- **Erstellt:** 2026-12-08

## Was gebaut wird

Der Token-Bericht ordnet den Verbrauch der richtigen Arbeitsphase zu, statt fast alles als Vorarbeit zu zählen.

## Definition of Done

Der Bericht zeigt Vorarbeit deutlich kleiner, echte Phasen und eine Zeile „ohne Workflow“ bei gleicher Summe; die Nachmessung steht am Ticket.

## Wie geprüft wird

Automatische Tests prüfen sechs Zuordnungsfälle und die gleichbleibende Gesamtsumme; Nachmessung und echte Einsparungen prüfen sie nicht.

## Kritische Anmerkungen

- Es wird nichts gespart: statt Einsparung wird die Messung berichtigt, Einsparungen folgen abgestimmt als eigene Tickets.
- Die Nachmessung zeigt erwartbar denselben mittleren Verbrauch je Ticket wie vorher, also keinen Spareffekt.
- Doppeltes Einlesen durch Entwickler-Helfer bleibt unbehandelt; laut Messung betrifft es nur rund 80.000 Tokens.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
