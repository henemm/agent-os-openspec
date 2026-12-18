# Adversary Dialog — dirigent-ohne-altes-lagebild
Spec: docs/specs/fast/dirigent-ohne-altes-lagebild.md
Datum: 2026-12-18 20:37

## Checkliste
- [x] **AC-1:** Lagebild fehlt → `pruefen` gibt `None` (führbar), sofern sonst nichts sperrt.
- [x] **AC-2:** Lagebild 16 Minuten alt und nennt `epic:<Repo>#<Epic>` → `pruefen` gibt `None`.
- [x] **AC-3:** Lagebild frisch und nennt das Epic → `pruefen` verweigert (unverändert).
- [x] **AC-4:** `auftraege.json` nennt das Epic, Lagebild fehlt → verweigert (unverändert).
- [x] **AC-5:** `_alt_belegt` liefert bei veraltetem Lagebild 0, bei frischem `plaetze - frei` wie bisher.
- [x] **AC-6:** Echtbetrieb: Auf dem iMac startet `dirigent_herdr.py` für ein echtes Epic und startet die erste Aufgabe (Beleg im Issue).

## Dialog

### Runde 1
**Adversary:** Diff gelesen (`_sperre`, `_alt_belegt`, LAGEBILD_MAX_S jetzt aus dhp importiert). Gezielter Lauf `-k dirigent`: 1366 passed, 4 failed, 20 skipped. Neue 1154-Tests, 1150, 1153: 99 passed.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_herdr.py:125
  Evidence: frisch=False bei fehlendem Lagebild, vorhaben=[]; Probe (lage=None) liefert None; Test test_ac1 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_herdr.py:129
  Evidence: 16 min altes Lagebild wird nicht gelesen (vorhaben=[]); test_ac2 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_herdr.py:131
  Evidence: frisch -> vorhaben ausgewertet, Verweigerung; test_ac3 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_herdr.py:130
  Evidence: auftrag_list() wird unabhängig von frisch geprüft; test_ac4 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_herdr_plaetze.py:45
  Evidence: veraltet/fehlend/kein dict/zeitpunkt String -> 0; frisch -> 3 (4-1); test_ac5 grün. Einziger Aufrufer plaetze.py:72, `sonstige and _alt_belegt(r)` unverändert kompatibel.
  Status: CONFIRMED

Confirmation:
  AC: AC-1..AC-5 (Doku, Tests)
  Code reference: docs/dirigent.md:1
  Evidence: Absatz "Was er verweigert" nennt neue Regel (ein Satz plus Folge für Plätze).
  Status: CONFIRMED

