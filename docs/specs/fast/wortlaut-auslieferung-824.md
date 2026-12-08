# Mini-Spec: wortlaut-auslieferung-824 (Issue #824)

Folge aus #817, Kategorie C der Bestandsliste `docs/tests/wortlaut-inventar-817.md`,
Bereich Auslieferung, Ship, Default-Branch, Deploy. 30 Testfunktionen in 10 Dateien prüfen
Prosa in Befehls- und Doku-Texten und brechen bei harmloser Umformulierung. Parallel #823
(andere Dateien, keine Überschneidung).

## Scope

- In: nur die im Issue gelisteten Testfunktionen in `tests/test_auto_ship_525.py`,
  `test_ship_default_branch_528.py`, `test_default_branch_fallback_530.py`,
  `test_ship_status_finalize_691.py`, `test_deploy_selbst_707.py`,
  `test_auslieferung_schneller_640.py`, `test_app_config_yaml_372.py`,
  `test_endzustand_550.py`, `test_plan_kopf_und_auslieferung_612.py`,
  `test_vorlagen_klartext_597.py`; neuer Verhaltenstest `tests/test_ship_verhalten_824.py`
  für `scripts/ship.py`.
- Out: App-Code, Befehlstexte, Hooks (keine Änderung); übrige Tests dieser Dateien
  (Generat-Sync, CHANGELOG-Prüfungen, `TestWindowNarrowing`); Dateien von #823.

## Was ändert sich

Je Test gilt die Spalte „Vorschlag“ der Bestandsliste. Konkret:

1. **Verhalten statt Prosa (neu, `test_ship_verhalten_824.py`)**, `ship._git`/`ship._gh`
   per monkeypatch ersetzt, Aufrufe protokolliert:
   - `default_branch()`: `symbolic-ref` scheitert → `ls-remote --symref` liefert den Namen;
     beide scheitern → `None` (ersetzt 530 `test_ls_remote_fallback…`, `test_both_fail…`).
   - `main()` auf `main` ohne `--branch` → Exit 2, kein `push`; detached HEAD → Exit 2
     (ersetzt 528 `test_switch_branch_before_commit…`, 530 `test_both_fail…`).
   - Name nur remote belegt (`ls-remote --heads` liefert Treffer) → `BRANCH=<name>-2`
     (ersetzt 528 `test_name_conflict_gets_suffix`, 530 `test_conflict_local_or_remote…`).
   - Voller Lauf `main()` (mit `--branch`, Fake-`gh`): kein `git`-Aufruf enthält `reset`
     oder `--force`, `push` nie auf den Default-Branch (ersetzt 528 `test_no_reset_and_no_force`).
2. **Token statt Prosa** (Befehl + `docs/befehle` als Gesamttext, kein Schnitt über
   Prosa-Überschriften oder fette Punkt-Titel):
   - 525: `auto-ship`, `AUTO_SHIP=on`/`off`, `autonomy.ship` im Gesamttext;
     `ship.py`-Aufruf im on-Teil; Sicherheitsregel als Token `--force` im on-Teil
     (`nie` in der Nähe); `deploy.autonomous` und `/70-deploy` vorhanden;
     off-Teil enthält `Git-Policy`-Bezug nur nach `AUTO_SHIP=off`.
     `test_du_line_never_names_git_step_when_on` wird gestrichen: Git-Wörter in der
     Fußzeile prüft `klartext_gate` per Verhalten (bestehende Tests).
   - 528: `auto-ship`-Aufruf steht vor dem ersten `git commit`/`ship.py`-Token; Marker
     `AUTO_SHIP=on` vor `AUTO_SHIP=off`; `git switch -c` als Token. Wortlaut-Absätze
     (`test_on_and_off_text_kept_verbatim`) entfallen bis auf diese Reihenfolge.
     `test_no_git_task_for_po_and_hint_only_for_off` bleibt abgeschwächt (eine feste
     Zeichenkette, gekennzeichnet `# Wortlaut bewusst festgeschrieben (#817)`).
   - 530: Punkt-Verweise generisch (jedes „Punkt N“ zeigt auf einen existierenden
     Listenpunkt), Mutationsprobe auf festem Fixture-Text; Deploy-Fenster gegen Marker
     `AUTO_SHIP=off` statt Prosa-Satz; `test_commit_point_refers…` gestrichen.
   - 691: `ship-status done` im Gesamttext; 707: Gesamttext statt Abschnitt „Step 0“/
     „Autonomen Weiterlauf prüfen“, Marker `deploy.autonomous`, `/70-deploy #`, `❗ Du`;
     640: Wortprüfung in SKILL.md streichen (Sync reicht), Doku-Konsistenz auf Token
     `Einzel-Auslieferung` reduziert; 372: Token `openspec.yaml` und `deploy:`;
     550: `test_no_fachliche_abnahme` gestrichen, Datei-Scan in
     `test_rule_text_has_three_forms` gestrichen (Code-Ausgabe-Prüfung bleibt);
     612: „Code fertig“ gestrichen, Befehls-Token bleiben; 597: Ausgabeblöcke über
     strukturelle Erkennung (Überschrift `###` + `---`-Block) ohne Pflicht-Wörter
     „Ausgabe“/„an den User“, Parser-Treffer > 0 in den vier Befehlen bleibt.
3. CHANGELOG, Patch-Version.

## Was darf sich nicht ändern

- Kein Befehls-, Doku- oder Hook-Text; Sicherheitsaussagen (nie `--force`, kein Deploy
  aus dem Auto-Modus, kein Git-Auftrag an den PO) bleiben durch Token oder Verhalten
  gesichert. Kein Test ohne Ersatz gelöscht, wo er eine Schnittstelle sichert.

## Acceptance Criteria

- AC-1: Jede der 30 Testfunktionen ist umgestellt, gestrichen (Grund im PR) oder mit
  `# Wortlaut bewusst festgeschrieben (#817): <Grund>` gekennzeichnet.
- AC-2: `scripts/ship.py` ist für Default-Branch-Fallback, Exit 2 ohne Default-Branch/auf
  `main` ohne `--branch`, Suffix bei nur remote belegtem Namen und Fehlen von
  `reset`/`--force` per Verhalten getestet.
- AC-3: Eine harmlose Umformulierung eines Prosa-Satzes (z. B. „löst nie ein Deploy aus“ →
  „startet nie ein Deploy“, Umbenennung des Punkt-Titels „Committen“) bricht keinen der
  umgestellten Tests (Mutationsprobe im Wegwerf-Stand).
- AC-4: Volle Suite grün mit `pytest -n 4`.

## Test Plan

- Neue Verhaltenstests zuerst gegen einen gezielt kaputten `ship.py` (Fallback entfernt)
  rot, dann grün.
- Mutationsprobe AC-3 in einer Wegwerf-Kopie der Doku; volle Suite.

## Definition of Done

- AC-1 bis AC-4 erfüllt, volle Suite grün (`pytest -n 4`), Skills synchron.
- CHANGELOG-Eintrag und Patch-Version; PR mit Streich-Begründungen je Test; Version veröffentlicht.
