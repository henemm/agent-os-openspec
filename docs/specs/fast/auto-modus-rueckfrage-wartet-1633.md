# Mini-Spec: Rückfrage „Run anyway?“ des Auto-Modus gilt als Warten auf den PO (#1633)

Befund (henemm-infra#837): Hält der Auto-Modus einen Aufruf an, zeigt Claude Code „Run anyway?“.
Nur der PO darf sie beantworten. `hc get` meldet dabei `done`, `openspec.turn` bleibt `claude`;
der Leitstand meldet nach 10 Min „steht still“ und könnte die Sitzung anschreiben.
Änderung in `core/hooks/leitstand_warten.py` (`_stillstand`).

## Acceptance Criteria
- **AC-1:** Given eine ruhende Sitzung (`done` oder `idle`) mit `openspec.turn=claude`, auf deren
  Bildschirm „Run anyway?“ steht / When der Leitstand die Sitzung liest / Then meldet er sie sofort
  als wartend mit dem Grund „wartet auf Erlaubnis des PO“, ohne die 10 Minuten Ruhe abzuwarten.
- **AC-2:** Given dieselbe Sitzung / When die Rückfrage erkannt wird / Then wird `openspec.turn=du`
  gesetzt, und die Stillstandsmeldung „steht still seit … Min“ erscheint nie für sie.
- **AC-3:** Given die Meldung wurde einmal abgegeben / When der Leitstand erneut liest / Then
  erscheint sie nicht noch einmal (Entprellung über `status_ms`).
- **AC-4:** Given ein Bildschirm ohne „Run anyway?“ / When der Leitstand liest / Then bleibt das
  bisherige Verhalten (Stillstandsmeldung erst nach der Frist, keine Meldung bei kürzerer Ruhe).
- **AC-5:** Die Sitzung beantwortet die Rückfrage nie selbst: der Code liest den Bildschirm
  (`hc read`) und setzt nur das Label, er sendet keine Tasten und keinen Text an das Terminal.

## Scope
Eine Datei App-Code: `core/hooks/leitstand_warten.py` (ca. 25 Zeilen); ein neuer Testfile. Keine neue
Abhängigkeit, keine Config- oder Berechtigungsänderung.

## Definition of Done
- [ ] Neuer Test erst rot, dann grün; `tests/test_selbst_clear_1613.py` und `tests/test_leitstand_warten_*.py` grün
- [ ] Notizdatei `changes/1633-rueckfrage-wartet.md`, Version veröffentlicht, Issue geschlossen

## Test Plan
Nachgebauter `hc`-Aufruf (`_hc`/`_hc_text` per monkeypatch): `ls`, `get` (done, turn=claude), `read`
mit Bildschirmtext inkl. „Run anyway?“; geprüft werden Meldezeile, gesetztes Label, Entprellung,
und der Fall ohne Rückfrage.

## Was darf sich nicht ändern
- Meldungen für `blocked`-Sitzungen und der Stillstand aus #1613 (AC-5/AC-6 in
  `tests/test_selbst_clear_1613.py`) bleiben unverändert.

## Manuelle Test-Schritte
Keine; automatisierte Tests in `tests/test_leitstand_rueckfrage_1633.py` mit nachgebautem Bildschirm.

## Inline-Test
- [ ] Rückfrage am Bildschirm → sofortige Meldung mit „Erlaubnis des PO“, Label `openspec.turn=du`
- [ ] zweiter Lesegang meldet nichts; ohne Rückfrage unverändertes Verhalten
