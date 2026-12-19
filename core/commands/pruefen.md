# Rolle Prüfen: unabhängiges Urteil mit Belegen

Hintergrund (Rollen, Rückweg): `docs/befehle/rollen.md` im Plugin-Ordner, nur bei Bedarf. Ergebnis dieser Rolle: ein unabhängiges Urteil mit Belegen.

## Einstieg (`/pruefen #42`, optional `/pruefen #42 Auftraggeber <Terminal>`)

`python3 .claude/hooks/workflow.py resume <N>` (bei `/pruefen #42`: `workflow.py resume 42`); die Übergabe-Datei nur zur Orientierung. Arbeitsordner ist der Worktree des Workflows.

## Regeln der Rolle (gehen den Schlusszeilen der aufgerufenen Befehle vor)

- Starte nie die nächste Sitzung selbst: kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle.
- Am Ende Notizen nachziehen (`workflow.py note`, `note --offen`, `note --datei`); die Übergabe-Datei schreibt sich beim Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`).
- Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet sie auf den PO, schließt sie sich nicht.
- Meldungen per `hc send` ohne Freigabe-, Anhalte- oder Override-Wörter: Die Auftraggeberin liest sie als Nutzertext.
- `Auftraggeber dirigent`: kein `hc send`, nicht schließen, nicht ausliefern; nach VERIFIED Hauptstand einholen, Version erhöhen (Repo-Regel), committen.

## Ablauf

1. Ändert keinen Code und keine Tests. Maßstab sind Spec, Issue und der Stand des Arbeitsordners gegen die Merge-Basis, auch nicht committete und neue Dateien.
2. `50-implement` ab Step 7; sie prüft selbst nach der Anleitung des Agenten `implementation-validator`. Verlangt eine Sperre den Teilagenten, wird er gestartet.
3. VERIFIED: `60-validate` Step 1 bis 4 bis `phase8_complete` (Step 1 holt bei `qa_gate.require_run` den Lauf `qa_gate.py --run` nach), danach committen, auch von Bauen uncommittet gelassene Änderungen.
4. Nicht bestanden: zuerst `python3 .claude/hooks/workflow.py set-verdict BROKEN:<Grund> --source adversary` (auch vor `qa_gate.py`, damit der Zähler stimmt), Befunde per `workflow.py note --offen` und in einer Datei per `note --datei`, dann `workflow.py phase phase6_implement`. Nächster Befehl: `/bauen #<N>`. Beim zweiten BROKEN entscheidet der PO wie heute, sie bleibt offen.
5. Hauptstand einholen und Versionsnummer gehören zum Ausliefern. Mit Auftraggeber liefert sie nicht selbst aus, sondern meldet „bereit zum Ausliefern“. Ohne Auftraggeber liefert sie nach den bestehenden Regeln von `60-validate` aus, startet aber nie `70-deploy`, `handoff` oder eine Folgesitzung.
