# Mini-Spec: Dirigent-Dienst 2, Server-Takt mit Heartbeat (#896)

Teil von #894, baut auf #895 (`dirigent.py run`). Zwei Repos: agent-os-openspec (Befehlstext
`/dirigent`, Beschreibung) und henemm-infra (Takt-Skript, Cron, Heartbeat, Regeltext).

## Scope
- agent-os-openspec: `core/commands/dirigent.md` (Befehlstext), Test, CHANGELOG, Version.
- henemm-infra: `scripts/dirigent-takt.sh`, Cron-Eintrag auf dem Server, Heartbeat-Monitor, `claude-global/CLAUDE.md`.
- Nicht im Scope: Änderungen an `dirigent.plan()` oder `dirigent_dienst.py`.

## Test Plan
- Unit-/Shell-Test mit Attrappen (git, dirigent.py, curl) für Ping bei Erfolg, kein Ping bei Fehler, Sperre.
- Test auf den Befehlstext (keine Schleife, `auftrag add` genannt).
- Echtlauf auf dem Server mit Log und grünem Heartbeat.

## Definition of Done
- Alle Tests grün, beide PRs gemergt, Cron aktiv, Heartbeat grün, Regeltext verteilt, Sitzung #690 umgestellt und geschlossen, Issue mit Nachweis geschlossen.

## Acceptance Criteria
- **AC-1:** Given der Server-Cron / When alle 2 Minuten `henemm-infra/scripts/dirigent-takt.sh` läuft / Then aktualisiert es einen eigenen Checkout von agent-os-openspec auf `origin/main` und ruft daraus `dirigent.py run` genau einmal auf.
- **AC-2:** Given `dirigent.py run` endet mit Exit 0 / When das Skript fertig ist / Then pingt es den BetterStack-Heartbeat (Readiness: erst nach der Arbeit, nur bei Erfolg).
- **AC-3:** Given `dirigent.py run` endet mit Exit ungleich 0, der Checkout lässt sich nicht aktualisieren oder `herdr` fehlt / When das Skript endet / Then wird kein Heartbeat gesendet und die Ursache steht im Log.
- **AC-4:** Given ein Lauf dauert länger als 2 Minuten / When der nächste Cron-Start kommt / Then läuft kein zweiter Dirigent parallel (Sperre; der übersprungene Lauf pingt nicht und ist kein Fehler im Log).
- **AC-5:** Given `/dirigent <Repo> #<Epic>` in einer Sitzung / When der Befehl läuft / Then registriert er nur den Auftrag (`dirigent.py auftrag add`), zeigt den Stand (`auftrag list`, `dirigent.log`) und startet keine Schleife und keinen `warten`-Wecker.
- **AC-6:** Given die globale Regel in `henemm-infra/claude-global/CLAUDE.md` / When ein Epic gesteuert werden soll / Then verweist sie auf den Dienst (`/dirigent` registriert) statt auf die Schleife in der Sitzung.
- **AC-7:** Given das Ende des Auftrags / When die Dirigent-Sitzung `henemm-infra #690` noch läuft / Then ist ihr Auftrag im Dienst registriert und die Sitzung geschlossen; läuft keine solche Sitzung, ist das im Issue vermerkt.

## Was darf sich nicht ändern
- `dirigent.plan()` bleibt die einzige Entscheidungsstelle; `dirigent.py run` und seine Sperre bleiben unverändert.
- Gates, Hooks und Workflow-Phasen bleiben unverändert; `plan`, `ausfall` und `warten` bleiben als Befehle erhalten (Migrationspfad).
- Ausfallmeldungen weiter nur bei Rechner-Ausfall, entprellt.

## Manuelle Test-Schritte
1. Skript lokal mit Testordner und Attrappen für `git`, `dirigent.py` und `curl`: Erfolg pingt, Fehler pingt nicht, zweiter Lauf wird durch die Sperre abgewiesen.
2. Auf dem Server einen Lauf von Hand, Log und Heartbeat prüfen, dann Cron eintragen und nach 2 Läufen den Heartbeat in BetterStack grün sehen.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Skript pingt nur bei Exit 0 (agent-os-openspec: `tests/`, Attrappen)
- [ ] Test: Sperre verhindert Doppellauf
- [ ] Test: `core/commands/dirigent.md` enthält keine Schleife (`warten` nur als Altweg erwähnt)
