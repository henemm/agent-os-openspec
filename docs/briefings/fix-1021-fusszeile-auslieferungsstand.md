---
spec_file: docs/specs/fast/fusszeile-auslieferungsstand-1021.md
spec_sha256: 646c779e701097d30994f040e8202034abd55bd1e891dcb5e5d7f77978a843a5
spec_frozen_sha256: 3cf648490491ce07bc45c21c230b434b1329e6687d2d6f53598dec99f66eae72
---

# PO-Briefing: fix-1021-fusszeile-auslieferungsstand

- **Spec:** docs/specs/fast/fusszeile-auslieferungsstand-1021.md
- **Issue:** #1021
- **Erstellt:** 2026-12-16

## Was gebaut wird

Die Anzeige zum Auslieferungsstand stimmt auch nach dem Hochstufen eines Vorgangs und bei früher Auslieferung.

## Definition of Done

Nach dem Hochstufen gilt nichts mehr als ausgeliefert, und eine früh erledigte Auslieferung erscheint im Plan abgehakt.

## Wie geprüft wird

Neue Tests spielen alle vier Kriterien über echte Befehle durch; die zusätzlich gelöschten Bereitstellungs-Vermerke prüft kein Kriterium.

## Kritische Anmerkungen

- Über das Ticket hinaus löscht das Hochstufen auch Bereitstellungs-Vermerke, genau wie beim Zurücksetzen einer Phase.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
