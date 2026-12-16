# Mini-Spec: fix-988-dirigent-fehlstart-reste (Issue #988)

Drei Reste aus der Gegenprüfung zu #981 (Teil von #894). Voraussetzung: #981 ist in
`origin/main`; RED und Umsetzung erst danach (vorher Rebase).

## Scope

- F007: `core/hooks/dirigent_po.py` (`_steht`): kein Stillstand, solange `ist["besetzt"]` einen
  Eintrag mit `fehlstart` enthält (von `dirigent_fehlstart.pruefen`).
- F008: `core/hooks/dirigent_dienst.py` (`_stand_eintrag`): gesperrte Issues
  (`dirigent_fehlstart.gesperrt(repo, n)`) aus `als_naechstes` herausfiltern.
- F006: Doku in `core/commands/dirigent.md` (Skill neu erzeugen) und im Docstring des
  Startbefehls in `core/hooks/herdr_bridge.py`; kein Verhalten ändert sich.
- Dazu CHANGELOG und Patch-Version.

## Entscheidungen

- Die 15-Minuten-Uhr für `stillstand` beginnt nach Aufheben der Sperre neu.
- Die Unterdrückung gilt für den ganzen Auftrag, auch wenn weitere Issues offen sind: der PO
  hat für diesen Auftrag bereits eine offene Störung; ein anderer Stillstand wird nach
  Aufheben der Sperre gemeldet. Verworfen: je Issue prüfen, warum es steht.

## Acceptance Criteria

- **AC-1:** Given das einzige offene Issue eines Auftrags ist nach zweitem Fehlstart gesperrt / When der Dienst länger als 15 Minuten läuft / Then entsteht nur `start_gescheitert`, keine Störung `stillstand` und keine zweite Fragesitzung.
- **AC-2:** Given die Sperre wurde mit `dirigent.py fehlstart frei` aufgehoben und der Auftrag steht weiter / When der Dienst läuft / Then meldet er `stillstand` frühestens 15 Minuten nach dem ersten Lauf ohne Sperre.
- **AC-3:** Given ein gesperrtes Issue und ein bereites nicht gesperrtes Issue / When `stand.json` geschrieben wird / Then fehlt das gesperrte in `als_naechstes`, das andere bleibt enthalten.
- **AC-4:** Given zwei Repos mit gleicher Issue-Nummer, gesperrt nur in einem / When `stand.json` geschrieben wird / Then bleibt das Issue des anderen Repos in `als_naechstes` stehen.
- **AC-5:** Given die Dirigent-Befehlsbeschreibung / When man den Abschnitt zum Fehlstart liest / Then steht dort, dass der Start das Plugin auch gegen `enabledPlugins: false` im Zielrepo einschaltet.

## Was darf sich nicht ändern

- `stillstand` ohne gesperrtes Issue verhält sich wie bisher (`tests/test_dirigent_po_943.py`).
- Meldung `start_gescheitert`, Sperre und Startbefehl bleiben unverändert.

## Manuelle Test-Schritte

Keine; alles automatisiert.

## Test Plan

- [ ] AC-1 und AC-2 über den ganzen Lauf, AC-3 und AC-4 über den `stand.json`-Eintrag.
- [ ] AC-5: Test, dass `core/commands/dirigent.md` den Schalter `enabledPlugins: false` nennt und der
  erzeugte Skill dazu passt (`scripts/sync_skills.py`).

## Definition of Done

- AC-1 bis AC-5 erfüllt, volle Suite grün, CHANGELOG-Eintrag und Patch-Version, Version
  veröffentlicht, Issue #988 geschlossen.
