# Adversary Dialog — feat-1048-worktree-pflicht-abschaltbar
Spec: docs/specs/feat-1048-worktree-pflicht-abschaltbar.md
Datum: 2026-12-16 22:25

## Checkliste
- [x] **Input:** Hook-Aufruf mit `cwd` und Werkzeugname; Projekt-Konfigurationsdatei im Hauptordner.
- [x] **Output:** Guard erlaubt (Exit 0) oder sperrt (Exit 2); Banner mit oder ohne Hinweis.
- [x] **Side effects:** keine neuen Dateien, keine Zustandsänderung.
- [x] **AC-1:** Given ein Git-Projekt, dessen Konfiguration keinen Eintrag, `required: true`, `"false"`, `0`, einen leeren Block oder kaputtes YAML enthält / When im Hauptordner ein Edit versucht wird / Then sperrt der Guard wie bisher (Exit 2)
- [x] **AC-2:** Given `worktree: required: false` in der `openspec.yaml` des Hauptordners / When im Hauptordner oder einem Unterordner Edit, Write oder Bash ausgeführt wird / Then erlaubt der Guard den Aufruf (Exit 0), ohne den Override-Token zu prüfen oder ein Sperr-Ereignis zu protokollieren
- [x] **AC-3:** Given `required: false` steht nur in `.claude/settings.local.json` oder nur in der Konfiguration einer Worktree-Kopie / When im Hauptordner ein Edit versucht wird / Then bleibt er gesperrt
- [x] **AC-4:** Given das Projekt hat `required: false` und `cwd` liegt in einem anderen Git-Repository / When dort ein Edit versucht wird / Then bleibt er gesperrt
- [x] **AC-5:** Given die einzige Konfiguration ist eine Root-`config.yaml`, die nur den Block `worktree` mit `required: false` enthält / When im Hauptordner ein Edit versucht wird / Then wirkt die Einstellung (Exit 0)
- [x] **AC-6:** Given die Konfiguration lässt sich nicht lesen oder die Auswertung wirft einen Fehler / When der Guard im Hauptordner läuft / Then bleibt die Sperre bestehen
- [x] **AC-7:** Given die Pflicht ist an / When der Guard sperrt / Then nennt die Meldung die Einstellung `worktree: required: false`, sagt, dass nur der Projektinhaber sie setzt, und fordert weiterhin EnterWorktree
- [x] **AC-8:** Given ein Projekt ohne wirksame Konfiguration / When eine Sitzung ohne Override-Token per Write eine `openspec.yaml` oder eine `config.yaml` mit dem Block `worktree` im Hauptordner anlegt / Then sperrt `edit_gate.py` den Schreibzugriff
- [x] **AC-9:** Given eine wirksame Konfiguration im Hauptordner / When ein Bash-Befehl ohne Override-Token per Umlenkung `required: false` hineinschreibt / Then sperrt `bash_gate.py` den Befehl
- [x] **AC-10:** Given `required: false` und eine Sitzung im Hauptordner / When die Sitzung startet, auch nach `clear` oder `compact` / Then enthält die sichtbare Meldung den Hinweis zur abgeschalteten Pflicht und der Kontext für Claude die Folgen
- [x] **AC-11:** Given `required: false` und zugleich ein abgeschaltetes Framework (Konfiguration oder `OPENSPEC_FRAMEWORK=off`) / When die Sitzung startet / Then erscheint ausschließlich der Worktree-Hinweis
- [x] **AC-12:** Given ein Projekt ohne die Einstellung / When die Sitzung startet / Then enthält die Ausgabe keinen Worktree-Hinweis, und bei abgeschaltetem Framework bleibt sie leer

## Dialog

