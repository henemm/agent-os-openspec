# Mini-Spec: Chronik-Dateien machen den Dialog-Nachweis nicht ungültig (#1456)

## Problem

Zitiert der Adversary-Dialog eine Chronik-Datei (z. B. `stand.md`), bindet der Block
`## Geprüfte Dateien` auch deren Hash. Wird danach nur die Chronik-Nummer geändert, meldet das
Gate „Prüfling seit dem Dialog geändert" und verlangt einen neuen Dialog samt Gesamtlauf.
Der Lauf-Stempel `qa_run_stamp` ist nicht betroffen: er bindet nur Code-Dateien.

## Lösung

Neuer Konfigurationswert `adversary_coverage_gate.chronicle_paths` (Liste von Mustern relativ zum
Repo, Standard leer). Geänderter Inhalt einer passenden Datei zählt beim Hash-Vergleich nicht als
Abweichung (`core/hooks/adversary_dialog.py`: `_verify_examined_file_hashes`, `_deviating_entries`).
Code-Dateien (`is_gated_code_path`) sind nie ausgenommen. Das CI-Gate braucht keine Änderung, es
prüft ohnehin nur Code-Dateien. Doku: `config.yaml` (Kommentar) und `docs/bedienung.md`.

## Scope

- **Affected Files:** `core/hooks/adversary_dialog.py`, `config.yaml`, `docs/bedienung.md`, `tests/test_issue_1456_chronicle_paths.py`, `changes/1456-chronik-stempel.md`
- **Estimated Changes:** ~30 LoC App-Code

## Test Plan

Automatische Tests in `tests/test_issue_1456_chronicle_paths.py` mit echtem Git-Arbeitsbaum:
je ein Test für AC-1 bis AC-6, danach die bestehenden Tests zum Dialog-Nachweis.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Projekt, das seine Chronik-Datei benennt, braucht nach einer reinen Chronik-Änderung keinen neuen Gesamtlauf
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria
- **AC-1:** Given `chronicle_paths: ["stand.md"]` und ein gestempelter Dialog, der `stand.md` zitiert / When sich danach `stand.md` ändert / Then bleibt der Nachweis gültig.
- **AC-2:** Given ein leerer oder fehlender Wert `chronicle_paths` / When sich eine zitierte Datei `stand.md` ändert / Then verlangt das Gate wie bisher einen neuen Dialog.
- **AC-3:** Given ein Muster, das auch auf eine zitierte Code-Datei passt (z. B. `*`) / When sich diese Code-Datei ändert / Then ist der Nachweis ungültig.
- **AC-4:** Given eine benannte Chronik-Datei steht im Hash-Block / When sie gelöscht oder unlesbar wird / Then ist der Nachweis wie bisher ungültig.
- **AC-5:** Given nur eine benannte Chronik-Datei weicht nach dem Dialog ab / When geprüft wird, ob eine Nachprüfung fällig ist / Then zählt diese Datei nicht als Abweichung.
- **AC-6:** Given ein ungültiger Wert (kein Listentyp oder Einträge, die kein Text sind) / When das Gate prüft / Then gilt er als nicht gesetzt und nichts wird ausgenommen.

## Was darf sich nicht ändern
- Ohne Eintrag im Projekt verhält sich jedes Gate exakt wie bisher.
- Abdeckung der Code-Dateien (#259), Lauf-Stempel (#404) und CI-Gate bleiben unverändert.

## Bekannte Grenzen
- Ausgenommen ist die ganze benannte Datei, nicht nur die Chronik-Nummer: auch inhaltliche
  Änderungen darin verlangen dann keinen neuen Dialog.
- Wirksam wird es erst, wenn ein Projekt seine Datei benennt. Nach der Veröffentlichung wird
  `stand.md` in flash-u_ontologie eingetragen.
- Die Vergabe der Chronik-Nummern selbst bleibt unverändert.

## Manuelle Test-Schritte
1. Keine; die Kriterien werden automatisch geprüft.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_issue_1456_chronicle_paths.py` deckt AC-1 bis AC-6 ab
