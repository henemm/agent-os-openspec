---
spec_file: docs/specs/fast/fix-1456-chronik-stempel.md
spec_sha256: 39e4df52e2fe861aa0608ab0256e3065e6173d22bd9bc5e7414f8697d25cd5cd
spec_frozen_sha256: 6d571d7e2ae577bae296ada50efb05a778f6afd17fa88d7ba62b22f3aebc4dad
---

# PO-Briefing: fix-1456-chronik-stempel

- **Spec:** docs/specs/fast/fix-1456-chronik-stempel.md
- **Issue:** #1456
- **Erstellt:** 2026-12-22

## Was gebaut wird

Benannte Chronik-Dateien dürfen sich nach der Prüfung ändern, ohne dass der Prüfnachweis ungültig wird.

## Sichtbare Änderung

- **Heute:** Wird nach der Prüfung nur die Chronik-Nummer in einer dort zitierten Datei geändert, sind neue Prüfung und Gesamtlauf fällig.
- **Danach:** Hat ein Projekt seine Chronik-Datei benannt, etwa „stand.md“, bleibt der Nachweis nach dem Umnummerieren gültig. Ohne Eintrag bleibt alles wie bisher.
- **Was wegfällt oder schlechter wird:** In benannten Dateien lösen auch inhaltliche Änderungen keine neue Prüfung mehr aus.

## Definition of Done

Ein Projekt mit benannter Chronik-Datei braucht nach einer reinen Chronik-Änderung weder eine neue Prüfung noch einen neuen Gesamtlauf.

## Wie geprüft wird

Automatische Tests belegen alle sechs Kriterien samt Schutz für Programmdateien, aber nicht den eingesparten Gesamtlauf im betroffenen Projekt.

## Kritische Anmerkungen

- Die ganze benannte Datei ist ausgenommen, nicht nur die Nummer: Inhaltliche Änderungen bleiben ungeprüft.
- Wirkt erst nach Eintrag im betroffenen Projekt; dieser folgt nach Veröffentlichung, ohne eigenes Abnahmekriterium.
- Doppelte Chronik-Nummern entstehen weiterhin: Wer später liefert, muss noch immer umnummerieren.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
