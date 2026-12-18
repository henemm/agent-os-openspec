---
entity_id: fix-1141-reste-nachziehen
type: bugfix
created: 2026-12-18
updated: 2026-12-18
status: draft
version: "1.0"
tags: [hauptordner, nachziehen, sync-main, datenverlust, reste]
workflow: fix-1141-reste-nachziehen
---

# Reste eines abgebrochenen Nachziehens im Hauptordner erkennen und heilen (#1141, Schritt 2 aus #1121)

## Approval

- [ ] Approved

## Purpose

Bricht ein Nachziehen mitten im Schreiben ab, bleiben im Hauptordner geänderte oder abgeschnittene versionierte Dateien zurück (belegt auf dem Server: 7 Dateien geändert, `CHANGELOG.md` auf genau 524288 Bytes abgeschnitten). Heute meldet `_blocker` dann „ungespeicherte Änderungen“, und kein späteres Nachziehen kommt je durch. Diese Änderung erkennt solche Reste nachweislich byteweise, sichert sie nach `.git/agentos-reste/<Zeit>/`, stellt den Stand her und zieht nach; alles, was nicht eindeutig ein Rest ist, bleibt unberührt und wird mit Pfad genannt.

## Source

- **File:** `core/hooks/main_folder_heal.py`, `core/hooks/session_banner.py`, `core/hooks/session_singleton_guard.py`
- **Identifier:** `heal_remnants` (neu), `heal_stale_lock` (neu), `_pull_forward`, `_heal`, `_restore`, `_blocker`, `_do_sync_main`, `_sync_main_message`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `main_folder_heal` (`_run`, `_stash_dir`, `_move_aside`, `_put_back`, `restore`, `heal_untracked`) | module | Bausteine aus #1121: Verschieben nach `agentos-reste`, Zurücklegen, Hash-Vergleich gegen den `upstream`-Baum, wirft nie |
| `session_banner.sync_folder` / `_pull_forward` | function | gemeinsamer Kern für Banner, Automatik nach Push (`post_bash.py`) und `sync-main` |
| `session_singleton_guard._do_sync_main` | function | Befehl `sync-main`, einziger Ort der `index.lock`-Sicherung |
| `post_bash.py` (Zeilen ~340-370) | module | Automatik nach Push/Merge, nutzt denselben Kern, bleibt unverändert |
| `docs/specs/fix-1121-hauptordner-reste.md` | spec | Vorgänger: nie löschen, im Zweifel unverändert lassen, jeder Fehler im Heil-Modul ergibt heutiges Verhalten |
| `docs/specs/fix-399-start-wartung.md` | spec | SIGTERM statt SIGKILL wegen `index.lock`; Flow vor Abwehr (#734): keine Härtung gegen Umgehung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/main_folder_heal.py` | MODIFY | `heal_remnants` (Prüfung, Sicherung, `checkout`), `heal_stale_lock`, ca. +95 |
| `core/hooks/session_banner.py` | MODIFY | Einhängung in `_pull_forward` vor dem Ergebnis „ungespeicherte Änderungen“, Rückgabe der Sicherung an `_restore`, Schalter für die Lock-Sicherung, ca. +20 |
| `core/hooks/session_singleton_guard.py` | MODIFY | `_do_sync_main` schaltet die Lock-Sicherung ein, Hinweis in der Meldung, Docstring, ca. +10 |
| `tests/test_reste_nachziehen_1141.py` | CREATE | Tests mit echtem Git in tmp-Repos |
| `docs/bedienung.md` | MODIFY | ein Satz: Reste eines abgebrochenen Nachziehens heilen sich, Abweichendes wird genannt |
| `CHANGELOG.md` | MODIFY | Eintrag 4.69.3 |
| `.claude-plugin/plugin.json` | MODIFY | Versionsbump 4.69.2 auf 4.69.3 |

### Estimated Changes

- Files: 7 (davon 3 App-Code)
- LoC: ca. +120/-5 App-Code, Tests nicht gezählt

**Nicht in Scope:** Ursachenjagd, warum der Abbruch entstand (unbekannt, bleibt als offene Notiz); versionierte `.pyc` (#980); Schreibsperre aus Worktrees (#1142); neue Einstellung (keine).

## Implementation Details

Neue Funktion `heal_remnants(folder, upstream, timeout)` in `core/hooks/main_folder_heal.py`. Rückgabe wie `heal_untracked`: `(Grund | None, gesicherte Dateien)`. Sie wirft nie; jede Ausnahme ergibt das heutige Verhalten (blockieren mit dem bisherigen Grund). Aufruf aus `_pull_forward` nur, wenn `_blocker` genau den Grund „ungespeicherte Änderungen an versionierten Dateien“ liefert (alle anderen Blocker bleiben unverändert). Zeitbudget wie `_heal`: `left(3)`; ist es überschritten, wird blockiert.

Regeln in dieser Reihenfolge:

1. Gestagte Änderung (`git diff --cached --name-only` nicht leer) blockiert immer, Grund wie heute.
2. Kandidatenmenge: `git diff --name-only -z HEAD <upstream>`. Jede geänderte oder fehlende versionierte Datei muss darin liegen, sonst blockieren mit Pfaden (höchstens 5, danach „ und N weitere“).
3. Je Datei werden die Roh-Bytes gegen den Blob aus `upstream` verglichen. **Voll:** identisch. **Anfang:** Länge größer 0, Vielfaches von 4096 und echter Anfang des Blobs. **Leer oder fehlend:** Länge 0 oder gelöscht; zählt nur, wenn mindestens eine Datei voll passt. Alles andere (auch Typänderung, Modusänderung, Symlink, Länge 4095 oder 4097) ist abweichend: nichts wird angefasst, die Pfade werden genannt.
4. Passen alle: Arbeitskopien nach `<git-dir>/agentos-reste/<UTC-Zeit>/<Pfad>` verschieben (nie löschen), dann `git checkout HEAD -- <Pfade>` nur für diese Pfade (Index bleibt unberührt), danach der normale `--ff-only`-Merge. Scheitert der Merge endgültig, legt der bestehende Mechanismus (`_restore`/`restore`) die Sicherung zurück. Scheitert die Sicherung oder das `checkout` mittendrin, wird Verschobenes zurückgelegt und nicht nachgezogen.
5. Verwaiste `index.lock` (älter als 10 Minuten, nur das Alter zählt) wird ausschließlich bei `sync-main` nach `<git-dir>/agentos-reste/<UTC-Zeit>/index.lock` verschoben und in der Meldung genannt. Banner und Automatik fassen sie nie an; der Schalter dafür kommt als Parameter von `_do_sync_main` in den gemeinsamen Kern.

Unversionierte Dateien werden nie berührt (kein `clean`, kein `reset`). Die Zusage „kein reset/checkout“ in `_do_sync_main` war schon in #1121 für nachweisliche Reste gelockert und wird im Docstring entsprechend benannt.

### Varianten

| Variante | Wirkung | Risiko | Zeilen |
|---|---|---|---|
| A (gewählt): prüfen, sichern in `agentos-reste`, `checkout` einzelner Pfade, dann Merge | heilt nachweisliche Reste, nichts geht verloren | gering: Vergleich ist byteweise, Sicherung vorher | ca. +120 |
| B: `git stash` als Sicherung | wie A | Stash ist mit allen Worktrees geteilt, schwerer zu belegen, Konflikt mit der Sitzungs-Stash-Regel | ca. +90 |
| C: `reset --hard` bei nachweislichem Rest | einfachste Heilung | löscht die Arbeitskopie ohne eigene Sicherung, bricht „nichts wird gelöscht“ | ca. +60 |
| D: nichts bauen, Server und iMac von Hand bereinigen | Fall weg | Rest kommt wieder, keine Automatik | 0 |

Begründung der Wahl: A erfüllt die Akzeptanz des Issues („nichts wird gelöscht“, Sicherung in `.git/agentos-reste/`) und hält die Sicherung als eigenen, nachvollziehbaren Zustand. B scheitert am geteilten Stash, C am Löschen ohne Sicherung (Flow vor Abwehr, #734, würde C stützen, die Vorgabe „nichts löschen“ und das Issue kippen das), D heilt nicht dauerhaft.

## Expected Behavior

- **Input:** Hauptordner im Rückstand, geänderte oder fehlende versionierte Dateien, die nach `status --untracked-files=no` heute „ungespeicherte Änderungen“ ergeben.
- **Output:** Alle Dateien nachweislich Rest: Hauptordner auf Upstream (`nachgezogen`), Kopien in `agentos-reste`. Sonst: Hauptordner unverändert, Meldung nennt bis zu 5 Pfade.
- **Side effects:** Sicherung unter `<git-dir>/agentos-reste/<Zeit>/`; bei `sync-main` zusätzlich eine alte `index.lock` dort.

## Known Limitations

- `agentos-reste` wird nicht automatisch geleert.
- Fehlheilung einer echten Änderung, die zufällig mit `upstream` übereinstimmt, ist unschädlich: Inhalt gleich Upstream, Sicherung existiert.
- Die Herkunft des Abbruchs bleibt unbekannt (nachstellbar nur mit RLIMIT_FSIZE von 512 KiB); das Merge-Protokoll aus #1121 soll sie beim nächsten Mal belegen.
- Der Betriebsnachweis auf Server und iMac (#1034) ist ein Nachweis nach dem Release und nicht Teil der automatischen Tests: Haupt-Ordner auf origin/main, unversionierte Dateien noch da; vorher `ulimit -f` und versionierte `.pyc` (#980) prüfen. Er läuft in Phase 7/Deploy und nie aus den Tests.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Hauptordner mit einem Rest aus vollen und abgeschnittenen Dateien zieht per `sync-main` nach, die Reste liegen in `agentos-reste`; bei einer abweichenden Datei bleibt alles unberührt und die Meldung nennt sie
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere `tests/test_hauptordner_reste_1121.py`, `tests/test_main_folder_sync_1069.py`, `tests/test_sync_main_169.py`)

## Acceptance Criteria

- **AC-1:** Given ein Hauptordner im Rückstand, dessen geänderte Dateien teils voll gleich dem Upstream-Blob, teils auf ein Vielfaches von 4096 Bytes (größer 0) abgeschnittener Anfang davon sind / When `sync_folder` bzw. `sync-main` läuft / Then steht er auf dem Upstream (`nachgezogen`) und die Arbeitskopien liegen unter `.git/agentos-reste/<Zeit>/`
  - Test: tests/test_reste_nachziehen_1141.py::test_voller_und_abgeschnittener_treffer_wird_nachgezogen
- **AC-2:** Given eine geänderte Datei, die weder voll noch abgeschnittener Anfang des Upstream-Blobs ist, neben passenden / When nachgezogen werden soll / Then bleibt HEAD stehen, alle Dateien sind unverändert und die Meldung nennt den Pfad, bei mehr als 5 Pfaden genau 5 plus „und N weitere“
  - Test: tests/test_reste_nachziehen_1141.py::test_eine_abweichende_datei_haelt_alles_an
- **AC-3:** Given eine geänderte Datei, die nicht in `git diff HEAD <upstream>` vorkommt / When nachgezogen werden soll / Then wird blockiert, nichts verändert und der Pfad genannt
  - Test: tests/test_reste_nachziehen_1141.py::test_datei_ausserhalb_des_diffs_blockiert
- **AC-4:** Given eine gestagte Änderung neben sonst passenden Resten / When nachgezogen werden soll / Then wird blockiert und nichts verändert
  - Test: tests/test_reste_nachziehen_1141.py::test_gestagte_aenderung_blockiert
- **AC-5:** Given eine leere oder fehlende Datei als einziger Befund / When nachgezogen werden soll / Then wird blockiert; liegt daneben mindestens ein voller Treffer, wird geheilt und nachgezogen
  - Test: tests/test_reste_nachziehen_1141.py::test_leer_oder_fehlend_nur_neben_vollem_treffer
- **AC-6:** Given eine Datei, deren Länge 4095 oder 4097 Bytes beträgt und die ein Anfang des Blobs wäre / When nachgezogen werden soll / Then gilt sie als abweichend, es wird blockiert und nichts verändert
  - Test: tests/test_reste_nachziehen_1141.py::test_laenge_kein_vielfaches_von_4096_blockiert
- **AC-7:** Given eine Typänderung, Modusänderung oder ein Symlink an einem Kandidatenpfad / When nachgezogen werden soll / Then gilt der Fall als abweichend, es wird blockiert und der Pfad genannt
  - Test: tests/test_reste_nachziehen_1141.py::test_typ_modus_symlink_blockiert
- **AC-8:** Given ein erkannter Rest / When geheilt wird / Then liegt jede betroffene Arbeitskopie unter `.git/agentos-reste/<Zeit>/<Pfad>` mit ihrem alten Inhalt, und es wurde nichts gelöscht
  - Test: tests/test_reste_nachziehen_1141.py::test_sicherung_unter_agentos_reste_nichts_geloescht
- **AC-9:** Given ein erkannter Rest, bei dem der anschließende Merge endgültig scheitert / When das Nachziehen endet / Then liegt die Sicherung wieder an ihrem Platz, ohne ein vorhandenes Ziel zu überschreiben
  - Test: tests/test_reste_nachziehen_1141.py::test_merge_scheitert_sicherung_zurueck
- **AC-10:** Given eine verwaiste `index.lock`, älter als 10 Minuten / When `sync-main` läuft / Then liegt sie unter `agentos-reste/<Zeit>/index.lock` und die Meldung nennt das; bei Banner und Automatik bleibt sie unangetastet am Platz, und eine jüngere Lock wird nie bewegt
  - Test: tests/test_reste_nachziehen_1141.py::test_alte_index_lock_nur_bei_sync_main
- **AC-11:** Given eine Ausnahme im Heil-Modul (per monkeypatch ausgelöst) / When nachgezogen werden soll / Then entsteht keine Ausnahme, es wird wie heute mit „ungespeicherte Änderungen“ blockiert und keine Datei geht verloren
  - Test: tests/test_reste_nachziehen_1141.py::test_ausnahme_im_heilmodul_blockiert_wie_heute
- **AC-12:** Given das Zeitbudget ist für die Heilung nicht mehr ausreichend / When nachgezogen werden soll / Then wird blockiert und nichts verändert
  - Test: tests/test_reste_nachziehen_1141.py::test_zeitbudget_ueberschritten_blockiert
- **AC-13:** Given unversionierte Dateien im Hauptordner, die nicht zum Rest gehören / When ein Rest geheilt und nachgezogen wird / Then bleiben sie unverändert an ihrem Platz
  - Test: tests/test_reste_nachziehen_1141.py::test_unversionierte_dateien_bleiben_unberuehrt

## Test Plan

Automatische Tests, jeweils an eine AC oben gebunden, alle mit echtem Git in Wegwerf-Repos unter dem tmp-Ordner nach dem Muster von `tests/test_hauptordner_reste_1121.py` (Bare-Origin, Hauptordner als Klon, Pusher-Klon). Die Tests laufen nie gegen echte Rechner und nie per ssh. In Tests und Fixtures stehen weder echte Namen noch absolute Pfade außerhalb von tmp. Das Abschneiden wird durch Schreiben eines Präfixes nachgestellt, nicht per `ulimit`.

- `pytest tests/test_reste_nachziehen_1141.py`
- Regression: `pytest tests/test_hauptordner_reste_1121.py tests/test_main_folder_sync_1069.py tests/test_sync_main_169.py tests/test_banner_behind_origin_185.py`

Betriebsnachweis (Server, iMac #1034) erst nach dem Release als Nachweis in Phase 7/Deploy, nicht als Test.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Linie aus #1121 („nie löschen, im Zweifel unverändert lassen“) bleibt bestehen; die Heilung beruht auf einem byteweisen Nachweis und einer Sicherung vor jedem `checkout`. Verworfen sind Stash (geteilter Zustand), `reset --hard` (Löschen ohne Sicherung) und reine Handarbeit (keine Automatik), siehe Varianten.

## Changelog

- 2026-12-18: Initial spec created
