---
spec_file: docs/specs/fast/fix-836-startkosten.md
spec_sha256: 2a8429ccf228df98906f08ceb58fe39bcfa92fbcc2da928ea9b9ede5fa8f7791
spec_frozen_sha256: d69204895e2d6b103bb8e86efb3e7ee06486e309e9fbcdd083cefa4c6e8c4dad
---

# PO-Briefing: fix-836-startkosten

- **Spec:** docs/specs/fast/fix-836-startkosten.md
- **Issue:** #836
- **Erstellt:** 2026-12-08

## Was gebaut wird

Die doppelt geladenen Agenten-Kopien tragen nur noch eine Kurzbeschreibung, damit jede Sitzung mit weniger Startballast beginnt.

## Definition of Done

Die Kopien zeigen nur noch den Verweis auf den Original-Agenten, alle Prüfungen sind grün, und Version 4.48.13 ist veröffentlicht.

## Wie geprüft wird

Tests weisen nach, dass jede Beschreibungsform vollständig ersetzt wird und sonst nichts abweicht; die tatsächliche Einsparung wird nicht gemessen.

## Kritische Anmerkungen

- Doppelte Agentenliste bleibt bestehen, nur gekürzt; Ersparnis etwa 1,9 Tsd. Zeichen, ein kleiner Teil der genannten Startkosten.
- Den grössten Hebel, die Nutzer-Anweisungsdatei, löst ein separates Ticket ausserhalb dieses Repos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
