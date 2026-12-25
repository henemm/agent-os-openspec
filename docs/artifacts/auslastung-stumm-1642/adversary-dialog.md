# Adversary Dialog — auslastung-stumm-1642
Spec: docs/specs/fast/auslastung-stumm-1642.md
Datum: 2026-12-25 23:26

## Checkliste
- [x] **AC-1:** Gleiche startbare Menge wie bei der letzten Prüfung: keine Meldung; neues Ticket: Meldung. — Beleg: Leere Menge bleibt stumm
- [x] **AC-2:** Epics und Tickets mit Sitzung (`#N` im Namen) zählen nicht zur Menge; ohne lesbares `gh` ist die Signatur `None` (wecken). — Beleg: 59 passed
- [x] **AC-3:** Nach SessionStart mit gespeicherter, jüngerer Prüfzeit ist die Prüfung nicht sofort fällig. — Beleg: 59 passed
- [x] **AC-4:** Tests grün, bestehende Leitstand-Tests unverändert grün. — Beleg: 59 passed

## Dialog

### Runde 1
**Adversary:** Testlauf `pytest tests/test_leitstand_auslasten_1560.py tests/test_leitstand_warten_1209.py -n 4`: 59 passed. AC-4 belegt. AC-3: Test test_1642_neuladen_setzt_frist_nicht_zurueck und Code `_letzte_pruefung` (SessionStart -> `_pruef_laden`) belegen, dass die gespeicherte Zeit gilt. AC-2: Signaturtest ohne Epics/belegte Tickets, ohne gh -> None, belegt.
**Implementierer:** (keine Antwort)

### Runde 2
**Adversary:** Gezielter Angriff auf leere Menge: `_pruef_speichern(p,1.0,'')` schreibt '1.0\n'; `_sig_laden` liefert dann None (`z[1]` leer -> None). Bei null startbaren Tickets (der Kernfall des Issues) ist sig_alt nie gleich "" -> `sig == sig_alt` nie wahr -> Wecken alle 30 Minuten wie vorher. AC-1 fuer leere Menge DISPROVEN; Tests decken nur nichtleere Menge ab. Altes Ein-Zeilen-Format: `_sig_laden` -> None, `_pruef_laden` -> Zeit, sauber (ok). Meldung durch Wartezeile: sig bleibt None, sig_alt bleibt erhalten, ok. gh-Haenger: timeout=30 -> SubprocessError -> None, ok.
**Implementierer:** (keine Antwort)

### Runde 3
**Adversary:** Nachpruefung F001: `_sig_laden` (Zeile 527) gibt bei leerer Zeile 2 jetzt "" zurueck, bei fehlender Zeile 2 None. Direkt geprueft: Speichern mit "" -> '1.0\n' -> Laden ''; Ein-Zeilen-Format '5.0' -> None. Lauf 61 passed. Leere Menge bleibt stumm (sig "" == sig_alt ""). F001 behoben.
**Implementierer:** F001 behoben.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Finding:
  ID: F001
  Severity: HIGH
  Category: edge_case
  Code reference: core/hooks/leitstand_warten.py:527
  Description: _sig_laden gibt bei leerer zweiter Zeile None zurueck; eine leere startbare Menge (Signatur "") wird so nie als gleich erkannt.
  Spec requirement: AC-1 — gleiche startbare Menge: keine Meldung
  Conflict: Bei null startbaren Tickets (Hauptfall) weckt die Pruefung weiter alle 30 Minuten.
  Remediation: Signatur nie leer speichern (z. B. Praefix/Marker wie "-" oder "[]"), oder Zeilenanzahl statt Leerheit pruefen.

