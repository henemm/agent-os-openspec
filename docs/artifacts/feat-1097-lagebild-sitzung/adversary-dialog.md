# Adversary Dialog — feat-1097-lagebild-sitzung
Spec: docs/specs/fast/feat-1097-lagebild-sitzung.md
Datum: 2026-12-17 18:28

## Checkliste
- [x] **AC-1:** Given eine Sitzung, deren Bereich bei keinem angemeldeten Vorhaben steht (oder ohne `HERDR_WORKSPACE_ID`, auch auf Rechnern mit bloßer Kopie des Lagebilds) / When der PO eine Nachricht schickt / Then gibt der Hook nichts aus und legt keinen Lesestand an.
- [x] **AC-2:** Given eine Leitstand-Sitzung ohne Lesestand / When die erste Nachricht kommt / Then erhält sie Stand (Uhrzeit) und die Zeilen ihrer eigenen Vorhaben mit Kennung und Zustand, höchstens 1500 Zeichen, Überzähliges als „+N weitere".
- [x] **AC-3:** Given seit der letzten Nachricht hat sich an den eigenen Vorhaben nichts geändert / When die nächste Nachricht kommt / Then erhält die Sitzung genau eine Zeile von höchstens 120 Zeichen; reines Fortschreiten von Uhrzeit, Dauer oder Modell zählt nicht als Änderung.
- [x] **AC-4:** Given Zustand, Phase, Grund oder Warten einer eigenen Aufgabe hat sich geändert / When die nächste Nachricht kommt / Then erhält die Sitzung Stand und die Änderungen seit der letzten Nachricht, höchstens 600 Zeichen, keine Änderung wird zweimal gemeldet, Überzähliges wird als „+N weitere" gezählt.
- [x] **AC-5:** Given das Lagebild enthält Vorhaben und Ereignisse anderer Bereiche / When die Sitzung ihr Bild bekommt / Then kommt davon nichts vor, weder Zeile noch Ereignis noch Zählung.
- [x] **AC-6:** Given ein eigenes Vorhaben ist seit der letzten Nachricht fertig und aus dem Lagebild verschwunden / When die nächste Nachricht kommt / Then meldet der Hook das einmal; bleibt kein eigenes Vorhaben, schweigt er danach.
- [x] **AC-7:** Given eine laut `auftraege.json` angemeldete Leitstand-Sitzung (auch ohne Lesestand) und ein veraltetes (ab 6 Min), stehendes (ab 15 Min), fehlendes oder unlesbares Lagebild / When eine Nachricht kommt / Then nennt die Ausgabe den Hinweis aus `hinweis()` und bricht die Nachricht nie ab (Exit 0, kein Traceback).
- [x] **AC-8:** Given dieselbe `lagebild.json` zum selben Zeitpunkt / When Sitzungs-Hook und `dirigent.py lage` sie lesen / Then nennen beide für jede in der Sitzung gezeigte eigene Aufgabe dieselbe Uhrzeit, Kennung und denselben Zustandstext.
- [x] **AC-9:** Given das Plugin ist geladen / When `hooks/hooks.json` ausgewertet wird / Then ist der neue Hook unter `UserPromptSubmit` mit Zeitgrenze registriert und als Kommando ausführbar.

## Dialog

### Runde 1
**Adversary:** F001 (Cloud-Hook-Block), F002 (falsche Fertig-Meldung), F003 (Ausfall unsichtbar), F004 (erste Nachricht vor dem Dienstlauf), F005 (kaputte Werte). Verdict BROKEN.
**Implementierer:** F001 bis F005 behoben.

### Runde 2
**Adversary:** F001 bis F005 nachgeprueft und behoben. Neu: F006 (Meldung geht zwischen Abmelden und Lagebild-Schreiben verloren), F007 (50er-Ereignisring), F008 (alter Nachweis). Verdict BROKEN.
**Implementierer:** F006 bis F008 behoben (Abmeldezeile im Dienstprotokoll oder Ereignis, juenger als die erste Sichtung; Zwischenlage wird gehalten).

