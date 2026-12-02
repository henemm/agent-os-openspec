# Adversary Dialog — fix-516-worktree-grenze
Spec: docs/specs/fix-516-worktree-grenze.md
Datum: 2026-12-02 12:13

## Checkliste
- [x] **Input:** ein registrierter Artefakt- oder Briefing-Pfad (relativ oder absolut) aus einer Hauptrepo- oder Worktree-Sitzung
- [x] **Output:** Pfade im eigenen Worktree, im Hauptrepo (außerhalb fremder Worktrees) und in Worktrees außerhalb des Hauptrepos werden wie bisher akzeptiert; Pfade in fremden Worktrees werden abgelehnt (bei workflow und adversary_dialog mit der bisherigen Meldung „außerhalb des Projekts“, bei tdd_enforcement mit der bisherigen Ablehnung des Artefakts)
- [x] **Side effects:** keine; bei Ablehnung bleibt der State byte-identisch
- [x] **AC-1:** Given ein eigener Worktree `wt` und eine Datei darin / When `inside_own_roots` für den relativ aufgelösten und den absoluten Pfad läuft / Then ist das Ergebnis jeweils wahr
- [x] **AC-2:** Given eine Datei im fremden Worktree `other` / When `inside_own_roots` bzw. `is_foreign_worktree_path` für (a) einen relativen Pfad mit `..` aus `wt`, (b) den absoluten Pfad läuft / Then ist die Datei jeweils fremd bzw. nicht erlaubt
- [x] **AC-3:** Given ein Symlink im eigenen Worktree oder im Hauptrepo, der auf eine Datei im fremden Worktree zeigt / When `inside_own_roots` läuft / Then ist das Ergebnis falsch (Auflösung vor Prüfung)
- [x] **AC-4:** Given eine Hauptrepo-Sitzung (`wt is None`) und Dateien unter `main/.claude/worktrees/wt` und `…/other` / When `is_foreign_worktree_path` läuft / Then sind beide fremd
- [x] **AC-5:** Given eine Datei im Hauptrepo außerhalb von `.claude/worktrees/` / When `inside_own_roots` in Worktree- und in Hauptrepo-Sitzung läuft / Then ist das Ergebnis jeweils wahr
- [x] **AC-6:** Given ein Worktree außerhalb des Hauptrepos (Geschwister-Ordner von `main`) als eigener Worktree und eine Datei darin / When `inside_own_roots` läuft / Then ist das Ergebnis wahr
- [x] **AC-7:** Given ein Ordner unter `main` mit `.git`-Datei, deren `gitdir:` nach `<main>/.git/modules/…` zeigt (Submodul), und eine Datei darin / When `is_foreign_worktree_path` läuft / Then ist das Ergebnis falsch und `inside_own_roots` wahr
- [x] **AC-8:** Given ein nicht existierender Pfad `main/.claude/worktrees/other/docs/artifacts/x/green.log` (auch der Ordner `other` fehlt) / When `is_foreign_worktree_path` und `inside_own_roots` laufen / Then ist der Pfad fremd bzw. nicht erlaubt (Variante A)
- [x] **AC-9:** Given eine Worktree-Sitzung in `wt` und das GREEN-Log nur im fremden Worktree, registriert (a) relativ per `..`, (b) absolut / When `workflow.py auto-green` läuft / Then `AUTO_GREEN=human` mit dem bisherigen Grund „GREEN-Artefakt fehlt, ist keine regulaere Datei oder liegt ausserhalb des Projekts“ und State byte-identisch
- [x] **AC-10:** Given ein Briefing-Pfad im fremden Worktree / When `set-briefing` bzw. `_briefing_path_inside_project` läuft / Then wird der Pfad mit der bisherigen Meldung abgelehnt; ein Briefing im eigenen Worktree und im Hauptrepo wird weiter akzeptiert
- [x] **AC-11:** Given ein Dialog-Artefakt im fremden Worktree / When `adversary_dialog._outside_roots` bzw. `check_dialog_evidence` läuft / Then gilt der Pfad als außerhalb mit der bisherigen Meldung; ein Artefakt im eigenen Worktree und im Hauptrepo wird weiter akzeptiert
- [x] **AC-12:** Given `tdd_enforcement._validate_artifact` mit `project_root = main` und (a) ein relativer Pfad mit `..` in den fremden Worktree, (b) der absolute Pfad dorthin / When die Prüfung läuft / Then wird das Artefakt abgelehnt
- [x] **AC-13:** Given ein RED-Log `/tmp/…/x.log` (absolut, außerhalb von Worktree und Hauptrepo) / When `tdd_enforcement._validate_artifact` läuft / Then wird es wie bisher akzeptiert (keine Positivgrenze)
- [x] **AC-14:** Given die Patch-Punkte `hook_utils._find_worktree_root` und `workflow._worktree_root_if_any` / When ein Test sie per `monkeypatch` ersetzt / Then wirkt die Ersetzung auf die neuen Helfer und auf alle drei Gates
- [x] **AC-15:** Given die bestehenden Tests zu #509, #1478 und zum Adversary-Dialog / When sie laufen / Then bleiben sie ohne Änderung grün
- [x] **AC-16:** Given `.claude-plugin/plugin.json` und `CHANGELOG.md` / When gelesen / Then steht die Version `4.31.1` in `plugin.json` und der oberste Versionsabschnitt des CHANGELOG nennt `#516`

