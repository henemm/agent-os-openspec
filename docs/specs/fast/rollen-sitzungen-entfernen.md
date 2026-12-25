# Mini-Spec #1615: Rollen-Sitzungen /klaeren, /bauen, /pruefen entfernen

## Problem

Die Rollen-Sitzungen aus #1158 sind ungenutzt (0 Aufrufe auf dem MacBook Pro vom 12.12. bis 25.12., auf dem iMac nach dem 20.12. kein Lauf, Bericht #1160). Sie kosten Pflegeaufwand im Workflow-Code, in Tests und in der Anleitung. Schritt 2/6 des Dirigent-Abbaus (Epic #1156, Zuschnitt #1161).

## Lösung

1. Befehle `core/commands/{klaeren,bauen,pruefen}.md`, die generierten `skills/*/SKILL.md`, die Alias-Kopien `.claude/commands/*.md` und `docs/befehle/rollen.md` werden gelöscht.
2. `core/hooks/workflow.py`: `ROLE_STEP_BY_PHASE`, `ROLE_STEPS`, `_ROLE_SOURCE_STEPS`, `roles_mode`, `_chain_role_next`, die Rollen-Texte in `NEXT_WHY`, die Rollen-Zweige in `next_step`, Endzeile, `chain`, `_handoff_same_route`, `handoff_clear_prompt` und der Kontext-Leeren-Pfad entfallen. `next_step` liefert direkt den Basisschritt.
3. `ablauf` bleibt kein gesperrtes Feld mehr (`_SET_FIELD_FROZEN_AFTER_APPROVAL` nur noch `spec_file`); alte Stände mit `ablauf=rollen` laufen mit den normalen Befehlen weiter, das Feld wird nicht mehr ausgewertet.
4. `core/hooks/handoff_file.py`: der Abschnitt „Testen“ (`_testing_lines`) entfällt.
5. Migration: `alias_sync.REMOVED_SKILLS` nennt `klaeren`, `bauen`, `pruefen`; markierte Alias-Kopien löscht `setup.py --refresh-aliases` bzw. der Start-Hinweis.
6. Tests `tests/test_rollen_befehle_1158.py` und `tests/test_rollen_uebergabe_1158.py` entfallen; Zähl-, Längen- und Verweis-Tests (`test_skills_sync`, `test_commands_slim_674/678/740`, `test_deploy_selbst_707`, `test_intake_regel_1215`, `test_alte_befehle_entfernt_1387`, `test_fix_1586_fortsetzung_arbeitskopie`, `test_skill_path_resolution`, `test_alias_marker_position_251`) werden angepasst.
7. Anleitung: Absatz „Rollen in eigenen Sitzungen“ in `docs/bedienung.md` und die drei Zeilen der Befehlstabelle in `README.md` entfallen; Notizdatei `changes/1615-rollen-sitzungen-entfernt.md` (bump: minor).

## Grenzen

- Kein anderes Verhalten des Workflows ändert sich; `/00-intake` bis `/60-validate` laufen wie bisher.
- Die Dirigent-Module und `herdr_bridge.py` (#1616) bleiben unberührt.
- Unmarkierte, projekteigene Befehle gleichen Namens werden nie gelöscht.

## Acceptance Criteria

- **AC-1:** Given das Repo nach der Änderung / When nach den Dateien der Rollen-Befehle gesucht wird / Then gibt es `klaeren`, `bauen`, `pruefen` weder in `core/commands`, `skills`, `.claude/commands` noch `docs/befehle/rollen.md`.
  - Test: tests/test_rollen_entfernt_1615.py::test_rollen_dateien_entfernt
- **AC-2:** Given ein Workflow-State mit `ablauf=rollen` in `phase4_approved` / When der nächste Schritt und die Endzeile berechnet werden / Then ist der Schritt der normale Befehl (`/40-tdd-red`), nie `/bauen`, und `chain` meldet nicht `CHAIN=stop` wegen einer Rolle.
  - Test: tests/test_rollen_entfernt_1615.py::test_alter_rollenstand_laeuft_mit_normalen_befehlen
- **AC-3:** Given der Quelltext von `workflow.py` und `handoff_file.py` / When nach `roles_mode`, `ROLE_STEP_BY_PHASE` und `_testing_lines` gesucht wird / Then kommen sie nicht mehr vor.
  - Test: tests/test_rollen_entfernt_1615.py::test_rollen_code_entfernt
- **AC-4:** Given ein Projekt mit markierten Alias-Kopien `klaeren.md`, `bauen.md`, `pruefen.md` und einer unmarkierten `bauen.md` in einem zweiten Projekt / When `refresh_aliases` läuft / Then werden die markierten gelöscht und die unmarkierte bleibt.
  - Test: tests/test_rollen_entfernt_1615.py::test_markierte_alias_kopien_werden_geloescht
- **AC-5:** Given `docs/bedienung.md` und `README.md` / When nach den Rollen-Befehlen gesucht wird / Then nennen sie keinen davon mehr.
  - Test: tests/test_rollen_entfernt_1615.py::test_anleitung_ohne_rollen
