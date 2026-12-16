---
spec_file: docs/specs/volllauf-sperre-1033.md
spec_sha256: 6216cc07007807e2aa5ed39a9847ee05bcb1eff1414ca0bd375b9913aefd820e
spec_frozen_sha256: 62f2cbc18c6e1aa1d097377498b5f33791dfea7c52df25604cb170112ccf02da
---

# PO-Briefing: volllauf-sperre-1033

- **Spec:** docs/specs/volllauf-sperre-1033.md
- **Issue:** #1033
- **Erstellt:** 2026-12-16

## Was gebaut wird

Große Testläufe aller angemeldeten Projekte auf dem Server laufen nacheinander; wartende Läufe melden sichtbar, worauf sie warten.

## Definition of Done

Zwei echte Volläufe verschiedener Projekte laufen nachweislich nacheinander, der Wartende nennt den Halter, und ein abgestürzter Halter blockiert nicht.

## Wie geprüft wird

Automatische Tests mit echten Prozessen decken alle acht Kriterien ab; der Nachweis mit zwei echten Volläufen auf dem Server bleibt Handarbeit.

## Kritische Anmerkungen

- Die verlangte Wiederholung der Wartemeldung (alle 5 Minuten) steht nur im Text, kein Kriterium und kein Test prüft sie.
- AC-3 verlangt Start "innerhalb weniger Sekunden", ohne feste Grenze; der Test muss eine konkrete Zahl wählen.
- Nach 90 Minuten läuft der Wartende ohne Sperre los; dann können wieder zwei Läufe gleichzeitig laufen (bewusst, dokumentiert).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
