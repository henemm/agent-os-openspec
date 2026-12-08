---
spec_file: docs/specs/fast/fix-809-knappe-werkzeugausgaben.md
spec_sha256: 5c98fe3b57fd62f47f32576067bd8830eca70e680c96efb06ba5059578f9c4c0
spec_frozen_sha256: 16d41e8e5dda6907935201ee45f8b15ce845d32905f0f23b06f249b3400638ec
---

# PO-Briefing: fix-809-knappe-werkzeugausgaben

- **Spec:** docs/specs/fast/fix-809-knappe-werkzeugausgaben.md
- **Issue:** #809
- **Erstellt:** 2026-12-08

## Was gebaut wird

Der Programmier-Helfer liest Dateien nur noch abschnittsweise und hält Ausgaben knapp, dazu kommt ein Messwerkzeug für den Verbrauch.

## Definition of Done

Neue Anleitung ist ausgeliefert, und nach drei weiteren Aufgaben zeigt eine Nachmessung im Ticket mindestens 30 Prozent weniger gelesenen Text je Lauf.

## Wie geprüft wird

Tests prüfen den Wortlaut der Anleitung und das Messwerkzeug mit Beispieldaten; die tatsächliche Einsparung zeigt erst die spätere Nachmessung.

## Kritische Anmerkungen

- Ticket bleibt bis zur Nachmessung offen; die Einsparung ist heute nur Erwartung, nicht nachgewiesen.
- Zusätzlich gebaut: eigenes Messwerkzeug, nötig für die verlangte Nachmessung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
