# Mini-Spec: Fernstart landet im Projektordner (#887)

Beim Fernstart auf einem Mac reicht `herdr_bridge._start_session_remote` den Server-Pfad
(`/home/hem/<repo>/…`) unverändert als `--cwd` weiter. Auf dem Mac gibt es ihn nicht, herdr
fällt still auf `/Users/hem` zurück, die Sitzung steht leer. Dieses Issue übersetzt den Pfad
und prüft den Ordner der neuen Pane, bevor etwas gestartet wird. #886 (lokaler Start,
Vorgängerin-Env) bleibt außen vor; berührt wird nur `_start_session_remote` samt `_ssr_workspace`.

## Acceptance Criteria

- **AC-1:** Given ein Server-Pfad `/home/hem/<repo>` oder `/home/hem/<repo>/.claude/worktrees/x`
  / When `_start_session_remote` für einen Mac startet / Then wird `workspace create` mit
  `--cwd /Users/hem/Developer/<repo>` (Repo-Wurzel) aufgerufen, nie mit dem Server-Pfad.
- **AC-2:** Given ein Pfad, der mit `/Users/` beginnt (z. B. der Ordner vom Starter) / When der
  Fernstart läuft / Then bleibt er unverändert; ein Pfad, der weder `/home/hem/<repo>` noch
  `/Users/…` ist, wird unverändert weitergereicht (Prüfung AC-3 fängt Fehler ab).
- **AC-3:** Given `workspace create` ist durch und `pane get <neu>` meldet `result.pane.cwd` /
  When dieser cwd vom Ziel abweicht / Then wird vor `pane run` der Arbeitsbereich geschlossen
  und `(False, <Grund mit Soll und Ist>)` zurückgegeben; es wird nichts gestartet.
- **AC-4:** Given `pane get` meldet den erwarteten cwd, oder meldet keinen cwd-Wert / When der
  Fernstart läuft / Then geht er wie bisher weiter (`pane run`, Nachprüfung, Erfolg).
- **AC-5:** Given `pane get` vor dem Start scheitert / When der Fernstart läuft / Then wird der
  Arbeitsbereich geschlossen und der Start meldet Fehlschlag, nie ein stilles Starten.

## Was darf sich nicht ändern

- Lokaler Start (`start_session`), Rückgabeform `(bool, str)`, `info["pane"|"workspace"]` bei Erfolg.
- Bestehende Tests `tests/test_handoff_ort_585.py` bleiben grün.

## Manuelle Test-Schritte

Keine manuellen Tests; alles per Fake-herdr automatisiert (Vorlage `tests/test_handoff_ort_585.py`).

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Übersetzung (rein) für Server-, Worktree-, Mac- und fremde Pfade
- [ ] Fake-herdr mit `FAKE_R_*`: cwd passt / weicht ab / fehlt / `pane get` scheitert

## Scope

- In: `core/hooks/herdr_bridge.py` (`_start_session_remote`, `_ssr_workspace`, neue reine Übersetzungsfunktion), Tests, CHANGELOG, Version 4.48.41.
- Out: `start_session` (lokal, #886), Aufrufer `workflow.py` und `dirigent`, Pfadtabelle aus `sitzung-starten.sh` über `/Users/hem/Developer/<repo>` hinaus.

## Definition of Done

- AC-1 bis AC-5 durch Tests belegt (erst rot, dann grün), bestehende Tests grün, CHANGELOG-Eintrag, Version 4.48.41, PR ausgeliefert.

## Test Plan

- Neue Datei `tests/test_fernstart_cwd_887.py` mit Fake-herdr (`FAKE_R_*`, `pane get` mit `result.pane.cwd`), dazu `tests/test_handoff_ort_585.py` unverändert grün.
