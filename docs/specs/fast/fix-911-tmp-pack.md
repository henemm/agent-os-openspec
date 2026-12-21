# Mini-Spec: Reste eines abgebrochenen git fetch entfernen (#911)

`_git` in `core/hooks/session_banner.py` beendet einen zu langsamen Fetch hart. Die halb geschriebenen
`tmp_*`-Dateien unter `objects/` bleiben liegen und sammeln sich je Sitzungsstart.

Zuordnung über offene Dateien, nicht über Zeitstempel: beim Fetch-Timeout wird die eigene Prozessgruppe
angehalten (SIGSTOP), ihre offenen `tmp_*` unter `<git-common-dir>/objects` werden ermittelt
(Linux `/proc/<pid>/fd`, sonst `lsof`), die Gruppe wird beendet, genau diese Dateien werden gelöscht.

## Acceptance Criteria
- **AC-1:** Given ein Fetch, der gerade `objects/pack/tmp_pack_*` schreibt / When er in den Timeout läuft / Then ist die Datei danach gelöscht und `_git` liefert wie bisher `None`
- **AC-2:** Given fremde `tmp_*`-Dateien unter `objects/`, die die eigene Prozessgruppe nicht offen hat (ältere Reste oder paralleler git-Vorgang, auch neuer als der Fetch-Start) / When der Fetch in den Timeout läuft / Then bleiben alle erhalten
- **AC-3:** Given die offenen Dateien lassen sich nicht ermitteln (kein `/proc`, `lsof` fehlt, hängt oder scheitert) / When der Fetch in den Timeout läuft / Then wird nichts gelöscht, die Prozessgruppe trotzdem beendet und kein Fehler geworfen
- **AC-4:** Given eine offene Datei, deren Name nicht mit `tmp_` beginnt oder die außerhalb des `objects`-Ordners dieses Repos liegt / When der Fetch in den Timeout läuft / Then bleibt sie erhalten
- **AC-5:** Given ein Aufruf in einem Worktree / When sein Fetch in den Timeout läuft / Then werden die eigenen Reste im gemeinsamen `objects`-Ordner des Haupt-Repos gelöscht
- **AC-6:** Given ein Fetch-Timeout mit hängendem `lsof` / When aufgeräumt wird / Then dauert das Aufräumen höchstens rund 1 Sekunde länger, damit der Sitzungsstart unter seiner 10-Sekunden-Grenze bleibt

## Was darf sich nicht ändern
- Andere git-Aufrufe als `fetch` und ein erfolgreicher Fetch verhalten sich wie bisher.
- Beim Timeout endet weiterhin die ganze Prozessgruppe (#371); eine angehaltene Gruppe bleibt nie zurück.
- Systeme ohne Prozessgruppen (Windows) verhalten sich wie bisher.

## Nicht Teil davon
- Schon liegende Reste aufräumen (das erledigt git selbst nach 2 Wochen).
- Den Fetch für langsame Ordner pausieren.

## Manuelle Test-Schritte
1. Keine; alles läuft automatisiert in Wegwerf-Repos.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Echter abgebrochener Fetch über `file://` hinterlässt keinen `tmp_*`-Rest, ein fremder Rest bleibt

## Scope
- `core/hooks/session_banner.py`: Aufräumen beim Fetch-Timeout in `_git` (geschätzt 60–70 Zeilen)
- `tests/test_fetch_timeout_reste_911.py`: neu, ausschließlich Wegwerf-Repos
- `changes/911-fetch-reste.md`: Notizdatei, keine Versionsnummer

## Test Plan
- Echter Fetch über `file://` mit großem Inhalt in den Timeout: kein `tmp_*`-Rest (AC-1), vorher angelegte und parallel offen gehaltene fremde Reste bleiben (AC-2)
- Die eigene Prozessgruppe hält eine Datei ohne `tmp_`-Namen unter `objects` und eine `tmp_`-Datei außerhalb von `objects` offen und läuft in den Timeout: beide bleiben (AC-4)
- Ermittlung fehlschlagend/hängend simuliert: nichts gelöscht, Gruppe beendet, Zeit begrenzt (AC-3, AC-6)
- Derselbe Fetch aus einem Worktree (AC-5); bestehende Banner-Tests bleiben grün

## Definition of Done
- AC-1 bis AC-6 durch automatisierte Tests belegt, Testsuite grün, Notizdatei vorhanden, Version veröffentlicht und #911 geschlossen
