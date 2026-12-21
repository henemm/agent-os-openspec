# Adversary Dialog — fix-752-abandon-uebergabe-datei
Spec: docs/specs/fast/fix-752-abandon-uebergabe-datei.md
Datum: 2026-12-21 19:46

## Checkliste
- [x] **AC-1:** Given ein laufender Workflow mit Übergabe-Datei / When `workflow.py abandon --reason "…"` läuft / Then ist die Übergabe-Datei entfernt und der Workflow archiviert
- [x] **AC-2:** Given ein Workflow mit Übergabe-Datei, dessen Issue geschlossen und PR gemergt ist / When `workflow.py closed-elsewhere` läuft / Then ist die Übergabe-Datei ebenfalls entfernt
- [x] **AC-3:** Given die Anleitung zu `autonomy.handoff_each_phase` / When man sie liest / Then nennt sie jeden YAML-Wahrheitswert „falsch“ (`false`, `no`, `off`) als abschaltend, nicht nur das Literal `false`

## Dialog

### Runde 1
**Adversary:** Ist die Datei wirklich weg (echte CLI, auch aus dem Worktree)? Bleiben fremde liegen, stoppt ein Fehler den Abbruch?
**Implementierer:** CLI-Proben in Wegwerf-Repos: normal, Worktree, Symlink, schreibgeschützter Ordner, fehlende Datei: Abbruch läuft durch, eigene Datei weg, fremde bleibt. Ohne Grund bzw. bei blockiertem closed-elsewhere bleibt alles. Gezielte Tests 37 und 275 bestanden, 1 übersprungen; red.txt zeigt AC-1/AC-2 ohne Fix rot.
AC-1 CONFIRMED.
Code reference: core/hooks/workflow.py:6153
Code reference: core/hooks/workflow.py:6072
Code reference: tests/test_fix_752_abandon_handoff.py:96
AC-2 CONFIRMED (gemeinsamer Weg, gh gemockt).
Code reference: core/hooks/workflow.py:6153

### Runde 2
**Adversary:** Gibt es einen weiteren Archivweg, der die Datei liegen lässt? Stimmt die Doku mit dem Parser, ist das Verhalten unverändert?
**Implementierer:** Zwei Archivwege, beide rufen den Helfer auf. false/no/off schalten ab; n, "false", 0, leer, true nicht. Bedingung unverändert, nur Docstring.
AC-3 CONFIRMED.
Code reference: core/hooks/workflow.py:7945
Code reference: docs/befehle/80-workflow.md:23
Code reference: docs/befehle/10-context.md:91
Code reference: docs/architektur.md:363
Code reference: config.yaml:468
complete unverändert.
Code reference: core/hooks/workflow.py:6091 Fremde Dateien bleiben.
Code reference: core/hooks/handoff_file.py:236
F001 LOW (edge_case, nicht blockierend): Verzeichnis statt Datei bleibt ohne Warnung liegen; Verhalten älter als der Fix.
Code reference: core/hooks/handoff_file.py:240

## Herkunft der Vorbedingungen

Keine Tabelle (kein default_lang); der Fix schreibt kein neues State-Feld.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:c8b4b317dfcc6176e9554871e5dfdbc95097089d57420d16bd67697ab5b338d4  config.yaml
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:1e8d4c05b034dd916c4dce3796ada97b2822ae72080145be48930c359989b605  core/hooks/workflow.py
- sha256:a86978c6752a99ddbe4b552d98d87529b92681ca785d35257f26810fbd95602e  docs/architektur.md
- sha256:e8407ade2b7e7181630176f969d543f86d56789bd6b5f573f72e94562f1b0c8b  docs/befehle/10-context.md
- sha256:deeb09dce9292f356a92ee9e92ab6de87c2f3c4d9fe99f2ee8e273ecc67820bd  docs/befehle/80-workflow.md
- sha256:0fc42603b08838f17bab5093127e880aaca7fcf4bc71f6c6d89dc40b91e6662f  tests/test_fix_752_abandon_handoff.py

## Prüfbasis

