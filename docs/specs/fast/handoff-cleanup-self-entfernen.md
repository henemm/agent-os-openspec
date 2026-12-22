# Mini-Spec: handoff-cleanup-self-entfernen (Issue #1384)

Das alte Selbst-Schließen der Vorgängerin nach einem Fernstart (`handoff-cleanup-self`, #766) bedient
nur das abgeschaltete alte herdr. Die neue Herdr-App schließt über `herdr-app do space.close`.
Teil von Epic #1217 (Abbau der Reste des alten herdr).

## Scope

- In: `core/hooks/herdr_bridge.py` (`start_self_cleanup`, `HCS`, `HCS_PANE_RE`, `_hcs_*`,
  `run_handoff_self_cleanup`, Dispatch im `__main__`), `core/hooks/workflow.py`
  (`_handoff_self_cleanup`, Aufruf samt `CLEANUP=`-Ausgabe, Nicht-MacBook-Zweig von
  `_handoff_try_remote`), Tests, Doku, Notizdatei.
- Out: `start_session_remote` (bleibt bis #1155), `handoff-cleanup` (#694) und dessen Helfer
  (`_hc_*`), der MacBook-Zweig (`_handoff_start_mac`).

## Acceptance Criteria

- **AC-1:** `herdr_bridge.py` enthält weder `handoff-cleanup-self`, `start_self_cleanup` noch
  `run_handoff_self_cleanup`; der Aufruf `herdr_bridge.py handoff-cleanup-self …` endet still mit Exit 0, ohne etwas zu tun.
- **AC-2:** `workflow.py` enthält `_handoff_self_cleanup` nicht mehr und gibt in `handoff --start` keine Zeile `CLEANUP=` aus.
- **AC-3:** `_handoff_try_remote` startet nur noch über den MacBook-Zweig; für jeden anderen Ort liefert sie `(False, "")` (lokaler Start), ohne `start_session_remote` aufzurufen.
- **AC-4:** `tests/test_handoff_self_766.py` entfällt, der `-self`-Fall in `tests/test_fix_706_vorgaengerin.py` ist entfernt; die betroffenen Tests und `handoff-cleanup` (#694) laufen unverändert grün.
- **AC-5:** Nach einem Lauf der betroffenen Tests bleiben keine losgelösten `herdr_bridge.py`-Prozesse zurück.

## Was darf sich nicht ändern

- `handoff-cleanup` (#694), `--close-prev`, MacBook-Start, `STARTED=`-Ausgabe.

## Test Plan

- RED: neuer Test `tests/test_issue_1384_cleanup_self_weg.py` prüft AC-1 bis AC-3 (Symbole fehlen, Aufruf endet still, `_handoff_try_remote` ruft `start_session_remote` nicht auf).
- GREEN: betroffene Tests (`test_fix_706_vorgaengerin`, `test_handoff_ort_770`, `test_issue_1382_schliessen_ssh`, `test_main_folder_owner_1031`, herdr_bridge-Tests) laufen grün; danach `ps` auf Rest-Prozesse.

## Definition of Done

- Alle ACs erfüllt, betroffene Tests grün, Doku-Verweise auf `handoff-cleanup-self` bereinigt, Notizdatei `changes/1384-cleanup-self-weg.md`, ausgeliefert und Release veröffentlicht.
