# Adversary Dialog — fix-1174-startregeln
Spec: docs/specs/fast/fix-1174-startregeln.md
Datum: 2026-12-18 19:02

## Checkliste
- [x] **AC-1 (Repo und Nummer, #1090):** Given ein Epic mit eigener offener Aufgabe #5 und einem fremden Teil `anderes-repo#5` (geschlossen) sowie ein Terminal mit Aufgaben-Label `anderes-repo#5` / When der neue Dirigent plant / Then startet er die eigene #5 genau einmal, das fremde Terminal blockiert sie nicht, und Start, Beenden und Gründe lesen den Eintrag der eigenen #5, nie den fremden.
- [x] **AC-2 (Unbekannt ist nicht frei, #1164):** Given eine Aufgabe mit Voraussetzung außerhalb des Epics, deren GitHub-Abfrage scheitert / When der neue Dirigent plant / Then startet er die Aufgabe nicht; scheitert die Abfrage der Aufgaben oder offenen PRs, startet die Runde nichts (wie bisher). Der alte Dirigent behält sein Verhalten.
- [x] **AC-3 (Voraussetzungen, #1166):** Given ein Issue-Text mit `Voraussetzung: #12`, `**#12**`, `[#12](url)`, `Issue #12`, Aufzählungen mit `,`, `+`, `und`, `sowie`, `&` oder verschachtelten Klammern („Voraussetzungen: #69 (Modell `foo()`) + #70“) / When die Verweise gelesen werden / Then zählen genau die aufgeführten Nummern, Nummern im Klammertext oder Linkziel nicht, „wartet auf“ und „blocked by“ wie bisher, „Keine Voraussetzung: #12“ (auch fett oder „keine offene/weiteren“) gar nicht.
- [x] **AC-4 (Arbeitsordner, #1111):** Given in `rechner.json` steht für den Rechner unter `ordner` ein Ordner des Repos / When der neue Dirigent eine Aufgabensitzung oder eine Prüfsitzung startet, lokal oder auf einem anderen Rechner / Then startet sie in genau diesem Ordner, nie ersatzweise im Repo-Ordner; hat der Rechner `ordner`-Einträge, aber keinen für dieses Repo, startet dort keine Sitzung. Nur wenn der Rechner überhaupt keine Ordner-Einstellung hat, ist der Standardordner des Repos (`~/<repo>` bzw. `~/Developer/<repo>`) der eingestellte Ordner. Sitzungsarten: Der neue Dirigent startet nur Aufgaben- und Prüfsitzungen (Prüfsitzung = Abnahme); Rückfrage- und Abschlusssitzungen des alten Dirigenten gibt es dort nicht, ihre Rolle übernimmt die Meldung „Needs you“ an den PO. Ein Test belegt, dass `hc run` im neuen Dirigenten nur an diesen beiden Stellen aufgerufen wird.
- [x] **AC-5 (Voller Befehlsname, #1110):** Given der neue Dirigent schickt einer Sitzung einen Befehl / When der Text gebaut wird / Then steht jeder Slash-Befehl in voller Form `/agent-os-openspec:<name>`; konkret beginnt der Startauftrag mit `/agent-os-openspec:00-intake #<N>`, und kein anderer gesendeter Text (Prüfauftrag, Fortsetzen nach Nutzungslimit) enthält eine Kurzform wie `/00-intake` oder `/50-implement`.
- [x] **AC-6 (Von Hand zugeordnet, #1088):** Given ein von Hand gestartetes Terminal im Repo mit Label `openspec.ticket=<N>` oder `openspec.dirigent_ticket=<Repo>#<N>` ohne das Epic-Label des Dirigenten / When der neue Dirigent plant, auch über mehrere Runden und nach erledigtem Issue / Then zählt #N als belegt, wird nicht gestartet, und das Terminal wird nie vom Dirigenten beendet.
- [x] **AC-7 (Wartende Sitzung, #1146; im Issue als „Zusätzlich aus #1146“ beauftragt):** Given eine eigene Sitzung zu einer offenen Aufgabe, die gemeldet hat (Status `idle` oder `blocked`), aber keine Workflow-Labels trägt, länger als Startfrist und Ruhezeit / When der neue Dirigent plant / Then beendet er sie nicht, zählt sie nicht als Fehlstart und startet die Aufgabe nicht ein zweites Mal; eine Aufgabe mit offener Voraussetzung im Epic wird gar nicht erst gestartet.

## Dialog

### Runde 1
**Adversary:** Suite: 1298 passed, 20 skipped (pytest -n 4 tests/test_dirigent*.py). Probe `vorgaenger_refs` mit 33 Randfaellen (Klammern, Links, Listen, Keine-Voraussetzung): AC-3 erfuellt. F001: `_VORAUSSETZUNG_RE` verschluckt jede Zeile `Voraussetzung: #N`, vor der im selben Text das Wort „keine“ + ein Wort steht, auch ueber Absatzgrenzen („Es gibt keine Einwaende.\n\nVoraussetzung: #12“ ergibt []). Code reference: core/hooks/dirigent.py:52. F002: `dirigent_herdr_limit.beobachten` baut `offen` ohne `fremd`-Filter (Zeile 32): ist die eigene #5 geschlossen und `anderes-repo#5` offen, gilt #5 als offen und eine Limit-Sitzung der erledigten #5 wird mit FORTSETZEN angestossen. Code reference: core/hooks/dirigent_herdr_limit.py:32. F003: `abnahme.schritt` iteriert `soll` inkl. fremder Eintraege ueber `lage.get(s["n"])`; ein fremder Teil gleicher Nummer wuerde „Abnahme: PO entscheidet“ bzw. Wiedereroeffnen der eigenen Nummer ein zweites Mal ausloesen. Code reference: core/hooks/dirigent_herdr_abnahme.py:238.
**Implementierer:** (vom Orchestrator nachzureichen)

### Runde 2
**Adversary:** Nachpruefung Commit 81b333c2. F001 behoben: Regex dirigent.py:52-54 erlaubt „keine“ nur direkt vor „Voraussetzung“ in derselben Zeile. Gegenbeispiele geprueft: „Keine Voraussetzung: #12“ (fett, offene, weiteren, GROSS, Liste, Zitat) -> []; „Es gibt keine Einwaende.\r\nVoraussetzung: #12“ und mit \n\n -> [12]; „Keine Voraussetzung: #12\r\nVoraussetzung: #13“ -> [13]; „Voraussetzung: #12\r\nKeine Voraussetzung: #13“ -> [12]; \r\n am Ende stoert nicht. F002: dirigent_herdr_limit.py:32 filtert fremd. F003: dirigent_herdr_abnahme.py (schritt, `eigene`) ueberspringt Fremde in beiden Schleifen. Tests tests/test_dirigent_herdr*.py: 220 passed; Koordinator-Gesamtlauf 1310 passed, 20 skipped. Hinweis: Rebase brachte #1189 mit, nicht Teil dieser Pruefung.
**Implementierer:** F001 bis F003 behoben in 81b333c2, je ein Test.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

BROKEN-Kandidaten aufgelistet; keine Blocker gegen AC-1..AC-7 im Normalfall.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent.py:52
  Description: Regex `(\bkeine\b(?:\W+\w+)?\W+)?\bVoraussetzung` darf ueber Absatzgrenzen matchen.
  Spec requirement: AC-3 - genau die aufgefuehrten Nummern zaehlen
  Conflict: „keine Einwaende.\n\nVoraussetzung: #12“ ignoriert #12; Aufgabe startet zu frueh.
  Remediation: Praefix auf dieselbe Zeile beschraenken ([ \t] statt \W, Wort direkt vor Voraussetzung).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_herdr_limit.py:32
  Description: `offen` zaehlt Fremd-Eintraege mit.
  Spec requirement: AC-1 - Start, Beenden und Gruende lesen nie den fremden Eintrag
  Conflict: Fortsetzen-Text an Sitzung einer erledigten eigenen #5, wenn fremde #5 offen ist.
  Remediation: `and not s.get("fremd")` ergaenzen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_herdr_abnahme.py:238
  Description: Schleife ueber `soll` inkl. Fremd-Eintraegen liest `lage[n]` der eigenen Nummer.
  Spec requirement: AC-1
  Conflict: doppelter Kommentar/Wiedereroeffnen moeglich.
  Remediation: `if s.get("fremd"): continue` in beiden Schleifen.

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_herdr.py:47
  Evidence: _aufgaben ruft _soll mit unbekannt_offen=True; Standard False bleibt fuer alten Dirigenten.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_herdr_plaetze.py:70
  Evidence: arbeitsordner liefert None bei ordner-Eintraegen ohne Repo; _ziel (Zeile 83) startet dann nichts; Abnahme wirft vor Startmarke (dirigent_herdr_abnahme.py:202).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_herdr.py:94
  Evidence: Voller Befehlsname; Pruef- und Fortsetzentext ohne Slash-Befehl.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_herdr.py:103
  Evidence: _eigene_eintraege filtert fremd in _eigene_pruefen, _gruende, _planen.
  Status: CONFIRMED

## Verdict: VERIFIED (F001-F003 behoben und nachgeprueft; Tests 1310 passed, 0 failed, 20 skipped)

## Geprüfte Dateien

- sha256:55ec54fe811f0746826a560e4e9ddf00f330e68ed0126cd722321947ebc4584e  core/hooks/dirigent.py
- sha256:4aacdc49b60ffc68e7aa09bc59caab6273c1627a0a721a5874675456fc4c1b3b  core/hooks/dirigent_herdr.py
- sha256:e68dd664a0d85d727351508d4e73a3bb9d8358cccfc90aa32f9d409f9f84a08c  core/hooks/dirigent_herdr_abnahme.py
- sha256:85f810614a62a16815893143c10c9493753ee691b40d10f1498b031224b91db1  core/hooks/dirigent_herdr_limit.py
- sha256:f0ce41524d8967479ef6dcf9a3175c870cb6669b41fc52be6e9ad0e82f396fe9  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:6fbc707af08c5a8d52d9d3bcbdff3251ddcbe270  core/hooks/dirigent.py
- blob:7e8841ca74eb28421e832f41dc7ff7d29fb67c9c  core/hooks/dirigent_herdr.py
- blob:9cf2ab03705d07c10c1412949c795dfbd498493a  core/hooks/dirigent_herdr_abnahme.py
- blob:d8276b723bc523eb208e62e8095b91a5b508fe25  core/hooks/dirigent_herdr_limit.py
- blob:32674a5ba498d9ea4c156919b7675b2b1868bb76  core/hooks/dirigent_herdr_plaetze.py
- fp:77f23f6022338758a3d1f82d083b62350d91926af55a93a6c994d53a14982e7d  core/hooks/dirigent.py
- fp:310da26cac48d80f5440cdf0f40638cce624e378571acfd07556937a5a3d4a60  core/hooks/dirigent_herdr.py
- fp:c56f3d154372263818f6deff0a8f0078185c97ac3517e0c21021233a1e69822b  core/hooks/dirigent_herdr_abnahme.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_herdr_limit.py
- fp:2ab226df436282c687bdd3e1c9a6c58242d1e6536096f26c98533a7ad1e48a3d  core/hooks/dirigent_herdr_plaetze.py

## Geprüfte Dateien

- sha256:c7ff19d4be59a8e66ecc6a262947e27781483b7909e3d21e9e5a40faf4dfd1ae  core/hooks/dirigent.py
- sha256:4dafcd68697f05bbb356623b86f5cb288a8a7f1388ef96330ba984cc46ec87a7  core/hooks/dirigent_herdr.py
- sha256:c350490fbdb65676afba2f7f192a77370e58d8912c7b85e5b32fe80d8a2ab9f5  core/hooks/dirigent_herdr_abnahme.py
- sha256:e081831628c239d07a24f421d9885827d55c418e532750e64ae8d2f785b2f620  core/hooks/dirigent_herdr_limit.py
- sha256:f0ce41524d8967479ef6dcf9a3175c870cb6669b41fc52be6e9ad0e82f396fe9  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 5078eb9c65cd8b93681f416e954c0e4072625200
- blob:a17c7a9c7575d40e60ce638942a50c5d40e6a147  core/hooks/dirigent.py
- blob:b690fd2a26f0cf68d3ca63a8b7bd706c7432a8dc  core/hooks/dirigent_herdr.py
- blob:c23bfb1ffaf5011ad093b98903cb9353b60c98cb  core/hooks/dirigent_herdr_abnahme.py
- blob:6a96167843b6725423d52f52d3f325cd04592140  core/hooks/dirigent_herdr_limit.py
- blob:32674a5ba498d9ea4c156919b7675b2b1868bb76  core/hooks/dirigent_herdr_plaetze.py
- fp:0b2fefe9cc1130bb77d942460f07e0f6bcce1e1ad5246cf4814070ea479f42e0  core/hooks/dirigent.py
- fp:310da26cac48d80f5440cdf0f40638cce624e378571acfd07556937a5a3d4a60  core/hooks/dirigent_herdr.py
- fp:e8eea81491fdb8ff44e7b6ad0ff75a57317d8475877b3fd50b0c99ef325fe1d7  core/hooks/dirigent_herdr_abnahme.py
- fp:40e3c8d935b4e55849442047cc5a429a8cee08882fa27d511bafdc32ca671cb8  core/hooks/dirigent_herdr_limit.py
- fp:2ab226df436282c687bdd3e1c9a6c58242d1e6536096f26c98533a7ad1e48a3d  core/hooks/dirigent_herdr_plaetze.py

## Geprüfte Dateien

- sha256:c7ff19d4be59a8e66ecc6a262947e27781483b7909e3d21e9e5a40faf4dfd1ae  core/hooks/dirigent.py
- sha256:4dafcd68697f05bbb356623b86f5cb288a8a7f1388ef96330ba984cc46ec87a7  core/hooks/dirigent_herdr.py
- sha256:c350490fbdb65676afba2f7f192a77370e58d8912c7b85e5b32fe80d8a2ab9f5  core/hooks/dirigent_herdr_abnahme.py
- sha256:e081831628c239d07a24f421d9885827d55c418e532750e64ae8d2f785b2f620  core/hooks/dirigent_herdr_limit.py
- sha256:f0ce41524d8967479ef6dcf9a3175c870cb6669b41fc52be6e9ad0e82f396fe9  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 5078eb9c65cd8b93681f416e954c0e4072625200
- blob:a17c7a9c7575d40e60ce638942a50c5d40e6a147  core/hooks/dirigent.py
- blob:b690fd2a26f0cf68d3ca63a8b7bd706c7432a8dc  core/hooks/dirigent_herdr.py
- blob:c23bfb1ffaf5011ad093b98903cb9353b60c98cb  core/hooks/dirigent_herdr_abnahme.py
- blob:6a96167843b6725423d52f52d3f325cd04592140  core/hooks/dirigent_herdr_limit.py
- blob:32674a5ba498d9ea4c156919b7675b2b1868bb76  core/hooks/dirigent_herdr_plaetze.py
- fp:0b2fefe9cc1130bb77d942460f07e0f6bcce1e1ad5246cf4814070ea479f42e0  core/hooks/dirigent.py
- fp:310da26cac48d80f5440cdf0f40638cce624e378571acfd07556937a5a3d4a60  core/hooks/dirigent_herdr.py
- fp:e8eea81491fdb8ff44e7b6ad0ff75a57317d8475877b3fd50b0c99ef325fe1d7  core/hooks/dirigent_herdr_abnahme.py
- fp:40e3c8d935b4e55849442047cc5a429a8cee08882fa27d511bafdc32ca671cb8  core/hooks/dirigent_herdr_limit.py
- fp:2ab226df436282c687bdd3e1c9a6c58242d1e6536096f26c98533a7ad1e48a3d  core/hooks/dirigent_herdr_plaetze.py

## Geprüfte Dateien

- sha256:c7ff19d4be59a8e66ecc6a262947e27781483b7909e3d21e9e5a40faf4dfd1ae  core/hooks/dirigent.py
- sha256:4dafcd68697f05bbb356623b86f5cb288a8a7f1388ef96330ba984cc46ec87a7  core/hooks/dirigent_herdr.py
- sha256:c350490fbdb65676afba2f7f192a77370e58d8912c7b85e5b32fe80d8a2ab9f5  core/hooks/dirigent_herdr_abnahme.py
- sha256:e081831628c239d07a24f421d9885827d55c418e532750e64ae8d2f785b2f620  core/hooks/dirigent_herdr_limit.py
- sha256:f0ce41524d8967479ef6dcf9a3175c870cb6669b41fc52be6e9ad0e82f396fe9  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 5078eb9c65cd8b93681f416e954c0e4072625200
- blob:a17c7a9c7575d40e60ce638942a50c5d40e6a147  core/hooks/dirigent.py
- blob:b690fd2a26f0cf68d3ca63a8b7bd706c7432a8dc  core/hooks/dirigent_herdr.py
- blob:c23bfb1ffaf5011ad093b98903cb9353b60c98cb  core/hooks/dirigent_herdr_abnahme.py
- blob:6a96167843b6725423d52f52d3f325cd04592140  core/hooks/dirigent_herdr_limit.py
- blob:32674a5ba498d9ea4c156919b7675b2b1868bb76  core/hooks/dirigent_herdr_plaetze.py
- fp:0b2fefe9cc1130bb77d942460f07e0f6bcce1e1ad5246cf4814070ea479f42e0  core/hooks/dirigent.py
- fp:310da26cac48d80f5440cdf0f40638cce624e378571acfd07556937a5a3d4a60  core/hooks/dirigent_herdr.py
- fp:e8eea81491fdb8ff44e7b6ad0ff75a57317d8475877b3fd50b0c99ef325fe1d7  core/hooks/dirigent_herdr_abnahme.py
- fp:40e3c8d935b4e55849442047cc5a429a8cee08882fa27d511bafdc32ca671cb8  core/hooks/dirigent_herdr_limit.py
- fp:2ab226df436282c687bdd3e1c9a6c58242d1e6536096f26c98533a7ad1e48a3d  core/hooks/dirigent_herdr_plaetze.py
