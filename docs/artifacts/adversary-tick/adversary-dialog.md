# Adversary Dialog — adversary-tick
Spec: docs/specs/fast/adversary-tick-1631.md
Datum: 2026-12-25 17:28

## Checkliste
- [x] **AC-1:** Given ein Protokoll mit offenem Punkt `- [ ] AC-2 …` und einem Beleg-Zitat, das wörtlich (Leerraum normalisiert) unter `## Dialog` steht / When `tick <protokoll> AC-2 --beleg "<Zitat>"` läuft / Then wird die Zeile zu `- [x] AC-2 … — Beleg: <Zitat>` und Exit 0. — Beleg: Kennung AC-1 trifft bei offenen AC-1 und AC-10 nur AC-1 (Zeile 4 abgehakt, AC-10 blieb offen)
- [x] **AC-2:** Given ein Beleg, der nicht im Abschnitt `## Dialog` vorkommt (auch nur in Checkliste oder Findings), ein leerer Beleg oder fehlendes `--beleg` / When `tick` läuft / Then Exit 1, Protokoll unverändert. — Beleg: Beleg aus Checkliste/Verdict (secret) wird mit Exit 1 abgelehnt, fehlendes --beleg ebenfalls
- [x] **AC-3:** Given ein Punkt, der keinen oder mehrere offene Punkte trifft / When `tick` läuft / Then Exit 1 mit Meldung, Protokoll unverändert; der Punkt wird über Kennung (`AC-2`) oder eindeutigen Textteil gewählt. — Beleg: mehrdeutiger Textteil Exit 1 ohne Aenderung (AC-3)
- [x] **AC-4:** Given ein nachgelagerter Punkt (`— NACHGELAGERT`) / When `tick` läuft / Then Exit 1 (gehört zu `workflow.py nachweis`). — Beleg: Marker am Zeilenende (AC-3) wird mit Exit 1 abgelehnt
- [x] **AC-5:** Given ein bereits abgehakter Punkt / When `tick` erneut läuft / Then Exit 0 ohne Änderung. — Beleg: bereits abgehakter Punkt liefert Exit 0 ohne Aenderung (AC-5)
- [x] **AC-6:** Given alle Punkte per `tick` abgehakt und gestempelte Runden / When `validate` läuft / Then gilt die Checkliste als erfüllt (kein Hinweis „noch offen“). — Beleg: validate-Verhalten (AC-6) durch die Suite
- [x] **AC-7:** Given `50-implement` (8b/8c) und der Agent-Text des Prüfers / When gelesen / Then nennen beide `adversary_dialog.py tick` als Weg zum Abhaken und verbieten das freie Editieren der Häkchen. — Beleg: Agent-Text werden von der Suite geprueft (AC-7)

## Dialog

### Runde 1
**Adversary:** Probe F001: Kennung AC-1 trifft bei offenen AC-1 und AC-10 nur AC-1 (Zeile 4 abgehakt, AC-10 blieb offen); AC-10 danach separat abhakbar; Kennung `AC-` trifft drei offene Zeilen und wird abgelehnt, Kennung `AC` ebenso. Probe F002: CRLF-Protokoll, alle 16 Zeilen behalten nach tick ihr CR, Punkt `foo bar` und AC-1 lassen sich abhaken. Probe F003: Marker `NACHGELAGERT` mitten in der Zeile (AC-2 zwei NACHGELAGERT text) wird abgehakt, Marker am Zeilenende (AC-3) wird mit Exit 1 abgelehnt. Beleg aus Checkliste/Verdict (secret) wird mit Exit 1 abgelehnt, fehlendes --beleg ebenfalls.
**Implementierer:** Code core/hooks/adversary_dialog.py: id_re mit Lookahead (?![\w-]) Zeile 1941, Textteil-Rueckfall nur ohne Kennungstreffer, newline="" Zeilen 1911 und 1975, Marker per endswith Zeile 1964.

### Runde 2
**Adversary:** Regressionen: bereits abgehakter Punkt liefert Exit 0 ohne Aenderung (AC-5), mehrdeutiger Textteil Exit 1 ohne Aenderung (AC-3), leerer Beleg Exit 1 (AC-2). Pruefliste-Befehle in 50-implement und Agent-Text werden von der Suite geprueft (AC-7), validate-Verhalten (AC-6) durch die Suite.
**Implementierer:** Gesamtlauf der Suite per qa_gate.py --run, Ergebnis siehe Verdict.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)


Confirmation:
  AC: AC-1
  Code reference: core/hooks/adversary_dialog.py:1944
  Evidence: Kennung mit Lookahead, AC-1 trifft nie AC-10; Textteil-Rueckfall nur ohne Kennungstreffer (F001 behoben)
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/adversary_dialog.py:1925
  Evidence: Beleg nur aus ## Dialog; Checkliste/Verdict-Zitat abgelehnt, Exit 1
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/adversary_dialog.py:1949
  Evidence: mehrere offene Treffer Exit 1 ohne Aenderung
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/adversary_dialog.py:1961
  Evidence: Marker nur am Zeilenende abgelehnt, mitten in der Zeile abgehakt (F003 behoben)
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/adversary_dialog.py:1953
  Evidence: erledigter Punkt Exit 0 ohne Schreiben
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/adversary_dialog.py:1966
  Evidence: Format `- [x] ... — Beleg:` wird von validate akzeptiert (Suite gruen, 9797 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/adversary_dialog.py:1896
  Evidence: tick in 50-implement.md:81 und implementation-validator.md:134 genannt; CRLF-Erhalt per newline="" (F002 behoben, Zeilen 1911 und 1975)
  Status: CONFIRMED

Gesamtlauf: 9797 passed, 40 skipped, 0 failed.

Findings: keine. Kleinigkeit (LOW, kein Bruch): Kennung `AC-1:` mit Doppelpunkt trifft dank Lookahead ebenfalls AC-1 (harmlos).

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:b55fee076b13e7251b0cca21cec58e6766f5f587dd1e65e9b9093d29c99ef4cd  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 3c2d786504db66f16a3bfa8e9b1310cbfab1f7bf
- blob:a25e5f747f3cfa9ab6c90043e6e40d82a0a440ab  core/hooks/adversary_dialog.py
- fp:9248ff52a2a437fab73ed72025f30cdc14c3dc797e0de19220e690e6d6329b2a  core/hooks/adversary_dialog.py

## Geprüfte Dateien

- sha256:b55fee076b13e7251b0cca21cec58e6766f5f587dd1e65e9b9093d29c99ef4cd  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 3c2d786504db66f16a3bfa8e9b1310cbfab1f7bf
- blob:a25e5f747f3cfa9ab6c90043e6e40d82a0a440ab  core/hooks/adversary_dialog.py
- fp:9248ff52a2a437fab73ed72025f30cdc14c3dc797e0de19220e690e6d6329b2a  core/hooks/adversary_dialog.py