- base: 04e3322fb2ee8a67d012d24bb52cbfd0f2c75fcd
- blob:23fa35373b837445fcdd969c722edca8162c689d  config.yaml
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:15a0f3ba728d545a46354c628d7c54feb5930ca9  core/hooks/workflow.py
- blob:ce759572175bfdf5c60e7b0e8f533bf5bd14273d  docs/architektur.md
- blob:3d0af6789f534c27d4ae42b747e10ff2180c1d04  docs/befehle/10-context.md
- blob:9c7e763eb76895b1fc742d6e8d3663dfa076bb81  docs/befehle/80-workflow.md
- blob:f70f77ad1d337a2abc01081791eb4fbcd88c72de  tests/test_fix_752_abandon_handoff.py
- fp:06fd5dea23215fea4fdabeb1a59f9e74621d4bd4c85bbabdfdcaf62e6df1d31c  config.yaml
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/handoff_file.py
- fp:3c5be2d2a766d1d00d784b6dd730f37a12c2b5c81d8a0ba8acc09910c7a8f8aa  core/hooks/workflow.py
- fp:bff21917fc35b7cf62c688b63d9bbba70391f8c53b83ea626628e530d1ae7311  docs/architektur.md
- fp:81b2589e75605a201d6520fcd83d30ae5da8ee0f8813eaffe2b0deaa4f4f733a  docs/befehle/10-context.md
- fp:7f00e9a9785cd78829214217f3cfdf55a48f6016285bd712b4e8df257d283abc  docs/befehle/80-workflow.md
- fp:8631e5c0a7bde4fc4c1539cf85ba07213ba03fa96e74174a237b3220458d759a  tests/test_fix_752_abandon_handoff.py

## Geprüfte Dateien

- sha256:c8b4b317dfcc6176e9554871e5dfdbc95097089d57420d16bd67697ab5b338d4  config.yaml
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:1e8d4c05b034dd916c4dce3796ada97b2822ae72080145be48930c359989b605  core/hooks/workflow.py
- sha256:a86978c6752a99ddbe4b552d98d87529b92681ca785d35257f26810fbd95602e  docs/architektur.md
- sha256:e8407ade2b7e7181630176f969d543f86d56789bd6b5f573f72e94562f1b0c8b  docs/befehle/10-context.md
- sha256:deeb09dce9292f356a92ee9e92ab6de87c2f3c4d9fe99f2ee8e273ecc67820bd  docs/befehle/80-workflow.md
- sha256:0fc42603b08838f17bab5093127e880aaca7fcf4bc71f6c6d89dc40b91e6662f  tests/test_fix_752_abandon_handoff.py

## Prüfbasis

- base: 04e3322fb2ee8a67d012d24bb52cbfd0f2c75fcd
- blob:23fa35373b837445fcdd969c722edca8162c689d  config.yaml
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:15a0f3ba728d545a46354c628d7c54feb5930ca9  core/hooks/workflow.py
- blob:ce759572175bfdf5c60e7b0e8f533bf5bd14273d  docs/architektur.md
- blob:3d0af6789f534c27d4ae42b747e10ff2180c1d04  docs/befehle/10-context.md
- blob:9c7e763eb76895b1fc742d6e8d3663dfa076bb81  docs/befehle/80-workflow.md
- blob:f70f77ad1d337a2abc01081791eb4fbcd88c72de  tests/test_fix_752_abandon_handoff.py
- fp:06fd5dea23215fea4fdabeb1a59f9e74621d4bd4c85bbabdfdcaf62e6df1d31c  config.yaml
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/handoff_file.py
- fp:3c5be2d2a766d1d00d784b6dd730f37a12c2b5c81d8a0ba8acc09910c7a8f8aa  core/hooks/workflow.py
- fp:bff21917fc35b7cf62c688b63d9bbba70391f8c53b83ea626628e530d1ae7311  docs/architektur.md
- fp:81b2589e75605a201d6520fcd83d30ae5da8ee0f8813eaffe2b0deaa4f4f733a  docs/befehle/10-context.md
- fp:7f00e9a9785cd78829214217f3cfdf55a48f6016285bd712b4e8df257d283abc  docs/befehle/80-workflow.md
- fp:8631e5c0a7bde4fc4c1539cf85ba07213ba03fa96e74174a237b3220458d759a  tests/test_fix_752_abandon_handoff.py

## Geprüfte Dateien

- sha256:c8b4b317dfcc6176e9554871e5dfdbc95097089d57420d16bd67697ab5b338d4  config.yaml
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:1e8d4c05b034dd916c4dce3796ada97b2822ae72080145be48930c359989b605  core/hooks/workflow.py
- sha256:a86978c6752a99ddbe4b552d98d87529b92681ca785d35257f26810fbd95602e  docs/architektur.md
- sha256:e8407ade2b7e7181630176f969d543f86d56789bd6b5f573f72e94562f1b0c8b  docs/befehle/10-context.md
- sha256:deeb09dce9292f356a92ee9e92ab6de87c2f3c4d9fe99f2ee8e273ecc67820bd  docs/befehle/80-workflow.md
- sha256:0fc42603b08838f17bab5093127e880aaca7fcf4bc71f6c6d89dc40b91e6662f  tests/test_fix_752_abandon_handoff.py