### Runde 1
**Adversary:** Behauptung: nur ein ausdrückliches `false` in der wirksamen Projekt-Datei hebt die Sperre auf. Beweis je Punkt durch Code, gezielte Tests (195 passed, 0 failed, 0 übersprungen; Versionstests 89 passed) und eigenen Angriff mit echten Hook-Subprozessen in temporären Ordnern.
**Implementierer:** `worktree_required` in hook_utils, Ausstieg im Guard vor der Override-Prüfung, Schlüssel in PLUGIN_CONFIG_KEYS, Banner-Hinweis.

Confirmation:
  AC: Input
  Code reference: core/hooks/session_singleton_guard.py:738
  Evidence: cwd und tool_name aus dem Payload, Datei über Projekt-Wurzel und find_config_file (core/hooks/hook_utils.py:2531).
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/session_singleton_guard.py:791
  Evidence: Exit 0 bei abgeschalteter Pflicht, sonst Exit 2; Banner mit oder ohne Hinweis.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/hook_utils.py:2509
  Evidence: Nur lesend. Dateivergleich vor/nach: bei false nur das schon vorher vorhandene Sitzungsregister, bei Sperre zusätzlich gate-events wie bisher.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:2539
  Evidence: Angriff: n, 'false', 'no', null, [], 0.0, Python-Tag, Alias-Liste, Liste statt Mapping, Mehrdokument, doppelter Schlüssel, tiefe Verschachtelung ergeben Exit 2. false/False/FALSE/no/off und Flow-Stil ergeben Exit 0 (wie dokumentiert).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/session_singleton_guard.py:795
  Evidence: Override-Prüfung liegt hinter dem Ausstieg; Test mit Spion und ohne gate-events. Alle PreToolUse-Hooks aus hooks.json im Hauptordner mit false ließen Edit/Write/Bash (touch, git commit) durch.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:2535
  Evidence: Direktes yaml.safe_load statt load_config; Mutation auf load_config wird vom Test erkannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:2543
  Evidence: Fremdes Repo, eingebettetes Repo, Untermodul, CLAUDE_PROJECT_DIR auf Unterordner oder anderes Projekt: Exit 2. Symlink auf das Projekt: Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/config_loader.py:51
  Evidence: Root-config.yaml nur mit worktree wirkt; ohne den Schlüssel schlagen 4 Tests fehl.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/hook_utils.py:2531
  Evidence: Fehler in Suche, YAML, Import, fehlendes PyYAML (auch real mit System-Python ohne yaml), Datei unlesbar oder Ordner: Exit 2.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/session_singleton_guard.py:821
  Evidence: Meldung nennt Einstellung, Projektinhaber und EnterWorktree.
  Status: CONFIRMED

### Runde 2
**Adversary:** Nachhaken bei Konfig-Schutz, Banner-Randfällen, der Zeile im CI-Skript und der Trennschärfe der Tests.
**Implementierer:** Konfig-Schutz nutzt die vorhandenen Gates; CI-Fallbackliste ist eine Kopie mit Drift-Test.

Confirmation:
  AC: AC-8
  Code reference: core/hooks/config_loader.py:51
  Evidence: Write auf .openspec.yaml, .claude/openspec.yaml, .claude/config.yaml, config.yaml (Block-, Flow-, Quoted-Stil) sowie Edit/MultiEdit, die eine App-config.yaml um den Block erweitern: Exit 2. Unbeteiligte App-Änderung: Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/config_loader.py:51
  Evidence: Umlenkung, tee, sed -i, cp, mv, rm, git checkout auf die wirksame Datei: Exit 2.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/session_banner.py:593
  Evidence: startup, resume, clear, compact, leere und fehlende Quelle, Unterordner: Hinweis da. Worktree-Sitzung: kein Hinweis.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/session_banner.py:644
  Evidence: Framework off per Variable und Konfiguration: genau eine Zeile, keine Wartung.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/session_banner.py:565
  Evidence: Ohne Einstellung None; Test für leere Ausgabe bei Framework off grün.
  Status: CONFIRMED

