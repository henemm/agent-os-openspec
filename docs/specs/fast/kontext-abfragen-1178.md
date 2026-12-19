# Mini-Spec: Echter Bildschirm von `hc attach` zählt nicht als „kein Bildschirm“ (#1178)

## Problem

4.89.1 prüft, ob `hc attach --observe` einen Bildschirm geliefert hat, mit „beginnt mit den
Terminal-Abfragen“. Im Betrieb beginnt aber auch ein gültiger Bildschirm damit (5788 Byte, danach
Inhalt). Folge: Der Helfer brach immer mit „kein Bildschirm“ ab, die Sitzung wurde nie geleert.
Nur die Ablehnung besteht ausschließlich aus den Abfragen (32 Byte).

## Acceptance Criteria

- **AC-1:** Given `hc attach` liefert die Terminal-Abfragen und danach einen echten Bildschirm mit leerer Eingabezeile, When der Helfer prüft, Then wird die Sitzung geleert (kein Abbruch mit „kein Bildschirm“).
- **AC-2:** Given `hc attach` liefert nur die Terminal-Abfragen (Ablehnung) oder nichts, When der Helfer prüft, Then keine Taste, keine Ersatzsitzung, Grund „kein Bildschirm“ im Protokoll.
- **AC-3:** Given die Eingabezeile zeigt nur Claude Codes grauen Vorschlag, When der Helfer prüft, Then gilt sie als leer und die Sitzung wird geleert; nur echter getippter Text löst den Rückfall aus (Test AC-6 und AC-5 aus #1178, unverändert grün).
- **AC-4:** Given eine Ersatzsitzung findet wieder angefangenen Text, When der Helfer greift, Then startet er keine weitere Ersatzsitzung (Test aus 4.89.1, unverändert grün).
- **AC-5:** Given eine Sitzung ohne Workflow (z. B. ein Leitstand), When sie die Schwelle überschreitet, Then leert sie sich genauso; die Tests laufen ohne Workflow.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py`, `tests/test_herdr_kontext_1178.py`, `CHANGELOG.md`, Versionsangaben.
- **Estimated Changes:** ~5 LoC App-Code

## Test Plan

Tests in `tests/test_herdr_kontext_1178.py`: Bildschirm mit vorangestellten Abfragen (AC-1) und
reine Abfragen (AC-2). Danach Echtlauf an einer Wegwerf-Sitzung auf MacBook Pro und iMac.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echtlauf: Wegwerf-Sitzung leert sich selbst und arbeitet weiter
- [ ] Regressionslauf grün, veröffentlicht
