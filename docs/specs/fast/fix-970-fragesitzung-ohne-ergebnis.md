# Mini-Spec: Fragesitzung ohne Ergebnis (#970)

## Problem

Eine Fragesitzung des Dirigenten endet, ohne den Fall zu lösen und ohne den PO zu fragen. Der Fall
bleibt als „wartet auf dich“ stehen, niemand arbeitet daran (Beleg #948).

## Änderung

- `core/hooks/dirigent_stoerung.py`
  - **Offene Frage** = Pane-Status `blocked`, oder `idle`/`done` und in den letzten 15 Zeilen der
    Ausgabe steht eine `❗ Du:`-Zeile. Eine solche Sitzung wird nicht wegen Ruhe geschlossen; der
    Eintrag trägt `frage`.
  - **Ohne Ergebnis** = Störung besteht, keine offene Frage, und die Pane ist weg oder 30 min ruhend.
    `behandeln` startet dann eine neue Sitzung, höchstens `ANLAEUFE = 3` je Störung. Ein Eintrag ohne
    Zähler (Altbestand) gilt als erster Anlauf.
  - Jeder Folgeauftrag nennt Anlauf-Nummer und dass der vorige ohne Ergebnis endete. Der letzte
    verlangt: technisch selbst lösen oder jetzt den PO per AskUserQuestion fragen.
  - Die Aufträge für `abnahme_po`/`epic_po` nennen den Weg zurück in die Arbeit
    (`dirigent.py abnahme neu <repo#n>`, gilt auch für Epics).
  - Endet auch der letzte Anlauf ohne Ergebnis: einmalig ein Issue-Kommentar mit Frage an den PO in
    Alltagssprache: Issue schließen (Fall ist erledigt) oder mit „nochmal“ kommentieren (neuer
    Anlauf). Erst wenn der Kommentar steht, trägt der Eintrag `erschoepft` samt Zeitpunkt; schlägt er
    fehl, versucht ihn der nächste Lauf erneut. Ohne Issue nur eine Protokollzeile, nie
    `erschoepft` (PO-Fälle haben immer ein Issue).
  - **Antwort:** Bei `erschoepft` liest jeder Lauf die Issue-Kommentare. Beginnt ein nach der Frage
    geschriebener Kommentar mit „nochmal“, werden Zähler und `erschoepft` zurückgesetzt und eine neue
    Sitzung startet. Ein geschlossenes Issue beendet den Fall wie bisher.
- `core/hooks/dirigent_po.py`: `po_lauf` belässt `abnahme_po`/`epic_po` nur dann in der
  Wartendenliste, wenn der Eintrag `frage` oder `erschoepft` trägt.
- `core/hooks/dirigent_dienst.py`: `po_lauf` läuft vor `_stand_wartet`, damit Übersicht,
  Seitenleiste und Auftragsstand dieselbe Liste sehen.

Nicht Teil: `_steht` bleibt unverändert (PO-Fälle treibt `po_lauf`); Abnahme-Logik bleibt unverändert.

## Acceptance Criteria

- **AC-1:** Ein PO-Fall ohne offene Frage und ohne ausgeschöpfte Anläufe erscheint weder in `wartet.json` noch in `wartet_auf_po` des Auftragsstands.
- **AC-2:** Ein PO-Fall, dessen Fragesitzung `blocked` ist oder mit `❗ Du:`-Zeile ruht, erscheint in `wartet.json` als wartend auf den PO.
- **AC-3:** Eine Fragesitzung mit offener Frage wird auch nach mehr als 30 Minuten Ruhe nicht geschlossen und nicht ersetzt.
- **AC-4:** Endet eine Fragesitzung ohne Ergebnis (30 min ruhend oder Pane weg), startet der nächste Lauf genau eine Folgesitzung mit Hinweis auf den Fehlversuch.
- **AC-5:** Je Störung starten höchstens drei Sitzungen; der Auftrag der dritten verlangt Lösen oder eine Frage an den PO per AskUserQuestion.
- **AC-6:** Nach dem dritten Anlauf ohne Ergebnis entsteht genau ein Issue-Kommentar mit Frage an den PO, und der PO-Fall steht als wartend in `wartet.json`.
- **AC-7:** Ein vorhandener Eintrag mit `geschlossen` und ohne Zähler (Stand von #948) führt im nächsten Lauf zu einer neuen Fragesitzung.
- **AC-8:** Ein Issue-Kommentar „nochmal“ nach der Schlussfrage setzt den Zähler zurück, nimmt den Fall aus `wartet.json` und startet eine neue Fragesitzung.
- **AC-9:** Der Auftrag einer Fragesitzung zu `abnahme_po` nennt für technische Reste den Rückweg in die Arbeit mit `dirigent.py abnahme neu` und der Issue-Kennung.

## Scope

Die drei oben genannten Dateien, eine neue Testdatei, CHANGELOG und Versionsnummer. App-Code unter
250 Zeilen.

## Test Plan

Neue Datei `tests/test_dirigent_fragesitzung_970.py`, je AC mindestens ein Test, herdr und
GitHub-Aufrufe ersetzt, Datenordner über `OPENSPEC_DIRIGENT_DIR` in `tmp_path`. Zuerst rot. Die
bestehenden Dirigent-Tests (`tests/test_dirigent*.py`) laufen mit.

## Definition of Done

Alle AC durch Tests belegt, Testlauf grün, ausgeliefert, Nachweis für #948 im Protokoll.

## Nachweis nach Auslieferung

`dirigent.log` des Dienst-Rechners zeigt, dass #948 über eine neue Fragesitzung weitergelaufen ist.
Erst dann wird #970 geschlossen.

## Abstimmung

#968 (gleiche Datei) und #966 (`dirigent_dienst.py`) laufen parallel: vor der Umsetzung Stand und
`origin/main` prüfen.
