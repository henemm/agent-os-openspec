# Mini-Spec: issue-1392-ship-repo

Issue #1392: `ship.py` legt aus einer Arbeitskopie keinen PR an bzw. findet ihn nicht;
`qa_gate.py --run` mit auf die Belegdatei umgeleiteter Ausgabe entwertet den eigenen Stempel.

Vermutete Ursache für Teil 1: `gh` wählt ein anderes Projekt als das Push-Ziel (z. B. bei
zusätzlichem Remote `upstream`). Am Meldeort nicht nachprüfbar.

Den im Ticket zusätzlich vorgeschlagenen Zweig (`--head <zweig>`) gibt `ship.py` beim Anlegen und
Suchen bereits heute mit; neu ist nur das ausdrücklich genannte Zielprojekt. `GH_REPO` wirkt wie das
vorgeschlagene `-R`, zusätzlich auch auf `gh api`.

## Acceptance Criteria

- **AC-1:** Given ein `origin` mit Push-Adresse auf github.com oder ssh.github.com (HTTPS-, SSH- oder scp-Schreibweise) / When `scripts/ship.py` gh aufruft / Then erhält jeder gh-Aufruf `GH_REPO=<owner>/<repo>` aus genau dieser Push-Adresse, auch wenn ein anderes Remote existiert; Anlegen und Suchen nennen weiterhin `--head <zweig>`.
- **AC-2:** Given ein `origin` auf einem anderen Host, ein lokaler Pfad oder kein `origin` / When `scripts/ship.py` gh aufruft / Then setzt ship.py kein eigenes `GH_REPO` und gh verhält sich wie bisher.
- **AC-3:** Given `gh pr create` scheitert und meldet zusätzlich `Warning: N uncommitted change(s)` / When ship.py den Fehler ausgibt / Then enthält die Meldung den eigentlichen Fehlertext, aber diese Warnzeile nicht.
- **AC-4:** Given stdout oder stderr von `qa_gate.py --run` zeigt auf die Belegdatei `test-run-output.txt` des Workflows / When das Gate startet / Then bricht es mit einem Hinweis ab, ohne den Testbefehl auszuführen oder einen Stempel zu schreiben.
- **AC-5:** Given die Anleitung zu `/50-implement`, Schritt 8d (Befehl und generierter Skill) / When man sie liest / Then steht dort, dass das Gate die Belegdatei selbst schreibt und die Ausgabe nie dorthin umgeleitet werden darf.

## Was darf sich nicht ändern

- `qa_gate.py --run` mit Ausgabe aufs Terminal, in eine Pipe oder eine andere Datei läuft wie bisher.
- Exit-Codes und Ausgabezeilen (`BRANCH=`, `PR=`, `CI=`, `MERGED=`) von ship.py bleiben.

## Manuelle Test-Schritte

1. Keine; alles über automatisierte Tests.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Tests unter `tests/` für AC-1 bis AC-4 (RED zuerst, Vorbild `tests/test_ship_closes_vermerk_906.py`)

## Scope

`scripts/ship.py`, `core/hooks/qa_gate.py`, `core/commands/50-implement.md` (samt generiertem Skill), Tests, Notizdatei `changes/1392-ship-gh-repo.md`. Nicht dabei: #1133.

## Test Plan

Automatisierte Tests zuerst rot: ship.py mit nachgebildetem `gh` und echten Wegwerf-Repos (AC-1 bis AC-3), qa_gate mit auf die Belegdatei umgeleiteter Ausgabe (AC-4); AC-5 per Textprüfung. Danach Gesamtlauf der Suite.

## Definition of Done

- AC-1 bis AC-5 durch Tests belegt, Suite grün.
- Veröffentlicht, Beleg als Kommentar in #1392.
