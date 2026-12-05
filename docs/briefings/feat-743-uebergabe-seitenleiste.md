---
spec_file: docs/specs/feat-743-uebergabe-seitenleiste.md
spec_sha256: cbf95ca53a463c42bde45e083f9a354ceee4c96ae9927b2b062a98b2b88ca8b2
spec_frozen_sha256: 17133ff318967a1ad40935530548c23b784ff06945597a1488ed7980ced6b114
---

# PO-Briefing: feat-743-uebergabe-seitenleiste

- **Spec:** docs/specs/feat-743-uebergabe-seitenleiste.md
- **Issue:** #743
- **Erstellt:** 2026-12-05

## Was gebaut wird

Das nächste Issue eines Auftrags startet als eigener beschrifteter Eintrag in der herdr-Seitenleiste statt als Tab.

## Definition of Done

Neue Sitzung erscheint als eigener Seitenleisten-Eintrag, der leere alte Eintrag verschwindet, bei gleicher Aufgabe bleibt es ein Eintrag mit einem Tab.

## Wie geprüft wird

Automatische Tests mit einem Ersatz-herdr belegen jede Anforderung; ein Echtlauf mit dem echten herdr findet nicht statt.

## Kritische Anmerkungen

- Zusatz: Aufräumen prüft bis zu 30 Minuten wiederholt nach (#706 Fehler 1), damit kein Tab stehen bleibt.
- Mit weiteren Sitzungen im alten Eintrag bleibt dieser stehen; nur die Vorgängerin wird geschlossen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
