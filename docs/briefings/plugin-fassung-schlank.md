---
spec_file: docs/specs/fast/plugin-fassung-schlank-1628.md
spec_sha256: 0a37f5bccd897705cffe2d12b8f43610652bb5cde58f8f57ac1139f1653f65fa
spec_frozen_sha256: 2994eb22557e37103e1979f7380b1108e53eb68bcc98ce42713029f9977faef5
---

# PO-Briefing: plugin-fassung-schlank

- **Spec:** docs/specs/fast/plugin-fassung-schlank-1628.md
- **Issue:** #1628
- **Erstellt:** 2026-12-25

## Was gebaut wird

Die installierte Plugin-Fassung wird von 57 MB auf höchstens 20 MB verkleinert, ohne dass sich etwas für Anwender ändert.

## Sichtbare Änderung

- **Heute:** Jede Installation lädt das ganze Repository, rund 57 MB, samt Nachweisen und Tests.
- **Danach:** Ein eigener Auslieferungszweig enthält nur, was Befehle und Hooks brauchen. Die Installation wiegt höchstens 20 MB, Name, Befehle und Hooks bleiben gleich.
- **Was wegfällt oder schlechter wird:** In der installierten Fassung fehlen Nachweise, Spezifikationen, Kontext, Briefings und Tests. Auf dem Hauptzweig bleiben sie vollständig erhalten.

## Definition of Done

Die nächste veröffentlichte Version liegt im Zwischenspeicher mit höchstens 20 MB, und die Sitzungsstart-Hooks laufen damit.

## Wie geprüft wird

Automatische Tests belegen Ausschlussliste, Hook-Lauffähigkeit und Marktplatz-Eintrag; die tatsächliche Größe nach Auslieferung wird nur manuell nachgewiesen.

## Kritische Anmerkungen

- Tickettext nicht lesbar; Abgleich nur gegen den PO-Auftrag. Abnahmekriterium AC-6 hat keinen automatischen Test.
- Spec nennt den nötigen Deploy-Schlüssel für den Auslieferungszweig nicht als eingerichtet.
- Zweig statt Unterordner gewählt, wie vom Auftrag erlaubt; Rückweg ist dokumentiert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
