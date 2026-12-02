# Adversary Dialog — feat-325-ci-adversary-gate
Spec: docs/specs/feat-325-ci-adversary-gate.md
Datum: 2026-12-02 08:20

## Checkliste
- [x] **Input:** PR-Stand (Head, Basis-Ref), Dialog-Artefakte im PR, Commit-Nachrichten, Config der Basis.
- [x] **Output:** Exit 0 mit kurzer Begründung (Ausnahme bzw. alle Dateien gebunden) oder Exit 1 mit Liste der Befunde (je Datei bzw. Dialog-Regel); im Modus `warn` immer Exit 0.
- [x] **Side effects:** Keine in der CI; lokal nur der erweiterte Stempel und `override-ambiguous` (schreibt in das registrierte Dialog-Artefakt).
- [x] **AC-1:** Given eine Code-Datei mit Änderung und ein Stempel / When `change_fingerprint` zweimal gegen unterschiedliche Basen (Rebase mit geändertem Nachbarbereich) läuft / Then ist der Fingerabdruck identisch, und bei geänderter eigener Zeile verschieden
- [x] **AC-2:** Given ein Stempelvorgang mit Git und `origin/main` / When `stamp_dialog_artifact` läuft / Then enthält `## Prüfbasis` je Datei eine Zeile `- fp:<64hex>  <pfad>`; ohne Git oder `origin/main` fehlt sie ohne Fehler
- [x] **AC-3:** Given ein PR mit Code-Datei, gültigem Dialog und passendem Hash / When das CI-Gate läuft / Then Exit 0
- [x] **AC-4:** Given ein gültig gestempelter PR, der danach auf eine Basis mit geänderten Nachbarzeilen umgepflanzt wurde / When das CI-Gate läuft / Then Exit 0 (Bindung über `fp`)
- [x] **AC-5:** Given ein Dialog mit passendem Stempel / When danach eine eigene Zeile der Code-Datei geändert wird / Then Exit 1
- [x] **AC-6:** Given ein PR mit Code-Änderung ohne Dialog im PR / When das CI-Gate läuft / Then Exit 1 mit Hinweis auf fehlenden Nachweis
- [x] **AC-7:** Given ein gültiger Dialog, der eine geänderte Code-Datei nicht im letzten `## Geprüfte Dateien`-Block führt / When das CI-Gate läuft / Then Exit 1 mit Nennung der Datei
- [x] **AC-8:** Given ein Dialog mit Verdict BROKEN / When das CI-Gate läuft / Then Exit 1
- [x] **AC-9:** Given ein Dialog mit Verdict AMBIGUOUS / When er keinen nichtleeren Abschnitt `## Freigabe trotz AMBIGUOUS` hat / Then Exit 1; mit diesem Abschnitt Exit 0
- [x] **AC-10:** Given ein PR-Commit mit Trailer `Adversary-Gate: skip <Grund>` / When das CI-Gate läuft / Then Exit 0 und der Grund wird ausgegeben; bei leerem Grund Exit 1
- [x] **AC-11:** Given ein PR mit Fast-Spec unter `docs/specs/fast/` / When das CI-Gate läuft / Then Exit 0 ohne Dialog
- [x] **AC-12:** Given ein PR ohne Code-Datei (nur Doku) / When das CI-Gate läuft / Then Exit 0
- [x] **AC-13:** Given `ci_adversary_gate.enabled: false` in der Basis-Config / When das CI-Gate läuft / Then Exit 0 auch ohne Dialog
- [x] **AC-14:** Given `mode: warn` / When Befunde vorliegen / Then werden sie ausgegeben, Exit 0; ohne Angabe gilt `block`
- [x] **AC-15:** Given ein PR, der die Config im PR-Head auf `enabled: false` setzt, die Basis aber nicht / When das CI-Gate läuft / Then gilt die Basis-Config (Exit 1 ohne Dialog)
- [x] **AC-16:** Given ein gelöschte Code-Datei in der Änderungsmenge / When das CI-Gate läuft / Then braucht sie keine Bindung
- [x] **AC-17:** Given Dialoge mit zu wenigen Runden oder unvollständiger Checkliste / When das CI-Gate läuft / Then Exit 1 nach denselben Regeln wie `validate_dialog_artifact_ex` (Mindestrunden `MIN_ROUNDS`)
- [x] **AC-18:** Given `workflow.py override-ambiguous <grund>` / When es ausgeführt wird / Then steht der Grund zusätzlich zum State im Abschnitt `## Freigabe trotz AMBIGUOUS` des registrierten Dialog-Artefakts
- [x] **AC-19:** Given eine Konsumenten-`.gitignore` / When `setup.py` zweimal läuft / Then steht die Dreierregel genau einmal darin und `git check-ignore` meldet `docs/artifacts/<wf>/adversary-dialog.md` als nicht ignoriert, andere Dateien dort weiter als ignoriert; `install_ci_gate` kopiert das Gate, installiert `adversary-gate.yml` mit Default `warn` und überschreibt eine vorhandene Datei nie
- [x] **AC-20:** Given ein aktiver Workflow mit registriertem oder Standard-Dialog / When `scripts/ship.py` stagt / Then ist der Dialog Teil des Commits
- [x] **AC-21:** Given ein gültiger Dialog, der ignoriert oder untracked ist / When das Commit-Gate 5c läuft / Then blockiert es mit Hinweis `git add <pfad>` und schreibt selbst keine Datei
- [x] **AC-22:** Given das Framework-Repo / When `.github/workflows/ci.yml` und die Config-Sektionslisten gelesen werden / Then existiert der Job `adversary-gate` (Checkout `head.sha`, `fetch-depth: 0`, block) und `ci_adversary_gate` steht in `config_loader.py` und `scripts/ci_spec_gate.py`

