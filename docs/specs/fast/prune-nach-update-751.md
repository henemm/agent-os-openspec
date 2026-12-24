# Mini-Spec: Plugin-Refresh räumt verwaiste Einträge im selben Lauf wie ein Update auf (#751)

Befund: `do_update` liest `installed_plugins.json` vor den `claude plugin update`-Aufrufen und
übergibt diese Fassung (`original`) an `prune_stale`. Installiert ein Update wirklich eine neue
Version, schreibt `claude` die Datei neu; der Unverändert-Vergleich schlägt an, das Aufräumen
entfällt. Aufgeräumt wird erst bei einem späteren Lauf ohne Versionswechsel (Verzögerung, kein
Datenverlust).

Lösung: Nach den Updates die Datei frisch lesen; diese Fassung ist Basis für Aufräumen und
Unverändert-Vergleich. Der Schutz gilt nur noch für das Fenster zwischen frischem Lesen und Schreiben.

## Acceptance Criteria
- **AC-1:** Given ein Update, bei dem Fake-claude die Installationsliste neu schreibt (z. B. neue
  Version) und ein Eintrag mit fehlendem `projectPath` bleibt / When `update` läuft / Then ist der
  verwaiste Eintrag nach demselben Lauf entfernt, die Änderung von `claude` bleibt erhalten und
  eine Sicherungskopie der frisch gelesenen Fassung liegt vor.
- **AC-2:** Given ein Lauf, in dem `claude` die Datei nicht verändert / When `update` läuft / Then
  verhält sich das Aufräumen wie bisher (nur fehlende Pfade entfernt, Sicherungskopie, Exit 0).
- **AC-3:** Given die Datei ändert sich zwischen dem frischen Lesen und dem Schreiben des
  Aufräumschritts / When der Aufräumschritt schreiben will / Then schreibt er nicht und die
  fremde Änderung bleibt erhalten (Schutz bleibt für dieses Fenster).
- **AC-4:** Given `prune_stale: false` oder eine nicht lesbare/ungültige Datei nach dem Update /
  When `update` läuft / Then bleibt die Datei unangetastet, kein Traceback, Exit 0.

## Was darf sich nicht ändern
- Nur Einträge mit nicht vorhandenem `projectPath` werden entfernt; Sicherungskopie und atomares
  Ersetzen bleiben.
- Die Update-Schleife selbst liest weiterhin die Fassung vor den Updates.
- Bestehende Prüfung `test_prune_skips_when_file_changed` ändert ihre Bedeutung: eine Änderung
  während `plugin update` bleibt erhalten UND der verwaiste Eintrag wird trotzdem entfernt.

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_plugin_refresh_746.py` (AC-3-Test angepasst, neue Tests für AC-1/AC-3/AC-4).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Änderung durch `claude` während Update: verwaister Eintrag trotzdem entfernt, Änderung erhalten
- [ ] Änderung zwischen frischem Lesen und Schreiben: nichts geschrieben
- [ ] `prune_stale: false` / ungültige Datei: unverändert

## Scope
- `core/hooks/plugin_refresh.py` (`do_update`, ggf. `prune_stale`): frische Lesung nach den Updates.
- `tests/test_plugin_refresh_746.py`: AC-3-Test angepasst, neue Tests. Keine neuen Abhängigkeiten, keine neuen Einstellungen.

## Definition of Done
- [ ] Tests grün (betroffene Tests in `tests/test_plugin_refresh_746.py`)
- [ ] Notizdatei `changes/751-prune-nach-update.md`

## Test Plan
Siehe Inline-Test; Tests laufen mit dem Fake-claude der bestehenden Testwelt (`world`).
