---
entity_id: fix-1121-hauptordner-reste
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [hauptordner, nachziehen, sync-main, datenverlust]
workflow: fix-1121-hauptordner-reste
---

# Hauptordner-Nachziehen scheitert nicht mehr an inhaltsgleichen unversionierten Dateien (#1121, Schritt 1)

## Approval

- [ ] Approved

## Purpose

Unversionierte Dateien, die byteweise mit dem eingehenden Stand übereinstimmen, lassen `git merge --ff-only` im Hauptordner scheitern; der Ordner bleibt dann beliebig weit zurück. Diese Änderung zieht in diesem Fall selbst nach, ohne je Arbeit zu verlieren, nennt abweichende Dateien mit Pfad, beendet einen langsamen Merge nicht mehr per Signal und protokolliert jeden Merge, damit die ungeklärte Abbruch-Ursache vom Server beim nächsten Mal belegbar ist.

## Source

- **File:** `core/hooks/session_banner.py`, `core/hooks/main_folder_heal.py` (neu), `core/hooks/session_singleton_guard.py`
- **Identifier:** `_pull_forward`, `_ff_merge`, `_retry_after_failed_merge`, `SyncResult`, `heal_untracked` (neu), `_sync_main_message`, `_do_sync_main`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `session_banner.sync_folder` | function | gemeinsamer Kern für Banner, Automatik nach Push und `sync-main` (#1069) |
| `post_bash._main_folder_note` | function | zeigt den Hinweis nach Push, prüft auf `nicht_nachgezogen`, bleibt unverändert |
| `session_singleton_guard._do_sync_main` | function | Befehl `sync-main`, Meldung je Status |
| `setup.py` | module | kopiert `core/hooks/*.py` per Glob, braucht keine Anpassung |
| `docs/specs/fix-1069-hauptordner-nachziehen.md` | spec | Vorgänger, gemeinsamer Kern |
| `docs/specs/fix-399-start-wartung.md` | spec | frühere Entscheidung „Merge bei Zeitüberschreitung per SIGTERM beenden“, wird hier gekippt |

## Scope

- **Affected Files:** `core/hooks/main_folder_heal.py` (CREATE), `core/hooks/session_banner.py` (MODIFY), `core/hooks/session_singleton_guard.py` (MODIFY), `tests/test_hauptordner_reste_1121.py` (CREATE), `docs/architektur.md` (MODIFY, Abschnitte sync-main ~419 und Banner ~384), `docs/bedienung.md` (MODIFY, Zeile 91), `CHANGELOG.md` und Versionsdatei (MODIFY, Bump 4.66.1)
- **Estimated Changes:** App-Code ca. +150/-20 LoC; `post_bash.py` bleibt unverändert, nur Test.

**Nicht in Scope:**
- Reste eines abgebrochenen Nachziehens heilen (geänderte oder abgeschnittene versionierte Dateien), alte `index.lock`, Betriebsnachweis Server und iMac: #1141.
- Schreibsperre aus Worktree-Sitzungen in den Hauptordner: #1142.
- Neue Einstellung: keine.

## Implementation Details

1. **Heilmodul** `core/hooks/main_folder_heal.py`, Aufruf in `_pull_forward` nach `_blocker(...) is None` und Budgetprüfung, vor dem Merge. Es wirft nie.
   - Kandidaten: `git diff --name-only -z --no-renames --diff-filter=A HEAD <upstream>`; ein Pfad ist Kandidat, wenn er auf der Platte existiert (lexists) oder ein Elternteil als Datei oder Symlink im Weg liegt.
   - Unversioniert zählt nur, was Git selbst so sieht: `git --literal-pathspecs ls-files --others -z -- <Kandidaten>` ohne exclude-Optionen (also samt ignorierter Dateien), in Blöcken. Eine reine Umbenennung in Groß-/Kleinschreibung auf macOS bleibt unberührt, weil die Datei versioniert ist.
   - Gleich heißt: reguläre Datei, Ausführbit gleich (Modus 100644/100755 aus `git ls-tree -z`), Roh-Bytes gleich (`git hash-object --no-filters` ist die Blob-ID). Symlink, Verzeichnis im Weg, Datei auf einem Elternpfad und abweichende Zeilenenden gelten als abweichend.
   - Mindestens eine abweichend: nichts verschieben, kein Merge, Status `nicht_nachgezogen`, Grund: „Im Hauptordner liegen nicht versionierte Dateien, die vom neuen Stand abweichen und deshalb nicht angefasst wurden: <Pfad>, <Pfad>“ mit höchstens 5 Pfaden, danach „ und N weitere“.
   - Alle gleich: per `os.rename` nach `<git-dir>/agentos-reste/<UTC-Zeitstempel-eindeutig>/<Pfad>` verschieben, nie löschen, dann Merge. Scheitert der Merge endgültig (auch der eine Wiederholungsversuch in `_retry_after_failed_merge` ist beendet und der Rückstand besteht weiter, also Status `nicht_nachgezogen`), werden die Dateien zurückgeschoben, ohne je ein vorhandenes Ziel zu überschreiben. Scheitert ein Verschieben mittendrin, wird bereits Verschobenes zurückgeschoben und nicht nachgezogen.
   - Jeder Fehler beim Prüfen: weiter zum Merge, den Git dann selbst verweigert; nie eine Datei verlieren.
2. **`_ff_merge`** erhält zusätzlich `--no-overwrite-ignore`. Am echten Git 2.54 belegt: ohne den Schalter wird eine ignorierte Datei mit anderem Inhalt beim Fast-Forward still überschrieben (rc 0), mit Schalter bricht Git ab (rc 1) und die Datei bleibt.
3. **Wartezeit** (`_MERGE_TIMEOUT_S`): Umsetzung der Issue-Forderung „das Nachziehen hinterlässt bei Abbruch keinen halben Stand“. Der Merge wird nicht mehr per SIGTERM beendet, es wird nur nicht mehr gewartet. `_ff_merge` unterscheidet Erfolg, gescheitert und läuft noch. Neuer `SyncResult`-Status `laeuft_noch`: kein zweiter Merge-Versuch (auch nicht in `_retry_after_failed_merge`), kein Zurückschieben. Banner und `post_bash` geben dafür keinen Hinweis aus. `sync-main`: Exit 1, Meldung „Haupt-Ordner <Pfad> wird noch nachgezogen, das läuft im Hintergrund zu Ende. Gleich erneut prüfen.“ ohne „nichts geaendert“. `_term_group` entfällt, wenn kein Aufrufer bleibt.
4. **Merge-Protokoll:** Umsetzung der Issue-Forderung „Ursache des Abbruchs untersucht“. Der Merge läuft über `sh -c '"$@" ; rc=$?; echo "exit=$rc"; exit $rc'` (Argumente als Positionsparameter, nie in den Text eingesetzt), stdout und stderr angehängt an `<git-dir>/agentos-nachziehen.log`, je Versuch eine Kopfzeile mit UTC-Zeit und Ziel; ab 64 KB beginnt die Datei neu. So steht der Exit-Code auch bei Ende im Hintergrund und bei Signal (128+n) fest. Ist das Protokoll nicht schreibbar, läuft der Merge trotzdem. Schlägt der Merge fehl, bleibt der Grundtext „Das Nachziehen ist fehlgeschlagen oder hat zu lange gedauert“, ergänzt um den Pfad des Protokolls.
5. **Doku:** `docs/architektur.md`, `docs/bedienung.md:91` (ein Satz: gleiche Dateien stören nicht, abweichende werden genannt), Docstring von `_do_sync_main` (Zusage „kein reset/checkout/stash/rebase“ bleibt, Verschieben ist neu und wird genannt), CHANGELOG, Version 4.66.1.

## Expected Behavior

- **Input:** Hauptordner im Rückstand, im Weg liegen unversionierte (auch ignorierte) Dateien am Zielpfad eingehender Dateien.
- **Output:** Alle gleich: Hauptordner auf Upstream, Kopien in `agentos-reste`. Eine oder mehr abweichend: Hauptordner unverändert, Meldung mit den Pfaden. Langsamer Merge: Status `laeuft_noch`.
- **Side effects:** Verschobene Dateien in `<git-dir>/agentos-reste/<Zeit>/`; Protokoll `<git-dir>/agentos-nachziehen.log`.

## Known Limitations

- `agentos-reste` wird nicht automatisch geleert (klein, im Git-Ordner).
- Scheitert ein im Hintergrund weiterlaufender Merge, bleiben die verschobenen Dateien in `agentos-reste`; ihr Inhalt ist auf dem Server identisch, der nächste Lauf zieht nach.
- Die Ursache des Server-Abbruchs (126 Commits Rückstand, auf 524288 Bytes abgeschnittene Datei) ist unbelegt; das 4-s-Limit scheidet aus. Das Protokoll soll sie beim nächsten Mal klären, die Heilung der Reste folgt in #1141.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Hauptordner mit inhaltsgleichen unversionierten Dateien zieht per `sync-main` nach, die Dateien liegen als Kopie in `agentos-reste`; bei abweichenden Dateien bleibt alles unberührt und die Meldung nennt sie
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere `tests/test_main_folder_sync_1069.py`, `tests/test_sync_main_169.py`, `tests/test_banner_behind_origin_185.py`)

