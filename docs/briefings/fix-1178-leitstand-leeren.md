---
spec_file: docs/specs/fast/leitstand-leeren-1178.md
spec_sha256: 581b91275ccd3436b16afc6254f18e27feef1789382973804687c4a9e740da5d
spec_frozen_sha256: b9c7c6910d6f3b6cc5affb933d1587a8ac6ae409f140b7fd63d94c9d55e8db49
---

# PO-Briefing: fix-1178-leitstand-leeren

- **Spec:** docs/specs/fast/leitstand-leeren-1178.md
- **Issue:** #1178
- **Erstellt:** 2026-12-19

## Was gebaut wird

Der Leitstand leert sich bei vollem Kontext selbst, behält deine offene Entscheidung und bleibt nie leer stehen.

## Definition of Done

Im echten Leitstand wird bei offener Entscheidung geleert, die Frage erscheint erneut, und es gibt keinen stillen Stillstand.

## Wie geprüft wird

Automatische Tests mit nachgebautem Steuerprogramm decken alle sieben Kriterien ab; das Verhalten im echten Betrieb zeigt nur der Echtlauf.

## Kritische Anmerkungen

- Das Ticket bleibt bewusst offen, bis der Echtlauf im Leitstand gelingt; automatische Tests allein beweisen die Behebung nicht.
- Die Wartezeit auf die neue Sitzung nach einem Tastenfehler ist nicht beziffert; Rücknahme des Leerens hängt daran.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
