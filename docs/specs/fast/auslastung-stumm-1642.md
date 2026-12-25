# Mini-Spec: auslastung-stumm-1642 (Issue #1642)

Die Auslastungsprüfung (#1560) weckt den Leitstand alle 30 Minuten, auch wenn kein Ticket
startbar ist, und jedes Neuladen der Plugins macht sie sofort wieder fällig. Jede leere
Prüfung kostet einen Zug.

## Scope

- In: `core/hooks/leitstand_warten.py`, Tests in `tests/test_leitstand_auslasten_1560.py`,
  `docs/bedienung.md`, Notizdatei `changes/1642-auslastung-stumm.md`.
- Out: Wartemeldungen, Soll, Frist, `leitstand.md`.

## Was ändert sich

- Bei fälliger Prüfung ohne Meldung wird die Signatur der startbaren Tickets gebildet (offene
  Issues ohne Label `epic`, ohne Sitzung, deren Name `#N` nennt) und mit der Signatur der
  letzten Prüfung verglichen (Zeile 2 der `.pruefung`-Datei). Gleich: stumm, Frist beginnt neu.
  Verschieden oder `gh` nicht lesbar: wie bisher wecken.
- SessionStart nutzt die gespeicherte Prüfzeit statt sie zu verwerfen; ohne gespeicherte Zeit
  bleibt die erste Prüfung sofort fällig.

## Was darf sich nicht ändern

Wartemeldungen, Auslastungszeile, Soll, Frist, Format der Zeit (Zeile 1 der Datei).

## Acceptance Criteria

- **AC-1:** Gleiche startbare Menge wie bei der letzten Prüfung: keine Meldung; neues Ticket:
  Meldung.
- **AC-2:** Epics und Tickets mit Sitzung (`#N` im Namen) zählen nicht zur Menge; ohne lesbares
  `gh` ist die Signatur `None` (wecken).
- **AC-3:** Nach SessionStart mit gespeicherter, jüngerer Prüfzeit ist die Prüfung nicht sofort
  fällig.
- **AC-4:** Tests grün, bestehende Leitstand-Tests unverändert grün.

## Test Plan

- [ ] Hook-Lauf mit Fake-`hc` und Fake-`gh`: gleiche Menge stumm, neues Ticket weckt.
- [ ] Unit: Signatur ohne Epics und ohne belegte Tickets; ohne `gh` None.
- [ ] Hook-Lauf: SessionStart mit jüngerer gespeicherter Prüfzeit weckt nicht.

## Definition of Done

- AC-1 bis AC-4 erfüllt, Notizdatei vorhanden, Version veröffentlicht, Issue #1642 geschlossen.
