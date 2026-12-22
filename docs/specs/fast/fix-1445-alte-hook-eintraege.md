# Mini-Spec: fix-1445-alte-hook-eintraege (Issues #1445, #1444)

Projekte, die vor Version 4.108.3 per `setup.py --plugin-mode` eingerichtet wurden,
tragen in `.claude/settings.json` einen wirkungslosen `hooks`-Block mit
`${CLAUDE_PLUGIN_ROOT}/core/hooks/….py`. Der Schreibschutz sperrt Handarbeit zu Recht,
ein erneuter Lauf von `setup.py --plugin-mode` räumt ihn bisher nicht weg. Fall:
henemm/henemm-buchfuhrung#42 (iMac, 28 Einträge). PO-Entscheidung 22.12.2026: das
Einrichtungswerkzeug räumt auf.

## Scope

- In: `generate_settings_json_plugin_mode` in `setup.py` entfernt die alten Einträge;
  Test in `tests/`; Notizdatei in `changes/`.
- Out: Schreibschutz (`bash_gate.py`), Kopiermodus, andere Schlüssel der Datei.

## Acceptance Criteria

- **AC-1:** Nach `setup.py --plugin-mode` enthält `.claude/settings.json` keinen Hook-Eintrag
  mehr, dessen Befehl `${CLAUDE_PLUGIN_ROOT}/core/hooks/<name>.py` enthält (mit oder ohne
  vorangestelltes `python3` und mit Argumenten).
- **AC-2:** Gruppen, die dadurch leer werden, Ereignisse ohne Gruppen und ein leerer
  `hooks`-Schlüssel fallen weg; eigene Hook-Einträge des Projekts (auch in einer Gruppe,
  die zugleich alte Einträge hatte) bleiben unverändert erhalten.
- **AC-3:** Alle anderen Schlüssel (`permissions`, `env`, `enabledPlugins` anderer
  Plugins …) bleiben unverändert; `enabledPlugins` enthält weiterhin den Eintrag für
  `agent-os-openspec@henemm-private`.
- **AC-4:** Ein zweiter Lauf ändert die Datei nicht mehr (idempotent); eine Datei ohne
  alte Einträge wird nicht neu geschrieben.
- **AC-5:** Eine nicht lesbare `settings.json` bleibt wie bisher unverändert.

## Was ändert sich

- `setup.py`: neuer Helfer, der den `hooks`-Block bereinigt, aufgerufen aus
  `generate_settings_json_plugin_mode`; Ausgabe `Updated: .claude/settings.json (alte Hook-Einträge entfernt)`.
- `tests/test_setup_plugin_mode_alte_hooks_1445.py` (neu), `changes/1445-alte-hook-eintraege.md` (neu).
- Keine neuen Berechtigungen, Abhängigkeiten oder Speicherschlüssel.

## Test Plan

- `tests/test_setup_plugin_mode_alte_hooks_1445.py`: Fixture mit altem Block (alle
  Befehlsformen, gemischte Gruppe mit Projekt-Hook, `permissions`), Lauf von
  `install_plugin_mode`, Prüfung AC-1 bis AC-5; zusätzlich Lauf von `setup.py` als Prozess.
- Kurzlauf der Setup-Tests (`tests/test_setup_*`).

## Definition of Done

- Tests grün, Notizdatei `changes/1445-alte-hook-eintraege.md` vorhanden.
- Veröffentlicht (Release durch `release.yml`), danach auf dem iMac im Ordner
  `henemm-buchfuhrung` gelaufen: kein `${CLAUDE_PLUGIN_ROOT}` mehr in `.claude/settings.json`,
  Sitzung startet ohne Hook-Fehler; Nachweis in henemm/henemm-buchfuhrung#42, #1444 und #1445 geschlossen.

## Klarstellungen

- **K-1 (zu AC-1/AC-2, Tech Lead 2026-12-22, Befund F001 der Gegenprüfung):** Maßgeblich ist der Teilstring
  `${CLAUDE_PLUGIN_ROOT}/core/hooks/` im Befehl, egal ob als Programm oder als Argument und auch ohne `.py`.
  Grund: `${CLAUDE_PLUGIN_ROOT}` ist in Projekt-Einstellungen nie gesetzt, jeder solche Eintrag ist wirkungslos;
  eine Unterscheidung nach Position brächte Komplexität ohne Nutzen. „Eigene Hook-Einträge des Projekts“ in
  AC-2 meint Einträge ohne diesen Teilstring.
