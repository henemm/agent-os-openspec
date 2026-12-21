# Mini-Spec: ship-status beschreibt nur eigene Abläufe (#1133)

Betroffen: `core/hooks/workflow.py` (`_ship_fallback_target`, `_mark_ship_open`,
`cmd_ship_status`, `_deploy_status_target`), Tests, Notizdatei unter `changes/`.

"Eigen" ist ein archivierter Ablauf, wenn der aktuelle Git-Zweig zu Name oder
Issue-Nummer passt (Regel wie `scripts/ship.py::_branch_match`) oder sein
Besitzer-Vermerk zur laufenden Sitzung passt (gleiche Sitzungskennung oder gleiche
Prozessnummer samt Boot-Kennung). Der Vermerk entsteht beim Offen-Markieren der
Auslieferung und bei jedem `ship-status`. Ein Zweig-Treffer geht dem Vermerk vor.
Ein zum Zweig passender Ablauf gilt auch dann als eigener, wenn ihn eine andere Sitzung begonnen
hat (Entscheidung Leitstand, Kommentar in #1133). Auf `main`/`master` oder ohne Zweig zählt nur der Vermerk.

## Scope

- **Affected Files:** `core/hooks/workflow.py`, `tests/test_plan_kopf_und_auslieferung_612.py`, `changes/1133-ship-status-eigene-sitzung.md`
- **Estimated Changes:** ~60 Zeilen App-Code, ~100 Zeilen Test

## Acceptance Criteria

- **AC-1:** Given kein aktiver Workflow und nur ein fremder archivierter Ablauf mit offener Auslieferung / When `ship-status done` ohne Angabe läuft / Then Exit 1 mit Hinweis auf Issue-Nummer oder Name, und die fremde Datei bleibt byte-gleich
- **AC-2:** Given ein eigener (Besitzer-Vermerk) und ein jüngerer fremder offener Archiv-Ablauf / When `ship-status done` ohne Angabe läuft / Then nur der eigene wird beschrieben, auch nach `failed` beim erneuten Lauf
- **AC-3:** Given ein offener Archiv-Ablauf ohne Vermerk, dessen Name oder Issue-Nummer zum aktuellen Git-Zweig passt, auch aus anderer Sitzung / When `ship-status` ohne Angabe läuft / Then dieser Ablauf wird beschrieben (Übergabe an frische Sitzung); auf dem Hauptzweig (`main`, `master`) oder ohne Zweig (losgelöster Stand, kein Git) gibt es keinen Zweig-Treffer: Exit 1, Datei byte-gleich
- **AC-4:** Given ein Ablauf, dessen Name die Issue-Nummer nicht enthält, aber im Zustand vermerkt hat / When `ship-status done <Nr>` oder `endstate <Nr>` läuft / Then der Ablauf wird gefunden, laufend wie archiviert
- **AC-5:** Given ein Ablauf mit der Nummer im Namen, aber einer anderen vermerkten Issue-Nummer / When nach der Nummer aus dem Namen gesucht wird / Then dieser Ablauf ist kein Treffer, der exakte Name findet ihn weiterhin

## Was darf sich nicht ändern

- Mit aktivem Workflow oder ausdrücklicher Angabe verhält sich `ship-status` wie bisher.
- Alte Zustände ohne vermerkte Nummer werden weiter über den Namen gefunden.
- Keine neue Sperrwirkung: `ship-status` bleibt rein informativ.

## Bekannte Grenze

- Archiv-Abläufe ohne Besitzer-Vermerk und ohne passenden Zweig brauchen die Angabe von Nummer oder Name.

## Manuelle Test-Schritte

1. Keine; alle Kriterien sind automatisch prüfbar.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_plan_kopf_und_auslieferung_612.py`: AC-1 bis AC-5 (AC-3 samt Hauptzweig und fehlendem Zweig); bestehender Fallback-Test erhält Sitzungskennung

## Test Plan

- `pytest tests/test_plan_kopf_und_auslieferung_612.py -n 4` (AC-1 bis AC-5), danach die Vollsuite.

## Definition of Done

- [ ] AC-1 bis AC-5 sind durch automatische Tests belegt, erst rot, dann grün.
- [ ] Ohne aktiven Workflow wird kein fremder Ablauf mehr beschrieben.
- [ ] Regressionslauf grün, Version veröffentlicht, Beleg im Issue.
