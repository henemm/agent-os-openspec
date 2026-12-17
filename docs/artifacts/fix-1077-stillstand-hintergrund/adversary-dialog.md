# Adversary Dialog — fix-1077-stillstand-hintergrund
Spec: docs/specs/fast/fix-1077-stillstand-hintergrund.md
Datum: 2026-12-17 21:03

## Checkliste
- [x] **AC-1:** Eine Sitzung in `phase8_complete` mit `done` oder `idle` und laufendem Hintergrundbefehl löst innerhalb von 180 Minuten auch nach 15 Minuten keine Stillstandsmeldung aus.
- [x] **AC-2:** Eine Sitzung in `phase8_complete` mit gefülltem Wartevermerk oder Status `working` löst innerhalb von 180 Minuten keine Stillstandsmeldung aus.
- [x] **AC-3:** Eine Sitzung in `phase8_complete` mit `wartet_bis` in der Zukunft löst keine Stillstandsmeldung aus, auch wenn sie länger als 180 Minuten unverändert ist.
- [x] **AC-4:** Ohne Hintergrundbefehl, Wartevermerk, `working` oder künftige Frist wird Stillstand wie bisher nach 15 Minuten gemeldet; eine abgelaufene Frist zählt nicht.
- [x] **AC-5:** Bleiben Hintergrundbefehl oder Wartevermerk länger als 180 Minuten unverändert, wird nach den weiteren 15 Minuten Stillstand gemeldet.
- [x] **AC-6:** Eine Sitzung vor `phase8_complete` mit `done` oder `idle` und laufendem Hintergrundbefehl löst auch nach 15 Minuten keine Stillstandsmeldung aus.

## Dialog

### Runde 1
**Adversary:** Beweis je AC gefordert. Gegenprobe mit dem Stand ohne Fix: neue Testdatei 8 failed, 8 passed; mit Fix `tests/test_dirigent*.py` 1035 passed, 20 skipped.
- AC-1 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:92
- AC-2 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:93
- AC-3 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:89
- AC-4 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:95
- AC-5 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:94
- AC-6 CONFIRMED.
Code reference: core/hooks/dirigent_po.py:87
**Implementierer:** Belege stammen aus Läufen des Prüfers; keine Codeänderung.

### Runde 2
**Adversary:** Echte Kette `_ist` -> `_seit` -> `stillstand` im Minutentakt. Erste Meldung: ohne Merkmale Minute 15; Hintergrund, Vermerk, `working` Minute 196; Frist +220 Minute 235; Hintergrundende bei Minute 60 -> Minute 75. Datenfluss: core/hooks/dirigent.py:564, core/hooks/dirigent.py:621, core/hooks/dirigent_dienst.py:763.
- F001 LOW (core/hooks/dirigent.py:556): ein fehlgeschlagener Bildschirm-Lesevorgang setzt `seit` zurück, die 180 Minuten beginnen neu. Bestehendes Verhalten aus #967.
- F002 LOW (core/hooks/dirigent_po.py:92): nach abgelaufener Frist hält ein Vermerk bis 180 Minuten still.
- F003 LOW (core/hooks/dirigent_po.py:87): Phase 8 mit offener Rückfrage und Vermerk bleibt bis gut 3 Stunden ohne Meldung.
**Implementierer:** F002 und F003 entsprechen der freigegebenen Spec. F001 liegt außerhalb des Scopes und wird als eigene Aufgabe festgehalten.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert; vom Prüfer von Hand ermittelt:

| Feld | Schreibstelle | Test |
|---|---|---|
| `hintergrund` | core/hooks/dirigent.py:622 | `test_ac1_*`; Weg über `_lesedaten` in der Probe |
| `wartet`, `wartet_bis` | core/hooks/herdr_bridge.py:316 -> core/hooks/dirigent.py:620 | `test_ac2_*`, `test_ac3_*` |
| `seit` | core/hooks/dirigent.py:564 | `test_ac5_*`; Kette in der Probe |
| `phase` | core/hooks/dirigent.py:617 | tests/test_dirigent.py:473 |

## Verdict

**VERIFIED**

## Geprüfte Dateien

- sha256:071eb7f6671b04afa0861ec5537de4cd2aa493d5dc7c07ad05930c4860dbd055  core/hooks/dirigent_po.py

## Prüfbasis

- base: 96b0c68b5809378ab4a7bbc95ee8c76caf94790f
- blob:a63b84c695d77c0619575caac6f159e9386d6b0a  core/hooks/dirigent_po.py
- fp:d32f8dd8ec6faf7511199be2db858e2c580c84dcc9d17265981b9ee8fd31a07a  core/hooks/dirigent_po.py
