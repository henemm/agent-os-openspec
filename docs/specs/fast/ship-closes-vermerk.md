# Mini-Spec: ship-closes-vermerk (Issue #906)

Nach der Auslieferung von #895 und #900 blieben beide Issues offen, weil der Pull-Request keinen
Schließ-Vermerk (`Closes #N`) trug. Kette und Statusleiste hielten Fertiges für offen. `scripts/ship.py`
soll den Vermerk selbst sicherstellen und vor dem Merge prüfen.

## Scope

- In: `scripts/ship.py` (Vermerk beim Anlegen und vor dem Merge sicherstellen), ein neuer Test,
  CHANGELOG, Patch-Version.
- Out: Hook-Logik, `workflow.py`, andere Auslieferungswege.

## Was ändert sich

- Die Issue-Nummer kommt aus dem zum Branch passenden Workflow (`_shipping_workflow`).
- Beim Anlegen eines neuen PR wird der Vermerk an den Text angehängt, falls er fehlt.
- Vor dem Merge (`--merge`) liest ship.py den PR-Text. Fehlt `Closes|Fixes|Resolves #<N>`, hängt es
  ihn per `gh pr edit` an und prüft erneut. Gelingt das nicht, oder ist keine Issue-Nummer
  bekannt, wird nicht gemergt (`MERGED=no`, Exit 1, Hinweis).
- Kein Ausweg per Flag: Das Ticket verlangt Abbruch, wenn die Nummer fehlt.

## Acceptance Criteria

- **AC-1:** Trägt der PR-Text den Vermerk `Closes #<N>` des Workflows, mergt `--merge` wie bisher.
- **AC-2:** Fehlt der Vermerk im PR-Text, ergänzt ship.py ihn per `gh pr edit` vor dem Merge und mergt danach.
- **AC-3:** Ist keine Issue-Nummer des Workflows bekannt, mergt ship.py nicht und meldet `MERGED=no` mit Hinweis.
- **AC-4:** Ohne `--merge` (nur PR anlegen) wird weder geprüft noch abgebrochen; der Vermerk wird trotzdem ergänzt, wenn eine Nummer bekannt ist.
- **AC-5:** Beim Anlegen eines neuen PR enthält der Text den Vermerk `Closes #<N>`, auch wenn `--title` ohne Text oder `--body-file` ohne Vermerk übergeben wurde.

## Test Plan

Neue Datei `tests/test_ship_closes_vermerk_906.py`: `ship._gh` und `_shipping_workflow` sind ersetzt,
kein Netz. Je ein Test pro AC (Merge mit Vermerk, Vermerk wird ergänzt, Abbruch ohne Issue,
kein Merge-Zwang ohne `--merge`, Vermerk beim Anlegen). Zuerst rot, dann grün.

## Definition of Done

- Build/Tests grün (`pytest -n 4`), Test-Datei zuerst rot belegt.
- CHANGELOG und Patch-Version aktualisiert.
- PR trägt `Closes #906`, ausgeliefert mit `scripts/ship.py --merge squash`.
