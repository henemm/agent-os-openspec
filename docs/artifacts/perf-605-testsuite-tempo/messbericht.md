## Messbericht #605: Testsuite-Tempo (lokal, MacBook Pro, 10 Kerne)

**Vorher** (Stand 4.48.3, Läufe der Vorgängersitzung, Last 8–16 durch andere Sitzungen und Simulatoren):

| Lauf | Prozesse | Zeit | Ergebnis |
|---|---|---|---|
| 1 | auto (10) | 10:01 | 1 rot (#280, fremde Log-Zeile) |
| 2 | auto (10) | 13:05 | 12 rot (Zeitgrenzen) |
| 3 | auto (10) | 10:28 | 1 rot (Zeitgrenze) |
| 4 | 4 | 17:38 | 3 rot (Zeitgrenzen) |

**Nachher** (Stand 4.48.6 = main 4.48.5 + #605, `pytest tests/ -n 4`, drei Läufe hintereinander, 2026-12-08 14:15–14:29 Uhr MEZ):

| Lauf | Zeit | Last Start → Ende (1 min) | Ergebnis |
|---|---|---|---|
| 1 | 4:20 | 3,9 → 9,3 | 4874 grün, 2 übersprungen |
| 2 | 4:57 | 9,3 → 10,7 | 4874 grün, 2 übersprungen |
| 3 | 4:09 | 10,7 → 5,6 | 4874 grün, 2 übersprungen |

Einschränkung: Die Rechnerlast war nachher etwas niedriger als vorher, ein Teil der Beschleunigung kommt also vom ruhigeren Rechner. Die Wirkung der entfernten Doppelläufe zeigt sich aber an den Einzeldateien unten.

**Zehn langsamste Dateien** (Summe der 40 langsamsten Einzeltests je Datei, Sekunden):

| vorher (`-n 4`) | s | nachher (Lauf 1) | s |
|---|---|---|---|
| plan_pane_lifecycle_496 | 147,6 | handoff_tab_694 | 25,9 |
| qa_run_require_404 | 134,4 | cloud_toctou_564 | 21,4 |
| heredoc_bash_oracle_357 | 82,7 | plan_pane_lifecycle_496 | 17,7 |
| herdr_sidebar_466 | 82,5 | handoff_self_766 | 17,5 |
| qa_gate_run_345 | 73,1 | plugin_refresh_746 | 15,8 |
| herdr_plan_pane_reuse_493 | 62,3 | auto_chain_flat_662 | 11,2 |
| config_edit_schutz_473 | 58,7 | rueckbau_autoclear_663 | 11,0 |
| bash_gate_erkennung_299 | 52,6 | reconcile_514 | 10,4 |
| precondition_section_gate | 50,4 | feat_739_uebergabe_datei | 10,1 |
| cloud_toctou_564 | 49,0 | herdr_plan_pane_reuse_493 | 9,1 |

Die Doppelläufe (473, 299, 311, 437, 633) tauchen nachher nicht mehr auf. Der #280-Test prüft jetzt einen lokalen Klon und wird von fremden Log-Zeilen nicht mehr rot.

Nicht mehr rot in diesen drei Läufen: auch die Zeitgrenzen-Tests (#816) blieben grün. Ihre Absicherung gegen Last bleibt trotzdem Aufgabe von #816.

CI-Zeit des PRs (verbindlich < 4 min): folgt als eigener Kommentar.
