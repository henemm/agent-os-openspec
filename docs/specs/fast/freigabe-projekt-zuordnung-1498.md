# Mini-Spec: Freigabe gilt nur dem Workflow des eigenen Projekts (#1498)

Befund: `phase_listener.py` bestimmt `_root` beim Import (Prozess-cwd bzw. `CLAUDE_PROJECT_DIR`),
übernimmt den Sitzungs-`cwd` aber erst danach. Liegt der aktive Workflow in einem anderen
Projekt als die Sitzung, wurde dort „approved“ gesetzt (`phase_listener.py`, `_read_active_workflow`).

## Acceptance Criteria
- **AC-1:** Given Hook-Projekt A mit Workflow in phase3 und Sitzungs-`cwd` in Projekt B / When
  „approved“ eintrifft / Then bleibt `spec_approved` false und eine Warnung nennt das fremde Projekt.
- **AC-2:** Given `cwd` im selben Projekt (auch Unterordner) / Then wirkt die Freigabe wie bisher.
- **AC-3:** Not-Aus (Stop-Lock) wirkt bei Projektabweichung weiter.

## Was darf sich nicht ändern
- Freigabe, GREEN und Override im eigenen Projekt.

## Inline-Test
- [x] `tests/test_phase_listener_projekt_zuordnung_1498.py` (AC-1, AC-2 inkl. Unterordner, AC-3)
