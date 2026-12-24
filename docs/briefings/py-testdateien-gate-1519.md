---
spec_file: docs/specs/fast/fix-1519-python-testdateien-gate.md
spec_sha256: 0957cd423550c546cd8f21b51a7051265e8c5273255c504e21a8104cbca96c34
spec_frozen_sha256: b3164d4c41bcee1d0a27883744339b2f4434c13c1daca8b5e44a9d441a2abc51
---

# PO-Briefing: py-testdateien-gate-1519

- **Spec:** docs/specs/fast/fix-1519-python-testdateien-gate.md
- **Issue:** #1519
- **Erstellt:** 2026-12-24

## Was gebaut wird

Python-Testdateien neben dem Code (test_*.py, *_test.py) werden in der Testphase als Tests erkannt und nicht mehr gesperrt.

## Sichtbare Änderung

- **Heute:** In Python-Projekten wird eine Datei wie test_parser.py in der Testphase gesperrt, als wäre sie normaler Code.
- **Danach:** test_parser.py oder pkg/x_test.py darf in der Testphase angelegt werden. In Ordnern namens hooks gilt das nicht, dort bleibt test_lock_guard.py Code.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Eine Datei test_x.py neben dem Code lässt sich in der Testphase anlegen, während Hook-Dateien und Namen wie contest.py weiterhin gesperrt bleiben.

## Wie geprüft wird

Automatische Tests prüfen die Dateinamen-Erkennung für Python, Go und JS; das Verhalten im echten Workflow wird nicht geprüft.

## Kritische Anmerkungen

- Die Spec fügt eine Ausnahme für hooks-Ordner hinzu, die das Ticket nicht nennt; vom Tech Lead entschieden, rein technisch.
- Test Plan nennt nur die Testdatei pauschal, nicht je Acceptance Criterion; die Fälle stehen aber in den Kriterien.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
