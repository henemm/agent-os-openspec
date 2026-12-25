---
entity_id: fix-1613-selbst-clear
type: bugfix
created: 2026-12-25
updated: 2026-12-25
status: draft
version: "1.0"
workflow: fix-1613-selbst-clear
tags: [herdr, kontext, leitstand, 1178]
---

# Selbst-/clear bleibt hängen, Leitstand erfährt nichts (Issue #1613)

## Approval

- [ ] Approved

## Purpose

Am 25.12.2026 wollte sich die Server-Sitzung t65 (henemm-infra#896) per `/clear` frisch fortsetzen. `hc keys t65 / c l e a r` lief nach 10 s in den Zeitablauf (`kontext.log`: `07:50:30 t65: hc keys /clear fehlgeschlagen (Exit -1: TimeoutExpired)`), die Tasten kamen aber verspätet doch an. `_leeren` las die Zeile sofort, fand noch kein `/clear`, nahm nichts zurück und gab auf; der Helfer endete (`helfer: null`). Einen neuen Versuch gäbe es erst beim nächsten Zugende, das in einer ruhenden Sitzung nie kommt. Der Leitstand meldet nur `blocked`, eine ruhende Sitzung (done/idle) mit `openspec.turn=claude` fiel durch. Ergebnis: drei Stunden Stillstand ohne Meldung.

Nachgestellt in einer Wegwerf-Claude-Sitzung: Mit offenem Befehlsmenü liest `_getippt` die Zeile korrekt als `/clear`. Das Lesen funktioniert, nur der Zeitpunkt war falsch.

## Source

- **File:** `core/hooks/herdr_kontext.py` (`_leeren`, `helfer`), `core/hooks/leitstand_warten.py` (`lesen`)
- **Identifier:** `_leeren`, `lesen`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/herdr_kontext.py` `_uebernehmen` / `_frisch` | function | Rückfall Ersatzsitzung aus #1178 |
| `core/hooks/herdr_bridge.py` `_app_turn` | function | setzt `openspec.turn` (`claude` = Claude ist am Zug) und `openspec.next` |
| `core/hooks/leitstand_warten.py` `abgleich` | function | meldet eine Wartestelle einmal je `wartet`-Wert |
| `tests/test_herdr_kontext_1178.py`, `tests/test_leitstand_warten*.py` | test | bestehende Fälle bleiben grün |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/herdr_kontext.py | MODIFY | Nachlauf nach Fehlschlag von `hc keys`, enter-Wiederholung, Rückfall Ersatzsitzung |
| core/hooks/leitstand_warten.py | MODIFY | ruhende Sitzung mit `openspec.turn=claude` als Wartestelle melden |
| tests/test_selbst_clear_1613.py | CREATE | Tests zu AC-1 bis AC-6 |
| changes/1613-selbst-clear.md | CREATE | Notizdatei |

### Estimated Changes

- Files: 2 Hook-Dateien, 1 Test, 1 Notiz
- LoC: ca. +90 App-Code
- Risk Level: LOW (kein Datenverlust, kein Gate, nur interne Steuerung)

## Implementation Details

**A. `_leeren` (herdr_kontext.py)**
1. Schlägt `hc keys … /clear` fehl, liest der Helfer die Eingabezeile wiederholt bis zu `OPENSPEC_KONTEXT_NACHLAUF` Sekunden (Standard 15), im Takt `OPENSPEC_KONTEXT_TAKT`. Zeigt sie genau `/clear`, geht es weiter wie nach erfolgreichem Tippen (Marke prüfen, enter). Sonst `_zuruecknehmen` mit dem zuletzt gelesenen Inhalt (wie heute, sechs Rücktasten nur wenn die Zeile auf `/clear` endet).
2. Kommt nach enter kein SessionStart (source=clear) in der Frist, liest der Helfer die Zeile: steht dort genau `/clear` und die Marke ist unverändert, drückt er enter **einmal** erneut und wartet nochmals die Frist. Erst danach `_zuruecknehmen`.
3. Rückgabe von `_leeren` unterscheidet „abgebrochen wegen neuer Marke/Eingabe“ von „Leeren gescheitert“. Nur im zweiten Fall und nur bei unveränderter Marke folgt der Rückfall aus #1178: `_uebernehmen(binary, term, daten)` (frische Ersatzsitzung; nie bei offener Entscheidung, nie aus einer Ersatzsitzung). Protokollzeile nennt den Rückfall.
4. Trifft zwischen Antwort und `/clear` eine Nachricht ein (neue Marke), bleibt es wie heute: kein enter, `/clear` zurücknehmen, kein Rückfall; das nächste Zugende startet einen neuen Helfer.

**B. `lesen` (leitstand_warten.py)**
1. Für Projektsitzungen mit Status `done` oder `idle` holt `lesen` per `hc get` die Labels und `status_ms`; zwischengespeichert je Adresse mit Schlüssel (Status, `turn`-Zähler aus `hc ls`), damit nicht jede Runde jede ruhende Sitzung abgefragt wird. Ist der Stillstand laut Zwischenspeicher fällig, wird vor der Meldung einmal frisch gelesen.
2. Gilt `openspec.turn == "claude"`, `openspec.next` nicht leer und ruht die Sitzung seit mindestens `OPENSPEC_LEITSTAND_STILLSTAND` Sekunden (Standard 600, gemessen ab `status_ms`), setzt der Eintrag `wartet = status_ms` und `grund = "steht still seit <N> Min, obwohl Claude am Zug ist; nächster Schritt: <next>"`. `abgleich` meldet das genau einmal je Stillstand (neuer `status_ms` = neuer Stillstand).
3. Der ⏳-Schluss der letzten Antwort ändert daran nichts: maßgeblich sind Status und `openspec.turn`. Sitzungen mit `turn` `wartet` oder `du` werden nie als Stillstand gemeldet.

## Expected Behavior

- **Input:** Helfer tippt `/clear`; Leitstand liest `hc ls` / `hc get` im Takt.
- **Output:** Verspätet angekommenes `/clear` wird erkannt und abgeschickt; scheitert das Leeren endgültig, übernimmt eine Ersatzsitzung; eine ruhende Sitzung, in der Claude am Zug ist, erzeugt nach der Frist genau eine Wartemeldung beim Leitstand.
- **Side effects:** bis zu `NACHLAUF` Sekunden längerer Helferlauf; ein zusätzliches `hc get` je ruhender Projektsitzung und Statuswechsel.

## Acceptance Criteria

- **AC-1 (Eingabe verspätet angenommen):** `hc keys /clear` meldet Zeitablauf, die Zeile zeigt kurz danach `/clear` → enter wird gedrückt, nach SessionStart wird der Auftrag gesendet.
- **AC-2 (Eingabe nicht angenommen):** `hc keys` scheitert und die Zeile zeigt in der Nachlauffrist nie `/clear` → kein enter; Rückfall Ersatzsitzung (`_frisch` aufgerufen), Protokoll nennt beides.
- **AC-3 (enter verpufft):** nach enter kein SessionStart, Zeile zeigt noch `/clear` → enter genau einmal wiederholt; danach SessionStart → Auftrag gesendet. Bleibt er aus → `/clear` zurückgenommen und Rückfall Ersatzsitzung.
- **AC-4 (Nachricht zwischen Antwort und /clear):** Marke ändert sich, während `hc keys` hängt → kein enter, `/clear` zurückgenommen, keine Ersatzsitzung; das nächste Stop startet einen neuen Helfer.
- **AC-5 (ruhende Sitzung mit ⏳ weckt den Leitstand):** Sitzung `done`, `openspec.turn=claude`, `openspec.next=/50-implement #896`, `status_ms` 11 Min alt, letzte Antwort mit ⏳ → `abgleich` liefert genau eine Meldezeile mit „steht still“ und dem nächsten Schritt; die nächste Runde ohne Änderung meldet nichts.
- **AC-6 (keine Fehlalarme):** dieselbe Sitzung nach 5 Min, oder mit `openspec.turn` `wartet`/`du`, oder ohne `openspec.next` → keine Meldung. Status `working` → unverändert wie heute.

## Test Plan

Neue Datei `tests/test_selbst_clear_1613.py`, aufgebaut auf der `welt`-Fixture aus `tests/test_herdr_kontext_1178.py` (gefälschtes `hc` mit Bildschirm-Folge, Protokoll, Marke):

- `test_ac1_keys_timeout_late_clear_is_sent`: keys-Exit -1, Bildschirm erst leer, dann `/clear` → enter, Auftrag gesendet.
- `test_ac2_keys_failed_never_lands_falls_back_to_replacement`: keys-Exit -1, Zeile bleibt leer → kein enter, `_frisch` aufgerufen.
- `test_ac3_enter_repeated_once_when_clear_still_in_line`: kein SessionStart nach erstem enter, Zeile `/clear` → zweites enter, dann SessionStart → gesendet; Variante ohne SessionStart → zurückgenommen, Ersatzsitzung.
- `test_ac4_message_during_keys_aborts_without_fallback`: Marke wechselt während keys → kein enter, kein `_frisch`, nächstes Stop startet Helfer.
- `test_ac5_resting_session_with_turn_claude_reported_once` und `test_ac6_no_false_alarms` gegen `leitstand_warten.lesen`/`abgleich` mit gefälschtem `_hc`.

Bestehende Läufe: `tests/test_herdr_kontext_1178.py`, `tests/test_leitstand_warten*.py` mit `pytest -n 4`.

## Known Limitations

- Warum `hc keys` überhaupt 10 s brauchte, ist nicht geklärt (Herdr-App-Seite); der Fix macht den Helfer robust gegen die Verzögerung.
- Läuft beim Leitstand der Warter nicht, kommt auch die Stillstandsmeldung nicht an (unverändert).

## Definition of Done

- Neue Tests zuerst rot, dann grün; `tests/test_herdr_kontext_1178.py` und Leitstand-Tests grün (`pytest -n 4`).
- Notizdatei `changes/1613-selbst-clear.md`.
