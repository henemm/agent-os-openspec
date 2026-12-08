---
spec_file: docs/specs/fast/fix-793-pytest-knapp.md
spec_sha256: 0d9d1bb151ccbb902b14ef51da9d9b04488c14756532857d553d4c5063fce57a
spec_frozen_sha256: 0ca7428756f3845b4a803c290028920c4330e07f654f3f23859bde879155ea0d
---

# PO-Briefing: fix-793-pytest-knapp

- **Spec:** docs/specs/fast/fix-793-pytest-knapp.md
- **Issue:** #793
- **Erstellt:** 2026-12-08

## Was gebaut wird

Testläufe melden künftig nur Fehlschläge und Zusammenfassung, damit weniger Testausgabe den Arbeitsspeicher der Sitzungen füllt.

## Definition of Done

Alle Anleitungen nennen den knappen Testaufruf, keine ruft ausführliche Ausgabe direkt auf, und die Testauswertung urteilt weiter richtig.

## Wie geprüft wird

Textsuche über alle Anleitungen und echte grüne wie rote Testläufe weisen das nach; die tatsächliche Einsparung zeigt erst die spätere Nachmessung.

## Kritische Anmerkungen

- Messung zeigt: Testausgaben sind unter 1 % des Verbrauchs; die Ersparnis bleibt klein, der Median ändert sich kaum.
- „Gesamtlauf nur einmal je Phase“ wird nur als Hinweis formuliert, nicht erzwungen.
- Die Abschlussprüfung-Anleitung bleibt ausgenommen, sie wird im Nachbar-Ticket #795 umgestellt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
