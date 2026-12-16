# Context: fix-1006-nachpruefung-neuer-hauptstand (#1006, Epic #431)

## Request Summary
Nach VERIFIED aufgesetzt auf neuen Hauptstand mit Konflikt in einer geprüften Datei: Der Nachweis ist
ungültig (#289), ein neuer Prüferstart ist gesperrt (#578). Ziel: eng begrenzte Nachprüfung ohne
Override. `endstate` soll die Nachprüfung als nächsten Schritt nennen, nicht die Umsetzung.

## Related Files
| File | Relevance |
|------|-----------|
| core/hooks/agent_spawn_gate.py | `limit_reached()` sperrt, sobald das letzte Ergebnis VERIFIED ist; `decide()` kennt nur den Override als Ausnahme |
| core/hooks/adversary_dialog.py | `_verify_examined_file_hashes`, `_own_change_survived_rebase`, `_parse_review_base_section` (Prüfbasis), `_review_base`, `check_dialog_evidence` |
| core/hooks/workflow.py | `next_step`, `reconcile_result`, `cmd_endstate`, `record_verdict` |
| core/commands/50-implement.md | beschreibt das Limit; bei Änderung `scripts/sync_skills.py` |
| tests/test_agent_spawn_gate_578.py, tests/test_adversary_rebase_289.py, tests/test_adversary_eskalation_794.py | bestehende Verträge |

## Existing Patterns
- Prüfbasis im Dialog-Artefakt (base-SHA, Blobs) belegt, ob die Basis vorgerückt ist und ob main eine geprüfte Datei angefasst hat.
- `agent_spawn_gate` ist fail-open Kostenbremse, keine Sicherheitsgrenze (Leitlinie #734).

## Dependencies
- Upstream: `adversary_dialog` (Artefakt, Git), `override_token`.
- Downstream: Commit-Gate und Phase-8-Gate nutzen `check_dialog_evidence`.

## Existing Specs
- docs/specs/**: feat-578-adversary-limit, fix-131, fix-253, fix-259, fix-794

## Analyse-Ansatz (Vorschlag, noch zu prüfen)
Ausnahme im Spawn-Gate nur, wenn: letztes Ergebnis VERIFIED, Nachweis wegen Hash-Abweichung ungültig,
Basis seit dem Stempel vorwärts gerückt und main hat eine geprüfte Datei geändert. Nach der
Nachprüfung stempelt der neue Dialog die neue Basis, die Sperre greift wieder von selbst.

## Risks & Considerations
- Eigene Nacharbeit nach VERIFIED darf keine neue Runde öffnen, auch nicht gemischt mit einem Basiswechsel.
- BROKEN in der Nachprüfung: Zählung mit früherem BROKEN (Eskalation bei 2) klären.
- Phase des Falls #979 beim `endstate`-Aufruf klären (woher `/50-implement`).
- Offene PRs: keine.

## Analysis

**Typ:** Bug. **Ursache:** `agent_spawn_gate.limit_reached()` sperrt allein am letzten Ergebnis VERIFIED und
kennt nicht, dass `adversary_dialog._verify_examined_file_hashes()` denselben Nachweis inzwischen verwirft (#289).
`workflow.next_step()` kennt den Zustand ebenfalls nicht.

**Ansatz (Entwurf):**
1. `adversary_dialog.py`: `recheck_due(wf)` — geprüfte Datei weicht ab, Basis seit dem Stempel vorwärts gerückt,
   main hat die Datei geändert und der 3-Wege-Merge ist nicht konfliktfrei. Konfliktfreier Merge mit abweichendem
   Inhalt = eigene Nacharbeit, keine Nachprüfung. Liegt mindestens ein echter Konflikt vor, darf Weiteres mit
   abweichen (wird ohnehin neu geprüft).
2. `agent_spawn_gate.py`: VERIFIED-Sperre entfällt, wenn `recheck_due`; Fehler dabei = Sperre bleibt.
   Der neue Stempel setzt die neue Basis, damit sperrt das Gate von selbst wieder.
3. `workflow.py`: `next_step` nennt in phase6/6b/7 die Nachprüfung; `_end_state_open` zeigt ⏳ (Claude führt sie
   aus), nicht ❗.
4. `core/commands/50-implement.md` (+ `sync_skills.py`), CHANGELOG, Version.

**BROKEN-Zählung:** unverändert (gleiches Kontingent, #259/#794).

**Offen für die Spec:** `recheck_due` löst Pfade gegen das aktuelle Projekt auf; `endstate <fremder Workflow>` aus
anderem Worktree darf keine Nachprüfung erfinden. Phase des Falls #979 nicht belegt (Regel gilt für 6/6b/7).

### Ergebnis der strategischen Bewertung (gilt vor dem Entwurf oben)

**Gewählt: Variante B.** Fällig, wenn main eine geprüfte Datei seit dem Stempel geändert hat und ihr Nachweis
#289 nicht überlebt. Verworfen: A (nur bei echtem Merge-Konflikt) — sperrt nötiges Umnummerieren/Anpassen weiter.
Reine Nacharbeit an Dateien, die main nicht angefasst hat, bleibt gesperrt.

Für die Spec (Befunde aus Code-Lektüre, per RED-Test zu belegen):
1. Schritt 8a (`scaffold >`) überschreibt den alten Dialog vor dem Prüferstart und hebt die Ausnahme auf →
   Nachprüfung schreibt in neue Datei, Registrierung erst in 8c.
2. Offener Merge: `_review_base` liefert die alte Basis → `MERGE_HEAD` berücksichtigen (Regel wie `bash_gate`).
3. Gelöschte/umbenannte Datei zählt, wenn main sie geändert hat; alle Einträge prüfen.
4. Ungelöster Konflikt (`git ls-files -u`, laufender Rebase): noch nicht fällig.
5. Nur der VERIFIED-Sperrgrund entfällt, `broken >= 2` wird weiter geprüft; `_second_broken` auch in phase7.
6. `recheck_due` nur für den eigenen aktiven Workflow (fremde Worktrees).
7. Schritt-Text beginnt mit „Auto-Nachprüfung“ (sonst zeigt `herdr_bridge` eine PO-Freigabe); ⏳-Zweig in
   `_end_state_open` und `_status_note_base`; in `next_step` vor `step_override`.
8. Kosten: erst State prüfen, dann hashen, Git nur bei Abweichung.
9. Gate-Ausnahme phasenunabhängig (auch phase8, Commit folgt dort); Anzeige in phase8 entscheidet die Spec.

**Scope:** `adversary_dialog.py`, `agent_spawn_gate.py`, `workflow.py`, `50-implement.md` (+ Sync), ggf.
`herdr_bridge` unberührt; Tests, CHANGELOG, Version.
