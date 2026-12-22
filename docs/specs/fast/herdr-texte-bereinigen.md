# Mini-Spec: Texte und Einstellungen des alten herdr bereinigen (#1387)

## Ziel
Befehlstexte, Doku, Kommentare und Einstellungen nennen keine Befehle des abgeschalteten alten herdr
(`herdr agent|workspace|pane|tab`, `HERDR_PANE_ID`, `OPENSPEC_HERDR_AUTO_CLEAR`) mehr. Kein geändertes Verhalten
der neuen Herdr-App; Code, den die `dirigent_*.py` brauchen (`plan_pane.machines`, Dirigent-Texte), bleibt bis #1155.

## Acceptance Criteria
- **AC-1:** `core/commands/{bauen,klaeren,pruefen}.md` und `docs/befehle/rollen.md` nennen als Schließweg nur `hc kill <eigenes Terminal>`, kein `herdr pane close`/`HERDR_PANE_ID`.
- **AC-2:** `60-validate.md`, `80-workflow.md` (Commands und docs/befehle) nennen beim Handoff-Start keinen Tab-/Split-Rückfall mehr, nur den eigenen Arbeitsbereich.
- **AC-3:** `herdr_env.start_hinweis()` enthält keinen Zweig „altes herdr“ mit `herdr workspace/agent`-Befehlen mehr; bei `HERDR_ENV=1` ohne neue App kommt der Terminal-Hinweis; Ausgabe bleibt höchstens 600 Zeichen.
- **AC-4:** `config.yaml` hat im Abschnitt `herdr:` keinen Block `auto_clear` und keinen Kommentar zu `OPENSPEC_HERDR_AUTO_CLEAR`/`herdr pane report-metadata`; `herdr.enabled` und `plan_pane.machines` bleiben unverändert wirksam.
- **AC-5:** `OPENSPEC_HERDR_AUTO_CLEAR` kommt weder in `conftest.py` noch im Kopftext von `herdr_bridge.py` noch in Tests vor; `test_config_kommentare_665` und `test_umgebung_banner_1115` sind an den neuen Stand angepasst und grün.
- **AC-6:** `docs/architektur.md`, `docs/bedienung.md` (Zeile zum Start-Hinweis) und `lage_uebersicht.py`-Texte nennen keine alten `herdr agent list`/`herdr pane read`-Befehle; Skills sind per `sync_skills.py` neu erzeugt (kein Drift).
- **AC-7:** `grep -rE "herdr (agent|workspace|pane|tab)|HERDR_AUTO_CLEAR|HERDR_PANE_ID"` findet außerhalb von Dirigent-Dateien und -Tests, `docs/artifacts`, `docs/context`, CHANGELOG und `changes/` nichts (Tests dürfen die Abwesenheit prüfen).

## Nicht dabei
`dirigent.md` und `dirigent_*.py` (#1155); Verhalten der Herdr-App.

## Scope
`core/commands/*.md`, `docs/befehle/{rollen,80-workflow,60-validate}.md`, `docs/architektur.md`, `docs/bedienung.md`, `config.yaml` (Abschnitt `herdr:`), `core/hooks/{herdr_env,herdr_bridge,lage_uebersicht}.py` (nur Texte/Docstrings), `tests/conftest.py` und die zwei genannten Tests. Etwa 12 Dateien, überwiegend Text.

## Definition of Done
Alle AC erfüllt, Suite grün, `sync_skills.py` ohne Drift, Notizdatei `changes/1387-herdr-texte.md`, Version veröffentlicht, Issue geschlossen.

## Test Plan
Neuer Test `tests/test_alte_befehle_entfernt_1387.py` prüft per grep-Muster AC-1/2/4/5/7 und `start_hinweis` (AC-3, ≤600 Zeichen); angepasste Tests 665 und 1115; Gesamtlauf der betroffenen Tests.

## Klarstellung (Tech-Lead-Entscheid, Leitstand 2026-12-22)
- AC-7: `docs/specs/` und `docs/tests/` sind eingefrorene historische Dokumente und von der Suche ausgenommen.
- AC-5: Regressionstests, die `OPENSPEC_HERDR_AUTO_CLEAR` nur setzen, um dessen Unwirksamkeit zu prüfen, bleiben erlaubt.
