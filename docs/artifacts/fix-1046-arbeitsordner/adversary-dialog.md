# Adversary Dialog — fix-1046-arbeitsordner
Spec: docs/specs/fast/fix-1046-arbeitsordner.md
Datum: 2026-12-16 22:31

## Checkliste
- [x] **Input:** optionaler Eintrag je Rechner in der Einstellungsdatei des Plugins
- [x] **Output:** Sitzungen aus diesen Ordnern zählen wie Sitzungen des Issue-Repos.
- [x] **Side effects:** keine; Starts erfolgen weiter im Ordner des Issue-Repos.
- [x] **AC-1:** Eine Sitzung in `~/flash-u_ontologie/.claude/worktrees/x` mit Issue-Angabe 88 zählt bei passendem Eintrag des Rechners als Sitzung für `playground-wild-poc#88`, auch mit Ersatznummer.
- [x] **AC-2:** Der Eintrag gilt nur für den Rechner, unter dem er steht; dieselbe Sitzung auf einem anderen Rechner ohne Eintrag wird wie bisher nicht zugeordnet.
- [x] **AC-3:** Sind alle offenen, nicht zurückgestellten Teile eines Repos mit `arbeitsordner`-Eintrag als „in Arbeit“ registriert und keine Sitzung erkannt, entsteht keine Störung `stillstand`.
- [x] **AC-4:** Ist mindestens ein offener, nicht zurückgestellter Teil nicht registriert, wird Stillstand weiterhin wie bisher gemeldet, auch mit `arbeitsordner`-Eintrag.
- [x] **AC-5:** Ohne `arbeitsordner`-Eintrag bleiben Sitzungszuordnung und Stillstand-Erkennung unverändert; ein fehlerhafter Eintrag (falscher Typ) wird ignoriert und führt nicht zum Abbruch.
- [x] **AC-6:** Steht derselbe Ordnername auf einem Rechner unter zwei Repos, wird er keinem zugeordnet, damit keine Sitzung unter einer falschen Aufgabennummer geschlossen wird.
- [x] **AC-7:** `arbeitsordner` kommt aus der Einstellungsdatei des Plugins; `henemm-infra` ist dafür nicht nötig. Die übrigen Einstellungen (Plätze, Ordner) bleiben dabei unverändert. Fehlt die Datei oder ist sie unlesbar, gilt für `arbeitsordner` der bisherige Pfad.

## Dialog

### Runde 1
**Adversary (erste Prüfung, Stand a457b280):** Gesamtlauf 19 failed, 6466 passed. F001 (CRITICAL, dirigent.md 6134 > 5300 Bytes, 4 Tests rot), F002 (LOW, geschlossene/zurückgestellte Teile bestimmten die eigenen Repos), F003/F004 (LOW).

