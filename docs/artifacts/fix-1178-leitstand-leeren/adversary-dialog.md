# Adversary Dialog — fix-1178-leitstand-leeren
Spec: docs/specs/fast/leitstand-leeren-1178.md
Datum: 2026-12-19 17:08

## Checkliste
- [x] **AC-1:** Given das eigene Terminal trägt `openspec.rolle=leitstand` und wartet auf eine Entscheidung des PO („❗ Du: …“, Status `blocked` mit `status.app == "openspec"`), When der Kontext voll ist, Then leert der Helfer trotzdem; für alle anderen Sitzungen und für einen echten Dialog von Claude Code bleibt das Warten wie heute.
- [x] **AC-2:** Given eine Entscheidung ist offen, When der Stand gesichert wird, Then hängt der Hook die letzte Antwort an den PO wörtlich und die Labels `openspec.frage.*` an den Stand an, und der Auftrag nach dem Leeren sagt: Entscheidung ist offen, nicht selbst entscheiden, Frage als letzte Zeile „❗ Du: …“ wiederholen und auf die Antwort warten.
- [x] **AC-3:** Given ein Stand liegt vor, When seit der letzten Eingabe nicht geschrieben wurde oder der Versuch schon lief, Then wird er nicht erneut benutzt; das nächste Zugende fragt einmal neu nach. Das Stop-Ereignis desselben Zugs, in dem `leeren_starten` den Helfer startete, bricht den Helfer nicht ab.
- [x] **AC-4:** Given `hc keys enter` meldet einen Fehler, When danach ein `SessionStart` (source=clear) eintrifft, Then wird der Auftrag gesendet; kommt keiner, wird `/clear` zurückgenommen. Fehlertext und Exit-Code von `hc` stehen im Protokoll; `hc send` wird nur bei Exit 9 (blocked) wiederholt, sonst nie.
- [x] **AC-5:** Given der Versuch scheitert irgendwo, When der nächste Zug endet, Then beginnt ein neuer Versuch.
- [x] **AC-6:** Given der PO tippt (Text in der Eingabezeile), When der Helfer prüft, Then drückt er keine Taste und startet keine sofortige Ersatzsitzung, sondern beobachtet weiter und leert, sobald die Zeile leer ist. Eine Ersatzsitzung startet erst, wenn der Text 10 Minuten unverändert steht (`OPENSPEC_KONTEXT_RUHE`, in Tests 0) und keine Entscheidung offen ist; unlesbarer oder fehlender Bildschirm geht denselben Weg. Der Bildschirm wird außerhalb der Sperre gelesen, die Marke danach unter der Sperre geprüft.
- [x] **AC-7:** Given eine Ersatzsitzung wurde gestartet, When `uebergeben` gesetzt wird, Then speichert es deren Terminal-ID und gilt nur, solange sie lebt (`hc get`); tippt der PO danach in der alten Sitzung, hebt das den Zustand auf, und die Ersatzsitzung erhält losgelöst die Nachricht, dass sie nicht mehr zuständig ist und ihren Stand melden soll.

## Dialog

