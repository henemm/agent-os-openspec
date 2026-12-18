# Kontext: Neuer Dirigent 3/6 – Abnahme (#1152)

## Auftrag
Schritt 3/6 aus #1149 (PO-Freigabe 17.12.2026 „Ja, so bauen“). Nach jeder geschlossenen Aufgabe
prüft eine frische Sitzung das Ziel am laufenden Stand; nicht erreicht → wieder öffnen, beim
zweiten Mal entscheidet der PO; am Ende Epic-Ziel prüfen und dem PO vorstellen.
Zusätze aus den Kommentaren: #1043 (Nachweis erst ab Zeitpunkt: vorher kein Start und kein
Stillstand-Alarm, dann ohne Handarbeit weiter), #1068 (PO schließt während der Abnahme: nicht
wieder öffnen, nicht fragen, Prüfsitzung endet), #1148 (Zurückstellung festhalten: keine
Fragesitzung, keine Schlussfrage; neuer Abnahmelauf hebt sie auf).

## Bestand
- `core/hooks/dirigent_herdr.py` (363 Z.): neuer Dirigent, Zustand nur im Prozess, Wahrheit =
  `hc` (Labels) und GitHub. Ein Platz je Epic. Start nur in `start_befehl`, „fertig“ nur in `fertig`.
- `core/hooks/dirigent_meldung.py`: „Needs you“ (OSC 7501); eine getippte Zeile quittiert, der
  Inhalt wird nicht gelesen.
- Alter Dirigent: `dirigent_abnahme.py` (reine `vorpruefung`, `ergebnis`, `auftrag_text`,
  I/O `verknuepfte_prs`, `kommentare`, `issue_oeffnen`), `dirigent_epic.py`, `dirigent_abschluss.py`
  (Vorstellung des Epics). Ablage dort in Dateien; bleibt unverändert.
- `dirigent._soll`/`_bereit`/`_erledigt`: Regeln für Reihenfolge; `abnahme` je Eintrag wird
  schon ausgewertet; `status:deferred` startet nicht.
- Tests: `tests/test_dirigent_herdr_1150.py`, `_1151.py` (Ersatz-`hc`); Doku `docs/dirigent.md`.

## Risiken
- Öffnet und schließt echte Issues (Wiederöffnen gegen PO-Willen, Doppelabnahme).
- Nach Neustart kein Gedächtnis: Abnahmestand muss aus GitHub bzw. Labels ableitbar sein.
- Bereits vor dem Start geschlossene Aufgaben: ohne Regel würden alle nachträglich abgenommen.
- Grenze: höchstens ~250 Zeilen App-Code; neues Modul neben `dirigent_herdr.py`.

## Analysis

**Art:** Feature. **Umfang gesamt:** geschätzt 330–380 Zeilen App-Code, über der Grenze von 250;
deshalb drei Teile nacheinander. Dieser Workflow (#1152) baut Teil 1.

| Teil | Inhalt | Zeilen |
|---|---|---|
| 1 (#1152) | Prüfsitzung je Aufgabe: erreicht, zweimal nicht erreicht, Stichtag, #1068, `status:deferred` | ~230 |
| 2 (#1188) | Epic prüfen, vorstellen, erst nach Bestätigung schließen (eine Sitzung) | ~130 |
| 3 (#1189) | Nachweis erst ab Zeitpunkt (`Abnahme: warten bis <ISO>`, #1043) | ~45 |

**Dateien Teil 1:** neu `core/hooks/dirigent_herdr_abnahme.py`; `dirigent_herdr.py` (Einbindung,
~40 Z.); neuer Test; `docs/dirigent.md`. Alter Dirigent bleibt unverändert (nur Import der reinen
Funktionen und gh-Lesestellen aus `dirigent_abnahme`), nichts nach `abnahmen.json`.

**Stand der Abnahme:** nur in GitHub (Kommentare mit Marker), damit neustartfest.
Stichtag-Kommentar im Epic beim ersten Start; vorher Geschlossenes und `not_planned` wird nie
geprüft. Startmarke je Prüfung; Urteile zählen nur nach der Startmarke. Verworfen: Labels
(ohne Zeitbezug), eigene Datei (zweite Wahrheit), `hc`-Labels (enden mit dem Terminal).

**Fallen:**
- `abnahme` erst nach `_eigene_pruefen` an den Soll hängen, sonst wird die Umsetzungssitzung nie beendet.
- Beim Wiederöffnen `starts[n]` auf 0, sonst sperrt `STARTS_MAX`.
- Prüfsitzung: eigenes Label `openspec.dirigent_pruefung`, ohne `openspec.ticket`.
- PO und Sitzungen sind derselbe GitHub-Nutzer: #1068 über Zeitvergleich (`closedAt` nach Startmarke),
  vor jedem Wiederöffnen neu lesen.
- Zu prüfen: gibt eine beendete Sitzung ihre Registrierung am Issue frei, bevor die Nacharbeit startet?

**PO-Entscheidungen (18.12.2026):** (1) Neuer Anlauf nach zweimal „nicht erreicht“ je Aufgabe per
Kommentar `Abnahme: neu` im Issue, nicht per Zeile im Dirigenten-Terminal. (2) Jede Schließung wird
geprüft; wer das nicht will, schließt als „nicht geplant“; Schließen während einer laufenden
Prüfung bleibt zu (#1068).
