# Mini-Spec: Abfrage der Spec-Freigaben durch den Leitstand dokumentieren (#1368)

Rest von #1368 (Nachweis im echten Betrieb): Wer wissen will, welche Spec-Freigaben der Leitstand erteilt hat, braucht eine feste, dokumentierte Abfrage über das Freigabe-Protokoll.

## Scope

- **Affected Files:** `docs/bedienung.md`, `changes/1368-freigabe-abfrage.md` (Änderungsnotiz je Auslieferung), `tests/test_leitstand_freigabe_abfrage_1368.py`
- **Estimated Changes:** ~6 Zeilen Doku, kein App-Code
- **Nicht dabei:** Änderungen an Hooks oder Gates.

## Definition of Done

- [ ] Abfrage steht in `docs/bedienung.md` beim Abschnitt „Der Leitstand gibt die Spec frei (#1368)“
- [ ] Die Abfrage läuft gegen die Workflow-Dateien dieses Repos fehlerfrei
- [ ] Freigabe dieser Spec stammt vom Leitstand (Eintrag in `approvals` mit `by: leitstand`), Beleg im Issue

## Test Plan

- AC-1: `tests/test_leitstand_freigabe_abfrage_1368.py` führt die in `docs/bedienung.md` genannte `jq`-Abfrage gegen eine Beispiel-Workflow-Datei aus und prüft Ausgabe und Exit 0.
- AC-2: derselbe Test prüft, dass der Abschnitt `.claude/workflows/`, `_archive` und die Felder `by`, `evidence`, `reason`, `at` nennt.

## Acceptance Criteria

- **AC-1:** Given ein Repo mit Workflow-Dateien unter `.claude/workflows/` / When man die in `docs/bedienung.md` genannte Abfrage ausführt / Then listet sie je Workflow Name, Freigeber-Adresse, Wortlaut und Zeitpunkt aller Spec-Freigaben mit `by` gleich `leitstand` und endet mit Exit 0.
- **AC-2:** Given ein Leser der Bedienungsanleitung / When er den Abschnitt zur Leitstand-Freigabe liest / Then findet er dort, wo das Protokoll liegt (aktive und archivierte Workflows) und was `by`, `evidence`, `reason`, `at` bedeuten.
