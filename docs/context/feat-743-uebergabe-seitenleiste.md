# Context + Analyse: feat-743-uebergabe-seitenleiste (Issue #743)

## Request Summary

Vorgabe Henning (2026-12-05): Die frische Sitzung für das **nächste Issue eines Auftrags**
(`workflow.py handoff --start`) soll als **eigener Eintrag in der herdr-Seitenleiste**
(eigener Arbeitsbereich) starten, nicht als Tab im Arbeitsbereich der Vorgängerin.
`handoff --same` (gleiche Aufgabe, Phasengrenze) bleibt im selben Arbeitsbereich.
Teil von Epic #734.

## Related Files

| Datei | Rolle |
|-------|-------|
| `core/hooks/herdr_bridge.py` | `start_session` (Z. 855), `_ss_tab`, `_ss_split`, `_ss_done`; Aufräumen `start_predecessor_cleanup`, `_hc_close` (Z. 1176), `run_handoff_cleanup` |
| `core/hooks/workflow.py` | `cmd_handoff` (Z. 6722, ruft `start_session(prompt, root, label)`), `_handoff_same_start` (Z. 6655), `_handoff_label` |
| `core/hooks/hook_utils.py` | `auftrag_owner_key` (Z. 3000: `herdr-<HERDR_WORKSPACE_ID>`), `auftrag_path(root, owner)` |
| `core/commands/60-validate.md` Z. 285, `core/commands/80-workflow.md` Z. 82 | Text „neuer Tab“ (Quelle für `skills/*/SKILL.md`, `sync_skills.py`) |
| `docs/befehle/80-workflow.md`, `docs/architektur.md` | Doku der Übergabe |
| `tests/test_handoff_tab_694.py` | Fake-herdr-Muster (`FAKE_HERDR`, `_calls`, `_of`), Vorbild für neue Tests |

## Existing Patterns

- `start_session`: erst `tab create --workspace <eigener>` (`_ss_tab`), Rückfall `pane split`
  (`_ss_split`), danach `pane run <neu> "exec claude <prompt>"`; scheitert `pane run` im neuen
  Tab, wird er geschlossen. Alles fail-open, Log über `_pp_log` (`.claude/herdr_plan_pane.log`).
- Env `OPENSPEC_HANDOFF_PREV_PANE=<Pane der Vorgängerin>` an der neuen Sitzung; deren
  SessionStart startet `handoff-cleanup <prev>`: wartet auf idle/done, liest die letzte
  Endmarke (nur ⏳ = übergeben), schließt dann Tab bzw. Panes der Vorgängerin.
- `_hc_close` listet die Panes nur im **eigenen** Arbeitsbereich (`HERDR_WORKSPACE_ID`):
  liegt die Vorgängerin in einem anderen, endet es heute mit „nicht im Workspace“.
- Plan-Fenster: `open_plan_pane` splittet das eigene Pane der Sitzung → entsteht automatisch im
  neuen Arbeitsbereich; Plan-Panes der Vorgängerin tragen Token `owner=<prev>`.
- Auftrag je Sitzung: `.claude/auftrag/herdr-<workspace>.json`. Der Startauftrag der
  Nachfolgerin legt den Auftrag per `queue add` neu an → im neuen Arbeitsbereich entsteht ihre
  eigene Datei; sie erkennt ihn damit als ihren (kein Zusatzmechanismus nötig).

## herdr-CLI (0.9.5, live geprüft 2026-12-05)

- `herdr workspace create --cwd <P> --label <T> --env K=V --no-focus` → JSON
  `result.workspace.workspace_id`, `result.root_pane.pane_id`, `result.tab.tab_id`.
- `herdr workspace close <workspace_id>` → `{"result":{"type":"ok"}}`.
- `pane list --workspace <W>` liefert je Pane `workspace_id`, `tab_id`, `pane_id`;
  `pane get <pane>` liefert `workspace_id` der Vorgängerin.

## Analyse / Ansatz

1. `start_session(prompt, cwd, label=None, workspace=False)`: mit `workspace=True` zuerst
   `_ss_workspace` (`workspace create …`), Rückfall Tab, dann Split, je mit Log-Zeile.
   Scheitert `pane run` im neuen Arbeitsbereich: `workspace close <neu>`, Abbruch (wie Tab).
   Nie das eigene Pane, nie der eigene Arbeitsbereich als Ziel.
2. `cmd_handoff --start` ruft mit `workspace=True`; `_handoff_same_start` unverändert (Tab im
   selben Arbeitsbereich, Aufräumen schließt den alten Tab → Nachfolgerin übernimmt den Platz).
3. `_hc_close`: Arbeitsbereich der Vorgängerin per `pane get <prev>` ermitteln (Rückfall: eigener).
   Ist es ein **anderer** als der eigene und enthält er nur die Vorgängerin und ihre Plan-Panes:
   `workspace close`. Läuft dort noch anderes (z. B. orchestrierende Sitzung, fremde Panes):
   nur Vorgängerin + ihre Plan-Panes schließen. Gleicher Arbeitsbereich: Verhalten wie bisher.
   Nach `workspace close` die Auftragsdatei `herdr-<alter Arbeitsbereich>.json` entfernen, wenn sie
   einen Übergabe-Vermerk trägt (der Arbeitsbereich existiert nicht mehr, die Datei wäre tot).
4. Texte „neuer Tab“ → „eigener Eintrag in der Seitenleiste (Arbeitsbereich); Rückfall Tab, dann Split“.

## Dependencies / Dependents

- Aufrufer von `start_session`: nur `workflow.py` (2 Stellen). Neuer Parameter mit Default
  `False` → kein Breaking Change; ohne herdr (`_pane() is None`) und in der Cloud unverändert.
- Offene Nachbar-Issues, **nicht** Teil dieses Issues: #716 (letzte Marke ✅ statt ⏳ → kein
  Aufräumen), #706 (Einmal-Prüfung, `already`), #692 (Plan-Fenster bleiben stehen). Die
  Bedingungen des Aufräumens (idle/done + ⏳) bleiben unverändert.

## Risks

- `workspace create` scheitert/ändert Format → Rückfall Tab, Log-Zeile; kein Abbruch der Kette.
- Fälschliches Schließen eines Arbeitsbereichs mit fremden Sitzungen → Schließen nur, wenn alle
  Panes dort Vorgängerin oder ihre Plan-Panes sind; nie der eigene Arbeitsbereich.
- Hoch-Risiko-Einstufung (Hook-Code) → 2 Adversary-Runden.

## Analysis

- **Type:** Feature (Änderung bestehenden Verhaltens)
- **Affected Files:** `core/hooks/herdr_bridge.py` (MODIFY), `core/hooks/workflow.py` (MODIFY, 1 Aufruf + Docstring),
  `core/commands/60-validate.md`, `core/commands/80-workflow.md` (MODIFY, Text), `skills/*/SKILL.md` (Generat),
  `docs/befehle/80-workflow.md`, `docs/architektur.md` (MODIFY, falls Tab erwähnt), `tests/test_handoff_workspace_743.py` (CREATE),
  `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Version 4.35.0)
- **Scope/Risk:** ca. 120 LoC Code + Tests; Risiko hoch nach Dateiliste (Hook-Code), fachlich mittel (fail-open, Rückfall Tab/Split)
- **Technical Approach:** siehe „Analyse / Ansatz“ oben (Punkte 1–4)
- **Dependencies:** herdr ≥ 0.9.5 (`workspace create --env`); ältere herdr → Rückfall Tab
- **Open Questions:** keine (Aufräum-Bedingungen bleiben wie #694; #716/#706/#692 eigene Issues)
