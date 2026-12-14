# Adversary Dialog — ship-closes-vermerk
Spec: docs/specs/fast/ship-closes-vermerk.md
Datum: 2026-12-14 13:29

## Checkliste
- [x] **AC-1:** Trägt der PR-Text den Vermerk `Closes #<N>` des Workflows, mergt `--merge` wie bisher.
- [x] **AC-2:** Fehlt der Vermerk im PR-Text, ergänzt ship.py ihn per `gh pr edit` vor dem Merge und mergt danach.
- [x] **AC-3:** Ist keine Issue-Nummer des Workflows bekannt, mergt ship.py nicht und meldet `MERGED=no` mit Hinweis.
- [x] **AC-4:** Ohne `--merge` (nur PR anlegen) wird weder geprüft noch abgebrochen; der Vermerk wird trotzdem ergänzt, wenn eine Nummer bekannt ist.
- [x] **AC-5:** Beim Anlegen eines neuen PR enthält der Text den Vermerk `Closes #<N>`, auch wenn `--title` ohne Text oder `--body-file` ohne Vermerk übergeben wurde.

## Dialog

### Runde 1
**Adversary:** Beweise je AC. AC-1: 
Code reference: scripts/ship.py:550
und scripts/ship.py:577 (Abbruch nur bei not closes_ok). AC-2:
Code reference: scripts/ship.py:356
(Vermerk anhängen per gh pr edit, erneut lesen). AC-3:
Code reference: scripts/ship.py:577
(ohne Nummer MERGED=no, Exit 1). AC-4:
Code reference: scripts/ship.py:550
(Ergänzung vor dem no-wait-Zweig, Abbruch nur mit --merge). AC-5:
Code reference: scripts/ship.py:549
(Vermerk direkt nach dem Anlegen per pr edit). Tests: 18 passed (test_ship_closes_vermerk_906.py, test_ship_verhalten_824.py).
Code reference: tests/test_ship_closes_vermerk_906.py:1
**Implementierer:** Belege bestätigt; Tests grün. 
Code reference: tests/test_ship_verhalten_824.py:1

### Runde 2
**Adversary:** Randfälle: #9061, #1906 nicht als Treffer; gh-Lesefehler fail-closed (
Code reference: scripts/ship.py:335
); leerer Body, Entwurf-PR, --no-wait, mehrere Issues geprüft. Findings F001 (LOW: PR erst ohne Vermerk, dann ergänzt), F002 (LOW: Codeblock zählt), F003 (LOW: `Closes: #N` mit Doppelpunkt nicht erkannt, nur redundant). Keines bricht ein AC.
**Implementierer:** Die LOW-Findings werden nicht umgesetzt (Endergebnis entspricht der Spec; Scope klein).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert; keine Vorbedingungen aus Fremdquellen.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:73d9c895d81212522a4a2f21302a8aac43eba17bb9723e1fadd47624b6991555  scripts/ship.py
- sha256:907062dbf7f111065eb4881129a3ed1050e857fdc323e637fb1b4b547babfd6a  tests/test_ship_closes_vermerk_906.py
- sha256:9d8dcdc8a3a1ddc42a90f891e89cd2ccb5d2966c66300ab59375e628ee127dd9  tests/test_ship_verhalten_824.py

## Prüfbasis

- base: feff6a502c1b62c0e781c1510b1842c39f115b43
- blob:695937ead43b7eefc77d34e35a46d510929b128d  scripts/ship.py
- blob:26809faaed438b2d1dc8cc2b4d6a96105a039a5d  tests/test_ship_closes_vermerk_906.py
- blob:5c7f58ae7e40fa7de768ae451067de6c038d986f  tests/test_ship_verhalten_824.py
- fp:e145ba94edc536cd9515b9a211742ead7e9943f7356409ebc77f4e4aa956edcd  scripts/ship.py
- fp:0eba21edc79647458229ba4a9ee24a10b3d823c211a02bf6c5f050aabb2060fe  tests/test_ship_closes_vermerk_906.py
- fp:fcc08c84f8c75aa8af58f6bce309d11e16bc5294af464b2c8f609d6a9a15480b  tests/test_ship_verhalten_824.py
