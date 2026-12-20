# Mini-Spec: versionen-bei-release (Issue #1326)

Heute ändert jede Auslieferung dieselben Stellen (Versionsnummer, Kopf von `CHANGELOG.md`, erzeugte Dateien mit Versionsnummer).
Ist eine durch, haben alle anderen einen Konflikt und wiederholen den Testlauf von 11 bis 15 Minuten.
Künftig liefert jede Änderung nur eine eigene Notizdatei; Version und Änderungsliste entstehen automatisch bei der Veröffentlichung.

## Entscheidung

- **Gewählt:** Notizdatei je Änderung, `release.yml` führt zusammen. Nur dieser Weg beseitigt die Konfliktursache.
- **Verworfen:** `ship.py` reiht sich ein (Konflikte bleiben); Merge Queue (löst Textkonflikte nicht); Release-PR nach jeder Änderung (zweiter voller Testlauf, mit #640 abgeschafft).
- **Kippt aus #640:** „Der PR enthält den Versions-Bump selbst“. Der Kern bleibt: höchstens ein zusätzlicher Testlauf.

## Belegt durch Probe (20.12.2026, Wegwerf-Zweige mit demselben Schutz wie `main`, wieder entfernt)

| Herkunft der grünen Pflicht-Checks | Push auf den geschützten Zweig |
|---|---|
| `workflow_dispatch` (Plan aus dem Intake) | abgelehnt, GH006 „3 of 3 required status checks are expected“, auch nach Ende des Laufs (Lauf 50597590805) |
| `push` auf einen Hilfszweig, `spec-gate` per `if` übersprungen | angenommen (Lauf 50597743079) |

Folge: Die Prüfung muss durch einen echten `push` auf den Hilfszweig starten. Ein Push mit `GITHUB_TOKEN` löst laut GitHub-Doku keine Läufe aus.
Nötig ist deshalb ein eigener Schreibschlüssel (Deploy Key) nur für dieses Repo, abgelegt als Actions-Secret `RELEASE_DEPLOY_KEY`.
Er schiebt den Versions-Commit zuerst auf den Hilfszweig und nach grünen Pflicht-Checks auch auf `main`; ohne grüne Pflicht-Checks kommt auch mit ihm nichts auf `main`. Der Schutz von `main` bleibt unverändert.
Alternative ohne Schlüssel: Die ausliefernde Sitzung baut den Versions-Commit lokal mit ihrer Anmeldung. Verworfen: hängt an einem laufenden Rechner und braucht eine eigene Sperre zwischen den Sitzungen.

## Scope

- In: neu `scripts/release_notes.py`; `scripts/release_check.py`, `scripts/ship.py`, `.github/workflows/release.yml`, `.github/workflows/ci.yml`; Ordner `changes/` mit `README.md`;
  Testhelfer `tests/_changelog.py`; Regeltexte in `docs/arbeitsweise.md`, `docs/architektur.md`, `CLAUDE.md`, `core/commands/60-validate.md`, `core/commands/bauen.md`, `core/agents/docs-updater.md` samt Generaten; Deploy Key und Secret.
- Out: inhaltliche Konflikte zweier Änderungen, Schutzregeln von `main`, Veröffentlichung in anderen Projekten.
- Schätzung: rund 230 Zeilen App-Code.

## Regel

- **Notizdatei** `changes/<Issue>-<kurzname>.md`: erste Zeile `bump: patch|minor|major`, danach ein CHANGELOG-Block ab `### `, der `#<Issue>` nennt. `changes/README.md` erklärt das Format und zählt nie als Notiz.
- **Zusammenführen** (`release_notes.py build`): höchste Stufe aller Notizen bestimmt die neue Version; alle Blöcke, nach Issue-Nummer sortiert, kommen in einen Abschnitt `## [x.y.z] - <Datum>`; ein gefüllter `[Unreleased]`-Text wandert mit hinein. Das Datum ist der Tag des Elterncommits (UTC), damit das Ergebnis wiederholbar ist. `plugin.json`, README, `CLAUDE.md`, `skills/` und `.claude/commands/` ziehen mit; die Notizen werden gelöscht.
- **Ablauf in `release.yml`:** (1) Liegt eine noch nicht veröffentlichte Version auf `main` (alter Weg), wird sie wie bisher veröffentlicht. (2) Liegen Notizen vor, baut der Lauf den Versions-Commit, schiebt ihn auf `release/v<x.y.z>`, wartet auf die Pflicht-Checks, schiebt ihn ohne Zwang auf `main`, setzt Tag und Release und löscht den Hilfszweig.
- **Hauptstand inzwischen weiter:** kein Schieben auf `main`, Hilfszweig weg, Lauf endet grün; der wartende nächste Lauf nimmt alle Notizen zusammen.
- **Checks rot, Zeitüberschreitung oder Schlüssel fehlt:** `main` und Tags bleiben unberührt, Hilfszweig weg, Lauf endet rot mit Grund.
- **Testumfang auf `release/**`:** kurz (nur versionsabhängige Tests) nur, wenn der Elterncommit den Tested-Nachweis (#633) hat **und** ein erneutes `build` auf dem Elterncommit exakt denselben Baum ergibt; sonst die volle Suite. Jede Unsicherheit heißt volle Suite.
- **PR-Prüfung (`release-readiness`):** falsches Notizformat ist rot; Notiz und eigener Versions-Bump im selben PR ist rot.
- **`ship.py --merge`:** Bringt der PR eine Notiz mit, wartet es nach dem Merge, bis sie auf `origin/main` aufgegangen ist (höchstens 40 Minuten), und meldet `RELEASE=yes` oder `RELEASE=pending`; erst danach werden Hauptordner und Plugin-Stände aktualisiert. Der Exit-Code hängt weiter nur am Merge.

## Definition of Done

- [ ] AC-1 bis AC-8 sind durch automatische Tests belegt, der volle Testlauf ist grün
- [ ] Diese Änderung selbst wurde über den neuen Weg mit eigener Version veröffentlicht (AC-9)
- [ ] Zwei gleichzeitig fertige Änderungen gingen ohne Konflikt in Versionsnummer oder CHANGELOG nacheinander durch (AC-10)

## Acceptance Criteria

- **AC-1:** Given zwei Zweige vom selben Stand mit je eigener Notizdatei und ohne inhaltliche Überschneidung / When beide nacheinander in den Hauptstand übernommen werden / Then gibt es keinen Konflikt, auch wenn zwischen beiden eine Version veröffentlicht wurde.
  - Test: tests/test_release_notes_1326.py::test_zwei_zweige_ohne_konflikt
- **AC-2:** Given mehrere Notizen mit `patch` und `minor` / When `release_notes.py build` läuft / Then entsteht genau eine neue Version nach der höchsten Stufe, ihr CHANGELOG-Abschnitt enthält jede Notiz genau einmal, und die Notizdateien sind gelöscht.
  - Test: tests/test_release_notes_1326.py::test_build_fasst_notizen_zusammen
- **AC-3:** Given ein Stand nach `build` / When die Release-Prüfungen für Version, README, CLAUDE.md und Skills laufen / Then sind alle grün und nennen dieselbe neue Version; ein gefüllter `[Unreleased]`-Text steht im neuen Abschnitt.
  - Test: tests/test_release_notes_1326.py::test_build_stand_ist_release_bereit
- **AC-4:** Given eine Notiz ohne gültige `bump`-Zeile, ohne `### `-Block oder ohne Issue-Nummer, oder ein PR mit Notiz und eigenem Versions-Bump / When `release_check.py --pr-gate` läuft / Then endet es rot und nennt Datei und Grund; ein gültiger PR mit Notiz ist grün.
  - Test: tests/test_release_notes_1326.py::test_pr_gate_prueft_notizen
- **AC-5:** Given ein Versions-Commit auf `release/**` / When der Testumfang bestimmt wird / Then ist er nur bei Tested-Nachweis des Elterncommits und identischem Nachbau kurz, bei jeder Abweichung oder jedem Fehler voll.
  - Test: tests/test_release_notes_1326.py::test_testumfang_fail_closed
- **AC-6:** Given der Hauptstand ist während der Prüfung weitergelaufen, die Checks sind rot oder der Schlüssel fehlt / When der Veröffentlichungsschritt läuft / Then bleiben `main` und Tags unverändert, und der Hilfszweig ist entfernt; nur der erste Fall endet grün.
  - Test: tests/test_release_notes_1326.py::test_kein_release_bei_abweichung
- **AC-7:** Given ein PR nach altem Muster mit eigenem Versions-Bump und ohne Notiz / When er im Hauptstand ist / Then wird seine Version wie bisher veröffentlicht, ohne neuen Versions-Commit.
  - Test: tests/test_release_notes_1326.py::test_alter_weg_bleibt
- **AC-8:** Given ein PR mit Notiz wurde per `ship.py --merge` übernommen / When die Notiz auf `origin/main` verschwindet oder die Wartezeit abläuft / Then meldet `ship.py` `RELEASE=yes` bzw. `RELEASE=pending`, aktualisiert die Plugin-Stände erst danach und endet in beiden Fällen mit Exit 0.
  - Test: tests/test_release_notes_1326.py::test_ship_wartet_auf_release
- **AC-9 (nachgelagert):** Given diese Änderung ist übernommen und bringt selbst eine Notizdatei mit / When `release.yml` auf `main` läuft / Then erscheint ohne Handgriff eine neue Version mit Tag und Release, und #1326 steht in deren CHANGELOG-Abschnitt.
- **AC-10 (nachgelagert):** Given zwei gleichzeitig fertige echte Änderungen mit Notizdatei / When sie nacheinander ausgeliefert werden / Then braucht keine eine Konfliktlösung in Versionsnummer oder CHANGELOG, und beide stehen unter einer veröffentlichten Version.

## Test Plan

- `pytest tests/test_release_notes_1326.py` (AC-1 bis AC-8), danach die volle Suite mit `-n 4`
- AC-9 und AC-10 am echten Lauf nach der Auslieferung

## Was darf sich nicht ändern

- Schutzregeln und Pflicht-Checks von `main`; kein Check wird von Hand oder per Schnittstelle grün gesetzt.
- Tag-Form `agent-os-openspec--v<x.y.z>`, Release-Text aus dem CHANGELOG, Tested-Nachweis (#633).
- Nutzer beziehen das Plugin weiter vom Hauptstand.

## Übergang und Rückweg

- Offene PRs mit eigenem Versions-Bump gehen wie bisher durch; gerät einer in Konflikt, wird er auf eine Notizdatei umgestellt.
- Versagt der neue Weg, veröffentlicht ein PR nach altem Muster (AC-7) sofort wieder; dafür ist kein Rückbau nötig.

## Known Limitations

- Werden dauernd neue Änderungen übernommen, bevor die Prüfung fertig ist, verschiebt sich die Veröffentlichung, bis ein Lauf durchkommt; dann enthält sie alles Aufgelaufene.
- Mehrere Änderungen können sich eine Version teilen.

## Manuelle Test-Schritte

1. Keine. AC-9 und AC-10 belegt Claude nach der Auslieferung am echten Lauf.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_release_notes_1326.py` mit echten Wegwerf-Repos (lokales `origin`), GitHub-Aufrufe ersetzt
