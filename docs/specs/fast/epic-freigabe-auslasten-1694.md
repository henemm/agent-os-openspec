# Mini-Spec: epic-freigabe-auslasten-1694 (Issue #1694)

PO-Regel vom 27.12.2026 (henemm-infra#996): Freie Plätze werden aktiv gefüllt, aber nur mit
Teilen von Epics, die der PO freigegeben hat (Label `epic:freigegeben`). Ohne Epic-Freigabe
gibt es nur den direkten PO-Auftrag und die Behebung eines laufenden Ausfalls. Teile, die
Claude nach der Freigabe selbst an ein Epic hängt, ruhen bis zum Ja des PO.

## Scope

- In: Abschnitt „Auslasten“ und „Ortsregel“ in `core/agents/leitstand.md`; die Menge der
  startbaren Tickets (`startbar_signatur`), der Weckentscheid und die Auslastungszeile in
  `core/hooks/leitstand_warten.py`; Tests; Anleitung `docs/bedienung.md` bzw. `docs/dirigent.md`.
- Out: Anlegen von Epics, Freigabe-Oberfläche, Cockpit-Anzeige.

## Was ändert sich

- Startbar ist nur ein offenes Issue ohne Sitzung, dessen Epic (`parent_issue_url`) das Label
  `epic:freigegeben` trägt; Epics selbst und Teile mit Label `ruht` zählen nicht.
- Die Auslastungsprüfung weckt den Leitstand nur, wenn die Menge nicht leer ist.
- Die Auslastungszeile der Wartemeldung nennt die startbaren Teile oder „kein Teil eines
  freigegebenen Epics startbar, nichts zu füllen“.
- `leitstand.md`: „nicht startbar, weil …“ um „kein Teil eines freigegebenen Epics“ ergänzt;
  Ausnahmen (direkter PO-Auftrag, laufender Ausfall) und die Ruhe-Regel genannt.

## Acceptance Criteria

- **AC-1:** `startbar_signatur` liefert nur offene Nicht-Epic-Issues ohne Sitzung und ohne Label
  `ruht`, deren Epic das Label `epic:freigegeben` trägt; ohne freigegebenes Epic ist das Ergebnis leer.
- **AC-2:** Fällige Auslastungsprüfung unter Soll mit startbaren Teilen weckt den Leitstand; ohne
  freigegebenes Epic (leere Menge) weckt sie nicht.
- **AC-3:** Die Auslastungszeile jeder Wartemeldung nennt die startbaren Teile freigegebener Epics
  bzw. dass keiner startbar ist; das Präfix „Auslastung: bauend x von y“ bleibt.
- **AC-4:** `leitstand.md` Abschnitt „Auslasten“ nennt `epic:freigegeben`, die Ausnahmen direkter
  PO-Auftrag und laufender Ausfall, die Ruhe-Regel (`ruht`) und „kein Teil eines freigegebenen Epics“.
  Zusätzlich: der Leitstand ordnet jedes neue Issue beim Anlegen einem Epic zu; ein Teil, das Claude
  nach der Freigabe selbst an ein freigegebenes Epic hängt, bekommt sofort das Label `ruht`, das erst
  nach dem Ja des PO entfernt wird (Wortlaut des Ja als Kommentar am Teil festhalten). Das Label `ruht`
  existiert im Repo.
- **AC-5:** Die Anleitung `docs/bedienung.md` beschreibt die Regel für den Wecktext der Auslastungsprüfung.

## Test Plan

- `tests/test_leitstand_auslasten_1560.py` (Weckentscheid, Signatur, Zeile, Anleitung) mit und
  ohne freigegebenes Epic; betroffene Tests aus #1209/#1642 mitlaufen lassen. AC-4 (Anweisungstext)
  prüft der Test auf die genannten Stichwörter im Abschnitt „Auslasten“ von `leitstand.md`.

## Definition of Done

- Tests grün, `leitstand.md` und Bedienungsanleitung angepasst, Notizdatei `changes/1694-…md`,
  veröffentlicht und auf beiden Macs eingespielt.
