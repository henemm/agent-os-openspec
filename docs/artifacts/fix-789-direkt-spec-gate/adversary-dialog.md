# Adversary Dialog — fix-789-direkt-spec-gate
Spec: docs/specs/fast/fix-789-direkt-spec-gate.md
Datum: 2026-12-08 07:57

## Checkliste

- [x] AC-1: Direkt-Workflow mit Issue 42 → Trailer `Spec-Gate: skip Direkt-Weg #42` in `origin/main..HEAD`, von `ci_spec_gate` erkannt (end-to-end: `ci_spec_gate.py --base origin/main` → rc 0)
- [x] AC-2: Trailer vorhanden → kein zweiter Commit (auch klein geschrieben, eingerückt, mitten im Body)
- [x] AC-3: `feature` / `feature-fast` → kein Commit
- [x] AC-4: archivierter Direkt-Workflow mit `ship_status: open` → Trailer gesetzt; im echten Worktree-Aufbau wird der State im Haupt-Repo gefunden
- [x] AC-5: kein Workflow / kein Base-Ref / kaputtes JSON / keine Hooks → kein Commit, kein Abbruch; `--dry-run` legt keinen Commit an
- [x] Gestagte Dateien landen nicht im Vermerk-Commit und bleiben gestagt
- [x] Randfall HEAD == origin/<base>: kein Vermerk-Commit mehr (F001 behoben, Runde 2)
- [x] Randfall parallele Sitzungen: nur ein zum Branch passender Workflow zählt, fremde/mehrdeutige nie (F002 behoben, Runde 2)
- [x] Reihenfolge in main(): nach `stage_dialog`, vor Push; TRAILER_RE-kompatibel
- [x] Version 4.46.2 konsistent (plugin.json, CLAUDE.md, README), CHANGELOG-Eintrag vorhanden

## Dialog

### Runde 1
(Zeilenangaben in Runde 1 beziehen sich auf den damaligen Stand von scripts/ship.py.)

**Adversary:**

Angriffe (alle im tmp-Git-Repo unter $TMPDIR, Skripte im Scratchpad, echte `scripts/ship.py` und `scripts/ci_spec_gate.py` des Worktrees):