Confirmation:
  AC: AC-2
  Code reference: core/hooks/leitstand_warten.py:540
  Evidence: startbar_signatur filtert Epics und #N-Sitzungen, None ohne gh.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/leitstand_warten.py:634
  Evidence: SessionStart nutzt gespeicherte Zeit.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_leitstand_auslasten_1560.py:255
  Evidence: 59 passed.
  Status: CONFIRMED

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:4a339472aecce2b18ca427a4d4d0c4a2acee49009205d0097acfd1484fbe3629  core/hooks/leitstand_warten.py
- sha256:b59b210ec188cd8e597893e829845768cfd69a1e5ae0ea37f31f78702ba82e90  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 4bf2990da93a7c8766aae48e8f2e69bb7bbd7cf0
- blob:2be469d10668c99850ead58a6ccf5fd8396d0793  core/hooks/leitstand_warten.py
- blob:925ea061c07f628dc9cbfcde409aaba510e38127  tests/test_leitstand_auslasten_1560.py
- fp:1a6bf1f40206a0b49e486e0855454f5ceb3b38957e4949be16be4431e135b98d  core/hooks/leitstand_warten.py
- fp:47e74e359f77f2c9ee4f67f547df9cf49df6d4dfb5ab48e0dd3ca047fd2e8c3b  tests/test_leitstand_auslasten_1560.py

## Geprüfte Dateien

- sha256:db32db2336115c11d2f8338337528f7311d75fa799064e35cbac3596302f770b  core/hooks/leitstand_warten.py
- sha256:8acc2597b94490fc1e61e5bdf98d91e99809934663073af5785a1e3ab434c33a  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 4bf2990da93a7c8766aae48e8f2e69bb7bbd7cf0
- blob:55dc969f91e0c60797dd4c06ddf073e2ae99a45b  core/hooks/leitstand_warten.py
- blob:b6c2617b9761b92e72a95a8087152771629c5b2b  tests/test_leitstand_auslasten_1560.py
- fp:2ec2702a3491f517dcc2da0f98a68d87270b12147a264b8290954efe1aefeb7f  core/hooks/leitstand_warten.py
- fp:769204024f84d86ec54771da5eb275d8a02167f51dd5f96aaadf90e3fa0294a3  tests/test_leitstand_auslasten_1560.py

## Geprüfte Dateien

- sha256:db32db2336115c11d2f8338337528f7311d75fa799064e35cbac3596302f770b  core/hooks/leitstand_warten.py
- sha256:8acc2597b94490fc1e61e5bdf98d91e99809934663073af5785a1e3ab434c33a  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 4bf2990da93a7c8766aae48e8f2e69bb7bbd7cf0
- blob:55dc969f91e0c60797dd4c06ddf073e2ae99a45b  core/hooks/leitstand_warten.py
- blob:b6c2617b9761b92e72a95a8087152771629c5b2b  tests/test_leitstand_auslasten_1560.py
- fp:2ec2702a3491f517dcc2da0f98a68d87270b12147a264b8290954efe1aefeb7f  core/hooks/leitstand_warten.py
- fp:769204024f84d86ec54771da5eb275d8a02167f51dd5f96aaadf90e3fa0294a3  tests/test_leitstand_auslasten_1560.py

## Geprüfte Dateien

- sha256:db32db2336115c11d2f8338337528f7311d75fa799064e35cbac3596302f770b  core/hooks/leitstand_warten.py
- sha256:8acc2597b94490fc1e61e5bdf98d91e99809934663073af5785a1e3ab434c33a  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 4bf2990da93a7c8766aae48e8f2e69bb7bbd7cf0
- blob:55dc969f91e0c60797dd4c06ddf073e2ae99a45b  core/hooks/leitstand_warten.py
- blob:b6c2617b9761b92e72a95a8087152771629c5b2b  tests/test_leitstand_auslasten_1560.py
- fp:2ec2702a3491f517dcc2da0f98a68d87270b12147a264b8290954efe1aefeb7f  core/hooks/leitstand_warten.py
- fp:769204024f84d86ec54771da5eb275d8a02167f51dd5f96aaadf90e3fa0294a3  tests/test_leitstand_auslasten_1560.py
