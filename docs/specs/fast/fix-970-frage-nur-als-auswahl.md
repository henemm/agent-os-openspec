# Mini-Spec: Fragesitzungen fragen den PO nur als Auswahlfrage (#970, zweite Nacharbeit)

## Problem

Der Auftrag jeder Fragesitzung endet mit „entscheide oder frage den PO“. Die Vorgabe AskUserQuestion steht
nur bei `abnahme_po`, `epic_po`, `stillstand` und im dritten Anlauf. Sitzungen der übrigen Arten fragen als
Freitext, werden nicht als wartend erkannt und nach 30 Minuten geschlossen: Die Frage verschwindet, ein
Anlauf ist verbraucht (Abnahme-Befund in #970, 16.12.).

## Änderung

Nur `auftrag_text` in `core/hooks/dirigent_stoerung.py`: Der gemeinsame Satz schreibt für alle Arten und ab
Anlauf 1 vor, den PO nur per AskUserQuestion zu fragen, nie als Freitext; das gilt auch für die Bitte um ein
Freigabe-Wort (approved, override). Der Satz steht vor dem Anlauf-Text.

Verworfen: Freitext-Fragen am Bildschirm erkennen. Das bleibt unzuverlässig, der Status `blocked` ist eindeutig.

## Acceptance Criteria

- **AC-1:** Im ersten Anlauf verlangt der Auftrag jeder Störungsart, auch einer unbekannten, den PO nur per AskUserQuestion und nie als Freitext zu fragen.
- **AC-2:** Der Auftrag sagt ausdrücklich, dass auch die Bitte um ein Freigabe-Wort (approved, override) als Auswahlfrage gestellt wird.
- **AC-3:** Die Vorgabe steht vor dem Anlauf-Text, sodass Folgeaufträge ab Anlauf 2 sie ebenfalls enthalten und der Anlauf-Text unverändert bleibt.
- **AC-4:** Der Auftrag bleibt eine einzige Zeile und nennt weiterhin Issue, Beleg und erwartete Entscheidung der jeweiligen Störungsart.

## Scope

`core/hooks/dirigent_stoerung.py`, Tests in `tests/test_dirigent_fragesitzung_970.py`, CHANGELOG und
Versionsnummer. App-Code unter 10 Zeilen.

## Test Plan

Neue Tests in `tests/test_dirigent_fragesitzung_970.py` über `auftrag_text` für alle Arten aus `ENTSCHEIDUNG`
und eine unbekannte Art, zuerst rot. Die bestehenden Dirigent-Tests laufen mit.

## Nachweis nach Auslieferung

Ein echter `melden_haenger`-Fall mit PO-Frage steht im ersten Anlauf auf `blocked` und bleibt länger als
30 Minuten offen; Beleg in #970.

## Definition of Done

Alle AC durch Tests belegt, Testlauf grün, ausgeliefert, Nachweis nach Auslieferung in #970 kommentiert.