## Acceptance Criteria

- **AC-1:** Given ein Hauptordner im Rückstand mit unversionierten Dateien, die byteweise gleich den eingehenden sind / When `sync_folder` bzw. `sync-main` läuft / Then ist er auf dem Upstream (`nachgezogen`) und je eine Kopie liegt unter `agentos-reste`
  - Test: tests/test_hauptordner_reste_1121.py::test_gleiche_unversionierte_werden_nachgezogen
- **AC-2:** Given die gleichen Dateien sind zusätzlich ignoriert / When nachgezogen wird / Then gelingt das Nachziehen ebenso und die Kopie liegt in `agentos-reste`
  - Test: tests/test_hauptordner_reste_1121.py::test_gleiche_ignorierte_werden_nachgezogen
- **AC-3:** Given eine abweichende unversionierte Datei neben gleichen / When nachgezogen werden soll / Then bleibt HEAD stehen, alle Dateien sind unverändert und die Meldung nennt nur die abweichende
  - Test: tests/test_hauptordner_reste_1121.py::test_eine_abweichende_haelt_alles_an
- **AC-4:** Given mehr als 5 abweichende Dateien / When nachgezogen werden soll / Then nennt die Meldung genau 5 Pfade plus „und N weitere“
  - Test: tests/test_hauptordner_reste_1121.py::test_mehr_als_fuenf_pfade_gekuerzt
