# Mini-Spec: Abbruch entfernt die Übergabe-Datei (#752)

`complete` entfernt `.claude/workflows/_handoff/<workflow>.md`, der Abbruch-Pfad
(`_release_and_archive` in `core/hooks/workflow.py`, genutzt von `abandon` und
`closed-elsewhere`) nicht. Die Datei bleibt als Waise liegen.

## Acceptance Criteria
- **AC-1:** Given ein laufender Workflow mit Übergabe-Datei / When `workflow.py abandon --reason "…"` läuft / Then ist die Übergabe-Datei entfernt und der Workflow archiviert
- **AC-2:** Given ein Workflow mit Übergabe-Datei, dessen Issue geschlossen und PR gemergt ist / When `workflow.py closed-elsewhere` läuft / Then ist die Übergabe-Datei ebenfalls entfernt
- **AC-3:** Given die Anleitung zu `autonomy.handoff_each_phase` / When man sie liest / Then nennt sie jeden YAML-Wahrheitswert „falsch“ (`false`, `no`, `off`) als abschaltend, nicht nur das Literal `false`

## Was darf sich nicht ändern
- Ein Fehler beim Entfernen hält den Abbruch nicht an (`remove_handoff` wirft nie).
- Übergabe-Dateien anderer Workflows bleiben liegen.
- Das Verhalten von `handoff_each_phase` selbst bleibt unverändert, nur die Beschreibung.

## Manuelle Test-Schritte
Keine; die Tests decken AC-1 und AC-2 ab, AC-3 ist reine Doku.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `abandon` entfernt die eigene Übergabe-Datei, eine fremde bleibt
- [ ] `closed-elsewhere` entfernt die Übergabe-Datei

## Scope
- `core/hooks/workflow.py` (`_release_and_archive`)
- neue Testdatei `tests/test_fix_752_abandon_handoff.py`
- Doku: `docs/architektur.md`, `docs/befehle/80-workflow.md`, `docs/befehle/10-context.md`, `config.yaml` (nur Kommentar)
- Notizdatei `changes/752-abandon-uebergabe-datei.md`

## Test Plan
- Zuerst rot: `abandon` und `closed-elsewhere` mit vorhandener Übergabe-Datei, Erwartung Datei weg; fremde Datei bleibt.
- Danach grün, plus die bestehenden Tests zu #739 und #755 und die volle Suite.

## Definition of Done
- AC-1 bis AC-3 belegt, Tests grün, PR mit `Closes #752` gemergt, Version veröffentlicht.