## Dialog

### Runde 1
**Adversary:** Angriff auf die Bindung (AC-1/AC-5, Expected Behavior Output): Eigene Zeile nach dem Stempel aendern und trotzdem Exit 0? Probe in temporaerem Git-Repo: `change_fingerprint` filtert per `startswith` Zeilen mit Prefix `--- ` / `+++ ` / `index ` usw. Im -U0-Diff tragen Inhaltszeilen aber das Praefix `-`/`+`: eine geloeschte Zeile `-- keep` erscheint als `--- keep`, eine hinzugefuegte Zeile `++ evil();` als `+++ evil();` und wird mitgefiltert. Ergebnis: Fingerabdruck identisch mit dem der unveraenderten Datei (e3b0c442… = sha256 leer). End-to-end (test_ci_adversary_gate-Helfer): Dialog gestempelt, danach Commit mit angehaengter Zeile `++ evil();` => Gate Exit 0 "ADVERSARY-GATE: OK". Code reference: core/hooks/adversary_dialog.py:888 und :928. Weitere Proben: Whitespace und CRLF aendern den fp (gut); Umordnen/Aendern von `-- `-Zeilen mit anderem Text aendert ihn (gut), nur reines Loeschen von `-- `-Zeilen bzw. Hinzufuegen von `++ `-Zeilen faellt durch. Moduswechsel (chmod +x) bleibt ungebunden (Spec-konform gefiltert, Inhalt-Hash greift dennoch).
**Implementierer:** (nicht anwesend; Isolation) — Code zeigt keine Absicherung gegen den Praefix-Konflikt.

**Selbstfreistellung:** `_load_hook_module` laedt `adversary_dialog`/`hook_utils` zuerst aus `<PR-Head>/core/hooks` und `.claude/hooks`; das Script selbst und der Workflow laufen aus dem PR-Head. Ein PR kann Validator, Gate oder CI-Job aendern. Code reference: scripts/ci_spec_gate.py:72 (geladen ueber scripts/ci_adversary_gate.py:56). Die Spec-Sektion Known Limitations nennt nur "Dialog faelschen", nicht dieses Umschreiben des Gates im selben PR (Befund F004, LOW, Doku-Luecke; gleiches Muster wie das bestehende Spec-Gate, bewusst nicht behoben).
Fast-Spec: `any(f.startswith("docs/specs/fast/"))` — jede beliebige existierende Datei (Probe: `docs/specs/fast/junk.txt` mit Inhalt `x`, Code-Aenderung ohne Dialog) => Exit 0 "Fast-Track-Spec im PR". Wortlaut der Spec AC-11 ("Fast-Spec unter docs/specs/fast/") deckt das, aber es ist eine billige Pauschalfreistellung ohne Inhalts- oder Namenspruefung. Code reference: scripts/ci_adversary_gate.py:129 (Befund F003, MEDIUM).
Trailer: Leerer Grund und Grund nur aus Leerzeichen => Exit 1 (bewiesen). Trailer im Fliesstext wird akzeptiert (`Ich erklaere:\n  Adversary-Gate: skip weil ich es sage` => Exit 0), ebenso `Adversary-Gate:\nskip nextline` (`\s*` ueberspannt Zeilenumbruch). Konsistent mit ci_spec_gate und Spec ("in irgendeinem PR-Commit"). Code reference: scripts/ci_adversary_gate.py:56 (F005, LOW).
Dialog-Erkennung: `.md` unter docs/artifacts mit "## Geprüfte Dateien" ist Dialog; ein Notiz-Dokument ohne Checkliste scheitert an validate_dialog_artifact_ex ("Keine Checklisten-Punkte gefunden") und ersetzt keinen echten Dialog (bewiesen). Ein vollstaendiger Dialog mit anderem Dateinamen (docs/artifacts/other/review.md) wird akzeptiert — gewollt laut Docstring. Code reference: scripts/ci_adversary_gate.py:116.

