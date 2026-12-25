bump: patch

### Fixed — Staging-AC: vorgesehener Weg auffindbar (#1610)

- Die Sperrmeldung für offene Dialog-Punkte nennt jetzt den vorgesehenen Weg: erst nach Deploy belegbare Punkte in der Spec als `(nachgelagert)` führen und später mit `workflow.py nachweis` belegen, nie ohne Beleg abhaken.
- `/30-write-spec` und der spec-writer-Agent weisen an, einen AC mit Nachweis erst nach Deploy/Staging als `- **AC-N (nachgelagert):**` zu führen; Phase 8 blockt bis zum Nachweis.
- `docs/arbeitsweise.md`: Nachgelagerte ACs gelten ausdrücklich auch für Staging-ACs.
