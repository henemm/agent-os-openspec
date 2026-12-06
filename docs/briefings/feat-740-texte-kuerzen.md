---
spec_file: docs/specs/feat-740-texte-kuerzen.md
spec_sha256: c79a987f4c80caef0ce1c7d2e1581c5662f1db7fb6dc6dcad4e8f22a285cb989
spec_frozen_sha256: e9b6ba36661483b378925a7262aeb8aaecbad7ee9a259c5393da5f940b18411d
---

# PO-Briefing: feat-740-texte-kuerzen

- **Spec:** docs/specs/feat-740-texte-kuerzen.md
- **Issue:** #740
- **Erstellt:** 2026-12-06

## Was gebaut wird

Befehlstexte und die Statusmeldung bei jeder Eingabe werden deutlich kürzer, ohne dass ein Arbeitsschritt des Ablaufs verloren geht.

## Definition of Done

Befehlstexte zusammen höchstens 50 KB, Folge-Meldungen höchstens 200 Zeichen, Vorher-/Nachher-Messung dokumentiert, Version 4.38.0 veröffentlicht.

## Wie geprüft wird

Automatische Tests messen Größen und Zeichenzahl und vergleichen Aufrufe alt gegen neu; Formulierungsnuancen im Text prüfen sie nicht.

## Kritische Anmerkungen

- Zusätzlich eingebaut: ein neuer Sammelbefehl für das Phasenende; alte Befehle bleiben. Vom Ticket nicht verlangt, aber ungefährlich.
- Die frühere Regel "Gerüst unverändert lassen" wird bewusst aufgehoben; ob inhaltlich nichts fehlt, zeigt nur der Aufruf-Vergleich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
