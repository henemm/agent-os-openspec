# Mini-Spec: Leitstand-Themen, Nacharbeiten aus der Gegenprüfung (#1401)

## Acceptance Criteria
- **AC-1:** Given ein offenes Thema beim Leitstand / When eine automatische Eingabe ankommt, die mit `<bash-input>`, `<bash-stdout>`, `<bash-stderr>`, `<local-command-…>` oder `Stop hook feedback:` (bzw. `<Name> hook feedback:`) beginnt, und der Leitstand danach `zuordnen` aufruft / Then entsteht kein Eintrag „PO“ (F107).
- **AC-2:** Given eine Antwort mit `![x](` gefolgt von 20 000 Leerzeichen ohne schließende Klammer / When die Bilder gesucht werden / Then ist die Suche in unter 1 Sekunde fertig; gültige Bilder mit Leerzeichen, einem Klammerpaar, Titel oder `<…>` im Ziel werden weiter erkannt (F106).
- **AC-3:** Given ein offenes Thema / When eine Sitzung ohne Terminal-Label `openspec.rolle=leitstand` eine Eingabe erhält / Then wird keine Eingabe-Merkdatei angelegt; beim Leitstand-Terminal wird sie wie bisher angelegt (F105).
- **AC-4:** Given liegengebliebene Merkdateien `.eingabe-*` und `.zug-*` / When der Leitstand eine Frage mit `ablegen` ablegt / Then sind die über der Aufbewahrungsfrist gelöscht, jüngere und alle Themenordner bleiben (F105).
- **AC-5:** Given dasselbe Thema zum Ticket einmal als `beispiel#812` und einmal als `henemm/beispiel#812` / When beide abgelegt werden / Then gibt es eine Ablage, und `schliessen` findet sie mit beiden Schreibweisen; ein Ticket eines anderen Eigentümers (`anderer/beispiel#812`) bleibt getrennt (F108).
- **AC-6:** Given ein lokales Bild, in der Antwort als `file://`-Adresse oder mit `%20` statt Leerzeichen angegeben / When die Antwort ins Thema übernommen wird / Then liegt eine Kopie im Ordner `bilder/` des Themas; eine Datei, deren Name wörtlich `%20` enthält, wird weiterhin gefunden (F108).

## Was darf sich nicht ändern
- Eingaben mit Marke `[Thema …]` und echte Eingaben des PO werden wie bisher eingetragen.
- Die Regel, welche Bilder kopiert werden (Endung, absoluter Pfad, bis 10 MB), bleibt; Web-Adressen bleiben Adressen.
- Die Hooks bleiben fail-open.

## Außerdem
- AC-8 in der Spec zu #1379 sagt künftig „`by` ist `po`“ (statt „nicht `auto`“); der Code ist richtig.
- Keine Migration: auf keinem Rechner gibt es schon eine Themenablage.
- Nicht dabei: Aufräumen alter Themen (#1396), Gesprächsansicht im Cockpit (#1394).

## Manuelle Test-Schritte
1. Keine.

## Scope
- **Affected Files:** `scripts/entscheidung.py`, `core/hooks/herdr_needs_you.py`, `tests/test_leitstand_themen_1401.py`, `tests/test_leitstand_themen_1379.py` (Attrappe), `docs/specs/fast/leitstand-gespraech-1379.md` (AC-8), `changes/1401-leitstand-themen-nacharbeit.md`
- **Estimated Changes:** ~40 Zeilen App-Code

## Definition of Done
- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Automatischer Text erscheint nicht mehr als Aussage des PO, Bilder werden sofort erkannt und mitkopiert, ein Ticket ergibt eine Ablage
- [ ] Bestehende Leitstand-Tests laufen weiter grün

## Test Plan
- `pytest tests/test_leitstand_themen_1401.py` (neu, je AC mindestens ein Test, zuerst rot, erfundene Daten)
- `pytest tests/test_leitstand_themen_1379.py` (Attrappe für `hc` liefert das Leitstand-Label)
