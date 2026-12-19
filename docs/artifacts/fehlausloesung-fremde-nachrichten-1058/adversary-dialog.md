# Adversary Dialog — fehlausloesung-fremde-nachrichten-1058
Spec: docs/specs/fast/fremde-nachrichten-sperre-1058.md
Datum: 2026-12-19 08:23

## Checkliste
- [x] **AC-1:** Eine Nachricht mit `<cross-session-message from="x">Danke fürs Anhalten</cross-session-message>` setzt den Stop-Lock nicht.
- [x] **AC-2:** Dieselbe Nachricht in der Form `<hc from="t3 lead">Danke fürs Anhalten</hc>` setzt den Stop-Lock nicht.
- [x] **AC-3:** Bei vom PO gesetztem Stop-Lock löst eine Nachricht beider Formen mit „weiter“ ihn nicht; er bleibt an.
- [x] **AC-4:** Tippt der PO selbst „stop“ bzw. „weiter“ als reine Zeile, wirkt es wie bisher (Lock an bzw. aus).
- [x] **AC-5:** Eine Nachricht beider Formen mit „approved“ setzt keine Spec-Freigabe.

## Dialog

### Runde 1
**Adversary:** AC-1/2/3/5 PROVEN: Marker core/hooks/phase_listener.py:62-63, Frühausstieg in `_is_notification_turn` und main; 9 neue + 139 Bestandstests grün. AC-4 PROVEN: reine Zeile stop/weiter bleibt wirksam (Probe `_is_notification_turn`=False).
F001 (LOW, edge_case): Prüfung ist „enthält“; PO-„stop“ im selben Turn wie eine fremde Nachricht wird verschluckt. F002 (LOW, edge_case): `<hc  from=` mit doppeltem Leerzeichen nicht erkannt.
Code reference: core/hooks/phase_listener.py:187
Code reference: core/hooks/phase_listener.py:675
**Implementierer:** F001 entspricht der freigegebenen Spec („Beginnt oder enthält“, wie `<task-notification>`); Rest-Grenze wird im Issue #1058 vermerkt, Spec-Freeze verbietet Nachführung. F002: herdr gibt die Form fest aus, keine Umgehungsabwehr (Leitlinie Flow vor Abwehr); kein Fix.

### Runde 2
**Adversary:** Groß-/Kleinschreibung geprüft (`<HC FROM=`, `<Cross-Session-Message`): erkannt, da beide Seiten kleingeschrieben werden. Keine Regression am Code, nur 2 Marker-Zeilen plus CHANGELOG.
Code reference: core/hooks/phase_listener.py:187
**Implementierer:** Keine weiteren Änderungen nötig.

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus Fremdquellen; reine Marker-Liste.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:7911775b5c3852dc465d7f060c2ac61019b9048c2cd5f4f824aca3a77712c878  core/hooks/phase_listener.py

## Prüfbasis

- base: 9056a964ba9f5206a526a98d15b1a3f62d2c5efa
- blob:6fc9e32d4747c3be9c574b20e1129db14fe41698  core/hooks/phase_listener.py
- fp:9718d4def44b1c79dfdba480d5f7993b9265502a26ce5dcaaa8066ecf031b2c8  core/hooks/phase_listener.py

## Geprüfte Dateien

- sha256:7911775b5c3852dc465d7f060c2ac61019b9048c2cd5f4f824aca3a77712c878  core/hooks/phase_listener.py

## Prüfbasis

- base: 9056a964ba9f5206a526a98d15b1a3f62d2c5efa
- blob:6fc9e32d4747c3be9c574b20e1129db14fe41698  core/hooks/phase_listener.py
- fp:9718d4def44b1c79dfdba480d5f7993b9265502a26ce5dcaaa8066ecf031b2c8  core/hooks/phase_listener.py

## Geprüfte Dateien

- sha256:7911775b5c3852dc465d7f060c2ac61019b9048c2cd5f4f824aca3a77712c878  core/hooks/phase_listener.py

## Prüfbasis

- base: 9056a964ba9f5206a526a98d15b1a3f62d2c5efa
- blob:6fc9e32d4747c3be9c574b20e1129db14fe41698  core/hooks/phase_listener.py
- fp:9718d4def44b1c79dfdba480d5f7993b9265502a26ce5dcaaa8066ecf031b2c8  core/hooks/phase_listener.py