### Runde 2
**Adversary:** Setup und Randpfade. (a) AC-19: `ensure_gitignore_entries` zweimal je Konsumenten-.gitignore: bei `docs/artifacts/*` genau eine Dreierregel und Dialog nicht ignoriert, andere Dateien ignoriert (bewiesen). Bei `docs/artifacts/` oder `docs/artifacts` (im Code ausdruecklich als erkannte Form gelistet) wird die Dreierregel angehaengt, aber der Dialog bleibt ignoriert, weil das Elternverzeichnis selbst ausgeschlossen ist (`git check-ignore` => ignoriert). Setup meldet Erfolg. Code reference: setup.py:101 und setup.py:185 (F002, MEDIUM; Fallback `git add -f` in ship.py/5c-Hinweis mildert). install_ci_gate: Kopie via shutil.copy, Vorlage nur ohne Existenz oder force — ueberschreibt nie (Code reference: setup.py:452). (b) Konsumenten-CI: der Job in templates/ci_adversary_gate.yml und .github/workflows/ci.yml installiert kein PyYAML. Probe mit blockiertem `yaml`-Import: gueltiger Dialog Exit 0, fehlender Dialog Exit 1 (gut), `mode: warn` ok, aber Kill-Switch/Mode mit Zeilenkommentar (`enabled: false   # off`) wird vom Mini-Parser nicht erkannt => Exit 1 statt 0 (fail-closed, F006 LOW). Zudem `full={}` ohne yaml: projektspezifische Code-Pfad-Konfiguration fuer is_gated_code_path entfaellt. Code reference: scripts/ci_spec_gate.py:185 (Mini-Parser) und scripts/ci_adversary_gate.py:79. (c) AC-15: Config nur aus Basis (`git show`), Head-Config mit enabled:false => Exit 1 (bewiesen); `enabled: "false"` (String) schaltet nicht ab (fail-closed). (d) Commit-Gate 5c: nur bei gueltigem Dialog, blockt untracked/ignored mit `git add`-Hinweis, schreibt nichts, Override-Token wirkt, Exceptions => fail-open. Code reference: core/hooks/bash_gate.py:1953. (e) ship.py committet per `git commit -- <pfad>` nur den Dialog des aktiven Workflows. Code reference: scripts/ship.py:120. (f) override-ambiguous schreibt Abschnitt, aber `append_ambiguous_release` haengt immer die Stempelzeile `(workflow.py override-ambiguous, <ts>)` an: der Abschnitt ist damit nie leer, auch bei Leer-Grund (`" "`); core/hooks/workflow.py:4447, core/hooks/adversary_dialog.py:938 (F007 LOW). (g) config_loader.py:45 und ci_spec_gate.py:92 fuehren `ci_adversary_gate`; Drift-Test existiert. (h) Hunk-Reihenfolge: -U0-Diff ist in Dateireihenfolge, Vertauschen veraendert fp; ABER der fp ist positionsunabhaengig: dieselben Zeilen an anderer Stelle der Datei (z.B. in einen anderen Scope verschoben) ergeben denselben fp (Design fuer Rebase-Stabilitaet, F008 LOW). (i) Tests: 22/22 Gate-Tests gruen; Fixture-Diffs der fuenf angepassten Testdateien enthalten nur Zusaetze (Platzhalter-Dialog-Versionierung wegen 5c), keine gelockerte Assertion.
**Implementierer:** (nicht anwesend)

