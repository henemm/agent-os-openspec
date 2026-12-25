# Mini-Spec: dirigent-abbau-4 (Issue #1617)

Schritt 4/6 des Dirigent-Abbaus (Epic #1156, Zuschnitt #1161). Der alte Dirigenten-Dienst ist seit 18.12.
angehalten (henemm-infra#772), kein Cron läuft mehr. Seine 17 Module importieren sich gegenseitig im Kreis;
sie werden deshalb gemeinsam gelöscht. Reine Löschung toter Module, die Grenzen je Änderung gelten nur für
den lebenden Code (wie beim flachen Aufräumen in #333).

## Scope

- In: Löschen von `core/hooks/dirigent.py`, `dirigent_abnahme`, `_abschluss`, `_ausfall`, `_dienst`, `_epic`,
  `_fehlstart`, `_fenster`, `_lagebild`, `_leiste`, `_limit`, `_po`, `_probe`, `_registrierung`, `_sitzung`,
  `_stoerung`, `_wiederholung` samt ihrer Tests; Hook-Eintrag `dirigent_sitzung` in `hooks/hooks.json` und in
  der Projekt-Hook-Konfiguration; `hook_utils.dirigent_uebernehmen` und `_normalize_dirigent`;
  `scripts/dirigent-takt.sh`; Befehl `/dirigent` (`core/commands/dirigent.md`, `skills/dirigent`, Alias-Kopien);
  `tests/conftest.py` und Tests der Bleibe-Module auf die Bleibe-Module zuschneiden; Doku (`docs/dirigent.md`
  samt Limit-Absätzen, `docs/bedienung.md`, `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md`).
- Out: Bleibe-Module `dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner` (nur Tests anpassen),
  `/klaeren`, `/bauen`, `/pruefen` (läuft parallel in #1615), Daten in `~/.openspec/dirigent/`
  (bleiben liegen, `rechner.json` wird weiter gebraucht).

## Acceptance Criteria

- **AC-1:** Die 17 genannten Module unter `core/hooks/` und alle Tests, die nur sie prüfen, existieren nicht
  mehr; die Suche nach ihren Modulnamen findet im lebenden Code (core, scripts, hooks, setup.py) nichts.
- **AC-2:** `hooks/hooks.json` und die Projekt-Hook-Konfiguration enthalten keinen Eintrag `dirigent_sitzung`
  mehr und bleiben gültiges JSON; die übrigen Hook-Einträge sind unverändert.
- **AC-3:** `hook_utils.dirigent_uebernehmen`, `_normalize_dirigent` und `scripts/dirigent-takt.sh` sind
  entfernt; `hook_utils` lässt sich ohne Fehler importieren und das Lesen der Zustandsdatei verhält sich
  für alle übrigen Felder unverändert.
- **AC-4:** Der Befehl `/dirigent` ist entfernt (`core/commands/dirigent.md`, `skills/dirigent`); Alias-Kopien
  entfernt `--refresh-aliases`; Anleitung (`docs/dirigent.md`, `docs/bedienung.md`) nennt keinen Dienst und
  keinen Befehl `/dirigent` mehr, die Nutzungslimit-Absätze sind gestrichen.
- **AC-5:** Die Bleibe-Module `dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner` sind unverändert;
  ihre Tests (u. a. `test_dirigent_messung_1066`, `_rechner_963`, `_rechnerdatei_1049`, `_arbeitsordner_1046`,
  `_auslastung_1370`) laufen grün ohne den alten Dienst; `tests/conftest.py` hängt nicht mehr an den
  gelöschten Modulen.
- **AC-6:** Die Auslastung (`dirigent_auslastung.py`) und die Leitstand-Wartestellen (`leitstand_warten.py`)
  laufen im echten Aufruf weiter (Aufruf beider Skripte endet ohne Fehler).
- **AC-7:** Die gesamte Testsuite ist grün; die Version ist veröffentlicht (Notizdatei in `changes/`).

## Definition of Done

- Module, Hook-Eintrag, Befehl, Tests entfernt; Bleibe-Module mit eigenen Tests grün.
- Auslastung und Leitstand-Wartestellen im echten Aufruf belegt.
- Testsuite grün, Version veröffentlicht, Issue geschlossen.

## Test Plan

- Neuer Test `tests/test_dirigent_abbau_1617.py`: Module/Befehl/Skript fehlen, `hooks.json` und Hook-Konfiguration
  ohne `dirigent_sitzung` und gültig, `hook_utils` ohne die zwei Funktionen und importierbar, Bleibe-Module
  importierbar (zuerst rot).
- Lauf der Bleibe-Modul-Tests und der gesamten Suite (`pytest -n 4`).
- Echter Aufruf von `dirigent_auslastung.py` und `leitstand_warten.py`.
