# Adversary Dialog — fix-1456-chronik-stempel
Spec: docs/specs/fast/fix-1456-chronik-stempel.md
Datum: 2026-12-22 22:29

## Checkliste
- [x] **AC-1:** Given `chronicle_paths: ["stand.md"]` und ein gestempelter Dialog, der `stand.md` zitiert / When sich danach `stand.md` ändert / Then bleibt der Nachweis gültig.
- [x] **AC-2:** Given ein leerer oder fehlender Wert `chronicle_paths` / When sich eine zitierte Datei `stand.md` ändert / Then verlangt das Gate wie bisher einen neuen Dialog.
- [x] **AC-3:** Given ein Muster, das auch auf eine zitierte Code-Datei passt (z. B. `*`) / When sich diese Code-Datei ändert / Then ist der Nachweis ungültig.
- [x] **AC-4:** Given eine benannte Chronik-Datei steht im Hash-Block / When sie gelöscht oder unlesbar wird / Then ist der Nachweis wie bisher ungültig.
- [x] **AC-5:** Given nur eine benannte Chronik-Datei weicht nach dem Dialog ab / When geprüft wird, ob eine Nachprüfung fällig ist / Then zählt diese Datei nicht als Abweichung.
- [x] **AC-6:** Given ein ungültiger Wert (kein Listentyp oder Einträge, die kein Text sind) / When das Gate prüft / Then gilt er als nicht gesetzt und nichts wird ausgenommen.
- [x] Ohne Eintrag im Projekt verhält sich jedes Gate exakt wie bisher.
- [x] Abdeckung der Code-Dateien (#259), Lauf-Stempel (#404) und CI-Gate bleiben unverändert.

## Dialog

### Runde 1
**Adversary:** Belegen die 14 neuen Tests die AC, oder sind sie auch ohne die jeweilige Schutzbedingung grün? Bricht der bestehende Dialog-Nachweis?
**Implementierer:** Gezielter Lauf (Dialog-, Nachprüfungs-, CI-Gate-Tests, -n 4): 1039 passed, 0 failed, 0 skipped (test-run-adversary-targeted.txt). Mutationsprobe an einer Kopie im Scratchpad: Code-Schutz, realpath, Typprüfung, Ausnahme beim Hash-Vergleich, Ausnahme bei der Nachprüfung und Gelöscht-Schutz einzeln entfernt, je mindestens ein Test rot. Nur der Schutz für Pfade außerhalb des Repos überlebt (F002).

### Runde 2
**Adversary:** Fremde Pfade, Unterordner, Muster `*`, kaputte Config, main ändert die Chronik, Worktree-Sitzung?
**Implementierer:** Eigene Proben mit echtem Git-Repo: außerhalb des Repos blockiert; `sub/stand.md` blockiert bei Muster `stand.md`; `src/a.py` und `src/A.PY` blockiert bei `*`; `adversary_coverage_gate: null`, `chronicle_paths:` leer und `code_extensions: null` blockieren; main ändert stand.md und wird gemergt: keine Abweichung, keine Nachprüfung, Nachweis gültig; Worktree-Sitzung: gültig. Bei `*` sind `scripts/*.py`, `tools/*.py`, `tests/*.py`, `*.sh` ausgenommen (F001).

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:786
  Description: "Code-Datei" ist is_gated_code_path. Bei breitem Muster (`*`) sind auch scripts/*.py, tools/*.py, tests/*.py und *.sh ausgenommen (Probe). docs/bedienung.md sagt dagegen "Programmcode ist nie ausgenommen".
  Spec requirement: AC-3 und Lösung ("Code-Dateien (`is_gated_code_path`)")
  Conflict: Verhalten ist spec-konform; nur der Satz in der Anleitung verspricht mehr.
  Remediation: Anleitungssatz präzisieren (Skripte, Werkzeuge und Tests zählen hier nicht als Programmcode).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:785
  Description: `not os.path.isabs(rel)` (Dateien außerhalb des Repos) hat keinen Test; ohne die Bedingung bleiben alle 14 Tests grün. Das Verhalten selbst ist per Probe korrekt.
  Spec requirement: keine AC
  Conflict: Testlücke, kein Fehlverhalten.
  Remediation: Ein Test mit Muster `*` und zitierter Datei außerhalb des Repos.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/adversary_dialog.py:815
  Evidence: Abweichende Chronik-Datei wird übersprungen; test_ac1 grün, ohne die Zeile rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/adversary_dialog.py:781
  Evidence: Fehlender Schlüssel (KeyError, False) und leere Liste (any=False) nehmen nichts aus; test_ac2 beide Varianten grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/adversary_dialog.py:786
  Evidence: Aufgelöster Pfad wird gegen is_gated_code_path geprüft, auch bei Symlink stand.md auf app.py; beide AC-3-Tests grün, Mutationen rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/adversary_dialog.py:1003
  Evidence: Lesefehler liefert actual=None und zählt immer; in der Prüfung kehrt der OSError-Zweig (Zeile 809) vor der Ausnahme zurück. test_ac4 gelöscht und unlesbar grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/adversary_dialog.py:1003
  Evidence: deviating=[] und due=False, auch nach Merge von main mit geänderter stand.md; ohne Eintrag due=True.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/adversary_dialog.py:782
  Evidence: String, Dict, Zahl, gemischte Liste und null nehmen nichts aus; 5 Testfälle grün plus Proben.
  Status: CONFIRMED

Confirmation:
  AC: Unverändert ohne Eintrag
  Code reference: core/hooks/adversary_dialog.py:787
  Evidence: Die neue Funktion wirkt nur bei Treffer; Standard leer, jeder Fehler ergibt False. 1039 Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: #259, #404 und CI-Gate unverändert
  Code reference: core/hooks/adversary_dialog.py:773
  Evidence: Diff berührt weder _uncovered_files noch change_set_hash noch scripts/ci_adversary_gate.py; dort werden nur Code-Dateien gebunden (Zeile 186).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:4eefe2507c9ba7ddc9e12da8538a8175ba3668e2319dc464187d064b800cf966  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 5747db6818edd0cd58f43af2c4d7bc1088bf6501
- blob:5c2a5816545a48470b8d186e896735fd5d6b5097  core/hooks/adversary_dialog.py
- fp:0f384c25dc73c984eafd0db48981cfc00e43cc3a9899e2d6093c7a3bbf2b45f1  core/hooks/adversary_dialog.py

## Geprüfte Dateien

- sha256:4eefe2507c9ba7ddc9e12da8538a8175ba3668e2319dc464187d064b800cf966  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 5747db6818edd0cd58f43af2c4d7bc1088bf6501
- blob:5c2a5816545a48470b8d186e896735fd5d6b5097  core/hooks/adversary_dialog.py
- fp:0f384c25dc73c984eafd0db48981cfc00e43cc3a9899e2d6093c7a3bbf2b45f1  core/hooks/adversary_dialog.py