### Runde 3 (Nach-Pruefung der Fixes)
**Adversary:** F001 erneut: Loeschen einer `-- keep`-Zeile und Anhaengen von `++ evil` aendern den fp jetzt (6da42a7…, 547cdc0… statt e3b0c44…); End-to-end Probe F (`++ evil();` nach dem Stempel) => Exit 1. Varianten: `+++ mid`/`--- gone` als Inhalt mitten in Hunks, zwei Dateien, neue Datei mit `++ a`/`-- b`/`--- c`/`+++ d` — jeweils fp aendert sich bei Textaenderung der Zeile, Kopfzeilen werden nur vor dem ersten `@@` je `diff --git` entfernt (kein Missbrauch moeglich, da Inhaltszeilen nie mit `diff --git`/`@@` beginnen). Rebase-Stabilitaet: tests/test_ci_adversary_gate.py 22+ Tests und 259er-Tests gruen (186 passed). Code reference: core/hooks/adversary_dialog.py:932. F002: `docs/artifacts`, `docs/artifacts/` und `docs/artifacts/*` ergeben nach zweimaligem Setup genau eine Dreierregel, Dialog nicht ignoriert, andere Dateien ignoriert. Code reference: setup.py:188. F003: `docs/specs/fast/junk.txt` blockiert jetzt; Fast-Spec im Basisstand ohne Aenderung blockiert; aber eine beliebige neue `docs/specs/fast/junk.md` mit Inhalt `x` hebt das Gate weiterhin aus (Restrisiko, nur noch Name+Endung; LOW, vom Fix bewusst nicht inhaltlich geprueft). Code reference: scripts/ci_adversary_gate.py:129. F005: Trailer im Fliessstext, ueber Zeilenumbruch und `skip: x` zaehlen nicht mehr; echte Zeile `Adversary-Gate: skip Grund` (auch mit Tab) und Leer-Grund-Blockade funktionieren. Code reference: scripts/ci_adversary_gate.py:56. F006: ohne PyYAML greifen Kill-Switch und `mode: warn` mit Zeilenkommentar jetzt (Exit 0). Code reference: scripts/ci_spec_gate.py:185. F007: Leer-Grund schreibt keinen Abschnitt mehr, Stempelzeile zaehlt nicht als Grund. Code reference: core/hooks/adversary_dialog.py:976 und core/hooks/workflow.py:4447. Unveraendert bewiesen: bash_gate 5c (core/hooks/bash_gate.py:1953), ship.py (scripts/ship.py:120), config_loader.py:45. Gesamtlauf: 4200 passed, 1 failed (test_arbeitszeit_628, Umgebung/vorbestehend), 27 skipped.
**Implementierer:** F004/F008 als Known Limitations in Docstring und Vorlage dokumentiert.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Findings

Finding:
  ID: F001
  Status: FIXED, in Runde 3 verifiziert
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/adversary_dialog.py:932
  Description: change_fingerprint filtert per startswith die Praefixe `--- ` und `+++ `. Im -U0-Diff tragen Inhaltszeilen das Praefix `-`/`+`; geloeschte Zeilen `-- x` und hinzugefuegte Zeilen `++ x` erscheinen als `--- x`/`+++ x` und werden mitgefiltert (Konstante bei Zeile 888).
  Spec requirement: AC-5 — nach einer Aenderung einer eigenen Zeile Exit 1; AC-1 — bei geaenderter eigener Zeile verschiedener Fingerabdruck
  Conflict: Reproduziert: Dialog gestempelt, danach Commit mit angehaengter Zeile `++ evil();` => Gate Exit 0 (OK); Fingerabdruck gleich dem der unveraenderten Datei. Gleiches fuers reine Loeschen einer Zeile `-- foo` (SQL/Lua/Haskell-Kommentar, JS-Dekrement `-- i;`).
  Remediation: Kopf-Praefixe nur vor dem ersten Hunk filtern (Zeilen vor dem ersten `@@`) und `@@`-Zeilen entfernen; oder `--no-prefix`/`git diff` Kopf per `--format` trennen, Inhaltszeilen nie per `--- `/`+++ ` filtern; Regressionstest mit Zeilen `-- x` und `++ x`.