**Implementierer:** F001 und F002 behoben, origin/main (#1044, #1053) eingemischt, Commit 6c03b4ca.

### Runde 2
**Adversary (Nachprüfung, Stand 6c03b4ca):** Gesamtlauf selbst ausgeführt (test-run-output.txt): 16 failed, 6472 passed, 13 skipped; alle 16 in test_volllauf_sperre_1033.py. Ein früherer Lauf mitten im Merge (Konfliktmarken in JSON) ist verworfen.
- F001 behoben: core/commands/dirigent.md 5345 Bytes, Budget 5350 in beiden Tests begründet; Budget- und Skill-Tests grün.
- F002 behoben: core/hooks/dirigent_dienst.py:184; roter Test vorher (test-red-f002.txt), jetzt grün; Sonde bestätigt True.
- Zusammenspiel #1044/_steht (core/hooks/dirigent_po.py:58 und :73), Sonde: nur zurückgestellt -> kein Stillstand (mit/ohne Eintrag); zurückgestellt+registriert -> keiner; zurückgestellt (registriert)+offen unregistriert -> Stillstand; geschlossen+registriert -> keiner. Kein Widerspruch: beide Regeln filtern `status:deferred` gleich.
- Der umgeschriebene AC-4-Test (zurückgestellter Teil) entspricht AC-4 und #1044.
- Ende-zu-Ende `_auftrag_lauf`: kein Stillstand bei Registrierung; Schließen nur auf dem Rechner mit Eintrag.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/lage_uebersicht.py:346
  Description: Übersicht im Arbeitsordner selbst zeigt dessen Sitzungen nicht (offen, spec-gedeckt).
  Spec requirement: Output
  Conflict: keiner mit der Spec.
  Remediation: hinnehmen oder dokumentieren.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_rechner.py:147
  Description: `owner/repo`, `ordner/`, `~/ordner` treffen nie, ohne Meldung (offen, spec-gedeckt).
  Spec requirement: Input (Basisname)
  Conflict: Tippfehler bleiben unbemerkt.
  Remediation: normalisieren.

Finding:
  ID: F005
  Severity: LOW
  Category: anti_pattern
  Code reference: core/commands/dirigent.md:41
  Description: Gestraffter Text nennt "Dienstordner-rechner.json" ohne "je Rechner"/JSON-Form; die Ausnahme von `stillstand` und der Rückfall auf henemm-infra stehen nicht mehr im Befehlstext. Form und Pfad stehen in docs/dirigent.md.
  Spec requirement: Scope (Beschreibung im Dirigent-Befehl)
  Conflict: Befehlstext zur Stillstand-Regel unvollständig.
  Remediation: optional, bei Gelegenheit ergänzen.

**Gegenprobe volllauf:** core/hooks/volllauf_sperre.py gibt es nur unter Linux (Zeile 153 ff.); die 16 Tests scheiterten in Runde 1 auch auf einem Export der Basis 84758146. CI (ubuntu) auf main war für 4.50.4 grün. Ein Nachstellen mit T_PLATTFORM=linux reicht auf dem Mac nicht (weiter 16 rot). Unter Linux ist 6c03b4ca noch nicht gelaufen (nicht gepusht).

**Stand main:** main steht inzwischen auf Release 4.51.0 (#1048); die hiesige Version 4.50.5 ist damit überholt und muss beim erneuten Einmischen angehoben werden.

**Implementierer:** keine Rückfrage möglich.

**Nachtrag zum Beleg (keine neue Runde), Stand bebad5fe (main 4.51.0 eingemischt, Version 4.52.0):** selbst geprüft: PR #1056, Lauf 49918238984 auf headSha bebad5fe, Job `tests` (ubuntu, gesamte Suite): 6512 passed, 11 skipped, 0 failed (ci-linux-bebad5fe.txt); test_volllauf_sperre_1033 hat keinen skipif und lief damit grün mit. spec-gate, adversary-gate, release-readiness pass. `git diff 6c03b4ca..bebad5fe` an core/hooks/dirigent*, lage_uebersicht.py und commands/dirigent.md ist leer. Die oben als offen genannten Punkte zu Linux-Lauf und Version 4.50.5 sind damit erledigt.

## Bestätigungen

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent_rechner.py:134
  Evidence: {Repo: [Ordner]} je Rechner; test_ac1_*, test_ac7_*.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/lage_uebersicht.py:346
  Evidence: repo wird vor Filter und `alle` umgeschrieben.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/dirigent_dienst.py:338
  Evidence: Start-Ordner nutzt nur `ordner`/`repo_ordner`.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/lage_uebersicht.py:346
  Evidence: Token- und Ersatznummer, kein Doppelstart (test_ac1_*).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:343
  Evidence: Zuordnung je Rechner; Sonde iMac ohne Eintrag.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_po.py:73
  Evidence: `_auftrag_lauf`-Sonde: kein Stillstand; F002 behoben (core/hooks/dirigent_dienst.py:184).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_po.py:53
  Evidence: alle offenen Teile in `claims` verlangt; Sondenmatrix.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_rechner.py:140
  Evidence: falsche Typen übersprungen; test_ac5_*.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_rechner.py:153
  Evidence: doppelte Namen entfallen; test_ac6_*.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_rechner.py:167
  Evidence: lesbare Plugin-Datei gilt allein, sonst Rückfall; test_ac7_*.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Proven points: 10/10. F001 und F002 behoben; F003, F004, F005 (LOW) bewusst offen.
Tests: 6512 passed, 0 failed, 11 übersprungen (CI Linux, bebad5fe).
Die lokalen 16 Fehler auf macOS (test_volllauf_sperre_1033, Linux-Funktion) waren der einzige Grund für AMBIGUOUS.

## Geprüfte Dateien

- sha256:13b2a76593cc130aba565a364c55755cb8fe717a166014ef7a8fcf3e35b924a3  core/commands/dirigent.md
- sha256:926c72798ac30f29b224288ac11d1d67807f657e4936403cf379fa7333029e0f  core/hooks/dirigent_dienst.py
- sha256:af14bd8c2da2f2ead0171162fdb3fd76bf4dba90111cde58c4ce89c6e2b93a3f  core/hooks/dirigent_po.py
- sha256:987941b26329239008031d27f3c3060586728d8a86ac80ea697cdb93c25658aa  core/hooks/dirigent_rechner.py
- sha256:967c69dc1ecb9babc8eb78c7c06d72f811f7823037a1b77b9e2fd27591d85454  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: eff56d16f8adb9bb4f83c8684045f5a518856c6e
- blob:2d7f5729737bab265e3a867bd5e0e1f3cfe1ba44  core/commands/dirigent.md
- blob:94d54f637b97fdb73ee8521aad1d95ed7d3ec840  core/hooks/dirigent_dienst.py
- blob:a9f2d0e03ee9c62c31ecdf85ae13937148279bf1  core/hooks/dirigent_po.py
- blob:1862af5a684a12f9f8d1c46fbbe0dd75422c86ed  core/hooks/dirigent_rechner.py
- blob:fee9b2b8c31ce13f0e4babd4eabc590e5ca084ef  core/hooks/lage_uebersicht.py
- fp:b5de902d0f4f07734608602b929918cca977879ab56f853d86bf0ffd09fa51b6  core/commands/dirigent.md
- fp:703af30f2a12dfa8013a20d6aea57af9cbacb342bf7d3a5ffeb81fce24836f5f  core/hooks/dirigent_dienst.py
- fp:dc30dee2d47d0a95aa1b4d5e018e6fc620f3913dd991d7b6e7be8921ee9c93f3  core/hooks/dirigent_po.py
- fp:88a8dc1dd46f5daaac2444f9875ccd4f60d592341c471e591c3120fe50458b46  core/hooks/dirigent_rechner.py
- fp:11817468cab059a6600c697ed70004a794b7904a5b6d65b3ad784ad974937811  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:13b2a76593cc130aba565a364c55755cb8fe717a166014ef7a8fcf3e35b924a3  core/commands/dirigent.md
- sha256:926c72798ac30f29b224288ac11d1d67807f657e4936403cf379fa7333029e0f  core/hooks/dirigent_dienst.py
- sha256:af14bd8c2da2f2ead0171162fdb3fd76bf4dba90111cde58c4ce89c6e2b93a3f  core/hooks/dirigent_po.py
- sha256:987941b26329239008031d27f3c3060586728d8a86ac80ea697cdb93c25658aa  core/hooks/dirigent_rechner.py
- sha256:967c69dc1ecb9babc8eb78c7c06d72f811f7823037a1b77b9e2fd27591d85454  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: eff56d16f8adb9bb4f83c8684045f5a518856c6e
- blob:2d7f5729737bab265e3a867bd5e0e1f3cfe1ba44  core/commands/dirigent.md
- blob:94d54f637b97fdb73ee8521aad1d95ed7d3ec840  core/hooks/dirigent_dienst.py
- blob:a9f2d0e03ee9c62c31ecdf85ae13937148279bf1  core/hooks/dirigent_po.py
- blob:1862af5a684a12f9f8d1c46fbbe0dd75422c86ed  core/hooks/dirigent_rechner.py
- blob:fee9b2b8c31ce13f0e4babd4eabc590e5ca084ef  core/hooks/lage_uebersicht.py
- fp:b5de902d0f4f07734608602b929918cca977879ab56f853d86bf0ffd09fa51b6  core/commands/dirigent.md
- fp:703af30f2a12dfa8013a20d6aea57af9cbacb342bf7d3a5ffeb81fce24836f5f  core/hooks/dirigent_dienst.py
- fp:dc30dee2d47d0a95aa1b4d5e018e6fc620f3913dd991d7b6e7be8921ee9c93f3  core/hooks/dirigent_po.py
- fp:88a8dc1dd46f5daaac2444f9875ccd4f60d592341c471e591c3120fe50458b46  core/hooks/dirigent_rechner.py
- fp:11817468cab059a6600c697ed70004a794b7904a5b6d65b3ad784ad974937811  core/hooks/lage_uebersicht.py
