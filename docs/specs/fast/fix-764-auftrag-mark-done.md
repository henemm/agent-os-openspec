# Fast Track: Abhaken in allen Auftragskopien beachtet Abschalter und Schreibfehler (#764)

## Approval

- [ ] Approved

## Problem

Nachtrag aus der Gegenprüfung zu #756 (`core/hooks/hook_utils.py`, `_auftrag_mark_done_copies`):

1. Mit `auftrag: enabled: false` in der Projekt-Konfiguration hakt `auftrag_mark_done` seit #756 die Nummer trotzdem in fremden Auftragskopien ab und liefert True. Vor #756: False, nichts geschrieben.
2. `found = True` wird vor dem Schreiben gesetzt; scheitert das Schreiben einer Kopie, meldet die Funktion trotzdem einen Treffer.

## Scope

- `core/hooks/hook_utils.py`, `_auftrag_mark_done_copies`: früh `False` ohne jede Schreibung, wenn `auftrag_settings()["enabled"]` False ist; Treffer erst nach erfolgreichem Schreiben (oder wenn die Kopie die Nummer schon als `done` führt).
- `tests/test_fix_756_kette.py`: zwei neue Tests (AC-1, AC-2).
- `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md`: Patch-Version 4.45.2.
- **Keine Sperre** zwischen Lesen und Schreiben einer fremden Kopie: Eine Sperre bräuchte eine neue Datei-Sperr-Mechanik, die alle Schreiber des Auftrags (`write_auftrag` usw.) mittragen müssten. Nach der Leitlinie „Flow vor Abwehr“ (#734) bleibt das eine bewusst akzeptierte Grenze: das Zeitfenster ist sehr klein, geändert wird nur das Statusfeld einer Nummer, und ein verlorener Schreibzugriff zeigt sich höchstens als noch offene Nummer, die beim nächsten Abhaken erneut gesetzt wird. Die Grenze steht im Docstring der Funktion.
- Nicht enthalten: Änderungen an `auftrag_mark_done` (eigene Kopie), `read_auftrag`, `write_auftrag`.

## Definition of Done

Beide neuen Tests sind ohne die Änderung rot und danach grün; die bestehenden Tests in `tests/test_fix_756_kette.py` und die volle Suite bleiben grün.

## Acceptance Criteria

- **AC-1:** Given ein Projekt mit `auftrag: enabled: false` und zwei Auftragskopien, die die Nummer als `open` führen, When `auftrag_mark_done` aus einer Sitzung aufgerufen wird, Then liefert es False und beide Dateien sind byte-gleich unverändert.
- **AC-2:** Given eine fremde Kopie mit der Nummer als `open`, deren Schreiben scheitert (Schreiben schlägt fehl, z. B. `atomic_write_text` wirft), und keine eigene Kopie, When `auftrag_mark_done` aufgerufen wird, Then wirft es nicht und liefert False; die Kopie ist unverändert.
- **AC-3:** Given eine fremde Kopie, die die Nummer schon als `done` führt, When `auftrag_mark_done` aufgerufen wird, Then liefert es weiterhin True (Verhalten aus #756 bleibt).

## Test Plan

- `tests/test_fix_756_kette.py`: neue Tests für AC-1 und AC-2; AC-3 durch einen kleinen Zusatztest bzw. die bestehenden #756-Tests.
- Volle Suite im venv.