## Dialog

### Runde 1
**Adversary:** Spec-Beweise je AC: 15 Tests aus tests/test_worktree_boundary_516.py gruen; 378 Tests (516, #509, #1478, adversary_*) gruen. Fremder Worktree relativ/absolut, Symlinks, wt=None, Geschwister-Worktree, Submodul, nicht existierender Pfad geprueft.
**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** Gezielte Angriffe mit echten `git worktree add`-Strukturen (Probe-Skript im Scratchpad): Praefix-Doppelgaenger `wt-evil` (fremd), verschachtelter Worktree ausserhalb `.claude/worktrees` (fremd, Variante B), `.git`-Datei mit leerer/kaputter gitdir-Zeile (nicht Worktree, kein Absturz), relatives gitdir auf `worktrees/other` (fremd), trailing slash, `.claude/worktrees` selbst (erlaubt), Wurzel des fremden Worktrees (fremd), Gross/Kleinschreibung (Linux case-sensitiv, nicht existent -> fremd), `.git/worktrees/other/HEAD` im Hauptrepo (erlaubt, unkritisch), tdd: `..`, absolut, /tmp, eigener. Alle 33 Probe-Faelle wie erwartet. Keine Luecke gefunden.
**Implementierer:** (nicht beteiligt)

Finding-Hinweis (LOW, kein Befund): tdd_enforcement meldet fuer fremde Worktrees neuen Text 'Artefakt-Datei liegt in einem fremden Worktree' statt 'nicht gefunden'; Spec verlangt 'bisherige Ablehnung', Ablehnung bleibt. Test-Hinweis: tests/test_arbeitszeit_628.py::test_fail_open_und_rueckfall scheitert umgebungsbedingt (Subprozess /usr/bin/python3 ohne pytest), unabhaengig von #516.


Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:2136
  Evidence: Probe own abs -> True
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:2109
  Evidence: Probe other abs/via .. -> False
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:2136
  Evidence: Probe symlink in wt, symlinked dir and file in main -> False (resolve vor Pruefung)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:2109
  Evidence: Probe wt None: wt-Name und other fremd
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:2136
  Evidence: Probe main file True mit wt und None
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/hook_utils.py:2136
  Evidence: Probe Geschwister-Worktree True
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/hook_utils.py:2109
  Evidence: Probe Submodul True
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/hook_utils.py:2109
  Evidence: Probe nicht existierender Pfad unter ghost/other False (Variante A)
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/workflow.py:6732
  Evidence: Test test_auto_green_worktree_509 + test_worktree_boundary_516 gruen; _green_artifact_file prueft is_foreign_worktree_path/_inside_own_roots vor Rueckgabe, State wird nicht beruehrt
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:217
  Evidence: Briefing-Pfad: _inside_own_roots in beiden Stellen
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/adversary_dialog.py:1236
  Evidence: _outside_roots = not inside_own_roots
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/tdd_enforcement.py:250
  Evidence: Probe tdd rel .. und abs -> fremd; _validate_artifact lehnt ab
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/tdd_enforcement.py:226
  Evidence: Probe /tmp/x.log nicht fremd
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/hook_utils.py:2078
  Evidence: Helfer lesen _find_worktree_root zur Laufzeit; Gates reichen wt/main aus Patch-Punkten durch; Tests gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/workflow.py:4269
  Evidence: 378 Tests (#509,#1478,adversary,516) gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/workflow.py:89
  Evidence: plugin.json 4.31.1; CHANGELOG [4.31.1] nennt #516
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)


## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4236 passed, 1 failed (test_arbeitszeit_628::test_fail_open_und_rueckfall, umgebungsbedingt: Subprozess /usr/bin/python3 ohne pytest, unabhaengig von #516), 27 übersprungen
Edge cases: All checked, none broken
Regressions: None found
Checklist: 16/16 points proven

## Geprüfte Dateien

- sha256:4f80c706bbf15501abc36e769b1a16b81b88cdd0ae07ec02d35758a98b77d338  core/hooks/adversary_dialog.py
- sha256:bc2e3b5f31d2923004546dc21c5dff8f503cc7226ecb9cbc5cc3d1ffcb776f5e  core/hooks/hook_utils.py
- sha256:c6833e7372ce4bcd896e421130dc3219708bd37005e8e134c8f84c8c7e64d082  core/hooks/tdd_enforcement.py
- sha256:b7bcec3c515c3927101a6b4c4ae7f0ee37c20f3d328630e9ec958d2141a9780e  core/hooks/workflow.py

## Prüfbasis

- base: 4a63ef7c6db2bdc0a23cfffca323e05f39efbbcd
- blob:843adad61c38e4c0a7933e7e1f6d64087d784a78  core/hooks/adversary_dialog.py
- blob:0c803f675750156c5ba352b2c6e60e9693e0cd78  core/hooks/hook_utils.py
- blob:78a0151f789c13d30b410368b67c61b1e1b3aff6  core/hooks/tdd_enforcement.py
- blob:92e268176c53957122e0e19e555fb569e6a2c834  core/hooks/workflow.py
- fp:b961c1cfd2574251d1b96a9a03b3cdbef306ef5a19964ae6d85af23be94ecba3  core/hooks/adversary_dialog.py
- fp:2c3305c9a127f70d146bd1fa97901ff185373dcd5a13308cf1d4dc9be7a1ee92  core/hooks/hook_utils.py
- fp:943fbc14f3812afde21c9e51bb32acccf8c7c8acd62b312522bab22c610fd71b  core/hooks/tdd_enforcement.py
- fp:24da9abb334aaf02e7c3dc903a878f1dfd6d139c75dfa89b255620379e19a614  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:4f80c706bbf15501abc36e769b1a16b81b88cdd0ae07ec02d35758a98b77d338  core/hooks/adversary_dialog.py
- sha256:bc2e3b5f31d2923004546dc21c5dff8f503cc7226ecb9cbc5cc3d1ffcb776f5e  core/hooks/hook_utils.py
- sha256:c6833e7372ce4bcd896e421130dc3219708bd37005e8e134c8f84c8c7e64d082  core/hooks/tdd_enforcement.py
- sha256:b7bcec3c515c3927101a6b4c4ae7f0ee37c20f3d328630e9ec958d2141a9780e  core/hooks/workflow.py

## Prüfbasis

- base: 4a63ef7c6db2bdc0a23cfffca323e05f39efbbcd
- blob:843adad61c38e4c0a7933e7e1f6d64087d784a78  core/hooks/adversary_dialog.py
- blob:0c803f675750156c5ba352b2c6e60e9693e0cd78  core/hooks/hook_utils.py
- blob:78a0151f789c13d30b410368b67c61b1e1b3aff6  core/hooks/tdd_enforcement.py
- blob:92e268176c53957122e0e19e555fb569e6a2c834  core/hooks/workflow.py
- fp:b961c1cfd2574251d1b96a9a03b3cdbef306ef5a19964ae6d85af23be94ecba3  core/hooks/adversary_dialog.py
- fp:2c3305c9a127f70d146bd1fa97901ff185373dcd5a13308cf1d4dc9be7a1ee92  core/hooks/hook_utils.py
- fp:943fbc14f3812afde21c9e51bb32acccf8c7c8acd62b312522bab22c610fd71b  core/hooks/tdd_enforcement.py
- fp:24da9abb334aaf02e7c3dc903a878f1dfd6d139c75dfa89b255620379e19a614  core/hooks/workflow.py