1. End-to-end Worktree-Aufbau: bare Remote, Haupt-Repo, `git worktree add`, State in `<main>/.claude/workflows/d.json`, Zeiger in `<wt>/.claude/active_workflow`, ohne Monkeypatch von `_shipping_workflow`. Danach `ci_spec_gate.py --base origin/main --root <wt>` (CI ruft es genauso mit `--base origin/<base.ref>` auf, `.github/workflows/ci.yml:37`).
2. Archiv-Rückfall: nur `<main>/.claude/workflows/_archive/d.json` mit `ship_status: open`.
3. Zwei archivierte Workflows mit offener Auslieferung (eigener `feature-fast`, danach jüngerer fremder `direct` mit `failed`).
4. Kaputtes JSON im aktiven State, kein State, keine Hooks, leere Base, nicht existierende Base.
5. HEAD == origin/main (keine eigenen Commits).
6. Vorhandener Trailer klein geschrieben/eingerückt im Body; Wort `Spec-Gate: skipped` (kein Trailer laut `\b`).
7. `main(["--dry-run","--base","main"])` mit Direkt-Workflow.
8. Keine Git-Identität, `commit.gpgsign=true` mit kaputtem `gpg.program`.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: regression
  Code reference: scripts/ship.py:167
  Description: `ensure_direct_trailer` prüft nur, ob in `origin/<base>..HEAD` ein Trailer steht, nicht ob es dort überhaupt eigene Commits gibt. Bei HEAD == origin/main (Direkt-Arbeit vergessen zu committen, nur uncommittete Änderungen) legt es einen leeren Vermerk-Commit an (Szenario 5: rev-list --count 0 → 1).
  Spec requirement: AC-5 / Lösung „fail-open, das Ausliefern läuft weiter“ — der Vermerk soll einen echten Code-PR durch das Gate bringen, nicht einen leeren PR erzeugen.
  Conflict: Vorher scheiterte `gh pr create` hier („No commits between …“) → `PR=none`, `ship_status failed`, der Fehler war sichtbar. Jetzt entsteht ein PR, der nur aus dem leeren Commit besteht; CI ist grün (keine geänderte Datei), mit `--merge` wird er gemergt und `ship_status` auf done gesetzt, während die eigentliche Änderung lokal liegen bleibt (nur der Hinweis „uncommittete Aenderungen bleiben lokal“). Ein erkannter Fehler wird zum falschen Erfolg.
  Remediation: Vor dem Vermerk `git rev-list --count origin/<base>..HEAD` prüfen; bei 0 nichts tun (Hinweis auf stderr). Test dazu ergänzen.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: scripts/ship.py:148
  Description: Der Archiv-Rückfall nimmt den jüngsten archivierten Workflow mit offener Auslieferung aus dem geteilten `<main>/.claude/workflows/_archive` — sitzungsübergreifend, ohne Bezug zum ausgelieferten Branch. Szenario 3: eigener `feature-fast` (archiviert, open), danach fremder `direct` (#99, `failed`) → ship.py setzt `Spec-Gate: skip Direkt-Weg #99` auf den Feature-PR, `ci_spec_gate` rc 0 („skip per Commit-Trailer“). Umgekehrt bekommt ein Direkt-PR keinen Vermerk, wenn ein jüngeres fremdes Feature-Archiv offen ist (Ursprungsfehler bleibt).
  Spec requirement: AC-3 — Feature-/Fast-Track-Workflows bleiben unberührt; Lösung verlangt „gleiche Auflösung wie `workflow.py ship-status`“.
  Conflict: Die Spec schreibt die Auflösung vor und `_ship_fallback_target` (core/hooks/workflow.py:5473) hat denselben Mangel; neu ist aber die Wirkung: bisher nur ein falscher Statusvermerk, jetzt das Abschalten des CI-Spec-Gates für einen fremden PR mit irreführendem Grund. Liegengebliebene `open`/`failed`-Archive (Auslieferung ohne ship.py) machen das nicht exotisch, bei herdr-Parallelbetrieb ist es realistisch.
  Remediation: Archiv-Treffer auf den ausgelieferten Branch eingrenzen (z. B. Name ↔ `worktree-<name>`/`branch`-Feld im State, oder Issue-Nummer im Branchnamen); ohne eindeutigen Treffer keinen Vermerk setzen. Alternativ: Workflow-Name/Issue beim `complete` in eine worktree-lokale Datei schreiben, die ship.py liest.

Confirmation:
  AC: AC-1
  Code reference: scripts/ship.py:182
  Evidence: `commit-tree HEAD^{tree} -p HEAD -m subject -m trailer` + `update-ref HEAD new old` (ship.py:184). E2E Szenario 1 (Worktree, echter State): Log `chore: Spec-Gate-Vermerk Direkt-Weg (#42) | Spec-Gate: skip Direkt-Weg #42`; `ci_spec_gate.py --base origin/main` → rc 0 „Spec-Gate: skip per Commit-Trailer — Grund: Direkt-Weg #42“. Test `tests/test_ship_direct_trailer_789.py:60` prüft zusätzlich `gate.TRAILER_RE`.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/ship.py:171
  Evidence: Regex `^\s*Spec-Gate:\s*skip\b` mit IGNORECASE|MULTILINE ist das Präfix von `TRAILER_RE` (scripts/ci_spec_gate.py:54) → beide erkennen dieselben Zeilen. Szenario 6: `  spec-gate:   SKIP  grund` mitten im Body → kein Zusatz-Commit (count bleibt 2); `Spec-Gate: skipped` → Commit wird gesetzt, wie TRAILER_RE es auch nicht als Trailer wertet. Test `tests/test_ship_direct_trailer_789.py:71`.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/ship.py:161
  Evidence: früher Ausstieg bei `workflow_type != "direct"`; Test `tests/test_ship_direct_trailer_789.py:80` (parametrisiert feature/feature-fast, count 1, kein „Spec-Gate“ im Log). Einschränkung siehe F002 (falscher Workflow aufgelöst).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/ship.py:122
  Evidence: Wurzel = Elternordner von `git rev-parse --git-common-dir`; im Worktree ist das das Haupt-Repo, wie `find_project_root` (core/hooks/hook_utils.py:1652) für `workflow._archive_dir`. Filter `open/running/failed` = `SHIP_PENDING_VALUES` (core/hooks/workflow.py:406), jüngstes mtime wie `_ship_fallback_target`. E2E Szenario 2 (Archiv im Haupt-Repo, cwd im Worktree, kein CLAUDE_PROJECT_DIR) → Vermerk #43, ci_spec_gate rc 0. Mit `CLAUDE_PROJECT_DIR=<wt>` gleiches Ergebnis. Test `tests/test_ship_direct_trailer_789.py:95`.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/ship.py:164
  Evidence: fehlende/leere Base → Hinweis „origin/ fehlt …“, kein Commit (Szenario 4); kaputtes JSON im aktiven State → `_shipping_workflow` None (Exception-Fang ship.py:150), kein Commit; `_workflow_py` None → None. `main(["--dry-run","--base","main"])` → rc 0, count unverändert, nur dry-run-Hinweis (ship.py:177). Tests `tests/test_ship_direct_trailer_789.py:110` und `:116`.
  Status: CONFIRMED

Confirmation:
  AC: Gestagte Dateien
  Code reference: tests/test_ship_direct_trailer_789.py:123
  Evidence: commit-tree nutzt `HEAD^{tree}`, nicht den Index; Test zeigt leeren Vermerk-Commit und `lose.py` weiter gestagt. Bei kaputtem gpg/ohne Identität lief commit-tree durch (count 2) — commit-tree signiert nicht per Config, kein Abbruch.
  Status: CONFIRMED

Confirmation:
  AC: Version/CHANGELOG
  Code reference: .claude-plugin/plugin.json:3
  Evidence: `"version": "4.46.2"`; CLAUDE.md:5 und README.md:5 4.46.2.
  Status: CONFIRMED

Confirmation:
  AC: CHANGELOG
  Code reference: CHANGELOG.md:10
  Evidence: `## [4.46.2] - 2026-12-08`, Abschnitt „Fixed — Direkt-PR besteht das CI-Spec-Gate ohne Handgriff (#789)“.
  Status: CONFIRMED

**Implementierer:**

Beweise aus Code und Tests: 9/9 Tests in `tests/test_ship_direct_trailer_789.py` grün (LC_ALL=C, venv). Reihenfolge in `main()` (scripts/ship.py:430): nach `stage_dialog()` (Dialog ist dann schon committet und liegt unter dem Vermerk), vor `ship_status("running")` und `push` — der Vermerk ist damit Teil des gepushten Branches. Die Fehlerpfade sind fail-open (Hinweis auf stderr, keine Exception nach oben). F001 und F002 sind durch den Code nicht widerlegt.

### Runde 2
**Adversary:**

Nachprüfung nach dem Fix (letzte erlaubte Runde). Eigene Szenarien `e2e.py`/`edge.py` gegen den neuen Stand, dazu Angriffe auf `_branch_match`.

E2E (echter Worktree, State im Haupt-Repo, kein Monkeypatch, danach `ci_spec_gate.py --base origin/main`):

| Szenario | Branch | Ergebnis |
|---|---|---|
| aktiver Direkt-Workflow `d` #42 | `worktree-d` | Vermerk #42, ci_spec_gate rc 0 |
| archiviert `d` #43 open | `worktree-d` | Vermerk #43, rc 0 |
| archiviert `d` #43 open | `feat` (passt nicht) | kein Vermerk |
| eigener `f` feature-fast + jüngerer fremder `other` direct #99 failed | `worktree-f` | `f` gewählt, kein Vermerk (F002-Szenario) |
| zwei Direkt-Archive, gleiche Issue 42 | `fix-42-x` | Gleichstand → Hinweis, kein Vermerk |
| kaputtes JSON / kein State | `worktree-d` | kein Vermerk, kein Abbruch |
| archiviert `d` #43 | `fix-43-kurz` | schwacher Treffer, Vermerk #43 |
| archiviert `d` #43 | `fix-430` | kein Treffer |

`edge.py`: HEAD == origin/main → Hinweis „keine eigenen Commits“, count 0 (F001 behoben). Klein geschriebener Trailer → kein Zusatz; `Spec-Gate: skipped` → Vermerk; `--dry-run` über `main()` → kein Commit; leere Base → Hinweis; keine Hooks → None. Unverändert wie Runde 1.

`_branch_match`-Angriffe: Issue 7 / `fix-78` → 0; Issue 78 / `fix-7` → 0; Name `fix-78` / `worktree-fix-789` → 0; Name `fix-789` / `worktree-fix-78` → 0; Name `d` / `worktree-dd` → 0; `x/worktree-d` → 0; `feature/d` → 2; Issue als String `"#7"` → 0 (kein Treffer, fail-safe). Detached HEAD → `_shipping_workflow()` None (`current_branch()` = `HEAD`).

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ship.py:122
  Description: Der schwache Treffer (Issue-Nummer als freistehende Zahl im Branch) greift auch bei Zahlen, die nichts mit dem Issue zu tun haben: Issue 7 passt auf `v2.7`, Issue 12 auf `bump-python-3-12`. Gewinnt nur, wenn kein starker Treffer existiert, d. h. der eigene Branch keinen passenden Workflow hat und zugleich ein fremdes offenes Direkt-Archiv mit genau dieser Nummer liegt.
  Spec requirement: Implementation Details — „Issue-Nummer als eigene Zahl im Branchnamen (schwach)“.
  Conflict: Keiner; spec-konform. Restrisiko eines falschen Skips ist sehr klein (niedrige Issue-Nummern sind längst ausgeliefert; Issue-Claim verhindert Doppelarbeit an derselben Nummer).
  Remediation: optional — Issue-Treffer nur mit Trennzeichen davor (`-`/`/`/`_`) oder Präfix `fix-`/`feat-`; kein Blocker.

Confirmation:
  AC: F001 / AC-7
  Code reference: scripts/ship.py:194
  Evidence: `rev-list --count origin/<base>..HEAD` in ("", "0") → Hinweis und Rückkehr vor jedem Commit. edge.py count 0; Test `tests/test_ship_direct_trailer_789.py:148`.
  Status: CONFIRMED

Confirmation:
  AC: F002 / AC-6
  Code reference: scripts/ship.py:173
  Evidence: Kandidaten = aktiver + archivierte mit offener Auslieferung, nur mit `_branch_match` > 0; bester Score muss eindeutig einen Namen haben, sonst None. Detached HEAD wird bei ship.py:146 abgefangen. E2E-Tabelle oben; Tests `tests/test_ship_direct_trailer_789.py:117`, `:129`, `:138`.
  Status: CONFIRMED

Confirmation:
  AC: Spec ergänzt
  Code reference: docs/specs/fast/fix-789-direkt-spec-gate.md:51
  Evidence: Abschnitt „Implementation Details“ beschreibt Branch-Bindung (stark/schwach, Gleichstand → kein Vermerk), „keine eigenen Commits“ und Index; deckt sich mit dem Code.
  Status: CONFIRMED

Confirmation:
  AC: AC-1 bis AC-5 (Regression)
  Code reference: scripts/ship.py:212
  Evidence: Vermerk-Pfad unverändert (`commit-tree` + `update-ref`); Aufruf in main() weiter nach `stage_dialog`, vor Push (scripts/ship.py:460). E2E AC-1/AC-4 rc 0 mit passendem Branch; AC-3 kein Vermerk; AC-5 kein Abbruch. Test-Fixture nutzt Branch `feat` (`tests/test_ship_direct_trailer_789.py:45`), AC-1/2/3/5 ersetzen `_shipping_workflow` und sind damit von der Branch-Bindung unabhängig.
  Status: CONFIRMED

**Implementierer:**

Belege: 35/35 grün in `tests/test_ship_direct_trailer_789.py` + übrige `tests/test_ship*.py`. Volle Suite (eigener Lauf, LC_ALL=C, venv): 4756 passed, 0 failed, 7 übersprungen (716 s). F001 und F002 behoben, beide durch eigene Szenarien gegen den neuen Stand bestätigt. F003 (LOW) ist spec-konform und kein Blocker.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`), keine Tabelle angehängt. Testvorbedingungen: AC-1/2/3/5/7 ersetzen `_shipping_workflow` per Monkeypatch; AC-4 und AC-6 schreiben echte State-Dateien (`_archive`, mit Branch `worktree-<name>` bzw. fremdem Archiv). Produktions-Schreibstelle von `ship_status: open` ist `_mark_ship_open` (core/hooks/workflow.py:5460; Bedingung davor: Phase 8 erreicht, kein `no_build_reason`, nicht abgebrochen). Test für den Weg „State im Haupt-Repo, cwd im Worktree, Branch `worktree-<name>`“: keiner im Testmodul (Fixture ohne `git worktree add`) — durch das eigene E2E-Szenario mit echtem Worktree abgedeckt; kein Befund, weil die Wurzel über `--git-common-dir` aufgelöst wird und das E2E grün ist.

## Verdict

VERDICT: VERIFIED

F001 und F002 behoben und nachgeprüft; F003 (LOW) offen als Hinweis, kein Blocker.

## Geprüfte Dateien

- sha256:034802a0e900fc50cb3f33e757f4b9c8306f1255aaab38ce0d3b851eb7d9bc61  .claude-plugin/plugin.json
- sha256:e9613ce7ba3915762711f8dc628eaa164f24277f4cd1dd7a5639aa5af5d2758e  CHANGELOG.md
- sha256:9b74f75898c9b35110b1813c0388a9a2f2169b8135ca05c567ea7e33aa5ef43c  docs/specs/fast/fix-789-direkt-spec-gate.md
- sha256:1530bdea7af7411cb3bd07f8a8556342a217008c5be4c4b81bb59ac53e89b6cf  scripts/ship.py
- sha256:b9dbf4c7796a887dcda8d262aef7db07edbd773656daf16740e168cdaede2903  tests/test_ship_direct_trailer_789.py

## Prüfbasis

- base: b3b363878684751ae3bd18426ddaa00a213e82de
- blob:c5f0122e486c41cf7df0aaa5223a24fe054d2b03  .claude-plugin/plugin.json
- blob:ea7574d5b12b0aac5eb8882a36e696956aed853a  CHANGELOG.md
- blob:88098edfc114317775c703d9a6dc14c355a70759  docs/specs/fast/fix-789-direkt-spec-gate.md
- blob:46d5d7a3616e5ad82a0c0df10f632b81993c662e  scripts/ship.py
- blob:ba76dcf63be7db075926b2460c642601e7c47f23  tests/test_ship_direct_trailer_789.py
- fp:b3fc24ac590dd4ebd34651977b9cfafbc0c16400660ad6c0d70cb3a4c40efc65  .claude-plugin/plugin.json
- fp:c713e6c039c18f8248bbe06cfed6d00a83852d0b9d6ef9dd47923a95236ba95c  CHANGELOG.md
- fp:39900c683cf3f0734f5339429347658bf6acb28f09821fcc9dbff6c206a8ed9f  docs/specs/fast/fix-789-direkt-spec-gate.md
- fp:cbd4281daf3da815c356191f2f6fd9dd8715dc10b23d09e7972014ef3b7b0a28  scripts/ship.py
- fp:c1cf99d740644103c3ea1e1c31a996f05bed77cc985d8647ad857156bf520573  tests/test_ship_direct_trailer_789.py
