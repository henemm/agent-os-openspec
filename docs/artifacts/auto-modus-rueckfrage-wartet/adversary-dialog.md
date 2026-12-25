# Adversary Dialog — auto-modus-rueckfrage-wartet
Spec: docs/specs/fast/auto-modus-rueckfrage-wartet-1633.md
Datum: 2026-12-25 19:38

## Checkliste
- [x] **AC-1:** Given eine ruhende Sitzung (`done` oder `idle`) mit `openspec.turn=claude`, auf deren Bildschirm „Run anyway?“ steht / When der Leitstand die Sitzung liest / Then meldet er sie sofort als wartend mit dem Grund „wartet auf Erlaubnis des PO“, ohne die 10 Minuten Ruhe abzuwarten. — Beleg: AC-1 bleibt erfuellt: bei turn=claude und "Run anyway?" auf dem Bildschirm wird sofort wartet/grund gesetzt, ohne Ruhefrist.
- [x] **AC-2:** Given dieselbe Sitzung / When die Rückfrage erkannt wird / Then wird `openspec.turn=du` gesetzt, und die Stillstandsmeldung „steht still seit … Min“ erscheint nie für sie. — Beleg: AC-2 bleibt erfuellt: Label `openspec.turn=du` wird gesetzt, Stillstandsmeldung entfaellt.
- [x] **AC-3:** Given die Meldung wurde einmal abgegeben / When der Leitstand erneut liest / Then erscheint sie nicht noch einmal (Entprellung über `status_ms`). — Beleg: AC-3 bleibt erfuellt: Entprellung ueber `c["rueckfrage"]` und `wartet=status_ms`, Test nur_einmal.
- [x] **AC-4:** Given ein Bildschirm ohne „Run anyway?“ / When der Leitstand liest / Then bleibt das bisherige Verhalten (Stillstandsmeldung erst nach der Frist, keine Meldung bei kürzerer Ruhe). — Beleg: AC-4 bleibt erfuellt: ohne "Run anyway?" gibt `_rueckfrage` False zurueck, altes Verhalten.
- [x] **AC-5:** Die Sitzung beantwortet die Rückfrage nie selbst: der Code liest den Bildschirm (`hc read`) und setzt nur das Label, er sendet keine Tasten und keinen Text an das Terminal. — Beleg: AC-5 bleibt erfuellt: im Code kein send/keys

## Dialog

### Runde 1
**Adversary:**
F001-Nachpruefung: `_rueckfrage` liest jetzt ohne `--lines` (nur sichtbarer Bildschirm). Gegenprobe im Scratchpad mit altem Aufruf `--lines 30`: test_f001_nur_sichtbarer_bildschirm scheitert (1 failed, 5 passed). Pytest der vier Dateien: 53 passed.
F001 behoben:
Code reference: core/hooks/leitstand_warten.py:202
F001-Test pinnt den Fix:
Code reference: tests/test_leitstand_rueckfrage_1633.py:82
AC-1 bleibt erfuellt: sofort wartend bei "Run anyway?", ohne Ruhefrist.
Code reference: core/hooks/leitstand_warten.py:204
AC-2 bleibt erfuellt: Label openspec.turn=du wird gesetzt.
Code reference: core/hooks/leitstand_warten.py:209
AC-3 bleibt erfuellt: Entprellung, nur einmal.
Code reference: tests/test_leitstand_rueckfrage_1633.py:57
AC-4 bleibt erfuellt: ohne Frage altes Verhalten.
Code reference: core/hooks/leitstand_warten.py:206
AC-5 bleibt erfuellt: kein send/keys/attach.
Code reference: tests/test_leitstand_rueckfrage_1633.py:79
**Implementierer:** Fix F001 ist umgesetzt, keine Einwaende.

### Runde 2
**Adversary:**
Zweite Probe: unlesbarer Bildschirm faellt auf bisheriges Verhalten zurueck. Keine neuen Befunde; F002/F003 (LOW) akzeptiert.
Code reference: core/hooks/leitstand_warten.py:203
**Implementierer:** Keine Einwaende.

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen, nur Bildschirmtext von hc read.

## Verdict

VERDICT: VERIFIED
F001 behoben, AC-1..AC-5 gelten weiter.
Code reference: core/hooks/leitstand_warten.py:202

## Geprüfte Dateien

- sha256:c3076e7870701e64103ca35d1213c8fb69b3b1a992958eb8df1d63026af4fbca  core/hooks/leitstand_warten.py
- sha256:44b958678a2990e34ff69b7766f24903584621a3ba6e3d38dbd6141ab90776e1  tests/test_leitstand_rueckfrage_1633.py

## Prüfbasis

- base: 1382779248424d0b4be5aa1c25375e5a1c0d40c3
- blob:6af10f14d722c31ebc8016bd405b087756db7c09  core/hooks/leitstand_warten.py
- blob:931bea385f0e226936379fd9fa2c07c3c253a84b  tests/test_leitstand_rueckfrage_1633.py
- fp:2a68178cf178012eb1c311461f46d868915ced5efdfb24a23f27422bebc16de9  core/hooks/leitstand_warten.py
- fp:f9a77e0698f025db5daf05ecd7a8fd39aa6688927e63171644956e3eeb997ce3  tests/test_leitstand_rueckfrage_1633.py

## Geprüfte Dateien

- sha256:c3076e7870701e64103ca35d1213c8fb69b3b1a992958eb8df1d63026af4fbca  core/hooks/leitstand_warten.py
- sha256:44b958678a2990e34ff69b7766f24903584621a3ba6e3d38dbd6141ab90776e1  tests/test_leitstand_rueckfrage_1633.py

## Prüfbasis

- base: 1382779248424d0b4be5aa1c25375e5a1c0d40c3
- blob:6af10f14d722c31ebc8016bd405b087756db7c09  core/hooks/leitstand_warten.py
- blob:931bea385f0e226936379fd9fa2c07c3c253a84b  tests/test_leitstand_rueckfrage_1633.py
- fp:2a68178cf178012eb1c311461f46d868915ced5efdfb24a23f27422bebc16de9  core/hooks/leitstand_warten.py
- fp:f9a77e0698f025db5daf05ecd7a8fd39aa6688927e63171644956e3eeb997ce3  tests/test_leitstand_rueckfrage_1633.py