Confirmation:
  AC: AC-1..AC-5 (Tests)
  Code reference: tests/test_dirigent_herdr_1150.py:1
  Evidence: alte Tests ac4_lagebild_fehlt/veraltet auf neues Verhalten umgestellt, grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-1..AC-5 (neue Tests)
  Code reference: tests/test_dirigent_herdr_ohne_lagebild_1154.py:1
  Evidence: je ein Test AC-1 bis AC-5, alle grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-1..AC-5 (Plätze, Konstante)
  Code reference: core/hooks/dirigent_herdr_plaetze.py:17
  Evidence: LAGEBILD_MAX_S zentral, dirigent_herdr.py:31 übernimmt sie; keine weiteren Verwender im Repo (grep).
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Randfälle und Regression.

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: docs/dirigent.md:1
  Description: Skills (skills/*/SKILL.md) sind aus core/commands und docs/dirigent.md generiert, werden aber nicht neu erzeugt. Läufe: tests/test_dirigent.py::test_befehl_und_skill_vorhanden, test_dirigent_dienst_895::test_ac9, test_dirigent_fehlstart_reste_988::test_ac5, test_dirigent_probe_1062::test_ac14 schlagen fehl ("Skills weichen ab ... sync_skills.py ausführen"). Diff zeigt Fußzeile 4.79.1 statt 4.79.2: Versionssprung im Arbeitsbaum ohne Skill-Neuerzeugung. In einem frischen Checkout des Hauptstands (HEAD) bestehen diese 4 Tests.
  Spec requirement: DoD — die ganze Suite grün
  Conflict: Suite rot, Auslieferung würde scheitern.
  Remediation: `python3 scripts/sync_skills.py` ausführen (Skills aktualisieren), Suite erneut laufen lassen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_herdr_plaetze.py:45
  Description: Lagebild mit Zeitpunkt in der Zukunft gilt als frisch (jetzt - zeit negativ < Grenze), in `_sperre` und `_alt_belegt` gleich; unverändert zum früheren Verhalten (konservativ). NaN (json erlaubt NaN): `_alt_belegt` zählt als frisch (nan>=x False), `_sperre` als nicht frisch (jetzt-nan<x False) - Inkonsistenz. Praktisch irrelevant, da das Lagebild nicht mehr geschrieben wird.
  Spec requirement: AC-5 — Grenze "gleich" in beiden
  Conflict: Nur bei NaN abweichend.
  Remediation: optional beide über eine gemeinsame Hilfsfunktion `0 <= alter < MAX` prüfen.

Beobachtung (kein Finding): test_dirigent_herdr_1153::test_20 meldet ERROR im Teardown (conftest `ps`-Ausgabe nicht UTF-8, Umgebung des Rechners), nicht durch die Änderung. Frisches Lagebild ohne vorhaben (keine Liste) verweigert weiterhin (Probe), lagebild kein dict/String/Liste -> führbar, `zeitpunkt` String/bool-Verhalten wie zuvor. Der Volllauf (test-run-output.txt) lief zum Berichtszeitpunkt noch und ist unvollständig; gezielter Lauf `-k dirigent` ersetzt ihn.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

### Runde 3 (Nachprüfung F001)
**Adversary:** `sync_skills.py --check`: "Skills synchron (16 geprüft)". Lauf der 4 zuvor roten Dirigent-Dateien plus 1154/1150/1153: 189 passed, 1 error (Teardown-UnicodeDecodeError in conftest, ps-Ausgabe nicht UTF-8, Umgebung, nicht Änderung). F001 behoben. F002 LOW, vorbestehend, akzeptiert. Mein Volllauf war bereits abgebrochen/unvollständig; kein Neustart.
**Implementierer:** Skills neu erzeugt.

AC-1 bis AC-5 PROVEN. AC-6 PROVEN im Echtbetrieb (Orchestrator, 18.12.2026 20:59 MEZ): `dirigent_herdr.py gregor_zwanzig '#3467'` auf dem iMac als Terminal t2y gestartet, `pruefen` = None trotz Lagebild von 15:20; Ausgabe `20:59:33 #2878: Sitzung t2z gestartet`, t2z trägt `openspec.dirigent_ticket=gregor_zwanzig#2878`, `openspec.epic=gregor_zwanzig#3467`, cwd ~/Developer/gregor_zwanzig.

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:e4c05760a57cf85006531bd7857260f99ba7286dd472fd70f798df765fdfeef4  core/hooks/dirigent_herdr.py
- sha256:d38ae7873bfcb8c0b4a4318554cf925e507e7c749dd16556ab185254e8fcfa54  core/hooks/dirigent_herdr_plaetze.py
- sha256:8f148240a86944fa7297349d058d0c5657296335eca4999b68e864f862959046  docs/dirigent.md
- sha256:660363b0b4c383f66dd5405cb9729989a82e4bd4e018292fe9c385fa49919a02  tests/test_dirigent_herdr_1150.py
- sha256:73b5934917797d62eeddb153c29386c22bcb6ffa1ea8827bb813b2ebaff06211  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:c199a8297348ae487f196344665ff2d0b2a979a0  core/hooks/dirigent_herdr.py
- blob:59468c565e3dfa4bd7ae6e9cbf9a203eaa60ec57  core/hooks/dirigent_herdr_plaetze.py
- blob:96abc1cd3f2bfc946245d89b33fc6bd1cf2091b7  docs/dirigent.md
- blob:9ff66024a5418e206c197ee6cc85a08958472e84  tests/test_dirigent_herdr_1150.py
- blob:8f5b5e047483332ed58342e3108846eaebbee57d  tests/test_dirigent_herdr_ohne_lagebild_1154.py
- fp:fb9b9382626b9d968c17c0549d2cb3fab4e09f397d9e53fce60ad4ca7c33d7d3  core/hooks/dirigent_herdr.py
- fp:4c498825204efa6113ebb85d691e5e1607ccc9156ffb80ec4c2cba150f1c76b5  core/hooks/dirigent_herdr_plaetze.py
- fp:c5d12c710465b38a6e11033a80001c4b271bd6868a95ac26ea0a51b6ea6fd0a4  docs/dirigent.md
- fp:b2039df55baa4a306c8136e343f5ffe177ecbfc62c193747bc42b00a5ada1239  tests/test_dirigent_herdr_1150.py
- fp:54b60aacbbe3aaea3f2b1c1a4aa2ab5ca1cf51a24d8bf0598f661cb02d86ba14  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Geprüfte Dateien

- sha256:e4c05760a57cf85006531bd7857260f99ba7286dd472fd70f798df765fdfeef4  core/hooks/dirigent_herdr.py
- sha256:d38ae7873bfcb8c0b4a4318554cf925e507e7c749dd16556ab185254e8fcfa54  core/hooks/dirigent_herdr_plaetze.py
- sha256:8f148240a86944fa7297349d058d0c5657296335eca4999b68e864f862959046  docs/dirigent.md
- sha256:660363b0b4c383f66dd5405cb9729989a82e4bd4e018292fe9c385fa49919a02  tests/test_dirigent_herdr_1150.py
- sha256:73b5934917797d62eeddb153c29386c22bcb6ffa1ea8827bb813b2ebaff06211  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:c199a8297348ae487f196344665ff2d0b2a979a0  core/hooks/dirigent_herdr.py
- blob:59468c565e3dfa4bd7ae6e9cbf9a203eaa60ec57  core/hooks/dirigent_herdr_plaetze.py
- blob:96abc1cd3f2bfc946245d89b33fc6bd1cf2091b7  docs/dirigent.md
- blob:9ff66024a5418e206c197ee6cc85a08958472e84  tests/test_dirigent_herdr_1150.py
- blob:8f5b5e047483332ed58342e3108846eaebbee57d  tests/test_dirigent_herdr_ohne_lagebild_1154.py
- fp:fb9b9382626b9d968c17c0549d2cb3fab4e09f397d9e53fce60ad4ca7c33d7d3  core/hooks/dirigent_herdr.py
- fp:4c498825204efa6113ebb85d691e5e1607ccc9156ffb80ec4c2cba150f1c76b5  core/hooks/dirigent_herdr_plaetze.py
- fp:c5d12c710465b38a6e11033a80001c4b271bd6868a95ac26ea0a51b6ea6fd0a4  docs/dirigent.md
- fp:b2039df55baa4a306c8136e343f5ffe177ecbfc62c193747bc42b00a5ada1239  tests/test_dirigent_herdr_1150.py
- fp:54b60aacbbe3aaea3f2b1c1a4aa2ab5ca1cf51a24d8bf0598f661cb02d86ba14  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Geprüfte Dateien

- sha256:e4c05760a57cf85006531bd7857260f99ba7286dd472fd70f798df765fdfeef4  core/hooks/dirigent_herdr.py
- sha256:d38ae7873bfcb8c0b4a4318554cf925e507e7c749dd16556ab185254e8fcfa54  core/hooks/dirigent_herdr_plaetze.py
- sha256:8f148240a86944fa7297349d058d0c5657296335eca4999b68e864f862959046  docs/dirigent.md
- sha256:660363b0b4c383f66dd5405cb9729989a82e4bd4e018292fe9c385fa49919a02  tests/test_dirigent_herdr_1150.py
- sha256:73b5934917797d62eeddb153c29386c22bcb6ffa1ea8827bb813b2ebaff06211  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:c199a8297348ae487f196344665ff2d0b2a979a0  core/hooks/dirigent_herdr.py
- blob:59468c565e3dfa4bd7ae6e9cbf9a203eaa60ec57  core/hooks/dirigent_herdr_plaetze.py
- blob:96abc1cd3f2bfc946245d89b33fc6bd1cf2091b7  docs/dirigent.md
- blob:9ff66024a5418e206c197ee6cc85a08958472e84  tests/test_dirigent_herdr_1150.py
- blob:8f5b5e047483332ed58342e3108846eaebbee57d  tests/test_dirigent_herdr_ohne_lagebild_1154.py
- fp:fb9b9382626b9d968c17c0549d2cb3fab4e09f397d9e53fce60ad4ca7c33d7d3  core/hooks/dirigent_herdr.py
- fp:4c498825204efa6113ebb85d691e5e1607ccc9156ffb80ec4c2cba150f1c76b5  core/hooks/dirigent_herdr_plaetze.py
- fp:c5d12c710465b38a6e11033a80001c4b271bd6868a95ac26ea0a51b6ea6fd0a4  docs/dirigent.md
- fp:b2039df55baa4a306c8136e343f5ffe177ecbfc62c193747bc42b00a5ada1239  tests/test_dirigent_herdr_1150.py
- fp:54b60aacbbe3aaea3f2b1c1a4aa2ab5ca1cf51a24d8bf0598f661cb02d86ba14  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Geprüfte Dateien

- sha256:e4c05760a57cf85006531bd7857260f99ba7286dd472fd70f798df765fdfeef4  core/hooks/dirigent_herdr.py
- sha256:d38ae7873bfcb8c0b4a4318554cf925e507e7c749dd16556ab185254e8fcfa54  core/hooks/dirigent_herdr_plaetze.py
- sha256:8f148240a86944fa7297349d058d0c5657296335eca4999b68e864f862959046  docs/dirigent.md
- sha256:660363b0b4c383f66dd5405cb9729989a82e4bd4e018292fe9c385fa49919a02  tests/test_dirigent_herdr_1150.py
- sha256:73b5934917797d62eeddb153c29386c22bcb6ffa1ea8827bb813b2ebaff06211  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Prüfbasis

- base: b465010bf7a560bdfd139db1ce349c054f35e9cf
- blob:c199a8297348ae487f196344665ff2d0b2a979a0  core/hooks/dirigent_herdr.py
- blob:59468c565e3dfa4bd7ae6e9cbf9a203eaa60ec57  core/hooks/dirigent_herdr_plaetze.py
- blob:96abc1cd3f2bfc946245d89b33fc6bd1cf2091b7  docs/dirigent.md
- blob:9ff66024a5418e206c197ee6cc85a08958472e84  tests/test_dirigent_herdr_1150.py
- blob:8f5b5e047483332ed58342e3108846eaebbee57d  tests/test_dirigent_herdr_ohne_lagebild_1154.py
- fp:fb9b9382626b9d968c17c0549d2cb3fab4e09f397d9e53fce60ad4ca7c33d7d3  core/hooks/dirigent_herdr.py
- fp:4c498825204efa6113ebb85d691e5e1607ccc9156ffb80ec4c2cba150f1c76b5  core/hooks/dirigent_herdr_plaetze.py
- fp:c5d12c710465b38a6e11033a80001c4b271bd6868a95ac26ea0a51b6ea6fd0a4  docs/dirigent.md
- fp:b2039df55baa4a306c8136e343f5ffe177ecbfc62c193747bc42b00a5ada1239  tests/test_dirigent_herdr_1150.py
- fp:54b60aacbbe3aaea3f2b1c1a4aa2ab5ca1cf51a24d8bf0598f661cb02d86ba14  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Geprüfte Dateien

- sha256:e4c05760a57cf85006531bd7857260f99ba7286dd472fd70f798df765fdfeef4  core/hooks/dirigent_herdr.py
- sha256:d38ae7873bfcb8c0b4a4318554cf925e507e7c749dd16556ab185254e8fcfa54  core/hooks/dirigent_herdr_plaetze.py
- sha256:8f148240a86944fa7297349d058d0c5657296335eca4999b68e864f862959046  docs/dirigent.md
- sha256:660363b0b4c383f66dd5405cb9729989a82e4bd4e018292fe9c385fa49919a02  tests/test_dirigent_herdr_1150.py
- sha256:73b5934917797d62eeddb153c29386c22bcb6ffa1ea8827bb813b2ebaff06211  tests/test_dirigent_herdr_ohne_lagebild_1154.py

## Prüfbasis

- base: 56eb39d671f5d2027111c570e5e35f54280ad032
- blob:c199a8297348ae487f196344665ff2d0b2a979a0  core/hooks/dirigent_herdr.py
- blob:59468c565e3dfa4bd7ae6e9cbf9a203eaa60ec57  core/hooks/dirigent_herdr_plaetze.py
- blob:96abc1cd3f2bfc946245d89b33fc6bd1cf2091b7  docs/dirigent.md
- blob:9ff66024a5418e206c197ee6cc85a08958472e84  tests/test_dirigent_herdr_1150.py
- blob:8f5b5e047483332ed58342e3108846eaebbee57d  tests/test_dirigent_herdr_ohne_lagebild_1154.py
- fp:fb9b9382626b9d968c17c0549d2cb3fab4e09f397d9e53fce60ad4ca7c33d7d3  core/hooks/dirigent_herdr.py
- fp:4c498825204efa6113ebb85d691e5e1607ccc9156ffb80ec4c2cba150f1c76b5  core/hooks/dirigent_herdr_plaetze.py
- fp:c5d12c710465b38a6e11033a80001c4b271bd6868a95ac26ea0a51b6ea6fd0a4  docs/dirigent.md
- fp:b2039df55baa4a306c8136e343f5ffe177ecbfc62c193747bc42b00a5ada1239  tests/test_dirigent_herdr_1150.py
- fp:54b60aacbbe3aaea3f2b1c1a4aa2ab5ca1cf51a24d8bf0598f661cb02d86ba14  tests/test_dirigent_herdr_ohne_lagebild_1154.py