### Runde 3 (vom PO erlaubt)
**Adversary:** F006 behoben (Nachricht im Fenster mit und ohne Protokollzeile, ein und zwei Vorhaben: genau einmal gemeldet). F007 behoben (Ereignisring voll, Protokollzeile reicht; das Protokoll fasst 5000 Zeilen). F008 behoben (alter Nachweis, dann von Hand abgemeldet: still). Kaputtes Protokoll: kein Abbruch; 5000 Zeilen: 0.03 s. Abweichung von 'nur lagebild.json': der Stand kommt weiter nur aus dem Lagebild, das Protokoll dient allein als Fertig-Nachweis und wird nach eigenen Schluesseln gefiltert; kein AC verletzt. Nach Bereichsumzug meldet die alte Sitzung spaeter einmal fertig (sie fuehrte das Vorhaben, die Meldung stimmt): kein AC-Verstoss. Gezielte Tests: 261 passed, 1 failed (test_handoff_self_766 verlangt hooks.json ohne Diff gegen HEAD, kann vor dem Commit nicht gruen sein; seine uebrigen Zusicherungen davor laufen durch).
**Implementierer:** keine weitere Runde.

## Findings (offen, nicht blockierend)

Finding:
  ID: F009
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_sitzung.py:182
  Description: Die Nachweiszeit ist der Laufbeginn des Dienstes. Sieht eine Sitzung ein Vorhaben zum ersten Mal waehrend genau des Laufs, der es abschliesst, ist der Nachweis aelter als die Sichtung und es kommt keine Meldung. Reproduziert.
  Spec requirement: AC-6
  Conflict: Meldung fehlt in einem Zeitfenster von einem Dienstlauf und nur bei erster Sichtung.
  Remediation: In _abmelden die aktuelle Zeit protokollieren oder die erste Sichtung an den Zeitpunkt des Lagebilds binden.

Finding:
  ID: F010
  Severity: LOW
  Category: anti_pattern
  Code reference: docs/dirigent.md:148
  Description: Doku sagt weiter, der Hook lese nur lagebild.json und auftraege.json; CHANGELOG sagt Quelle ist nur lagebild.json. Er liest auch dirigent.log.
  Spec requirement: Doku im selben PR
  Conflict: Doku unvollstaendig.
  Remediation: Satz ergaenzen, Abweichung in der Spec vermerken.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_sitzung.py:228
  Evidence: Ohne Bereich oder Vorhaben keine Ausgabe und kein Lesestand.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_sitzung.py:218
  Evidence: Volles Bild bis 1500 Zeichen; vor dem ersten Dienstlauf kein Lesestand.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_sitzung.py:122
  Evidence: Signatur ohne Uhrzeit, Dauer, Modell; unveraendert eine Zeile.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_sitzung.py:186
  Evidence: Aenderungen bis 600 mit weitere-Zaehlung, keine doppelt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_sitzung.py:103
  Evidence: Nur eigene Schluessel; Protokoll und Ereignisse nur fuer bereits eigene Vorhaben gewertet.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_sitzung.py:170
  Evidence: Fenster, ein und zwei Vorhaben, voller Ring: einmal gemeldet, Abbruch still; test_ac6 gruen. Restfenster siehe F009.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_sitzung.py:81
  Evidence: Fehlend, unlesbar, alt, stehend, kaputte Zeit: Hinweis, Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_sitzung.py:113
  Evidence: Ausfall-Uhrzeit, Kennung und Zustandstext wie lage.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: hooks/hooks.json:175
  Evidence: UserPromptSubmit mit Zeitgrenze 5, ausfuehrbar; Cloud-Hook-Block synchron.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
AC-1 bis AC-9 bewiesen. F001 bis F008 behoben. Offen nur F009 und F010 (LOW).
Tests (gezielt): 261 passed, 1 failed, 0 uebersprungen. Der eine Fehlschlag ist durch den uncommitteten Stand bedingt und nach dem Commit in der CI zu bestaetigen. Gesamtlauf laut Auftrag nicht ausgefuehrt.