- **AC-5:** Given eine ignorierte Datei mit anderem Inhalt am Zielpfad / When nachgezogen wird, und getrennt davon, wenn `_ff_merge` allein aufgerufen wird / Then wird sie nie überschrieben und im ersten Fall genannt
  - Test: tests/test_hauptordner_reste_1121.py::test_ignorierte_abweichende_nicht_ueberschrieben
  - Test: tests/test_hauptordner_reste_1121.py::test_ff_merge_allein_ueberschreibt_ignorierte_nicht
- **AC-6:** Given am Zielpfad liegt ein abweichendes Ausführbit, ein Symlink, ein Verzeichnis im Weg oder eine Datei auf einem Elternpfad / When nachgezogen werden soll / Then gilt der Fall als abweichend, nichts wird angefasst und der Pfad genannt
  - Test: tests/test_hauptordner_reste_1121.py::test_abweichende_arten_gelten_als_abweichend
- **AC-7:** Given der Merge scheitert, nachdem gleiche Dateien verschoben wurden / When das Nachziehen endet / Then liegen alle Dateien wieder an ihrem Platz, ohne ein vorhandenes Ziel zu überschreiben
  - Test: tests/test_hauptordner_reste_1121.py::test_merge_scheitert_dateien_zurueck
- **AC-8:** Given ein Merge, der länger als die (per monkeypatch verkürzte) Wartezeit dauert / When nachgezogen wird / Then wird er nicht beendet, der Status ist `laeuft_noch`, der Merge kommt danach fertig an und die `sync-main`-Meldung enthält kein „nichts geaendert“
  - Test: tests/test_hauptordner_reste_1121.py::test_langsamer_merge_laeuft_zu_ende
- **AC-9:** Given ein gescheiterter Merge / When das Protokoll gelesen wird / Then enthält `agentos-nachziehen.log` die Git-Meldung und `exit=`, und der Grund nennt den Pfad des Protokolls
  - Test: tests/test_hauptordner_reste_1121.py::test_gescheiterter_merge_wird_protokolliert
- **AC-10:** Given ein Fehler im Heilmodul / When nachgezogen wird / Then entsteht keine Ausnahme und keine Datei geht verloren
  - Test: tests/test_hauptordner_reste_1121.py::test_fehler_im_heilmodul_verliert_nichts
- **AC-11:** Given unbeteiligte unversionierte Dateien im Hauptordner / When nachgezogen wird / Then bleiben sie unberührt
  - Test: tests/test_hauptordner_reste_1121.py::test_unbeteiligte_dateien_bleiben
- **AC-12:** Given eine reine Umbenennung in Groß-/Kleinschreibung bzw. Pfade mit Leerzeichen, Umlaut und Glob-Zeichen / When nachgezogen wird / Then ist der Status `nachgezogen`, die umbenannte versionierte Datei liegt nicht in `agentos-reste`, und jede gleiche Datei mit Sonderpfad liegt dort unter ihrem unveränderten Pfad
  - Test: tests/test_hauptordner_reste_1121.py::test_gross_kleinschreibung_und_sonderpfade
- **AC-13:** Given eine abweichende unversionierte Datei / When der Hinweis nach Push (`post_bash`) bzw. beim Start (Banner) entsteht / Then nennt er die abweichenden Pfade
  - Test: tests/test_hauptordner_reste_1121.py::test_hinweis_nach_push_und_banner_nennt_pfade

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), alle mit echtem Git in Wegwerf-Repos nach dem Muster von `tests/test_main_folder_sync_1069.py` (Bare-Origin, Hauptordner als Klon, Pusher-Klon):
- `pytest tests/test_hauptordner_reste_1121.py`
- Regression: `pytest tests/test_main_folder_sync_1069.py tests/test_sync_main_169.py tests/test_banner_behind_origin_185.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Zusage aus #169 und #1069 „überschreibt nie Arbeit“ bleibt bestehen. Verworfen: Löschen statt Verschieben (wie im Issue vorgeschlagen), weil ein Wettlauf zwischen Vergleich und Löschen Daten kosten könnte; ebenso `git reset --hard` und `merge -f` aus demselben Grund. Die frühere Entscheidung aus #399, einen Merge bei Zeitüberschreitung per SIGTERM zu beenden, wird gekippt: ein mitten im Schreiben beendeter Merge kann grundsätzlich halbe Stände hinterlassen (für den Server-Fall scheidet das 4-s-Limit als Ursache aus).

## Changelog

- 2026-12-17: Initial spec created
