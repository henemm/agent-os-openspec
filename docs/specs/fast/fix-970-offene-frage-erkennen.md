# Mini-Spec: Offene Frage trotz nachträglicher Einblendungen erkennen (#970, Nacharbeit)

## Problem

`_offene_frage` sucht die `❗ Du:`-Zeile nur in den letzten 15 Zeilen der Ausgabe. Eingabefeld,
Statusleiste, recap-Blöcke und automatisches Plugin-Nachladen zählen mit. Ab etwa zwei Nachladevorgängen
gilt eine offene Frage als nicht vorhanden, die Sitzung wird nach 30 Minuten geschlossen
(Abnahme-Befund in #970, 16.12.).

## Änderung

Nur `core/hooks/dirigent_stoerung.py`; die Zeilengrenze `FRAGE_ZEILEN` entfällt.

- **Fußbereich abschneiden:** Alles ab der oberen Trennlinie des Eingabefelds (vorletzte Zeile, die mit
  `──` beginnt) zählt nicht.
- **Von unten lesen:** Die Frage ist offen, wenn nach der letzten Du-Zeile nichts folgt, das zeigt, dass
  es weiterging. „Weitergegangen“ ist eine Zeile, die mit `⏺`, `●` oder `›` beginnt, oder eine Eingabe
  `❯ …`, die nicht `/reload-plugins` oder `/reload-skills` ist. Alles andere (recap, Verdichtungs- und
  Update-Hinweise, Nachladen, Fußzeilen) wird überlesen.
- **Erkannte Frage behalten:** Ist im gelesenen Ausschnitt (`PANE_LESEN_ZEILEN`) weder eine Du-Zeile noch
  ein Zeichen für Weitergehen zu sehen, bleibt ein vorhandenes `frage` am Eintrag bestehen. Der Status
  `working` löscht es.

Die gelesene Zeilenzahl und alle anderen Aufrufer von `pane_lesen` bleiben unverändert.

## Acceptance Criteria

- **AC-1:** Eine ruhende Sitzung mit Du-Zeile, recap-Block und zweimaligem Plugin-Nachladen wird auch nach mehr als 30 Minuten nicht geschlossen.
- **AC-2:** Folgt nach der Du-Zeile eine neue Antwort oder eine eingegangene Nachricht, gilt die Frage als beantwortet und die Sitzung wird wie bisher geschlossen.
- **AC-3:** Folgt nach der Du-Zeile eine getippte Eingabe, die kein Nachladen ist, gilt die Frage als beantwortet.
- **AC-4:** Eine einmal erkannte Frage bleibt bestehen, wenn die Du-Zeile durch weitere Einblendungen aus dem gelesenen Ausschnitt gerutscht ist.
- **AC-5:** Arbeitet die Sitzung wieder (`working`), wird die gemerkte Frage gelöscht und zählt danach nicht mehr.
- **AC-6:** Eingaben und Zeichen unterhalb des Eingabefelds (leeres Eingabefeld, Statusleiste, Agentenliste) gelten nicht als Weitergehen.

## Scope

`core/hooks/dirigent_stoerung.py`, Tests in `tests/test_dirigent_fragesitzung_970.py`, CHANGELOG und
Versionsnummer. App-Code unter 40 Zeilen.

## Test Plan

Neue Tests in `tests/test_dirigent_fragesitzung_970.py`, je AC mindestens einer, mit dem echten
Bildschirmaufbau (Trennlinien, Eingabefeld, Statusleiste, recap, Nachladen) und erfundenen Inhalten.
Zuerst rot. Die bestehenden Dirigent-Tests laufen mit.

## Nachweis nach Auslieferung

`_offene_frage` des ausgelieferten Stands erkennt die Frage an den in #970 gemessenen Bildschirminhalten.

## Definition of Done

Alle AC durch Tests belegt, Testlauf grün, ausgeliefert, Nachweis nach Auslieferung in #970 kommentiert.
