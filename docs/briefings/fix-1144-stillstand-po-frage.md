---
spec_file: docs/specs/fast/fix-1144-stillstand-po-frage.md
spec_sha256: 864405122515b5d9520f230f483f1032d16d62156b9cd1fec2ab79b271cc94cd
spec_frozen_sha256: 746f04f385edebdbb122b80de712844abce61b3ef593ccf489a0ca64e6db3970
---

# PO-Briefing: fix-1144-stillstand-po-frage

- **Spec:** docs/specs/fast/fix-1144-stillstand-po-frage.md
- **Issue:** #1144
- **Erstellt:** 2026-12-17

## Was gebaut wird

Steht ein Vorhaben still und niemand klärt es, wirst du gefragt und siehst „wartet auf dich“.

## Definition of Done

Nach drei erfolglosen Klärungsversuchen steht genau eine Frage am Vorhaben, sichtbar als wartend; auch Altfälle werden nachgeholt.

## Wie geprüft wird

Automatische Tests mit nachgestellten Diensten sollen alle zehn Kriterien belegen; manuelle Tests sind nicht vorgesehen.

## Kritische Anmerkungen

- Fehlalarme beim Stillstand werden hier nicht behoben; du könntest also auch unnötig gefragt werden.
- Ein Sonderfall wiederholter Störungen ohne zugehöriges Vorhaben erreicht dich weiterhin nicht.
- Antwortest du „nochmal“, beginnen die Klärungsversuche von vorn; das Issue dabei nicht schließen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