## Prüfbasis

- base: 04e3322fb2ee8a67d012d24bb52cbfd0f2c75fcd
- blob:23fa35373b837445fcdd969c722edca8162c689d  config.yaml
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:15a0f3ba728d545a46354c628d7c54feb5930ca9  core/hooks/workflow.py
- blob:ce759572175bfdf5c60e7b0e8f533bf5bd14273d  docs/architektur.md
- blob:3d0af6789f534c27d4ae42b747e10ff2180c1d04  docs/befehle/10-context.md
- blob:9c7e763eb76895b1fc742d6e8d3663dfa076bb81  docs/befehle/80-workflow.md
- blob:f70f77ad1d337a2abc01081791eb4fbcd88c72de  tests/test_fix_752_abandon_handoff.py
- fp:06fd5dea23215fea4fdabeb1a59f9e74621d4bd4c85bbabdfdcaf62e6df1d31c  config.yaml
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/handoff_file.py
- fp:3c5be2d2a766d1d00d784b6dd730f37a12c2b5c81d8a0ba8acc09910c7a8f8aa  core/hooks/workflow.py
- fp:bff21917fc35b7cf62c688b63d9bbba70391f8c53b83ea626628e530d1ae7311  docs/architektur.md
- fp:81b2589e75605a201d6520fcd83d30ae5da8ee0f8813eaffe2b0deaa4f4f733a  docs/befehle/10-context.md
- fp:7f00e9a9785cd78829214217f3cfdf55a48f6016285bd712b4e8df257d283abc  docs/befehle/80-workflow.md
- fp:8631e5c0a7bde4fc4c1539cf85ba07213ba03fa96e74174a237b3220458d759a  tests/test_fix_752_abandon_handoff.py

## Geprüfte Dateien

- sha256:c8b4b317dfcc6176e9554871e5dfdbc95097089d57420d16bd67697ab5b338d4  config.yaml
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:1e8d4c05b034dd916c4dce3796ada97b2822ae72080145be48930c359989b605  core/hooks/workflow.py
- sha256:a86978c6752a99ddbe4b552d98d87529b92681ca785d35257f26810fbd95602e  docs/architektur.md
- sha256:e8407ade2b7e7181630176f969d543f86d56789bd6b5f573f72e94562f1b0c8b  docs/befehle/10-context.md
- sha256:deeb09dce9292f356a92ee9e92ab6de87c2f3c4d9fe99f2ee8e273ecc67820bd  docs/befehle/80-workflow.md
- sha256:0fc42603b08838f17bab5093127e880aaca7fcf4bc71f6c6d89dc40b91e6662f  tests/test_fix_752_abandon_handoff.py

## Prüfbasis

- base: 04e3322fb2ee8a67d012d24bb52cbfd0f2c75fcd
- blob:23fa35373b837445fcdd969c722edca8162c689d  config.yaml
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:15a0f3ba728d545a46354c628d7c54feb5930ca9  core/hooks/workflow.py
- blob:ce759572175bfdf5c60e7b0e8f533bf5bd14273d  docs/architektur.md
- blob:3d0af6789f534c27d4ae42b747e10ff2180c1d04  docs/befehle/10-context.md
- blob:9c7e763eb76895b1fc742d6e8d3663dfa076bb81  docs/befehle/80-workflow.md
- blob:f70f77ad1d337a2abc01081791eb4fbcd88c72de  tests/test_fix_752_abandon_handoff.py
- fp:06fd5dea23215fea4fdabeb1a59f9e74621d4bd4c85bbabdfdcaf62e6df1d31c  config.yaml
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/handoff_file.py
- fp:3c5be2d2a766d1d00d784b6dd730f37a12c2b5c81d8a0ba8acc09910c7a8f8aa  core/hooks/workflow.py
- fp:bff21917fc35b7cf62c688b63d9bbba70391f8c53b83ea626628e530d1ae7311  docs/architektur.md
- fp:81b2589e75605a201d6520fcd83d30ae5da8ee0f8813eaffe2b0deaa4f4f733a  docs/befehle/10-context.md
- fp:7f00e9a9785cd78829214217f3cfdf55a48f6016285bd712b4e8df257d283abc  docs/befehle/80-workflow.md
- fp:8631e5c0a7bde4fc4c1539cf85ba07213ba03fa96e74174a237b3220458d759a  tests/test_fix_752_abandon_handoff.py
