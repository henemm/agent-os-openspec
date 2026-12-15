# Mini-Spec: Dirigent-Stand: wartende Teil-Issues eines Epics beim Vorhaben (#958)

Epic #894, Nacharbeit zu #936. Befund: Wartet ein Teil eines Epics auf den PO, zeigt die
"Lage" das Ausrufezeichen nicht beim Epic, sondern in der Zeile "ohne Vorhaben".
Ursache: `_stand_eintrag` (`core/hooks/dirigent_dienst.py`) fuellt `wartet_auf_po` nur aus
`melden_wartet`-Aktionen; PO-Faelle und wartende Abnahme-/Epic-/Abschluss-Sitzungen entstehen
erst in `_abnahme_lauf`, `_epic_lauf`, `_abschluss_lauf`, also nach dem Schreiben von
`stand.json`. `wartet.json` wird je Lauf mehrfach geschrieben, zuerst ohne diese Faelle, und ist
so zeitweise leer. `lage.py` (henemm-infra) bleibt unveraendert.

## Acceptance Criteria
- **AC-1:** Given ein Teil eines Auftrags (Epic oder Kette) wartet auf den PO, als Sitzung
  (`melden_wartet`), als `abnahme_po` oder als wartende Abnahmesitzung / When der Lauf endet /
  Then steht sein `repo#N` genau einmal in `wartet_auf_po` jedes Auftrags in `stand.json`, zu dem
  es gehoert.
- **AC-2:** Given das Epic selbst wartet (`epic_po`, wartende Epic-Abnahme- oder
  Abschluss-Sitzung) / When der Lauf endet / Then steht `repo#Epic` in `wartet_auf_po` seines
  Epic-Auftrags.
- **AC-3:** Given ein wartendes Issue, das zu keinem Auftrag gehoert / When der Lauf endet /
  Then steht es in keinem `wartet_auf_po`.
- **AC-4:** Given ein Lauf / When er endet / Then wird `wartet.json` genau einmal geschrieben,
  mit der vollstaendigen Liste, und ein durchgehend wartendes Issue fehlt zu keinem Zeitpunkt
  des Laufs; nach einem Soll/Ist-Ausfall bleibt der letzte Stand von `wartet.json` stehen.
- **AC-5:** Given Abnahme-, Epic- oder Abschluss-Schritt scheitert / When der Lauf endet /
  Then wird `stand.json` trotzdem geschrieben, und ein erledigter Auftrag bleibt abgemeldet.

## Was darf sich nicht aendern
- Die Felder von `stand.json` ausser dem Inhalt von `wartet_auf_po`; `lage.py` unveraendert.
- Der Inhalt von `wartet.json` (gleiche Eintraege wie bisher, nur einmal geschrieben).
- Ein Auftrag, dessen Soll/Ist-Abfrage ausfiel, behaelt seinen alten Stand.

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_dirigent_stand_wartet_958.py`.
2. Lauf mit Epic, dessen letztes Teil `abnahme_po` meldet: `stand.json` nennt es beim Epic.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] Teil-Issue mit `abnahme_po` steht in `wartet_auf_po` des Epics, einmal
- [ ] Epic mit `epic_po` steht in `wartet_auf_po` des eigenen Epic-Auftrags
- [ ] Fremdes wartendes Issue steht in keinem Auftrag
- [ ] `wartet.json` wird je Lauf einmal geschrieben; bei Ausfall bleibt der alte Stand
- [ ] Abnahme-Schritt wirft: `stand.json` wird geschrieben, erledigter Auftrag bleibt abgemeldet

## Scope
- `core/hooks/dirigent_dienst.py`: Teile je Auftrag sammeln, `stand.json` nach den Abnahme-,
  Epic- und Abschluss-Schritten mit der vollstaendigen Warteliste fuellen, `wartet.json` nur
  einmal am Laufende schreiben.
- `core/hooks/dirigent_stoerung.py` und `dirigent_abnahme.py` bleiben unveraendert, der
  Schreibaufruf in `_abnahme_lauf` und `_auftrag_lauf` entfaellt.
- Neuer Test `tests/test_dirigent_stand_wartet_958.py`.

## Test Plan
- Laeufe ueber `dirigent_dienst.run` mit den Hilfen aus den #895/#936/#943-Tests.
- Faelle: `abnahme_po` eines Teil-Issues, `epic_po`, fremdes Issue, Zahl der Schreibvorgaenge
  von `wartet.json`, Ausfall der Soll/Ist-Abfrage, werfender Abnahme-Schritt.

## Definition of Done
- [ ] Tests rot, dann gruen; bestehende Dirigent-Tests gruen
- [ ] Version erhoeht, CHANGELOG ergaenzt
