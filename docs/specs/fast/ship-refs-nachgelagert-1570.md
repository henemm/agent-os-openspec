# Mini-Spec: ship.py schließt kein Issue mit offenem nachgelagertem AC (Issue #1570)

`scripts/ship.py --merge` hängt immer `Closes #<N>` an den PR-Text. Hat die Spec ein Kriterium
`(nachgelagert)` ohne Beleg, schließt der Merge das Issue trotzdem, obwohl Phase 8 genau deswegen
noch gesperrt ist (`post_merge_problem`, #444). Erwartet: `Refs #<N>` statt `Closes #<N>`.

## Scope

- In: `scripts/ship.py` (offene nachgelagerte ACs erkennen, `Refs` statt `Closes`),
  `core/hooks/workflow.py` (`nachweis AC-<n>` sagt das Schließen an, wenn der letzte Beleg da ist),
  ein neuer Test, Notizdatei.
- Out: andere Auslieferungswege, Gate-Logik von `post_merge_problem`.

## Was ändert sich

- ship.py liest `spec_file` und `post_merge_evidence` des ausgelieferten Workflows. Fehlt zu mindestens
  einem `(nachgelagert)`-AC der Beleg, gilt das Issue als „nicht abgeschlossen“.
- In dem Fall steht im PR-Text `Refs #<N>` (angehängt, falls das Issue noch nicht erwähnt ist); ein
  vorhandener Schließ-Vermerk für dieses Issue wird zu `Refs` umgeschrieben. Der Merge läuft.
- Lässt sich die Spec nicht lesen, gilt das alte Verhalten (`Closes`).
- `workflow.py nachweis AC-<n> '<beleg>'`: ist danach kein nachgelagertes AC mehr offen und das
  Issue bekannt, wird `ISSUE_SCHLIESSEN=#<N>` mit Hinweis ausgegeben (das Issue ist noch offen und
  wird jetzt geschlossen, sobald Phase 8 erreicht ist).

## Acceptance Criteria

- **AC-1:** Offenes nachgelagertes AC ohne Beleg: der PR-Text bekommt `Refs #<N>`, kein `Closes`; `--merge` mergt.
- **AC-2:** Enthält der PR-Text bereits `Closes #<N>` und ein nachgelagertes AC ist offen, wird es zu `Refs #<N>`.
- **AC-3:** Ohne nachgelagertes AC oder mit Beleg für alle: Verhalten wie bisher (`Closes #<N>`).
- **AC-4:** `workflow.py nachweis` für das letzte offene AC gibt `ISSUE_SCHLIESSEN=#<N>` aus; solange eines offen ist, nicht.

## Test Plan

`tests/test_ship_refs_nachgelagert_1570.py`: `ship._gh` und `_shipping_workflow` ersetzt, Spec in
`tmp_path`. Test je AC; AC-4 über `workflow.cmd_nachweis` mit ersetzten `_read_active`/`_save_active`.
Zuerst rot, dann grün.

## Definition of Done

- Tests grün (`pytest -n 4`), RED belegt. Notizdatei `changes/1570-ship-refs-nachgelagert.md`.
- PR `Closes #1570`, ausgeliefert mit `scripts/ship.py --merge squash`.