Confirmation:
  AC: CI-Zeile (außerhalb der Spec)
  Code reference: scripts/ci_spec_gate.py:98
  Evidence: Nötig: ohne sie schlägt test_ac7_ci_gate_fallback_keys_match_config_loader fehl. Fehlt nur in der Tabelle Affected Files.
  Status: CONFIRMED

Mutationsprobe auf temporärer Kopie: 9 gezielte Verfälschungen (Git-Wurzel, load_config, lockerer Wertvergleich, Reihenfolge Override, Schlüssel, CI-Schlüssel, Banner zweimal, Meldungstext) wurden alle von Tests erkannt.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/session_singleton_guard.py:821
  Description: Die Sperrmeldung nennt fest `openspec.yaml`. Nutzt ein Projekt eine nachrangige wirksame Datei (config.yaml, .openspec.yaml) und legt der Inhaber eine neue openspec.yaml nur mit dem worktree-Block an, verdeckt sie alle übrigen Einstellungen.
  Spec requirement: AC-7 (erfüllt; die Spec schreibt openspec.yaml vor)
  Conflict: Kein Spec-Verstoß, nur Stolperfalle. setup.py legt standardmäßig openspec.yaml an.
  Remediation: Optional in der Meldung "in der Projekt-Konfiguration (meist openspec.yaml)". Nicht blockierend.

Hinweis ohne Befundstatus: Der Guard prüft nur cwd; aus dem freigestellten Hauptordner sind Edits per absolutem Pfad in fremde Repositories möglich. Das gilt heute schon für jede Worktree-Sitzung.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 195 passed, 0 failed, 0 übersprungen (gezielt; keine ganze Suite laut Auftrag)
Checkliste: 15/15 bewiesen. Ein nicht blockierender Befund (F001, LOW).

## Geprüfte Dateien

- sha256:077d10f2eef54d4d07e7a317775a694bea45893053e83de31e6a965e359b4e4a  core/hooks/config_loader.py
- sha256:683e1be7081c7dfe1836dc2ed612d86f125a4a75274dcd38cb179685bfb6ed7e  core/hooks/hook_utils.py
- sha256:94fce286d99adea050510153fd33ddb366572f88dcf63afd54558c977a9b635a  core/hooks/session_banner.py
- sha256:2fec4997b4dd1aa7da61008ae97797b46cd98cf5c45925ce216260274be9fd9e  core/hooks/session_singleton_guard.py
- sha256:0809a1feb11c8c6e05382ba3fb5cbf8bb4fcb1c66bc824dfdb205cc0ee3f856e  scripts/ci_spec_gate.py

## Prüfbasis

- base: 8475814617907901b37b1e5194e7822d1eb14774
- blob:17acab0a8fcaeb259bec04cd7358a2544d9ea04e  core/hooks/config_loader.py
- blob:959d7dc4eb1e5aa9e4c70a139e0dbcf5f1ad40aa  core/hooks/hook_utils.py
- blob:eff672cca17aa11a03015add089cb14d3d35b653  core/hooks/session_banner.py
- blob:5791797610b2a497f921299cd00be4359fb78565  core/hooks/session_singleton_guard.py
- blob:e452a31f130b5abfd2415e4ea1788dd4d1b34b0a  scripts/ci_spec_gate.py
- fp:a4c8c5cb6107cd51f98b776089ff612696d83a9217c48d0756a917a56ac02f8a  core/hooks/config_loader.py
- fp:e834862224b5a4c8afe8e0a928d529f11acd0910db01b5b1dd3ec090d9d66448  core/hooks/hook_utils.py
- fp:7c83969393753a9fdb508342927316bd0bce94419b83c383d1a29c1e2d6c5d9b  core/hooks/session_banner.py
- fp:14b89c436119c7df312b6cc5804c0fa09d203dba16066fd9cb043e815d080fa3  core/hooks/session_singleton_guard.py
- fp:a4c8c5cb6107cd51f98b776089ff612696d83a9217c48d0756a917a56ac02f8a  scripts/ci_spec_gate.py
