# Mini-Spec: Intake-Regel für die Workflow-Wahl (#1215)

## Acceptance Criteria
- **AC-1:** Given ein Vorhaben ohne benanntes Risiko und mit höchstens einer Code-Datei bzw. nur Doku/Konfiguration (~30 Zeilen) / When `workflow.py intake-rule` mit diesen Angaben läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=direct` samt Zeile `KRITERIUM=…`.
- **AC-2:** Given ein normales Feature, das kein Risiko (Datenverlust, Sicherheit, Kundenwirkung) berührt, auch wenn es groß ist / When `intake-rule` läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=fast`.
- **AC-3:** Given ein Vorhaben mit mindestens einem benannten Risiko UND großem Umfang (mehrere Module oder neue Schnittstelle) / When `intake-rule` läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=full`; ein Risiko bei kleinem Umfang ergibt `fast`, nie `full`.
- **AC-4:** Given `workflow.py start <name> --type feature` ohne `--begruendung "<Kriterium>"` / When der Befehl läuft / Then erscheint ein Hinweis mit den Kriterien auf stderr, der Workflow wird trotzdem angelegt (Leitplanke, keine Sperre); mit `--begruendung` bleibt der Hinweis aus.
- **AC-5:** Given `core/commands/00-intake.md` und `docs/bedienung.md` / When ein Mensch oder eine Sitzung sie liest / Then nennen beide die Regel „voll nur bei Risiko UND umfangreich, im Zweifel Fast Track“ und die Pflicht, Wahl plus Kriterium als Satz ins Issue zu schreiben.

## Was darf sich nicht ändern
- `start --type feature|feature-fast|direct` legt weiterhin an wie bisher; `upgrade` bleibt möglich.
- `INTAKE_RULE=score` (alte Regel) bleibt unverändert.

## Manuelle Test-Schritte
1. `workflow.py intake-rule --risiko sicherheit --umfang gross` ausführen, `full` erwarten.
2. `workflow.py start x --type feature` ausführen, Hinweis erwarten.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Tests: Kleinkram→direct, normales Feature→fast, riskant+groß→full, Hinweis bei `--type feature` ohne Begründung.
- [ ] Test für AC-5: liest `core/commands/00-intake.md` und `docs/bedienung.md` und prüft, dass beide die Regel „Risiko UND umfangreich“ sowie „im Zweifel Fast Track“ nennen (rot, solange die Texte fehlen).
