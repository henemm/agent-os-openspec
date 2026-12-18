---
entity_id: feat-1152-dirigent-abnahme
type: feature
created: 2026-12-18
updated: 2026-12-18
status: draft
version: "1.0"
tags: [dirigent, herdr, abnahme, github]
workflow: dirigent-abnahme
---

# Neuer Dirigent 3/6, Teil 1: Abnahme je geschlossener Aufgabe (#1152)

## Approval

- [ ] Approved

## Purpose

Der neue Dirigent (`dirigent_herdr.py`) hält eine Aufgabe heute für erledigt, sobald ihr Issue geschlossen ist. Nach dieser Änderung prüft nach jeder Schließung eine frische Sitzung das eigentliche Ziel am laufenden Stand: Erreicht gilt die Aufgabe als erledigt, nicht erreicht öffnet der Dirigent sie einmal wieder, beim zweiten Mal entscheidet der PO. Der Stand der Abnahme steht nur in GitHub-Kommentaren und überlebt so jeden Neustart.

## Source

- **Files:** `core/hooks/dirigent_herdr_abnahme.py` (neu), `core/hooks/dirigent_herdr.py`, `tests/test_dirigent_herdr_1152.py` (neu), `docs/dirigent.md`
- **Identifier:** `abnahme_stand(issue_daten, kommentare, stichtag, jetzt)`, `dirigent_herdr.runde`
- **Wiederverwendet (unverändert):** `dirigent_abnahme.ergebnis`, `auftrag_text`, `kommentare`, `issue_oeffnen`, `SCHREIBRECHT`, `dirigent_registrierung._freigeben`; `dirigent._soll`, `_erledigt`, `_bereit` bleiben unverändert.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_abnahme` | module | Urteil lesen (`ergebnis`), Auftrag der Prüfsitzung, Kommentare lesen, Issue wieder öffnen, Schreibrecht |
| `dirigent_registrierung` | module | Verwaiste Registrierung am Issue freigeben (`_freigeben`) |
| `dirigent_dienst` | module | `issue_kommentar` (Kommentar schreiben), `repo_ordner` |
| `dirigent` | module | `_soll`, `_erledigt`, `_bereit` (Regeln für Reihenfolge, unverändert) |
| `dirigent_meldung` | module | Gründe für „Needs you“ (`dm.gruende` bleibt, Gründe der Abnahme kommen dazu) |
| `hc` / `gh` | extern | Prüfsitzung starten und beenden; Issue und Kommentare lesen und schreiben |

## Scope

### Affected Files
| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/dirigent_herdr_abnahme.py | CREATE | Reine Stand-Funktion, gh-Zugriffe, Prüfsitzung starten und beenden, Wiederöffnen |
| core/hooks/dirigent_herdr.py | MODIFY | Einbindung in `runde`, `_planen` (Ende nur ohne offene Abnahme), `_gruende` |
| tests/test_dirigent_herdr_1152.py | CREATE | Ersatz-`hc` und Ersatz-gh wie in `_1150`/`_1151` |
| docs/dirigent.md | MODIFY | Abschnitt Abnahme, Marker, Bedienung des PO |

### Estimated Changes
- Files: 4
- LoC: App-Code höchstens ~230 (neues Modul ~190, `dirigent_herdr.py` ~40); Tests und Doku zählen nicht dazu

## Implementation Details

### Zustand nur in GitHub-Kommentaren

Jeder Marker ist die erste Zeile eines Kommentars. Es gibt keine Datei, keine Labels und nichts in `abnahmen.json`. Es zählen nur Kommentare von Autoren mit `SCHREIBRECHT` (OWNER, MEMBER, COLLABORATOR). Alle Zeitvergleiche nutzen GitHub-Zeiten (`createdAt`, `closedAt`), nie die Uhr des Rechners; die lokale Uhr dient nur den Fristen.

| Marker | Wo | Bedeutung |
|--------|----|-----------|
| `Abnahme: Stichtag <ISO>` | Epic, einmal beim ersten Lauf | Was vorher geschlossen wurde, wird nie geprüft |
| `Abnahme: Start <ISO>` | Aufgabe, je Prüfung | Startmarke; Urteile zählen nur danach |
| `Abnahme: erreicht` / `Abnahme: nicht erreicht` | Aufgabe, von der Prüfsitzung | Urteil (bestehendes `ergebnis(kommentare, seit)`) |
| `Abnahme: wieder geöffnet` | Aufgabe | Zähler der Wiederöffnungen |
| `Abnahme: PO entscheidet` | Aufgabe | Zweites „nicht erreicht“, der PO ist dran |
| `Abnahme: neu` | Aufgabe, vom PO | Neuer Anlauf, Zähler zurück (PO-Entscheidung 1) |
| `Abnahme: zurückgestellt` | Aufgabe, vom PO | Wie Label `status:deferred` (#1148) |

### Reine Funktion `abnahme_stand(issue_daten, kommentare, stichtag, jetzt)`

`issue_daten` enthält Zustand, Grund der Schließung, `closedAt` und Labels. Rückgabe genau eines von: `None` (nicht prüfen, zählt als erledigt), `"pruefen"` (Prüfsitzung starten), `"laeuft"` (Prüfung oder Wiederöffnen steht aus), `"erreicht"`, `"po"`. Es gilt die erste zutreffende Regel (N, S, W, P = jüngster Marker `neu`, `Start` nach N, `wieder geöffnet`, `PO entscheidet`):

1. Issue offen: `None`.
2. Geschlossen mit Grund `not_planned`: `None` (PO-Entscheidung 2: wer nicht geprüft werden will, schließt als „nicht geplant“; das gilt auch während einer Prüfung, #1068).
3. Zurückgestellt (`status:deferred` oder `zurückgestellt` nach N): `None`; keine Prüfung, keine Frage (#1148). Ein `Abnahme: neu` nach der Zurückstellung hebt sie auf.
4. `closedAt` vor dem Stichtag: `None`.
5. P nach N: ist `closedAt` nach P, hat der PO selbst geschlossen: `None`; sonst `"po"`.
6. S vorhanden und `closedAt` nach S und kein W nach S: der PO hat während der Prüfung geschlossen (#1068): `None`.
7. S nach `closedAt` (Prüfung zu dieser Schließung gestartet): Urteil nach S aus `ergebnis`; `erreicht` gibt `"erreicht"`; `nicht erreicht` gibt `"po"`, wenn nach N schon ein W steht, sonst `"laeuft"` (Wiederöffnen steht aus); ohne Urteil `"laeuft"`.
8. W nach `closedAt` bei geschlossenem Issue (Kommentar geschrieben, Öffnen scheiterte): `"laeuft"`.
9. Sonst (neue Schließung, auch nach Nacharbeit): `"pruefen"`.

### Einbindung in `dirigent_herdr.runde`

- Reihenfolge: erst `_eigene_pruefen` (dort gilt eine geschlossene Aufgabe noch als erledigt, sonst würde die Umsetzungssitzung nie beendet; als Test belegt), danach hängt `anhaengen(...)` `s["abnahme"]` an die Aufgaben aus `_aufgaben`. `dirigent._erledigt` und `_bereit` bleiben unverändert: nur `erreicht` und `None` gelten als erledigt, `"po"` startet nicht, `status:deferred` startet nicht.
- Stichtag: fehlt `Abnahme: Stichtag` im Epic, schreibt der Dirigent ihn beim ersten Lauf (erst lesen, dann schreiben). Ohne lesbaren oder schreibbaren Stichtag wird nichts geprüft.
- Prüfsitzung: höchstens eine, nur bei freiem Platz, vor jeder neuen Umsetzung. Zuerst wird die Startmarke geschrieben (Neustart und Absturz starten nie doppelt), dann `hc run` mit Label `openspec.dirigent_pruefung=<repo>#<n>` und `openspec.dirigent_epic=<repo>#<epic>`, ohne `openspec.ticket` (sie belegt keine Aufgabe und trägt keine Registrierung). Auftrag ist `dirigent_abnahme.auftrag_text`. Die Prüfsitzung hält den Platz des Epics wie eine Umsetzungssitzung.
- Prüfsitzung beenden (`hc kill`): bei Urteil im Kommentar und `RUHE_S` Ruhe; sofort, wenn der Stand `None` oder `"po"` wird, ohne dass ein Urteil vorliegt (PO schließt, stellt zurück oder plant nicht, #1068); bei Stille oder Startfrist über `_stumm`. Ein Neustart des Dirigenten findet die Sitzung über ihr Label wieder.
- Erstes „nicht erreicht“: Issue neu lesen; ist es noch zu und nicht `not_planned`, Registrierung freigeben (siehe unten), Kommentar `wieder geöffnet` schreiben, per `issue_oeffnen` öffnen, `starts[n]` auf 0 und `aufgegeben` bereinigen (sonst sperrt `STARTS_MAX`). Danach startet die Umsetzungssitzung wie gehabt. Der Kommentar steht vor dem Öffnen: scheitert das Öffnen, greift Regel 8 und der nächste Lauf versucht nur das Öffnen.
- Zweites „nicht erreicht“: nicht öffnen, einmal `Abnahme: PO entscheidet` kommentieren, Stand `"po"`. Grund für „Needs you“ in Alltagssprache: „#12 wurde zweimal nicht erreicht, der Dirigent öffnet es nicht noch einmal. Kommentiere im Issue `Abnahme: neu`, um einen neuen Anlauf zu starten, oder schließe es selbst.“ Ein neuer Anlauf entsteht nur durch den Kommentar `Abnahme: neu` im Issue, nicht durch eine Zeile im Terminal.
- #1068: vor jedem Öffnen wird das Issue neu gelesen. Weil PO und Sitzungen derselben GitHub-Nutzer sind, entscheidet allein der Zeitvergleich (`closedAt` gegen Startmarke und Wiederöffnungs-Marker).
- Fehlt nach 30 Minuten (`ERGEBNIS_FRIST_S`) jedes Urteil, und keine Prüfsitzung lebt mehr, meldet der Dirigent das als Grund („Abnahme von #12 ohne Ergebnis“); er öffnet nichts und startet die Prüfung nicht erneut. `Abnahme: neu` startet sie neu.
- Lesen und Schreiben über wenige austauschbare Modulfunktionen (`issue_lesen`, `kommentare_lesen`, `kommentieren`, `oeffnen`; im Test wie `FakeHc` ersetzt). Jeder gh-Fehler heißt „nicht prüfbar“: diese Runde wird nichts geöffnet und nichts gestartet, es kommt eine Meldungszeile. Endgültige Stände (`erreicht`, `None`) merkt sich der Prozess zur Ersparnis von gh-Aufrufen; nach einem Neustart werden sie aus GitHub neu gelesen.
- `_planen`: das Ende des Epics (`zustand["fertig"]`) gilt nur, wenn keine Aufgabe auf `pruefen`, `laeuft` oder `po` steht (eine geschlossene `po`-Aufgabe ist nicht „offen“, würde sonst das Ende auslösen).

### Belegte Entscheidung: Registrierung vor der Nacharbeit

Beobachtet im Code: `issue_claim.valid_entries` zählt nur OWNER-Einträge im Status aktiv an einem offenen Issue. Solange das Issue geschlossen ist, sind alte Einträge unwirksam; nach dem Wiederöffnen würde ein nicht freigegebener Eintrag der beendeten Umsetzungssitzung wieder gelten, und die neue Sitzung bräche mit „arbeitet bereits eine andere Sitzung“ ab. Eine Sitzung gibt ihren Eintrag nur selbst in Phase 8 oder per `nachweis --fertig` frei; wird sie vom Dirigenten beendet (`hc kill`), geschieht das nicht von selbst. Den Weg „vormerken, im nächsten Lauf freigeben“ gibt es nur im alten Dirigenten (`dirigent_dienst` ruft `dirigent_registrierung.lauf`); der neue ruft ihn nie auf. Kleinste Lösung: Das neue Modul ruft vor dem Wiederöffnen `dirigent_registrierung._freigeben(repo, n, jetzt)` auf (setzt aktive OWNER-Einträge mit `Erreichbar: herdr`, die vor `jetzt` angelegt wurden, auf freigegeben), und nur wenn kein lebendes Terminal die Aufgabe belegt. Scheitert die Freigabe, wird nichts geöffnet. Keine Änderung am alten Modul, keine neue Datei.

## Test Plan

### Automated Tests (TDD RED)
`tests/test_dirigent_herdr_1152.py` mit Ersatz-`hc` (aus `_1150`) und Ersatz-gh (Issues, Kommentare, Öffnen, Kommentieren); Tests zuerst rot, dann grün.

- [ ] Test 1: GIVEN eine nach dem Stichtag geschlossene Aufgabe ohne Marker WHEN `abnahme_stand` rechnet THEN `"pruefen"`; vor dem Stichtag oder mit Grund `not_planned` THEN `None`.
- [ ] Test 2: GIVEN Startmarke und Urteil `erreicht` WHEN gerechnet THEN `"erreicht"`; ein Urteil von vor der Startmarke oder von einem Autor ohne Schreibrecht zählt nicht.
- [ ] Test 3: GIVEN erstes `nicht erreicht` WHEN die Runde läuft THEN Kommentar `wieder geöffnet`, Registrierung freigegeben, Issue geöffnet, `starts[n]` ist 0, danach startet die Umsetzungssitzung.
- [ ] Test 4: GIVEN zweites `nicht erreicht` WHEN die Runde läuft THEN nichts geöffnet, Kommentar `PO entscheidet`, Stand `"po"`, ein Grund in `zustand["gruende"]`, die Aufgabe startet nicht, das Epic endet nicht.
- [ ] Test 5: GIVEN Stand `"po"` WHEN der PO `Abnahme: neu` kommentiert (Autor mit Schreibrecht; ohne Schreibrecht wirkungslos) THEN Zähler zurück und `"pruefen"`.
- [ ] Test 6: GIVEN `closedAt` nach der Startmarke ohne `wieder geöffnet` oder Grund `not_planned` während der Prüfung WHEN die Runde läuft THEN nichts geöffnet, keine Frage, die Prüfsitzung wird beendet; das Issue wird vor dem Öffnen neu gelesen.
- [ ] Test 7: GIVEN `status:deferred` oder Kommentar `zurückgestellt` WHEN die Runde läuft THEN keine Prüfsitzung, kein Grund; nach `Abnahme: neu` wird wieder geprüft.
- [ ] Test 8: GIVEN eine geschlossene Aufgabe mit ruhender Umsetzungssitzung WHEN `abnahme` angehängt wird THEN endet die Sitzung wie bisher (Reihenfolge nach `_eigene_pruefen`).
- [ ] Test 9: GIVEN Prüfsitzung gestartet WHEN `hc run` geprüft wird THEN Label `openspec.dirigent_pruefung` und `openspec.dirigent_epic`, kein `openspec.ticket`, Auftrag aus `auftrag_text`, Startmarke vor dem Start, genau ein Start auch nach Neustart des Dirigenten.
- [ ] Test 10: GIVEN Urteil und `RUHE_S` Ruhe, oder Stille nach der Startfrist WHEN die Runde läuft THEN `hc kill` der Prüfsitzung; ohne Urteil nach `ERGEBNIS_FRIST_S` ein Grund, kein Öffnen, kein Neustart der Prüfung.
- [ ] Test 11: GIVEN ein gh-Fehler beim Lesen, Kommentieren oder Öffnen WHEN die Runde läuft THEN nichts geöffnet und nichts gestartet, eine Meldungszeile; Kommentar geschrieben, Öffnen gescheitert: nächster Lauf öffnet ohne zweiten Kommentar.
- [ ] Test 12: GIVEN der alte Dirigent und Aufrufe von `dirigent._erledigt` und `_bereit` WHEN die bestehenden Tests `_1150` und `_1151` laufen THEN bleiben sie grün (keine Änderung am alten Verhalten).

## Acceptance Criteria

- **AC-1:** Given eine nach dem Stichtag geschlossene Aufgabe ohne Abnahme-Marker / When die Runde läuft / Then schreibt der Dirigent die Startmarke und startet genau eine Prüfsitzung mit Label `openspec.dirigent_pruefung` ohne `openspec.ticket`.
- **AC-2:** Given vor dem Stichtag geschlossene oder als „nicht geplant“ geschlossene Aufgaben / When die Runde läuft / Then wird nie geprüft und die Aufgabe gilt als erledigt.
- **AC-3:** Given das Urteil `Abnahme: erreicht` nach der Startmarke von einem Autor mit Schreibrecht / When die Runde läuft / Then gilt die Aufgabe als erledigt und die Prüfsitzung endet nach der Ruhe.
- **AC-4:** Given das erste `Abnahme: nicht erreicht` / When die Runde läuft / Then wird die Registrierung freigegeben, `Abnahme: wieder geöffnet` kommentiert, das Issue geöffnet und `starts[n]` auf 0 gesetzt, sodass die Umsetzung erneut startet.
- **AC-5:** Given das zweite `Abnahme: nicht erreicht` / When die Runde läuft / Then wird nicht wieder geöffnet, `Abnahme: PO entscheidet` kommentiert und „Needs you“ nennt den Grund in Alltagssprache; die Aufgabe startet nicht und das Epic endet nicht.
- **AC-6:** Given der Stand `po` / When der PO `Abnahme: neu` ins Issue schreibt / Then beginnt ein neuer Anlauf mit zurückgesetztem Zähler; eine Zeile im Terminal des Dirigenten bewirkt das nicht.
- **AC-7:** Given der PO schließt das Issue während einer Prüfung (`closedAt` nach der Startmarke oder `not_planned`) / When die Runde läuft / Then öffnet der Dirigent es nicht, fragt nicht, und die Prüfsitzung wird beendet; vor jedem Öffnen wird neu gelesen.
- **AC-8:** Given `status:deferred` oder `Abnahme: zurückgestellt` / When die Runde läuft / Then gibt es keine Prüfsitzung und keine Frage; `Abnahme: neu` hebt die Zurückstellung auf.
- **AC-9:** Given eine geschlossene Aufgabe mit ruhender Umsetzungssitzung / When die Runde läuft / Then endet die Umsetzungssitzung wie bisher, weil `abnahme` erst nach `_eigene_pruefen` angehängt wird.
- **AC-10:** Given ein gh-Fehler oder ein Neustart des Dirigenten / When die Runde läuft / Then wird bei Fehlern nichts geöffnet oder gestartet, und nach einem Neustart ergibt sich der Stand allein aus den Kommentaren, ohne doppelte Prüfung.
- **AC-11:** Given kein Urteil nach 30 Minuten ohne lebende Prüfsitzung / When die Runde läuft / Then erscheint ein Grund unter „Needs you“, und es wird weder geöffnet noch neu geprüft.
- **AC-12:** Given der alte Dirigent und die bestehenden Tests zu `_1150` und `_1151` / When die Suite läuft / Then bleibt alles grün; `dirigent.py` und `dirigent_abnahme.py` sind unverändert.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kein neues Muster: Der Zustand folgt dem schon beschlossenen Weg des neuen Dirigenten (Wahrheit in `hc` und GitHub) und vermeidet bewusst eine zweite Ablage; das Wiederverwenden bestehender reiner Funktionen ist keine Grundsatzentscheidung.

## Definition of Done

Neue Tests erst rot, dann grün; volle Testsuite (`pytest -n 4`) grün; CHANGELOG und Version erhöht; `docs/dirigent.md` angepasst; Abnahmelauf mit Ersatz-`hc` belegt erreicht, erstes und zweites „nicht erreicht“, PO-Schließung und Zurückstellung; Issue-Kommentar mit Ergebnis; Version veröffentlicht.

## Known Limitations

- **Epic-Abnahme (#1188) fehlt noch:** Das Ziel des ganzen Epics wird nicht geprüft und nicht vorgestellt; das Epic endet weiter, sobald alle Aufgaben erledigt sind.
- **Wartezeitpunkt (#1189) fehlt noch:** `Abnahme: warten bis <ISO>` (Nachweis erst ab einem Zeitpunkt, #1043) ist nicht Teil dieser Spec; bis dahin gibt es keine verzögerte Prüfung.
- Neues Verhalten gilt nur im neuen Dirigenten (`dirigent_herdr.py`); der alte Dirigent und `abnahmen.json` bleiben unverändert, keine Umstellung von Server oder iMac.
- Die Startmarke steht vor dem Start der Prüfsitzung: scheitert `hc run`, meldet der Dirigent das als Grund, und erst `Abnahme: neu` startet die Prüfung neu.
- Schließt der PO eine Aufgabe nach einem Urteil von Hand wieder (ohne `wieder geöffnet`), gilt sie ohne weitere Prüfung als erledigt.
- Pro Runde liest der Dirigent je nicht endgültig geprüfter, geschlossener Aufgabe Issue und Kommentare per gh; endgültige Stände merkt er sich nur im Prozess.

## Changelog

- 2026-12-18: Initial spec created (#1152, Teil 1 von 3: #1152, #1188, #1189)
