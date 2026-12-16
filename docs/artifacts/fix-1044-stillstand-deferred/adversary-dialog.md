# Adversary Dialog — fix-1044-stillstand-deferred
Spec: docs/specs/fast/fix-1044-stillstand-deferred.md
Datum: 2026-12-16 21:33

## Checkliste
- [x] **AC-1:** Sind alle nicht erledigten Soll-Einträge zurückgestellt, entsteht kein Stillstand.
- [x] **AC-2:** Gibt es daneben ein offenes, nicht zurückgestelltes Teil, wird Stillstand weiter gemeldet.

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt gefordert: greift die Bedingung im ganzen Dienstlauf, ohne die Meldung bei offenen Teilen zu schlucken?
**Implementierer:** RED (red.txt): AC-1 schlug vor dem Fix fehl (Fragesitzung trotz nur Zurückgestelltem). Jetzt grün, alle Dirigent-Tests 697 passed, 6 skipped.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_po.py:47
  Evidence: `_steht` liefert False, wenn jeder Eintrag erledigt oder `status:deferred` ist; `test_ac1_...` grün, vorher rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_po.py:48
  Evidence: `all(...)` wird durch ein offenes, nicht zurückgestelltes Teil falsch, die übrigen Prüfungen bleiben; `test_ac2_...` grün (genau eine Fragesitzung).
  Status: CONFIRMED

### Runde 2
**Adversary:** Angriffe: leeres Soll, `labels` fehlt/None, ähnliches Label `status:deferred-x`, geschlossen ohne Abnahme neben Zurückgestelltem, fremde Teile (Epic), Nachfolger hinter zurückgestelltem Vorgänger, Zurückstellen nach bereits gemeldetem Stillstand, Aufheben der Zurückstellung.
**Implementierer:** Eigene Sonden (Scratchpad, 3 passed): alle Fälle wie erwartet. Nach dem Zurückstellen keine neue Meldung; die offene Störung verschwindet, sobald die Fragesitzung idle ist (bei `working` bleibt sie, allgemeines Verhalten). Nach dem Aufheben läuft die 15-Minuten-Uhr neu, dann genau eine neue Meldung. Ein offener Nachfolger eines zurückgestellten Glieds meldet weiter (entspricht AC-2 wörtlich).

F001 (in Runde 2 offen, jetzt geklärt): Der macOS-Volllauf hatte 15 Ausfälle in tests/test_volllauf_sperre_1033.py. Kein Fehler dieser Änderung.

Code reference: core/hooks/volllauf_sperre.py:153

- Die Sperre gibt es nur unter Linux; dieselbe Datei scheitert auf unverändertem HEAD auch auf macOS. Erfasst als #1045 (offen).
- Linux-Volllauf mit diesem Arbeitsstand (Beleg linux-volllauf.txt, von der Hauptsitzung auf dem Server erzeugt): 6463 passed, 10 skipped, 0 failed. Die Gesamtzahl 6473 stimmt mit dem eigenen macOS-Lauf überein.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**
AC-1 und AC-2 bewiesen (2/2), keine Regression gefunden.
Tests: 6463 passed, 0 failed, 10 übersprungen (Linux, Volllauf). macOS: 15 vorbestehende Ausfälle (#1045).

## Geprüfte Dateien

- sha256:705a3747228ee086378343341c6da0185d4ca794c55e5d5d27812a1e9a792a14  core/hooks/dirigent_po.py
- sha256:cfd03ab6448b0c377093ab70d3e1e9ca54da902432e4440eb8ffc7f63dd9ac3b  core/hooks/volllauf_sperre.py

## Prüfbasis

- base: 8475814617907901b37b1e5194e7822d1eb14774
- blob:aaa3bf122dfa033e5357c3da9adc9ae73b81d23a  core/hooks/dirigent_po.py
- blob:1d1110b52376e42a5d5e7468021275c101b60110  core/hooks/volllauf_sperre.py
- fp:826a69e024664505ed00d15b7a0604946b7a542d5e6cab8f8a09406ae80a75f5  core/hooks/dirigent_po.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/volllauf_sperre.py
