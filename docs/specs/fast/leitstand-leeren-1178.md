# Mini-Spec: Der Leitstand leert sich selbst, ohne Entscheidungen zu verlieren (#1178)

Grundlage: `docs/context/fix-1178-leitstand-leeren.md` (Analyse mit Betriebsbefund, 19.12.2026) und der Issue-Kommentar vom 19.12.2026, 16:41 UTC. Refs #1178, nie „Closes“: offen bis zum Beleg im echten Betrieb.

## Problem

Im Leitstand (imac, Terminal t6f) wurde um 16:04:52 geleert, aber der Fortsetzungsauftrag nie gesendet (`hc keys enter` meldete einen Fehler): der Leitstand stand leer da. Zusätzlich kamen Ersatzsitzungen, während der PO in der alten Sitzung weiterschrieb. Nach „❗ Du: …“ steht das Terminal auf `blocked`; Helfer und `hc send` verweigern dann. Eine offene Entscheidung des PO ging so verloren oder wurde von der frischen Sitzung selbst entschieden.

## Acceptance Criteria

- **AC-1:** Given das eigene Terminal trägt `openspec.rolle=leitstand` und wartet auf eine Entscheidung des PO („❗ Du: …“, Status `blocked` mit `status.app == "openspec"`), When der Kontext voll ist, Then leert der Helfer trotzdem; für alle anderen Sitzungen und für einen echten Dialog von Claude Code bleibt das Warten wie heute.
- **AC-2:** Given eine Entscheidung ist offen, When der Stand gesichert wird, Then hängt der Hook die letzte Antwort an den PO wörtlich und die Labels `openspec.frage.*` an den Stand an, und der Auftrag nach dem Leeren sagt: Entscheidung ist offen, nicht selbst entscheiden, Frage als letzte Zeile „❗ Du: …“ wiederholen und auf die Antwort warten.
- **AC-3:** Given ein Stand liegt vor, When seit der letzten Eingabe nicht geschrieben wurde oder der Versuch schon lief, Then wird er nicht erneut benutzt; das nächste Zugende fragt einmal neu nach. Das Stop-Ereignis desselben Zugs, in dem `leeren_starten` den Helfer startete, bricht den Helfer nicht ab.
- **AC-4:** Given `hc keys enter` meldet einen Fehler, When danach ein `SessionStart` (source=clear) eintrifft, Then wird der Auftrag gesendet; kommt keiner, wird `/clear` zurückgenommen. Fehlertext und Exit-Code von `hc` stehen im Protokoll; `hc send` wird nur bei Exit 9 (blocked) wiederholt, sonst nie.
- **AC-5:** Given der Versuch scheitert irgendwo, When der nächste Zug endet, Then beginnt ein neuer Versuch.
- **AC-6:** Given der PO tippt (Text in der Eingabezeile), When der Helfer prüft, Then drückt er keine Taste und startet keine sofortige Ersatzsitzung, sondern beobachtet weiter und leert, sobald die Zeile leer ist. Eine Ersatzsitzung startet erst, wenn der Text 10 Minuten unverändert steht (`OPENSPEC_KONTEXT_RUHE`, in Tests 0) und keine Entscheidung offen ist; unlesbarer oder fehlender Bildschirm geht denselben Weg. Der Bildschirm wird außerhalb der Sperre gelesen, die Marke danach unter der Sperre geprüft.
- **AC-7:** Given eine Ersatzsitzung wurde gestartet, When `uebergeben` gesetzt wird, Then speichert es deren Terminal-ID und gilt nur, solange sie lebt (`hc get`); tippt der PO danach in der alten Sitzung, hebt das den Zustand auf, und die Ersatzsitzung erhält losgelöst die Nachricht, dass sie nicht mehr zuständig ist und ihren Stand melden soll.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py`, `tests/test_herdr_kontext_1178.py`, `docs/bedienung.md`, `CHANGELOG.md`, Versionsangaben. `herdr_needs_you.py` bleibt unverändert (die Lockerung liegt im Helfer).
- **Estimated Changes:** ~120–150 LoC App-Code (über der Direkt-Grenze, Fast Track). PR #1296 (#1205, 4.93.0) berührt `herdr_kontext.py` nicht; vor dem Ausliefern darauf aufsetzen, nächste Version nehmen. Dessen Text „Closes #1205“ ist zu korrigieren (Messreihe offen).
- **Nebenwirkungen:** keine neuen Berechtigungen, keine neuen Abhängigkeiten; neue Umgebungsvariable nur `OPENSPEC_KONTEXT_RUHE` (Standard 600 s).

## Test Plan

Tests in `tests/test_herdr_kontext_1178.py` mit nachgebautem `hc`: Leitstand-Label und `blocked` (AC-1, plus Gegenprobe ohne Label), Stand mit Antwort und Labels (AC-2), frischer Stand und Stop im selben Zug (AC-3), `enter`-Fehler mit/ohne SessionStart sowie Exit 9 (AC-4), Neuversuch (AC-5), Text in der Eingabezeile mit Ruhezeit 0 (AC-6), `uebergeben` mit Terminal-ID (AC-7). Bewusst angepasst: `test_after_abort_by_new_input_next_stop_starts_helper_again` und die AC-5-Tests der Vorrunde. Danach Echtlauf auf dem iMac im Leitstand.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echtlauf im Leitstand: Leeren bei offener Entscheidung, Entscheidung bleibt offen und wird wiederholt, kein stiller Stillstand
- [ ] Regressionslauf grün, veröffentlicht; Issue bleibt offen bis zum Beleg im Betrieb
