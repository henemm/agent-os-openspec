# Adversary Dialog — fix-988-dirigent-fehlstart-reste
Spec: docs/specs/fast/fix-988-dirigent-fehlstart-reste.md
Datum: 2026-12-16 19:07

## Checkliste
- [x] **AC-1:** Given das einzige offene Issue eines Auftrags ist nach zweitem Fehlstart gesperrt / When der Dienst länger als 15 Minuten läuft / Then entsteht nur `start_gescheitert`, keine Störung `stillstand` und keine zweite Fragesitzung.
- [x] **AC-2:** Given die Sperre wurde mit `dirigent.py fehlstart frei` aufgehoben und der Auftrag steht weiter / When der Dienst läuft / Then meldet er `stillstand` frühestens 15 Minuten nach dem ersten Lauf ohne Sperre.
- [x] **AC-3:** Given ein gesperrtes Issue und ein bereites nicht gesperrtes Issue / When `stand.json` geschrieben wird / Then fehlt das gesperrte in `als_naechstes`, das andere bleibt enthalten.
- [x] **AC-4:** Given zwei Repos mit gleicher Issue-Nummer, gesperrt nur in einem / When `stand.json` geschrieben wird / Then bleibt das Issue des anderen Repos in `als_naechstes` stehen.
- [x] **AC-5:** Given die Dirigent-Befehlsbeschreibung / When man den Abschnitt zum Fehlstart liest / Then steht dort, dass der Start das Plugin auch gegen `enabledPlugins: false` im Zielrepo einschaltet.

## Dialog

### Runde 1
**Adversary:** Gezielte Tests (test_dirigent*, fix_886, herdr*, skill/version/release/command): 732 passed, 7 skipped, 0 failed (`adversary-test-output.txt`); `sync_skills.check()` = []. Mutationsprobe an einer Kopie: ohne die neue Zeile in `_steht` fallen AC-1 und AC-2 rot, ohne den Filter in `_stand_eintrag` fallen AC-3 und AC-4 rot (AC-5 in der Kopie ohne `.claude-plugin` ohnehin rot, Rot-Nachweis steht in `test-red-output.txt`: 5 failed).
**Implementierer:** (nicht befragt, Kontext-Isolation)

### Runde 2
**Adversary:** Gezielte Angriffe: (a) Stillstands-Uhr, die schon VOR der Sperre läuft: wird im ersten gesperrten Lauf gelöscht (Probe: `uhr locked run {}`); nach `frei` startet der echte Planer neu, kein Stillstand. (b) Einziger Aufrufer von `_steht` ist `stillstand()`, einziger Schreiber der Marke `fehlstart` ist `dirigent_fehlstart.pruefen`, die Marke bleibt durch `_vorbereiten` erhalten. (c) `_stand_eintrag`: Repo aus `_nr_repos` (ohne fremde Teile), `gesperrt()` wirft nie. (d) Geschlossenes gesperrtes Issue wird in `pruefen` ausgetragen, dann gilt wieder normaler Stillstand. (e) `dirigent_fehlstart.py` unverändert, `herdr_bridge.py` nur Docstring: Meldung, Sperre, Startbefehl unverändert.
**Implementierer:** (nicht befragt)

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1020
  Description: Docstring ist an den eindeutigen Plugin-Schlüssel gebunden; der neue Satz in `core/commands/dirigent.md:45` sagt das ohne Einschränkung. Ist `_plugin_key()` None (mehrdeutig, Kopier-Modus), fehlt `--settings`. Der Vorrang von `--settings` wurde hier nicht live nachgestellt.
  Spec requirement: AC-5
  Conflict: Keiner mit dem Wortlaut von AC-5; nur Ungenauigkeit im Randfall.
  Remediation: Optional "(bei eindeutigem Plugin-Schlüssel)" ergänzen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_po.py:59
  Evidence: Gesperrt-Marke in `besetzt` -> kein Stillstand; test_ac1 grün, ohne Zeile rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_po.py:59
  Evidence: `_steht` False löscht die Uhr; test_ac2 prüft 0/5/10/14 Min keine, 15 Min eine Meldung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:502
  Evidence: Gesperrte Nummern fehlen in `als_naechstes`, die übrigen bleiben; test_ac3.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:502
  Evidence: `gesperrt(repos.get(n), n)` prüft Schlüssel `<repo>#<n>`; test_ac4.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:1020
  Evidence: `core/commands/dirigent.md:45` und erzeugter Skill nennen `enabledPlugins: false`; test_ac5, sync_skills.check() leer.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: core/hooks/dirigent_po.py:59
  Evidence: Ohne Marke unveränderter Pfad (test_dirigent_po_943 grün); Startbefehl/Sperre/Meldung ohne Codeänderung.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 732 passed, 0 failed, 7 übersprungen (gezielte Dateien, keine volle Suite)
Checklist: 5/5 points proven; ein LOW-Hinweis (F001), nicht blockierend

## Geprüfte Dateien

- sha256:02a63e6584a765ce86615d2d931b6830ac0cc1367212dddd0ae3bd0015ee678b  core/hooks/dirigent_dienst.py
- sha256:abb181d88e5882ba78789fa7a7f53c0c6525f9aeb978b5c4c15435923c97bb73  core/hooks/dirigent_po.py
- sha256:5aa102e3aa83e47d4d08ddde97ea448f1a60b6d1a92751352e7622812600d17c  core/hooks/herdr_bridge.py

## Prüfbasis

- base: c67c02783cfec7a329241ac3f8a36f02429e7db2
- blob:e779a469fb0eef732d1457cf191acddb3633f499  core/hooks/dirigent_dienst.py
- blob:15215fdf475b220bc187d51277904d5c85f3afbf  core/hooks/dirigent_po.py
- blob:8835fc582cd51792dda8af486406982e9eecb666  core/hooks/herdr_bridge.py
- fp:0799bb1d87e849fdabbd0e607b41f6b0931cda025c6b0d337252ab94a9afeef1  core/hooks/dirigent_dienst.py
- fp:df31170272c701526a3f15ffe760e8ba8691ff9bb0c9943f957ec3e7e4e4beee  core/hooks/dirigent_po.py
- fp:6d4707aee1df2c6ef8b1957ab9276fce220c4a3385ee7c8d100cac5f97875a10  core/hooks/herdr_bridge.py
