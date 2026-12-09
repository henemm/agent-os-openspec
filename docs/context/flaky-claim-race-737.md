# Context: flaky-claim-race-737 (#737)

## Problem
`tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt`
scheiterte einmal in CI (Lauf 47556502708, 2026-12-05): `phase phase8_complete` lieferte
Exit 0, der State zeigte danach trotzdem `phase7_validate`. Seither in ~130 CI-Läufen nicht
wieder aufgetreten (alle anderen Rotläufe seit 05.12. haben andere Ursachen).

## Ursache (belegt)
- `cmd_phase` (`core/hooks/workflow.py:4432`) ruft nach jedem Phasenwechsel `_spawn_claim_sync`
  (`:3802`): ein abgekoppelter Prozess `workflow.py claim nachholen <name> --still`.
- Im Test heißt der Workflow `wf-439` → `workflow_issue_number` = 439, Registrierung ist
  standardmäßig an, `issue_claim.status` fehlt (gehört zu `CLAIM_CATCH_UP`) → jeder
  Phasenwechsel im Test startet diesen Hintergrundprozess (nachgewiesen: nach dem Testlauf
  trägt der State `issue_claim.status = pending`).
- Der Prozess schreibt über `_claim_store` (`:3741`): frisch lesen → `issue_claim` ersetzen →
  atomar schreiben, **ohne Sperre**. Schreibt ein paralleler Phasenwechsel zwischen Lesen und
  Schreiben, überschreibt `_claim_store` ihn mit dem alten Stand (Lost Update).
- Nachgestellt deterministisch (Scratch `race_demo.py`: Verzögerung zwischen Lesen und
  Schreiben in `_claim_store`, dazwischen phase8 schreiben) → Ergebnis `phase7_validate`,
  genau das CI-Fehlerbild. In CI genügt eine Verdrängung des Prozesses im Lese-Schreib-Fenster
  auf einem ausgelasteten Runner (`-n 4`).
- Kein reines Testproblem: in echten Sitzungen kann derselbe Hintergrundprozess einen
  Phasenwechsel oder ein anderes Feld verlieren lassen.

## Vorhandenes Muster
- `herdr_bridge._pp_flock(path)` (`core/hooks/herdr_bridge.py:569`): exklusive Sperre
  `<path>.lock` per `fcntl.flock`, max. ~2 s, fail-open (None → ohne Sperre weiter).
  Schon genutzt in `_store_issue_brief` (`workflow.py:1940`).
- Verzeichnis-Listings der Workflows nutzen `*.json`; eine Sidecar-Datei `<name>.json.lock`
  stört nicht.

## Betroffene Dateien
- `core/hooks/workflow.py`: `_save_active`, `_claim_store`.
- Neuer Test `tests/test_state_write_lock_737.py`.
- CHANGELOG, Version.

## Risiken
- Sperre darf nie hängen: Zeitgrenze 2 s, fail-open.
- `_save_active` schreibt weiter seinen (ggf. älteren) `issue_claim`; ein verlorener
  Registrierungs-Eintrag wird beim nächsten Phasenwechsel nachgeholt (Status None/pending).

## Analysis

### Typ
Bugfix (Nebenläufigkeit beim Schreiben des Workflow-States). Ursache nachgestellt, siehe oben.

### Bewertung (Plan-Agent, unabhängig)
| Variante | App-Zeilen | Risiko | Nutzen |
|---|---|---|---|
| A Sperre um `_claim_store` (Lesen+Schreiben) und Schreibstelle `_save_active` | ~20 | gering, fail-open | Ursache behoben, auch in echten Sitzungen |
| **A+** wie A, `_save_active` übernimmt unter der Sperre `issue_claim` frisch von der Platte | ~25 | gering | zusätzlich kein Verlust des Claims (umgekehrtes Lost Update → sonst ggf. zweiter Issue-Kommentar) |
| B nur Test: Registrierung im Test abschalten | 0 (+3 Test) | keins | verdeckt den echten Fehler |
| C `issue_claim` als Sidecar-Datei | ~80–120 + Migration | mittel | sauberste Trennung, großer Umbau |
| D Compare-and-Swap auf `last_updated` | ~15 | mittel | Fenster nur kleiner, nicht zu |

### Entscheidung
**A+**, zusätzlich `post_bash._record_test_run` (eigenes Lesen-Ändern-Schreiben, läuft als Hook parallel) unter dieselbe Sperre (~8 Zeilen).
Alternative, die kippen würde: C, falls `issue_claim` künftig häufiger aus Hintergrundprozessen geschrieben wird.

### Grenzen der Sperre
- Sperre umfasst nur Lesen+Schreiben der State-Datei, nie `_herdr`, `_write_handoff_file` oder Netzaufrufe (`mod.register`).
- Keine Reentranz: kein Aufrufer hält schon eine Sperre auf die State-Datei (geprüft). Neue Stellen dürfen `_save_active` nicht zusätzlich umschließen (Selbstblockade 2 s).
- Zeitgrenze ~2 s, danach ohne Sperre weiter (bewusst, fail-open).
- `issue_claim` setzen nur `start` (:3732), `_claim_store` (:3747), `release` (:3832); `_save_active`-Aufrufer setzen ihn nicht → Übernahme von der Platte ist sicher. Ausnahme prüfen: `start`/`release` schreiben `issue_claim` bewusst über `_save_active`? → in Spec klären (nur übernehmen, wenn im Speicher unverändert gegenüber dem Lesezeitpunkt bzw. wenn Platte neuer).

### Außerhalb des Scopes (Folge-Issue)
Weitere Schreiber ohne Sperre: `reset_status_note_marker` (:1613), `handoff_same` (:7463), `cmd_ship_status` (:5648), `cmd_deploy_status` (:5768), `cmd_waiting` (:5866).

### Testplan (deterministisch, `tests/test_state_write_lock_737.py`)
1. Rennen wie `race_demo.py`: `_claim_store` nach dem Lesen per Event anhalten, parallel `_save_active(phase8)` im Thread → Thread wartet; nach Freigabe bleibt `phase8_complete`. Ohne Fix: `phase7_validate` (RED).
2. Sperre im Test halten → `_claim_store` schreibt nicht, bis freigegeben.
3. Zeitgrenze: gehaltene Sperre → `_save_active` schreibt nach ≤ ~2,5 s trotzdem.
4. A+: Platte hat aktiven `issue_claim`, Speicher keinen → nach `_save_active` bleibt der aktive Claim.
5. `_record_test_run` unter Sperre (analog 1).

### Betroffene Dateien
`core/hooks/workflow.py`, `core/hooks/post_bash.py`, neuer Test, CHANGELOG, `.claude-plugin/plugin.json`. Geschätzt ~35 App-Zeilen.

### Risiko
Niedrig: fail-open, Zeitgrenze, keine neue Abhängigkeit.
