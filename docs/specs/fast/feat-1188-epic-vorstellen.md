# Mini-Spec: Neuer Dirigent 3b, fertiges Epic prüfen und vorstellen (#1188)

Teil von #1149, aus #1152 herausgeschnitten. Heute endet `dirigent_herdr.py`, sobald alle Aufgaben
des Epics abgenommen sind (`zustand["fertig"]`): „alle Aufgaben erledigt, Ende“. Das Epic selbst
bleibt ungeprüft offen. Nach dieser Änderung prüft dann eine frische Sitzung das Ziel des Epics am
laufenden Stand und der PO bestätigt; erst danach schließt der Dirigent das Epic.

## Entscheidungen

- **Zustand nur in GitHub-Kommentaren des Epics** (wie #1152): Marker in der ersten Zeile, nur
  Autoren mit `SCHREIBRECHT`, Zeiten von GitHub (`createdAt`, `closedAt`), nie die lokale Uhr.
- **Eigenes Modul** `core/hooks/dirigent_herdr_epic.py` (reine Stand-Funktion `epic_stand`, gh- und
  hc-Zugriffe als austauschbare Funktionen). `dirigent_herdr.py` ruft es nur an zwei Stellen.
  Das alte Modul `dirigent_abschluss.py` und der alte Dirigent bleiben unverändert.
- **Kein zweiter Anlauf automatisch:** „nicht erreicht“ öffnet nichts wieder; der PO entscheidet
  (neue Aufgaben ins Epic oder `Epic: neu`). Alternative wäre ein Wiederöffnen wie in #1152; es
  entfällt, weil ein Epic keine eigene Umsetzung hat, die man neu starten könnte.

## Marker (erste Zeile eines Kommentars am Epic)

| Marker | Von | Bedeutung |
|--------|-----|-----------|
| `Epic: Start <ISO>` | Dirigent | Prüfung begonnen; nur Urteile danach zählen |
| `Epic: erreicht` / `Epic: nicht erreicht` | Prüfsitzung | Urteil, darunter der Beleg am laufenden Stand |
| `Epic: bestätigt` | PO | Bestätigung; erst danach wird das Epic geschlossen |
| `Epic: zurückgestellt` | PO | Keine Prüfung und keine Schlussfrage (vgl. #1148); Label `status:deferred` am Epic wirkt gleich |
| `Epic: neu` | PO | Neuer Anlauf; alles davor zählt nicht mehr, hebt `zurückgestellt` auf |

## Stand `epic_stand(epic_daten, kommentare)`

Rein, gilt erst, wenn alle Aufgaben fertig sind (`zustand["fertig"]`). Rückgabe genau eines von
`"zu"`, `"ruhend"`, `"bestaetigt"`, `"po_bestaetigen"`, `"po_nicht_erreicht"`, `"laeuft"`,
`"pruefen"`. Erste zutreffende Regel (N = jüngstes `neu`, S = jüngstes `Start` nach N):

1. Epic geschlossen: `"zu"` (Dirigent endet).
2. Label `status:deferred` oder `zurückgestellt` nach N: `"ruhend"` (Dirigent endet ohne Prüfung und
   ohne Frage).
3. S fehlt: `"pruefen"`.
4. Urteil `erreicht` nach S und `bestätigt` nach diesem Urteil: `"bestaetigt"`.
5. Urteil `erreicht` nach S, keine Bestätigung: `"po_bestaetigen"`.
6. Urteil `nicht erreicht` nach S: `"po_nicht_erreicht"`.
7. Sonst `"laeuft"` (Startmarke da, noch kein Urteil).

## Ablauf in der Runde

- Ist `zustand["fertig"]` wahr, ruft `runde` `dirigent_herdr_epic.schritt(...)`. Die Schleife endet
  nur noch, wenn `zustand["epic_ende"]` gesetzt ist (Stand `"zu"`, `"ruhend"` oder nach dem
  Schließen). Bis dahin meldet der Dirigent „Needs you“ bzw. „läuft“.
- `"pruefen"`: nur bei freiem Platz (`lokal_frei`), zuerst Startmarke schreiben, dann `hc run` mit
  Label `openspec.dirigent_epic_pruefung=<repo>#<epic>`, ohne `openspec.ticket`. Auftrag: Ziel und
  „Fertig, wenn“ des Epics am laufenden Stand prüfen, nichts umsetzen, nichts schließen, genau ein
  Kommentar mit erster Zeile `Epic: erreicht` oder `Epic: nicht erreicht` und dem Beleg darunter.
- `"po_bestaetigen"`: Grund für „Needs you“ in Alltagssprache, z. B. „Epic #1149: Das Ziel ist am
  laufenden Stand erreicht, Beleg steht im Epic. Bestätige mit `Epic: bestätigt`.“ Danach nichts.
- `"po_nicht_erreicht"`: Grund „Epic #1149: Ziel nicht erreicht (siehe Beleg im Epic). Füge Aufgaben
  hinzu und kommentiere `Epic: neu`, oder schließe das Epic selbst.“ Kein Wiederöffnen von Aufgaben.
- `"bestaetigt"`: Kommentar `Epic: abgeschlossen`, Epic per `gh issue close` schließen, dann Ende.
  Scheitert das Schließen, bleibt der Stand `"bestaetigt"` und der nächste Lauf versucht nur das
  Schließen.
- Prüfsitzung beenden (`hc kill`): bei Urteil im Kommentar und Ruhe (`RUHE_S`), bei Stand `"zu"` oder
  `"ruhend"` ohne Urteil, bei Stille über `_stumm`. Ohne Urteil 30 Minuten nach der Startmarke und
  ohne lebende Sitzung: Grund „Prüfung des Epics ohne Ergebnis“; kein neuer Start (nur `Epic: neu`).
- Jeder gh-Fehler heißt „nicht prüfbar“: diese Runde startet, schreibt und schließt nichts, eine
  Meldungszeile. Endgültige Stände merkt sich der Prozess nur bis zum Neustart.
- Eine zurückgestellte Schlussfrage wird nie erneut gestellt: bei `"ruhend"` erzeugt der Dirigent
  keinen Grund und keine Sitzung.

## Acceptance Criteria

- **AC-1:** Given alle Aufgaben abgenommen und das Epic offen ohne Marker / When die Runde läuft /
  Then schreibt der Dirigent `Epic: Start`, startet genau eine Prüfsitzung mit Label
  `openspec.dirigent_epic_pruefung` ohne `openspec.ticket`, und die Schleife endet nicht.
- **AC-2:** Given ein Urteil `Epic: erreicht` nach der Startmarke von einem Autor mit Schreibrecht /
  When die Runde läuft / Then steht ein Grund „Bestätige mit `Epic: bestätigt`“ unter Needs you, das
  Epic bleibt offen; ein Urteil von vor der Startmarke oder ohne Schreibrecht zählt nicht.
- **AC-3:** Given `Epic: erreicht` und danach `Epic: bestätigt` / When die Runde läuft / Then
  kommentiert der Dirigent `Epic: abgeschlossen`, schließt das Epic und endet; scheitert das
  Schließen, versucht der nächste Lauf nur das Schließen ohne zweiten Kommentar.
- **AC-4:** Given Urteil `Epic: nicht erreicht` / When die Runde läuft / Then öffnet der Dirigent
  nichts, startet keine Prüfung neu, und es steht ein Grund mit dem Weg `Epic: neu` unter Needs you;
  nach `Epic: neu` (Schreibrecht) beginnt eine neue Prüfung.
- **AC-5:** Given Label `status:deferred` am Epic oder `Epic: zurückgestellt` / When die Runde läuft
  / Then startet keine Prüfung, es entsteht kein Grund und keine Frage, der Dirigent endet; nach
  `Epic: neu` wird wieder geprüft (das Label wirkt, bis es entfernt ist).
- **AC-6:** Given Prüfsitzung mit Urteil und Ruhe, oder Epic geschlossen/zurückgestellt ohne Urteil /
  When die Runde läuft / Then `hc kill` der Prüfsitzung; ohne Urteil nach 30 Minuten und ohne
  lebende Sitzung ein Grund „ohne Ergebnis“, kein Neustart.
- **AC-7:** Given gh-Fehler beim Lesen, Kommentieren oder Schließen / When die Runde läuft / Then
  nichts gestartet und nichts geschlossen, eine Meldungszeile.
- **AC-8:** Given offene oder noch nicht abgenommene Aufgaben / When die Runde läuft / Then läuft
  keine Epic-Prüfung (`zustand["fertig"]` falsch); das Verhalten aus #1150 bis #1153 bleibt grün.

## Was darf sich nicht ändern

- Alter Dirigent (`dirigent.py`, `dirigent_epic.py`, `dirigent_abschluss.py`) und die Abnahme je
  Aufgabe (`dirigent_herdr_abnahme.py`) bleiben unverändert; ihre Tests bleiben grün.
- Ein Epic wird nie ohne `Epic: bestätigt` geschlossen; die Prüfsitzung selbst schließt und öffnet
  nichts.

## Scope

- App-Code: `core/hooks/dirigent_herdr_epic.py` (neu, ~150 Zeilen), `core/hooks/dirigent_herdr.py`
  (~15 Zeilen). Dazu `tests/test_dirigent_herdr_1188.py` (neu), `docs/dirigent.md` (Abschnitt
  „Epic vorstellen“, Marker, Bedienung), `CHANGELOG.md`, Versionsnummer in `plugin.json` und
  `CLAUDE.md`.

## Test Plan (Inline-Test, zuerst rot, dann grün)

- [ ] `tests/test_dirigent_herdr_1188.py` mit Ersatz-`hc` und Ersatz-gh wie in `_1152`: je ein Test
  je AC, dazu `epic_stand` rein für die sieben Regeln.
- [ ] Simulierter Durchlauf mit dem echten `runde`: fertiges Epic, Start, Urteil, Bestätigung,
  Schließen.

## Definition of Done

- [ ] Alle Acceptance Criteria durch Tests belegt, Tests zuerst rot, dann grün.
- [ ] Bestehende Dirigent-Tests (`_1150` bis `_1153`) weiter grün.
- [ ] `docs/dirigent.md`, CHANGELOG und Version angepasst; Auslieferung per PR mit Release.
