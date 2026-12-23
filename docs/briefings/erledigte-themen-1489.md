---
spec_file: docs/specs/fast/erledigte-themen-1489.md
spec_sha256: 8b1befcd8e11515f31e41d55e97a885ddc6c0038c42cc08b53045e27704573ef
spec_frozen_sha256: 2cc4f94039faede983863bf524b45357f98cc1c80664a8b8c65659188ddf1080
---

# PO-Briefing: erledigte-themen-1489

- **Spec:** docs/specs/fast/erledigte-themen-1489.md
- **Issue:** #1489
- **Erstellt:** 2026-12-23

## Was gebaut wird

Erledigte Themen verschwinden selbstständig aus „Mit dir zu klären“, sodass dort nur noch wirklich offene Karten stehen.

## Sichtbare Änderung

- **Heute:** Karten zu längst geschlossenen Tickets bleiben unter „Mit dir zu klären“ stehen.
- **Danach:** Ist das Ticket zu, gilt das Thema als erledigt und die Karte ist weg. Eine Karte, die über 4 Stunden ungeprüft ist, wird ausgeblendet, bis der Leitstand sie neu bestätigt.
- **Was wegfällt oder schlechter wird:** Eine wirklich noch offene Karte kann nach 4 Stunden ohne Leitstand-Prüfung kurz verschwinden. Sonst nichts.

## Definition of Done

Nach Schließen eines Tickets verschwindet die zugehörige Karte beim nächsten Abgleich, und ältere ungeprüfte Karten erscheinen nicht mehr.

## Wie geprüft wird

Automatische Tests mit Attrappe für GitHub belegen jede Anforderung; das Verhalten des Leitstands selbst wird nur über seine Anleitung, nicht live, geprüft.

## Kritische Anmerkungen

- Das Abgleichen bei Start, nach Wartemeldung und vor neuer Frage ist teils nur Anleitungstext an den Leitstand, technisch nicht erzwungen.
- Ticketprüfung nimmt Eigentümer „henemm“ an; Tickets anderer Eigentümer werden nicht erkannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
