---
spec_file: docs/specs/hooks/sitzungs-sperre-1104.md
spec_sha256: c9a9d40c0efee3dac8b0fc917875fd80d4b4a114f8544b595d75d723d158c64b
spec_frozen_sha256: 0c7a4c5fda7ff4f6ec279970f130955bd76661614f970b5ecfa986ea70b98e05
---

# PO-Briefing: 1104-sitzungen-eigenes-projekt

- **Spec:** docs/specs/hooks/sitzungs-sperre-1104.md
- **Issue:** #1104
- **Erstellt:** 2026-12-17

## Was gebaut wird

Eine Sitzung kann Fenster fremder Projekte weder lesen, anschreiben noch schließen und bekommt nur gefilterte Sitzungslisten.

## Definition of Done

Fremde Fenster werden mit klarer Meldung abgelehnt, während eigenes Projekt, vom PO genannte Ziele und selbst gestartete Untersitzungen frei erreichbar bleiben.

## Wie geprüft wird

Automatische Tests gegen das echte Gate mit nachgestellten Programmen belegen alle 16 Kriterien; echte Herdr-Umgebung und absichtliche Umgehung werden nicht geprüft.

## Kritische Anmerkungen

- Ticket verlangt Einstellung je Projekt; Spec liefert einen Schalter in der Konfigurationsdatei, ob projektweise, bleibt unklar.
- Name und Schalter folgen erst dem Benennungs-Schema aus #1064, bis dahin provisorisch.
- Nach /clear müssen vom PO genannte Ziele erneut genannt werden.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