Finding:
  ID: F002
  Status: FIXED, verifiziert
  Severity: MEDIUM
  Category: spec_violation
  Code reference: setup.py:188
  Description: _ensure_dialog_rules haengt die Dreierregel auch bei `docs/artifacts/` bzw. `docs/artifacts` an (Liste setup.py:101), aber dort ist das Verzeichnis selbst ignoriert; die Negation `!docs/artifacts/*/` kann es nicht wieder oeffnen.
  Spec requirement: AC-19 — `git check-ignore` meldet den Dialog als nicht ignoriert
  Conflict: Probe: .gitignore `docs/artifacts/` oder `docs/artifacts` + zweimal ensure_gitignore_entries => Regel genau einmal vorhanden, Dialog trotzdem ignoriert; Setup meldet Erfolg.
  Remediation: Diese Formen auf `docs/artifacts/*` umschreiben oder nur `docs/artifacts/*` erkennen; Test mit allen Formen.

Finding:
  ID: F003
  Status: TEILWEISE FIXED: nur .md, neu/geaendert; beliebige junk.md exempt weiterhin (LOW, akzeptiert)
  Severity: LOW
  Category: security
  Code reference: scripts/ci_adversary_gate.py:129
  Description: Jede existierende Datei unter docs/specs/fast/ (auch `junk.txt`, ohne Inhaltspruefung) hebt das Gate fuer den ganzen PR aus.
  Spec requirement: AC-11 — Fast-Spec unter docs/specs/fast/ => Exit 0 (wortgleich erfuellt)
  Conflict: Billige Pauschalfreistellung, in Known Limitations nicht genannt; Reproduktion: Code-Aenderung + docs/specs/fast/junk.txt => Exit 0.
  Remediation: Nur `.md` mit gueltigem Fast-Spec-Aufbau zaehlen oder die Grenze in Known Limitations aufnehmen.

Finding:
  ID: F004
  Status: DOKUMENTIERT
  Severity: LOW
  Category: security
  Code reference: scripts/ci_adversary_gate.py:56
  Description: Hook-Module (adversary_dialog, hook_utils) und das Script selbst stammen aus dem PR-Head (_load_hook_module, Projekt-Hooks zuerst); ein PR kann den Validator aendern.
  Spec requirement: Expected Behavior Output / Known Limitations
  Conflict: Nicht als bekannte Grenze dokumentiert (nur "Dialog faelschen"); Muster entspricht dem bestehenden Spec-Gate.
  Remediation: In Known Limitations aufnehmen; optional Hook-Module aus dem Basis-Stand laden.

Finding:
  ID: F005
  Status: FIXED, verifiziert
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ci_adversary_gate.py:56
  Description: Trailer-Regex akzeptiert `Adversary-Gate: skip` im Fliesstext und ueber einen Zeilenumbruch (`Adversary-Gate:\nskip grund`).
  Spec requirement: AC-10
  Conflict: Spec fordert Trailer; leerer Grund wird korrekt blockiert, aber Fliesstext/Zeilenumbruch zaehlt als Trailer (wie ci_spec_gate).
  Remediation: `\s*` durch `[ \t]*` ersetzen; Fliesstext ggf. ausschliessen.

Finding:
  ID: F006
  Status: FIXED, verifiziert
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ci_spec_gate.py:185
  Description: Der CI-Job installiert kein PyYAML; der Mini-Parser versteht `enabled: false   # kommentar` und `mode: warn # x` nicht (fail-closed, Exit 1), und full-Config fuer is_gated_code_path ist leer.
  Spec requirement: AC-13, AC-14
  Conflict: Kill-Switch/warn mit Zeilenkommentar greift in der CI ohne PyYAML nicht.
  Remediation: `pip install pyyaml` im Job bzw. Kommentar im Mini-Parser abschneiden.

Finding:
  ID: F007
  Status: FIXED, verifiziert
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:976
  Description: append_ambiguous_release haengt immer die Zeile `(workflow.py override-ambiguous, <ts>)` an den Abschnitt; ambiguous_release_text (Zeile 938) ist damit nie leer, auch bei Grund aus Leerzeichen.
  Spec requirement: AC-9 — nichtleerer Abschnitt noetig
  Conflict: Leer-Grund besteht die AMBIGUOUS-Freigabe.
  Remediation: Grund beim Schreiben trimmen und leeren Grund ablehnen (core/hooks/workflow.py:4447).

