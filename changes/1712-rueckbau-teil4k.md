bump: patch

### Removed — Letzte Reste des Phasen-Zustands in den Hooks (#1712, Teil 4k)

- `core/hooks/handoff_file.py` entfernt: hatte keinen Aufrufer mehr (löschte nur alte Übergabedateien des früheren Phasen-Ablaufs).
- Kontext-Hinweis (`hook_utils.context_cut_note`) nennt keine Spec, keinen Phasenwechsel, keinen Workflow-State und keine Übergabe-Datei mehr.
- Kommentar in `bash_gate` ohne `.claude/workflows`; Architektur-Doku nachgezogen.
