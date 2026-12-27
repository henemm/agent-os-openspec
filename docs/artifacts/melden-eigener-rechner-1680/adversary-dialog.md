# Adversary Dialog — melden-eigener-rechner-1680
Spec: docs/specs/fast/melden-eigener-kurzname-1680.md
Datum: 2026-12-27 01:49

## Checkliste
- [x] **AC-1:** Given die Adresse `imac/t1t` auf einem Rechner mit Namen `imacm4`, bei dem weder hc noch leitstand.json `imac` kennen / When `senden` laeuft / Then wird lokal per `hc send t1t` zugestellt (Grund `lokal`). — Beleg: Code reference: core/hooks/melden.py:72
- [x] **AC-2:** Given ein Praefix, der kuerzer als 3 Zeichen ist oder kein Namensanfang eines eigenen Namens ist (`im`, `macbook-pro`) / When `senden` laeuft / Then bleibt es bei "nicht erreichbar". — Beleg: Code reference: core/hooks/melden.py:72
- [x] **AC-3:** Given ein Rechner `imac`, den leitstand.json oder hc kennt / When `senden` laeuft / Then geht die Meldung ueber diesen Weg (`ssh imac` bzw. `hc`), nie ueber die Namensanfang-Vermutung. — Beleg: Code reference: core/hooks/melden.py:72

## Dialog

### Runde 1
**Adversary:** AC-1: Beweis, dass imac/t1t auf imacm4 lokal zugestellt wird. Probe mit gemockten Namen {imacm4}, hc ohne Treffer, keine SSH-Ziele.
**Implementierer:** pytest tests/test_melden_1593.py: 18 passed (inkl. test_1680_kurzname_als_anfang_des_eigenen_namens). Probe: imac/t1 -> lokal send t1; IMAC/t1 (Grossschreibung) -> lokal; imacm/t1 -> lokal.
Code reference: core/hooks/melden.py:72

### Runde 2
**Adversary:** AC-2 und Fehlzustellung: Praefix mac, imacm4x (laenger als Name), im, i, macbook-pro. AC-3: bekannter Rechner hat Vorrang, kein Fallback bei Fehlschlag.
**Implementierer:** Probe: mac/t1, imacm4x/t1, im/t1, i/t1 -> False, keine Aufrufe. (`mac` hat 3 Zeichen, ist aber kein Anfang von imacm4.) Fallback steht hinter `if not wege`: bei hc-Treffer oder SSH-Ziel ist wege gefuellt, Namensanfang wird nie erreicht (test_1680_echter_fremder_rechner_vor_namensanfang: ssh imac). Fehlschlag eines bekannten Wegs faellt nicht auf lokal zurueck. Restrisiko (LOW, spec-konform): ein nur zeitweise nicht erreichbarer SSH-Rechner, dessen Name Anfang des eigenen Namens ist, wuerde lokal zugestellt.
Code reference: core/hooks/melden.py:72-74

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1..3 bewiesen durch Tests (18 passed) und Probeaufrufe; Restrisiko LOW (Spec-Klarstellung: kurzzeitig unerreichbarer SSH-Rechner mit Namensanfang-Name).

## Geprüfte Dateien

- sha256:9e996c2a4dc5b26929ead48ef8f57a781fc0337f975c762979839c889184451f  core/hooks/melden.py

## Prüfbasis

- base: 0c2bd2e61f9f713dbf2bcb8f226d853e727b6c33
- blob:1630f2e47557ea498ff989b93addfd516b969078  core/hooks/melden.py
- fp:86bef0fbb9653c27700ddfc6fa3b8536102c6db050f31fda3d24227d496123e4  core/hooks/melden.py
