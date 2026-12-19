# Rolle Bauen: rote Tests, dann grüne Lösung

Hintergrund (Ablauf der Rollen, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf. Ergebnis dieser Rolle: rote Tests, dann eine grüne Lösung.

## Einstieg (`/bauen #42`, optional `/bauen #42 Auftraggeber <Terminal>`)

`python3 .claude/hooks/workflow.py resume <N>` (bei `/bauen #42`: `workflow.py resume 42`), dann die Übergabe-Datei lesen (Spec, Dateien, Testen, offene Punkte). Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich beim Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet sie auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` ohne Freigabe-, Anhalte- oder Override-Wörter: Die Auftraggeberin liest sie als Nutzertext.
- `Auftraggeber dirigent`: kein `hc send`, nicht schließen, Zug beenden.

## Ablauf

1. `40-tdd-red`, dann `50-implement` bis einschließlich Step 6.
2. Die GREEN-Freigabe mit `go` wird im Rollenablauf nicht erfragt (PO, 17.12.2026); `auto-green` darf wie heute greifen. Die unabhängige Prüfung folgt in eigener Sitzung.
3. Keine Versions-Erhöhung. CHANGELOG-Eintrag unter `[Unreleased]`.
4. Committen (`git commit` ohne vorangestelltes `cd`), dann `python3 .claude/hooks/workflow.py phase phase6b_adversary`. Sperrt eine Sperre den Commit (etwa fehlender Lauf-Stempel bei `qa_gate.require_run`, kein Ticket-Zweig), nie umgehen: Änderungen uncommittet lassen, per `workflow.py note` festhalten, weiter mit `phase phase6b_adversary`; Prüfen committet nach VERIFIED.
5. Nach einem BROKEN der Prüfung: genau die Befunde aus der Übergabe beheben, nicht committen (die Sperre erlaubt es nicht, sie wird nicht umgangen), dann `workflow.py phase phase6b_adversary`.
6. Nächster Befehl: `/pruefen #<N>`. Mit Auftraggeber melden und schließen, ohne Auftraggeber ihn in der Schlusszeile nennen.
