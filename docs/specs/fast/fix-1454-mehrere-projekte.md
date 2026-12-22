# Mini-Spec: fix-1454-mehrere-projekte (Issue #1454)

Ein Leitstand steuert manchmal Sitzungen in mehreren Repos. `leitstand_freigabe.py` vergleicht
`openspec.projekt` aber mit genau einem Wert, sodass seine Freigabe nur für ein Repo zählt.
Teil von Epic #1460.

## Scope

- In: `openspec.projekt` darf eine kommagetrennte Liste sein (`a,b`); jedes Element wird mit
  dem Repo-Namen verglichen (gleiche Normalisierung wie bisher, Leerzeichen um Kommas egal).
  Gilt für die Prüfung der Freigabe (`pruefen`) und die Suche nach Leitständen (`_suchen`).
  Doku in `docs/bedienung.md`; `core/agents/leitstand.md` nur an der Label-Stelle.
- Out: Ticket-Spalte, Dirigent, übrige Label-Auswertung.

## Acceptance Criteria

- **AC-1:** Label `openspec.projekt=a,b` und Repo `a` oder `b`: die Freigabe des Leitstands zählt (`pruefen` liefert "").
- **AC-2:** Label `a,b` und Repo `c`: abgelehnt, die Meldung nennt das Label.
- **AC-3:** Ein Einzelwert verhält sich wie bisher; leere Elemente (`a,,b`) und Leerzeichen um Kommas werden ignoriert.
- **AC-4:** `_suchen` findet einen Leitstand mit Liste für jedes seiner Repos.
- **AC-5:** `docs/bedienung.md` und die Label-Stelle in `core/agents/leitstand.md` nennen die Listenform.

## Test Plan

Neue Datei `tests/test_leitstand_projektliste_1454.py`: Unit-Tests für `_passt` (AC-1 bis AC-3) und
`pruefen` mit Attrappen für `_kandidaten`/`_json` (AC-1, AC-2), `_suchen` (AC-4); Textprüfung der
Listenform in Doku und Agentendatei (AC-5). Bestehende Leitstand-Freigabe-Tests laufen mit.

## Definition of Done

- Neue Tests zuerst rot, dann grün; `test_leitstand_freigabe*.py` grün.
- Notizdatei `changes/1454-leitstand-projektliste.md` (seit #1326 setzt release.yml Version und CHANGELOG); veröffentlicht und eingeschaltet (Plugin aktualisiert).