Finding:
  ID: F008
  Status: DOKUMENTIERT
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:907
  Description: Der Fingerabdruck ist positionsunabhaengig; dieselben Aenderungszeilen an anderer Stelle der Datei ergeben denselben fp.
  Spec requirement: AC-1
  Conflict: Design fuer Rebase-Stabilitaet, aber Verschieben in anderen Scope bleibt ungebunden; nicht dokumentiert.
  Remediation: In Known Limitations dokumentieren.

## Confirmations

Confirmation:
  AC: AC-2, AC-3, AC-4
  Code reference: core/hooks/adversary_dialog.py:907
  Evidence: fp-Zeilen im Stempel (render_review_base_section), Gate-Test valid (Exit 0); Rebase-Fall durch test_rebase_neighbor_change_stays_green (gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-6, AC-7, AC-8, AC-12, AC-16, AC-17
  Code reference: scripts/ci_adversary_gate.py:264
  Evidence: Proben: ohne Dialog Exit 1, zweite Datei ungebunden Exit 1 mit Dateiname (H), geloeschte/Doku-Dateien frei, validate_dialog_artifact_ex mit file_check wiederverwendet.
  Status: CONFIRMED

Confirmation:
  AC: AC-9, AC-10, AC-11, AC-13, AC-14, AC-15
  Code reference: scripts/ci_adversary_gate.py:92
  Evidence: Basis-Config via git show (Probe I: Head enabled:false => Exit 1); leerer Trailer-Grund => Exit 1; warn => Exit 0 (Probe 3); Einschraenkungen F003/F005/F006/F007.
  Status: CONFIRMED

Confirmation:
  AC: AC-18, AC-20, AC-21
  Code reference: core/hooks/workflow.py:4447
  Evidence: override-ambiguous schreibt Abschnitt (mit F007); ship.py stage_dialog (scripts/ship.py:120) committet nur den Dialogpfad; bash_gate 5c (core/hooks/bash_gate.py:1953) blockt unversioniert, schreibt nichts, Token wirkt, fail-open bei Fehlern.
  Status: CONFIRMED

Confirmation:
  AC: AC-20
  Code reference: scripts/ship.py:118
  Evidence: (Zitat aus der Confirmation darüber, als eigene Code reference) stage_dialog committet nur den Dialogpfad.
  Status: CONFIRMED

Confirmation:
  AC: AC-21
  Code reference: core/hooks/bash_gate.py:1953
  Evidence: (Zitat aus der Confirmation darüber, als eigene Code reference) 5c blockt gültigen, unversionierten Dialog mit git-add-Hinweis, schreibt nichts.
  Status: CONFIRMED

Confirmation:
  AC: AC-22
  Code reference: core/hooks/config_loader.py:45
  Evidence: ci_adversary_gate in config_loader.py:45 und scripts/ci_spec_gate.py:92; Job adversary-gate in .github/workflows/ci.yml mit head.sha, fetch-depth 0, Basis-Fetch, block.
  Status: CONFIRMED

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Alle Fixes (F001, F002, F005, F006, F007) mit eigenen Proben bestaetigt; F004/F008 dokumentiert.
Restrisiko F003 (LOW): eine beliebige neue .md unter docs/specs/fast/ hebt das Gate aus (Name+Endung, keine Inhaltspruefung).
Tests: Gesamtlauf 4200 passed, 1 failed (test_arbeitszeit_628::test_fail_open_und_rueckfall, vorbestehend/Umgebung, #689/#697), 27 übersprungen; Gate- und 259er-Tests 186 passed
Edge cases: Praefix-Varianten (+++/---) mitten in Hunks, mehrere Dateien, neue Datei geprueft, keine neue Luecke
Regressions: Keine gefunden
Checklist: 25/25 Punkte bewiesen

## Geprüfte Dateien

- sha256:0f889918f3ccd461b41cbb48405f402858b987af289d48f23c24fc1eb4c66df7  core/hooks/adversary_dialog.py
- sha256:c3da973122635f17add2f832f87dd24f846e4ec64a617424f2ae813c8a869e39  core/hooks/config_loader.py
- sha256:86a98b6a1aed1b4309fe4f72774e6329f15954cde5fc480015e058b23e336499  core/hooks/workflow.py
- sha256:23785a8176a451a177bb2ee56ab240fbe57c52583ec266bc4e6ad5007e63bf96  scripts/ci_adversary_gate.py
- sha256:892e570d02284d2ea17257fb477727ef435990c0598aab827c0b43017313f03e  scripts/ci_spec_gate.py
- sha256:5cc49564db6f6c1613876145209a24430f9d9a64813f6c7b73d1fab47482d062  setup.py

## Prüfbasis

- base: 005c18c26d9c287283d8a3ee75ff015f82c29799
- blob:a541e1413682024fd079bf101c91e1e0ff00d3ee  core/hooks/adversary_dialog.py
- blob:10e73e2330ffec6cc2a1f5e68ef0f201821ce1f8  core/hooks/config_loader.py
- blob:ef749b5c49a2e2ad32abd476389f47fb2f3b0d37  core/hooks/workflow.py
- blob:6afee6955e0cbc0f907785075d19e6ec0e32b371  scripts/ci_adversary_gate.py
- blob:0f36da9b359966b7dd9b60a0f536a38c83c75fd9  scripts/ci_spec_gate.py
- blob:5f135351671c092b0c360ed485608f670b66b78f  setup.py

## Geprüfte Dateien

- sha256:0f889918f3ccd461b41cbb48405f402858b987af289d48f23c24fc1eb4c66df7  core/hooks/adversary_dialog.py
- sha256:861c89c4a436f16d38234ac71d0559943f02e5493fd3f421d522a88123cac764  core/hooks/bash_gate.py
- sha256:c3da973122635f17add2f832f87dd24f846e4ec64a617424f2ae813c8a869e39  core/hooks/config_loader.py
- sha256:86a98b6a1aed1b4309fe4f72774e6329f15954cde5fc480015e058b23e336499  core/hooks/workflow.py
- sha256:23785a8176a451a177bb2ee56ab240fbe57c52583ec266bc4e6ad5007e63bf96  scripts/ci_adversary_gate.py
- sha256:892e570d02284d2ea17257fb477727ef435990c0598aab827c0b43017313f03e  scripts/ci_spec_gate.py
- sha256:896200400915b536d5c809f6fd37c3bf74f0e5b92f9b52327452d1645360ab36  scripts/ship.py
- sha256:5cc49564db6f6c1613876145209a24430f9d9a64813f6c7b73d1fab47482d062  setup.py

## Prüfbasis

- base: 005c18c26d9c287283d8a3ee75ff015f82c29799
- blob:a541e1413682024fd079bf101c91e1e0ff00d3ee  core/hooks/adversary_dialog.py
- blob:e6cdd446a5e941a4924e8830efe7b08d8a91f628  core/hooks/bash_gate.py
- blob:10e73e2330ffec6cc2a1f5e68ef0f201821ce1f8  core/hooks/config_loader.py
- blob:ef749b5c49a2e2ad32abd476389f47fb2f3b0d37  core/hooks/workflow.py
- blob:6afee6955e0cbc0f907785075d19e6ec0e32b371  scripts/ci_adversary_gate.py
- blob:0f36da9b359966b7dd9b60a0f536a38c83c75fd9  scripts/ci_spec_gate.py
- blob:6d51a6470e5393c27064a89113db62ad397a7b0e  scripts/ship.py
- blob:5f135351671c092b0c360ed485608f670b66b78f  setup.py
- fp:648fa10958e87a17803abcdca83c85f8568fddc1a132898551a587701369360c  core/hooks/adversary_dialog.py
- fp:38191053539db9829d0f691da3507c47b2c317e929b6074e1f725f5f567a6a28  core/hooks/bash_gate.py
- fp:0aaf8e61c29213e2e9561ae4acc910242fd3cb98bed9d2ab91bcf9977f5ac5cb  core/hooks/config_loader.py
- fp:ef9261f1df6c379cd9b0f82b876762f857b74448f57e0b80847494705d7387f0  core/hooks/workflow.py
- fp:9e39da6ff43ec74a45e4acb47cd33f399614809c5d05b81b33c0af9b18b37181  scripts/ci_adversary_gate.py
- fp:50d3b5e7cd2e493c8efe172453662c17c516945d893c0a9cdcab4435472d2ce0  scripts/ci_spec_gate.py
- fp:2d860cf2c48753a69c007eeb9a37bdd1706f04a2078b46ffbea820e981447356  scripts/ship.py
- fp:3a88aae694c4cfa01cd7203332262abdfbf1a3dbadb542a3566c6282509c1fd2  setup.py
