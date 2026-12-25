# Adversary Dialog — dirigent-lebende-teile-1616
Spec: docs/specs/fast/dirigent-lebende-teile-1616.md
Datum: 2026-12-25 12:37

## Checkliste
- [x] **AC-1:** Kein Modul außerhalb der `dirigent*`-Familie und keines der Bleibe-Module (`dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner`) importiert ein anderes `dirigent*`-Modul als ein Bleibe-Modul; ein Test prüft das am Quelltext.
- [x] **AC-2:** Der Nachweisweg in `/00-intake` bewertet Issue-Stand, Merge-Zeiten und Abnahme-Kommentare wie bisher, auch wenn `dirigent_abnahme` nicht importierbar ist.
- [x] **AC-3:** Rechnerdatei und Ordnerzuordnung liegen wie bisher unter `OPENSPEC_DIRIGENT_DIR` bzw. `~/.openspec/dirigent`, auch wenn `dirigent_dienst` nicht importierbar ist.
- [x] **AC-4:** `pane_lesen` meldet den Status, den die Umgebung liefert, unabhängig von einer Limit-Meldung im Text, und lädt dafür kein `dirigent*`-Modul.

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt, gegen den Code und in einer Kopie ohne die alten Dirigent-Module (nur auslastung, messung, rechner).
- AC-1: Import jedes Moduls aus core/hooks in der Kopie: kein fehlendes dirigent-Modul. Mutation (Import von dirigent_abnahme in nachweis.py) macht den AC-1-Test rot (docs/artifacts/dirigent-lebende-teile-1616/adversary-cli-mutation.txt).
- AC-2: Intake-Nachweisweg als CLI mit Attrappen-gh in der Kopie ergibt WEG=nachweis, Exit 0. 100000 Zufallsfälle `ergebnis` alt gegen neu sowie `_ts`: 0 Abweichungen (docs/artifacts/dirigent-lebende-teile-1616/adversary-differenz.txt).
- AC-3: `datei()` gegen den Ordner des alten Dienstes für Variable fehlt, leer, `~`, relativ, absolut: 0 Abweichungen.
- AC-4: Die Umdeutung ist entfernt, `pane_lesen` gibt den Status unverändert zurück; Statusfälle und Importsperre im neuen Test sind grün.
**Implementierer:** keine Rückfrage nötig.

### Runde 2
**Adversary:** Angriff auf Randfälle und Regressionen.
- Aufrufer von `pane_lesen`: nur alte Module (abschluss, abnahme, epic, fehlstart, stoerung, limit). Die neuen Dirigent-Module, Leitstand und Cockpit rufen sie nicht. Die Folge steht in der Spec unter "Bekannte Folge".
- Dynamische Importe der alten Module außerhalb der Familie: keine gefunden.
- Gezielte Tests (dirigent*, nachweis, herdr, lage, leitstand, -n 4): mit System-Node 18.19.1 sind 2765 bestanden, 434 rot, 3 übersprungen. Dieselben 434 sind auf HEAD ohne die Änderung rot (docs/artifacts/dirigent-lebende-teile-1616/adversary-basisvergleich.txt). Mit Node 22.22.2 laufen die betroffenen Dateien vollständig grün: 554 bestanden (docs/artifacts/dirigent-lebende-teile-1616/adversary-node22.txt).
- Kopie ohne alte Module: 181 bestanden, 12 rot. Die roten prüfen die alten Module selbst (test_dirigent_nachweis_967, AC-8 in test_intake_nur_nachweis_994) und entfallen oder ändern sich in Schritt 4 (docs/artifacts/dirigent-lebende-teile-1616/adversary-ohne-alte-module.txt).
**Implementierer:** keine Rückfrage nötig.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/nachweis.py:75
  Evidence: `ergebnis` und `_ts` liegen lokal; keine dirigent-Importe mehr; Mutation wird vom Test erkannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/nachweis.py:56
  Evidence: CLI-Lauf ohne dirigent_abnahme liefert WEG=nachweis; Differenzprobe 0 Abweichungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_rechner.py:37
  Evidence: eigener Datenordner, identisch zum bisherigen; auch `arbeitsordner_zuordnung` (Zeile 261) nutzt `datei()`.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:818
  Evidence: gelieferter Status wird unverändert zurückgegeben; `_am_limit` samt Import von dirigent_limit ist entfernt.
  Status: CONFIRMED

## Hinweise für Schritt 4 (keine Verstöße gegen diese Spec)

Finding:
  ID: F001
  Severity: LOW
  Category: regression
  Code reference: hooks/hooks.json:216
  Description: Ein Hook startet weiter das alte Modul dirigent_sitzung.py (Aufruf, kein Import).
  Spec requirement: keine (Löschen ist "Nicht dabei")
  Conflict: erst beim Löschen muss der Hook-Eintrag mit entfallen.
  Remediation: in Schritt 4 entfernen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/conftest.py:120
  Description: Eine autouse-Vorrichtung importiert dirigent_herdr_abnahme; ohne die alten Module brechen damit Tests mit core/hooks im Suchpfad.
  Spec requirement: keine
  Conflict: erst beim Löschen.
  Remediation: in Schritt 4 die Vorrichtung entfernen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 3199 bestanden (2765 plus 434 im Nachlauf mit Node 22), 0 rot, 3 übersprungen. Checkliste 4/4 belegt. Keine volle Testsuite (Auftrag).

## Geprüfte Dateien

- sha256:821bb609a7f10098791db9ef806533a89d16c94d9047bbacaaf0296e01296e75  core/hooks/dirigent_rechner.py
- sha256:ac93373d678cda3c85eda13c3f9214d00d2ae546449a2e1559928a54061048b0  core/hooks/herdr_bridge.py
- sha256:d5f79dab4e46d19686a9faf6aba877c384c300f3bdacc198b1a0cf1c8091f6fb  core/hooks/nachweis.py
- sha256:7026df2426675ab6910b300f9fe2786347e2a5924f994c1027964d9adde8fe29  hooks/hooks.json
- sha256:3f4cbba26498f313cc192713c71832a38983b22669e441201f471a2c5bcd4ea1  tests/conftest.py

## Prüfbasis

- base: 3a35c9eb76ed0013e1179244fa0a74e0b2bc3619
- blob:a03a89dcd7a160943983af7ad7d2f2c1e1a09855  core/hooks/dirigent_rechner.py
- blob:7a1a50deb8ef4416bc0daa8366031358159b5613  core/hooks/herdr_bridge.py
- blob:75a0b89714e3decb0cabccc6dfe33010b2dd7f28  core/hooks/nachweis.py
- blob:6d1605b3f5bb8fe5ec4d2b70bbe0e2857dd66b76  hooks/hooks.json
- blob:061389e41d741290e443e446457c738b73866afd  tests/conftest.py
- fp:acc667893abb99dc7a5cb86356883cb91115b187873c51093fef8a74e234b69e  core/hooks/dirigent_rechner.py
- fp:c4570dbf6600e1211ba2508dfe328b3871b4d26acfff4d9d845c771a24e1b78b  core/hooks/herdr_bridge.py
- fp:6a673427abaa49ad01f042d6f96a8d611eb07d803fe4f810f864e92bff0ad9d6  core/hooks/nachweis.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  hooks/hooks.json
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  tests/conftest.py
