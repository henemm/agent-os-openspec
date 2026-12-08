---
spec_file: docs/specs/fast/fix-816-zeitgrenzen.md
spec_sha256: 7632d2afaa2df55accde3d62d5d5492db1794fcc03c1d7f39c02bc820b92f92f
spec_frozen_sha256: 7d292c9a07b971680141bcdf261903ced78b4f8c698136cc3e4c3de99bf8a1a1
---

# PO-Briefing: fix-816-zeitgrenzen

- **Spec:** docs/specs/fast/fix-816-zeitgrenzen.md
- **Issue:** #816
- **Erstellt:** 2026-12-08

## Was gebaut wird

Zeitempfindliche Prüfungen der Testsammlung werden so umgebaut, dass ein ausgelasteter Rechner sie nicht mehr fälschlich rot färbt.

## Definition of Done

Drei vollständige lokale Testläufe auf gezielt stark belastetem Rechner bleiben ohne Fehler, die vorher elf roten Prüfungen werden grün.

## Wie geprüft wird

Lastläufe vorher und nachher, dazu je eine Gegenprobe, dass absichtlich langsames Verhalten weiterhin auffällt; Produktverhalten selbst ändert sich nicht.

## Kritische Anmerkungen

- Fünf früher gemeldete Ausreißer ließen sich nicht nachstellen und bleiben unverändert; treten sie auf, scheitert die Abnahme.
- Laufzeit wird künftig als Rechenaufwand gemessen statt relativ; gleiche Aussage, anderer Weg als im Ticket genannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
