# Gestrichene Tests (#825)

Regel aus #817: Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von Code
gelesen wird. Die folgenden drei Tests prüften ausschließlich Prosa, die keins von beidem ist.

| Test | Datei | Begründung |
|------|-------|------------|
| `test_human_gates_named` | `tests/test_autonomy_kette_472.py` | Prüfte die Zeile „Immer menschlich bleiben …“ in 00/10/20/40/60 auf sechs Begriffe. Die Zeile ist eine Anweisung an Claude, kein Ausgabeblock an den PO und wird von keinem Code gelesen. Die Gates selbst (AMBIGUOUS, zweites BROKEN/Circuit Breaker, Override, Deploy, Stop-Lock) erzwingen die Hooks und sind dort getestet. Spec: „gestrichen oder auf Marker reduziert … bleibt nur, wenn die Zeile wörtlich an den PO geht“. |
| `test_replacement_paragraph_mentions_automatic_recall` | `tests/test_wakeup_blocks.py` | Prüfte die Phrase „automatisch erneut aufgerufen“ im Ersatz-Absatz. Reine Prosa; dass der Ersatz-Absatz da ist, belegen `test_replacement_paragraph_mentions_task_list` und `test_replacement_paragraph_mentions_task_stop` derselben Datei über die Werkzeugnamen `TaskList`/`TaskStop` (Schnittstellenprobe: `TaskList` aus 20-analyse entfernt → rot). |
| `test_feat_106_ac11_marked_superseded` | `tests/test_session_register_docs_120_121.py` | Prüfte, dass AC-11 der historischen Spec `docs/specs/feat-106-session-register.md` als „ÜBERHOLT“ markiert ist. Einmalig gesetzte Prosa in einer abgeschlossenen Spec; kein Code liest sie, kein PO-Ausgabeblock. Spec: „gestrichen (historische Spec, einmalig gesetzt)“. |

Kein gestrichener Test sicherte eine Schnittstelle ohne Ersatz.
