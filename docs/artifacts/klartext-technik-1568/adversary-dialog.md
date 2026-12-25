# Adversary Dialog — klartext-technik-1568
Spec: docs/specs/klartext-technik-1568.md
Datum: 2026-12-25 01:37

## Checkliste
- [x] AC-1: Given eine Antwort mit „PR 26 und 33“ oder „1498 Tests“ oder „Gegenprüfung“, When das Gate prüft, Then blockt es und nennt den Treffer.
- [x] AC-2: Given eine Antwort mit Dateiname (`workflow.py`) oder snake_case-Bezeichner außerhalb von Backticks, Then blockt es; innerhalb von Backticks nicht.
- [x] AC-3: Given eine Alltagsantwort („Der Dienst läuft wieder, Ticket #1568 ist erledigt“), Then bleibt sie frei.
- [x] AC-4: Given der Nutzer fragt selbst mit Technikwort, oder `OPENSPEC_KLARTEXT=0`, Then bleibt es frei.

## Dialog

### Runde 1
**Adversary:** Suite gelaufen: 36 passed (test_klartext_gate_1568 + _582). Eigene Einzeiler gegen `treffer`: "PR 26 und 33" -> [PR, PR 26]; "1498 Tests" -> Treffer; "Gegenprüfung" -> Treffer; "workflow.py geändert" und "wert_alt" -> Treffer; dieselben in Backticks -> frei; "Der Dienst läuft wieder, Ticket #1568 ist erledigt" -> frei. Fehlalarmsuche: "Phase zwei", "Version 4.115.2", "Stand 12.30 Uhr", "Specht", "Briefings", "Testläufen", "Ich rufe an (bitte)", "Spezial-Fall", "mein_Name" -> alle frei. Treffer, die laut Spec gewollt sind: "3 Tests", "Spec-Datei". Ausnahmen: OPENSPEC_KLARTEXT=0 und Nutzerfrage laufen über dieselbe `pruefe`-Logik wie vorher, `treffer(frage)` nutzt nun beide Muster.
**Implementierer:** Bestätigt; Muster sind in `_TECHNIK` gebündelt, Ausnahmen unverändert.

### Runde 2
**Adversary:** Regex-Härtung: lange Läufe aus a, `a-`, `a_`, `docs/a/...`, `a.` und `(` bleiben unter 0,02 s. Aber eine Ziffernfolge ohne Treffer ("1"*50000 + " x") braucht 50 s, bei 10000 Ziffern 1,6 s, bei 5000 0,37 s (quadratisch). Ursache: Muster `\d[\d.]*\s+...Tests?` ohne Anker vor der ersten Ziffer, jede Startstelle läuft die ganze Ziffernfolge ab. In echten Antworten kommen so lange Ziffernfolgen kaum vor (Hashes sind hex, Zahlen kurz); Hook ist fail-open, aber ein Zeitlimit würde den Zug höchstens ohne Prüfung durchlassen. Befund F001 (LOW).
**Implementierer:** Kein Einwand; Abhilfe `(?<![\d.])` vor `\d`.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/klartext_gate.py:57
  Description: Muster `\d[\d.]*\s+(?:...)Tests?\b` ohne Anker vor der ersten Ziffer; Laufzeit quadratisch in der Länge einer Ziffernfolge (10000 Ziffern = 1,6 s, 50000 = 50 s).
  Spec requirement: AC-3 — Alltagsantworten bleiben frei (Hook darf nicht hängen)
  Conflict: Pathologische Eingabe verzögert das Turn-Ende; praktisch kaum erreichbar.
  Remediation: `(?<![\d.])\d[\d.]*` verwenden.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/klartext_gate.py:56
  Evidence: "PR 26 und 33", "1498 Tests", "Gegenprüfung" liefern Treffer (Zeilen 56, 57, 64); `treffer` vereint beide Mengen (Zeile 95).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/klartext_gate.py:60
  Evidence: Dateiname (60) und snake_case (62) treffen; `ohne_code` (Zeile 86-87) entfernt Backticks vorab, `workflow.py` in Backticks frei.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/klartext_gate.py:67
  Evidence: Alltagssatz mit #1568 liefert []; viele Alltagsvarianten ohne Fehlalarm.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/klartext_gate.py:182
  Evidence: `treffer(frage)` gibt frei; `_abgeschaltet` (Zeile 166) gibt []; ⚙-Zeile wird in `ohne_code` (Zeile 88) entfernt.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:68
  Evidence: Änderung betrifft nur die Ersatzwortliste: "Worktree" wird als "Arbeitskopie" statt "Arbeitsordner" vorgeschlagen, damit das neue Gate das Ersatzwort nicht selbst sperrt; Test 582 grün.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine verdächtigen Schreibstellen, das Gate liest nur.

## Verdict

VERDICT: VERIFIED
Alle vier Punkte belegt, 36 Tests grün, keine Fehlalarme bei Alltagssätzen gefunden. Nur F001 (LOW): quadratische Laufzeit bei sehr langen Ziffernfolgen, kein Blocker.

## Geprüfte Dateien

- sha256:4577fefa5f1f8fba70e7e4b74e750f8b29db8e7898e7d3ac4057161c3c6d1316  core/hooks/klartext_gate.py
- sha256:d847f637038bb7c9f8095768595a1f51c859604d1e595536f2c31afc5df6841a  core/hooks/next_suggestion.py

## Prüfbasis

- base: 1ace564dfb13a5b78532de3c35781ca57373ac76
- blob:d820ebd92b853e013d8191882d848c650b47affc  core/hooks/klartext_gate.py
- blob:442e3fe2073257045904310ce2a6650d7b65b57b  core/hooks/next_suggestion.py
- fp:a7a02f231465b114c033718d5e36b82f39d807fe2cfe415d3337d5afd4dbec0a  core/hooks/klartext_gate.py
- fp:72355fd113e563d3e77eb691d0f784a31cbabec6d4816680b5468083f01adfbb  core/hooks/next_suggestion.py

## Geprüfte Dateien

- sha256:4577fefa5f1f8fba70e7e4b74e750f8b29db8e7898e7d3ac4057161c3c6d1316  core/hooks/klartext_gate.py
- sha256:d847f637038bb7c9f8095768595a1f51c859604d1e595536f2c31afc5df6841a  core/hooks/next_suggestion.py

## Prüfbasis

- base: 1ace564dfb13a5b78532de3c35781ca57373ac76
- blob:d820ebd92b853e013d8191882d848c650b47affc  core/hooks/klartext_gate.py
- blob:442e3fe2073257045904310ce2a6650d7b65b57b  core/hooks/next_suggestion.py
- fp:a7a02f231465b114c033718d5e36b82f39d807fe2cfe415d3337d5afd4dbec0a  core/hooks/klartext_gate.py
- fp:72355fd113e563d3e77eb691d0f784a31cbabec6d4816680b5468083f01adfbb  core/hooks/next_suggestion.py