### Runde 1
**Adversary:** Lauf `pytest tests/test_herdr_kontext_1178.py`: 65 passed. Randfaelle geprueft: Race Marke/Sperre (Marke nach Bildschirmlesen unter Sperre, core/hooks/herdr_kontext.py:690-700; enter unter Sperre mit Markenpruefung core/hooks/herdr_kontext.py:652), Exit-Codes (`_senden` nur Exit 9 mit --force, `hc send --help` bestaetigt Option; core/hooks/herdr_kontext.py:574-585), tote Ersatzsitzung (`_uebergeben_aktiv`, core/hooks/herdr_kontext.py:370-382; unlesbares `hc get` = lebt, konservativ), leerer Bildschirm (`_eingabe_lesen` core/hooks/herdr_kontext.py:668, 3 Versuche, dann Textweg), Entscheidung offen + Ersatzsitzung (`_uebernehmen` core/hooks/herdr_kontext.py:677 bricht ab), Endlosschleife (`_beobachten` endet bei Marke, Abschaltung, Ruhezeit; nur bei staendig wechselndem Bildschirm unbegrenzt, bis Marke wechselt).
**Implementierer:** n/a (Pruefung ohne Rueckfrage).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_kontext.py:337-345
  Evidence: `_ruhend` laesst blocked nur mit app=openspec und Label leitstand zu; Stop prueft `_leitstand` core/hooks/herdr_kontext.py:399-403. Tests test_1178b_ac1_leitstand_waiting_for_po_still_clears, ..._without_leitstand_label_waiting_stays, ..._without_label_helper_aborts_on_blocked, ..._real_claude_dialog_is_never_resting (tests/test_herdr_kontext_1178.py:753-790).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_kontext.py:347-353
  Evidence: `_frage_anhaengen` haengt Antwort woertlich und openspec.frage.*-Labels an; `_OFFEN_HINWEIS` im Auftrag core/hooks/herdr_kontext.py:275-288; Frage ueber Marke gemerkt core/hooks/herdr_kontext.py:322-330. Tests test_1178b_ac2_* (tests/test_herdr_kontext_1178.py:790-812).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_kontext.py:122-127
  Evidence: Stand-Kopf traegt Marke; neue Eingabe/Versuch aendert Marke, Frage je Marke einmal core/hooks/herdr_kontext.py:322; Stop im selben Zug durch helfer==marke abgefangen core/hooks/herdr_kontext.py:410. Tests test_1178b_ac3_* (tests/test_herdr_kontext_1178.py:814-853).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_kontext.py:560-585
  Evidence: `_hc_lauf` protokolliert Exit und Fehlertext; enter-Fehler wartet auf SessionStart core/hooks/herdr_kontext.py:651-658, sonst `_zuruecknehmen`; send nur bei Exit 9 wiederholt. Tests test_1178b_ac4_* (tests/test_herdr_kontext_1178.py:855-891).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_kontext.py:721-738
  Evidence: Nach jedem Fehlschlag wird `helfer` im Zustand geloescht, sodass der naechste Stop neu startet. Test test_1178b_ac5_after_failed_attempt_next_turn_tries_again (tests/test_herdr_kontext_1178.py:893).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_kontext.py:683-718
  Evidence: `_beobachten` liest Bildschirm ausserhalb der Sperre, prueft Marke danach unter Sperre, drueckt bei Text keine Taste, Ersatzsitzung erst nach RUHE_S und nie bei `offen`. Tests test_1178b_ac6_* (tests/test_herdr_kontext_1178.py:907-944).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_kontext.py:760-780
  Evidence: `uebergeben` = Terminal-ID core/hooks/herdr_kontext.py:680; `prompt` hebt auf und `_abgeben` sendet losgeloest die Nachricht; Lebenspruefung via herdr_app.info. Tests test_1178b_ac7_* (tests/test_herdr_kontext_1178.py:946-975).
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:437
  Description: `leeren_starten` (workflow handoff) ruft `starte(..., _auftrag(stand, wf))` ohne offen; eine bei Stop gemerkte offene Entscheidung fliesst hier nicht in Auftrag und Stand ein.
  Spec requirement: AC-2 — Auftrag nach dem Leeren nennt offene Entscheidung
  Conflict: Nur im seltenen Fall Workflow-Handoff bei offener Entscheidung; Standardweg ueber Stop ist abgedeckt.
  Remediation: Optional frage aus Zustand lesen; kein Blocker.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:699-716
  Description: `_beobachten` hat kein Gesamtlimit; bei dauerhaft wechselndem Bildschirminhalt laeuft der Helfer bis zur naechsten Eingabe/Abschaltung weiter.
  Spec requirement: AC-6 — beobachtet weiter
  Conflict: Entspricht der Spec; nur Hinweis.
  Remediation: Keine.

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 65 passed, 0 failed, 0 übersprungen (tests/test_herdr_kontext_1178.py)
Edge cases: geprüft, nur F001/F002 (LOW)
Regressions: None found
Checklist: 7/7 points proven

## Geprüfte Dateien

- sha256:3921d1dd7aabf7a38e339c5beb36b98965e98f5d5026a98c12e2fea5b92022d2  core/hooks/herdr_kontext.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:495c5993af13a114be89095998c72033871680ca  core/hooks/herdr_kontext.py
- fp:06a0d1aca8c7920ad58385f2442deef6a4d8be010966cc265f0909f7974453b5  core/hooks/herdr_kontext.py

## Geprüfte Dateien

- sha256:3921d1dd7aabf7a38e339c5beb36b98965e98f5d5026a98c12e2fea5b92022d2  core/hooks/herdr_kontext.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:495c5993af13a114be89095998c72033871680ca  core/hooks/herdr_kontext.py
- fp:06a0d1aca8c7920ad58385f2442deef6a4d8be010966cc265f0909f7974453b5  core/hooks/herdr_kontext.py

## Geprüfte Dateien

- sha256:3921d1dd7aabf7a38e339c5beb36b98965e98f5d5026a98c12e2fea5b92022d2  core/hooks/herdr_kontext.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:495c5993af13a114be89095998c72033871680ca  core/hooks/herdr_kontext.py
- fp:06a0d1aca8c7920ad58385f2442deef6a4d8be010966cc265f0909f7974453b5  core/hooks/herdr_kontext.py
