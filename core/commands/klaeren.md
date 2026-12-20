# Rolle Klären: Anforderung bis zur Freigabe

Hintergrund (Ablauf der Rollen, kurzer Weg, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf. Ergebnis dieser Rolle: eine freigegebene Anforderung.

## Einstieg (`/klaeren #42`, optional `/klaeren #42 Auftraggeber <Terminal>`)

Läuft schon ein Workflow: `python3 .claude/hooks/workflow.py resume <N>` (bei `/klaeren #42`: `workflow.py resume 42`), dann die Übergabe-Datei lesen. Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich beim Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet sie auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` ohne Freigabe-, Anhalte- oder Override-Wörter: Die Auftraggeberin liest sie als Nutzertext.
- `Auftraggeber dirigent`: kein `hc send`, kein `auto-approve`, nicht schließen, Zug beenden.

## Ablauf

1. Ohne Workflow: Einordnung nach den Regeln von `00-intake`. Kurzer Weg: Ergibt sie Direkt oder Fast Track, setze `ablauf` nicht und arbeite wie heute weiter, ohne Rollen.
2. Nur beim vollen Prozess: `python3 .claude/hooks/workflow.py start --type feature "<name>" --issue <N> --begruendung "<KRITERIUM>"`, dann `python3 .claude/hooks/workflow.py set-field ablauf rollen`. `workflow.py start` legt keinen Ticket-Zweig an: Steht die Sitzung auf `main`, `master`, dem Default-Branch oder detached `HEAD`, vor dem ersten Commit `git switch -c <workflow-name>` (wie `60-validate`), sonst sperrt der Commit von Bauen.
3. `10-context`, bei Bedarf `20-analyse`, dann `30-write-spec` samt PO-Briefing.
4. Testangaben und betroffene Dateien eintragen: `workflow.py set-field test_command "<Befehl>"`, `workflow.py set-field test_env "<Umgebung>"`, betroffene Dateien wie in `30-write-spec`.
5. Vor der Freigabe-Frage: Notizen setzen, Kontext, Spec und Briefing committen. Erst danach die Freigabe zeigen. Nur diese Sitzung nennt das Freigabe-Wort; die Autonomie-Einstellung gilt wie heute (`auto-approve`).
6. Nach der Freigabe: keine Tests, kein Code. Mit Auftraggeber melden und schließen, ohne Auftraggeber `/bauen #<N>` als nächsten Befehl nennen.
