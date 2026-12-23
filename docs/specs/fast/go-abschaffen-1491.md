# Mini-Spec: „go“ als PO-Freigabe abschaffen (#1491)

## Acceptance Criteria
- **AC-1:** Given Workflow im Modus manual in phase6_implement mit gültigem GREEN-Artefakt (RED belegt, grün, höchstens 30 Min alt) / When `workflow.py auto-green` läuft / Then `AUTO_GREEN=done`, `green_approved` ist gesetzt, ohne getipptes „go“ (Test).
- **AC-2:** Given ein fehlendes, rotes, leeres oder zu altes GREEN-Artefakt (oder Stop-Lock) / When `auto-green` läuft / Then `AUTO_GREEN=human` mit `REASON=` für die Sitzung, `green_approved` bleibt ungesetzt und `awaiting_human_approval` meldet in phase6 nie mehr „wartet auf PO“ (Test).
- **AC-3:** Given Modus manual in phase6 / When die Sitzung Code editiert oder Bash nutzt / Then sperrt `post_implementation_gate` nie wegen fehlendem „go“, in jedem Modus (Test).
- **AC-4:** Given der Plugin-Quelltext / When per grep über `core/` und `docs/bedienung.md` nach Aufforderungen zu „go“ gesucht wird / Then fordert keine Ausgabe, Vorlage, Doku oder Leitstand-Auftrag mehr „go“ (grep-Test); ein getipptes „go“ bleibt harmlos (Migrationspfad).

## Was darf sich nicht ändern
- `override` bleibt allein beim PO; die Spec-Freigabe `approved` bleibt unverändert.
- Die Prüfkette von `auto-green` (RED, Artefakt, Alter, FAILED/ERROR, Stop-Lock) bleibt wortgleich, nur die Modus-Bedingung entfällt.
- Ein getipptes „go“ wird weiter ohne Fehler akzeptiert (`phase_listener` unverändert).

## Manuelle Test-Schritte
1. Automatisiert: neue Tests in `tests/test_go_abschaffen_1491.py`, dazu die bestehenden Tests zu auto-green und Gate.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] manual + gültiges Artefakt → AUTO_GREEN=done
- [ ] rotes/altes Artefakt → human, kein GREEN
- [ ] Gate sperrt in manual nicht; awaiting_human_approval false in phase6
- [ ] grep-Test: keine „schreibe go“-Aufforderung in core/ und docs/bedienung.md

## Umsetzung (Überblick)
`workflow.py`: Modus-Prüfung in `_auto_green_decision` entfernen, phase6-Zweig in `awaiting_human_approval` entfernen. `post_implementation_gate.py`: immer allow. `core/commands/50-implement.md` (Step 6: `auto-green` in jedem Modus, Rückfrage-Block entfällt), `bauen.md`, `leitstand.md`, `entscheidungen.js` (Freigabe-Zeile „go“), `docs/bedienung.md`; danach `sync_skills.py`.