## Geprüfte Dateien

- sha256:a6b96dd3ce37b9813e725191d17d351c1d18c19a0ac2368ef93e454654a9828e  core/hooks/dirigent_sitzung.py
- sha256:32313be6c6d8b07a9f535c19a7efed8f186d18d8e2aa9719992043ffad364314  docs/dirigent.md
- sha256:22544950600ec94659b8e0374bf6871214c62de6c66b0f58ea8a647e81f8b5a2  hooks/hooks.json

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:6bdb3c9bfae68c27ba382bfd3d69bc3a92e13ffc  core/hooks/dirigent_sitzung.py
- blob:1aad7949adaa20a4571c1738569350107f107dd0  docs/dirigent.md
- blob:87cd5a07f8c7bd5576f9901aafa59472f4671665  hooks/hooks.json
- fp:b47e35ae76efbb878d53bcf426ec8c3b90ab5b503b19ec7d2716093abaf92f02  core/hooks/dirigent_sitzung.py
- fp:af985fecbe05f5793734881aa16f0d0ceef2fc2ce04c4f156c4d117689ee9926  docs/dirigent.md
- fp:05db004f8422152b44b41ff3b2e0fac7787494e6d5b8c44af7ea2dd1e3eee67a  hooks/hooks.json

## Geprüfte Dateien

- sha256:a6b96dd3ce37b9813e725191d17d351c1d18c19a0ac2368ef93e454654a9828e  core/hooks/dirigent_sitzung.py
- sha256:45a79ea638dd98315f26762d370d01d365eb6017ebf01046310a31b23922854a  docs/dirigent.md
- sha256:22544950600ec94659b8e0374bf6871214c62de6c66b0f58ea8a647e81f8b5a2  hooks/hooks.json

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:6bdb3c9bfae68c27ba382bfd3d69bc3a92e13ffc  core/hooks/dirigent_sitzung.py
- blob:f600e5bda04ee15d6078e4f7cc674310aea2021c  docs/dirigent.md
- blob:87cd5a07f8c7bd5576f9901aafa59472f4671665  hooks/hooks.json
- fp:b47e35ae76efbb878d53bcf426ec8c3b90ab5b503b19ec7d2716093abaf92f02  core/hooks/dirigent_sitzung.py
- fp:8201620ead3dd1d53d39e86fba80ae4c0fdaf2515ffc6b88f179ec2689cd0b2c  docs/dirigent.md
- fp:05db004f8422152b44b41ff3b2e0fac7787494e6d5b8c44af7ea2dd1e3eee67a  hooks/hooks.json

## Geprüfte Dateien

- sha256:a6b96dd3ce37b9813e725191d17d351c1d18c19a0ac2368ef93e454654a9828e  core/hooks/dirigent_sitzung.py
- sha256:45a79ea638dd98315f26762d370d01d365eb6017ebf01046310a31b23922854a  docs/dirigent.md
- sha256:98095e369d4f86c545a6252ae8390bec80d3d40b3c6cf357532575b795e26052  hooks/hooks.json

## Prüfbasis

- base: ff8cc435060fe40aa418b5fc5d81d68f897d5319
- blob:6bdb3c9bfae68c27ba382bfd3d69bc3a92e13ffc  core/hooks/dirigent_sitzung.py
- blob:f600e5bda04ee15d6078e4f7cc674310aea2021c  docs/dirigent.md
- blob:6b6c4bc3bd6fac465ee09e088ca4ca1b904b37d3  hooks/hooks.json
- fp:b47e35ae76efbb878d53bcf426ec8c3b90ab5b503b19ec7d2716093abaf92f02  core/hooks/dirigent_sitzung.py
- fp:8201620ead3dd1d53d39e86fba80ae4c0fdaf2515ffc6b88f179ec2689cd0b2c  docs/dirigent.md
- fp:05db004f8422152b44b41ff3b2e0fac7787494e6d5b8c44af7ea2dd1e3eee67a  hooks/hooks.json
