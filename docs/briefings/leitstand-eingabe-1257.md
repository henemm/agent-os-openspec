---
spec_file: docs/specs/fast/leitstand-eingabe-1257.md
spec_sha256: ccaa9aa2f39c5982dd9b32aca719a6848d090d8ed96b48b58e59c0712b6aaaf8
spec_frozen_sha256: 777c7b7d988e69db504414c48253e0f9696886281178e8b4a82a4c7f200b1776
---

# PO-Briefing: leitstand-eingabe-1257

- **Spec:** docs/specs/fast/leitstand-eingabe-1257.md
- **Issue:** #1257
- **Erstellt:** 2026-12-19

## Was gebaut wird

Ein festes Eingabefeld in allen Leitstand-Ansichten, mit dem der PO den Leitstand fragt, beauftragt und die Antwort liest.

## Definition of Done

Der PO sieht das Feld auf dem MacBook Pro im echten Fenster, sendet eine Frage per Tastatur und liest die Antwort dort.

## Wie geprüft wird

Automatische Tests prüfen Empfängerwahl, Zustellung, Antwort und Einrichtung; Tastatur, Aussehen hell und dunkel sowie Anzeige weisen nur das Durchspielen und Bild nach.

## Kritische Anmerkungen

- Anfrage verlangt „eigenes Wort des PO“ und eindeutiges Ziel vor dem Senden; die Spec regelt das nur indirekt.
- Tastenverhalten (⌘L, Ziffern im Feld) hat keinen automatischen Test, nur manuelles Durchspielen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
