---
spec_file: docs/specs/fast/dirigent-unklare-faelle-897.md
spec_sha256: b2b83e6b30029842f26696752a17d4b3fd3699669ade3ce25e330ae040f518ec
spec_frozen_sha256: 57f1b8a1a9fed991a843c6141744da212e74bb80991bc6777da0ab75e8606df8
---

# PO-Briefing: dirigent-unklare-faelle-897

- **Spec:** docs/specs/fast/dirigent-unklare-faelle-897.md
- **Issue:** #897
- **Erstellt:** 2026-12-14

## Was gebaut wird

Bei Fehlern und festhängenden Sitzungen startet der Dirigent einmal je Störung eine gezielte Claude-Sitzung und legt eine Liste wartender Sitzungen ab.

## Definition of Done

Eine Störung löst genau eine Fragesitzung aus, tritt sie nach Behebung erneut auf, wieder eine; wartende Sitzungen stehen in einer Datei.

## Wie geprüft wird

Automatische Tests mit Attrappen prüfen Einmaligkeit, Wiederholung nach Fehlstart und Wartedatei; das ❗ in der Leiste ist nicht Teil davon.

## Kritische Anmerkungen

- Das ❗ in der Leiste fehlt bewusst, kommt laut deiner Entscheidung als Folge-Issue in henemm-infra.
- Die Fragesitzung wird bei gutem Zustand nicht geschlossen; nur der Merkeintrag wird gelöscht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
