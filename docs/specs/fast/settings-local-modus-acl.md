# Mini-Spec: settings-local-modus-acl (Issue #1575)

`hook_utils.atomic_write_text/json` ersetzt Dateien über eine neue Temp-Datei mit Modus 0600.
`workflow.py` (`_persist_env`, `_clear_shared_env`) und `herdr_bridge.py` schreiben so auch
`.claude/settings.local.json`, eine Datei, die dem Projekt gehört, nicht dem Plugin. Modus und
POSIX-ACL der bestehenden Datei gehen verloren; ein Dienst-Benutzer mit Gruppen-/ACL-Zugriff
bekommt EACCES (henemm-infra#710).

## Scope

- In: neuer Parameter `keep_perms` in `atomic_write_text/json` (Standard `False`, 0600 bleibt für
  alle Zustandsdateien des Plugins); bei `True` und bestehender Zieldatei werden Modus und
  Linux-POSIX-ACL (`system.posix_acl_access`) auf die Ersatzdatei übertragen. Die drei Schreiber
  von `settings.local.json` setzen `keep_perms=True`. Test in `tests/`.
- Out: Zustandsdateien des Plugins, Neuanlage der Datei (bleibt 0600), Default-ACLs von Ordnern.

## Acceptance Criteria

- **AC-1:** Ersetzt `atomic_write_text(..., keep_perms=True)` eine bestehende Datei mit Modus 0660, hat die Datei danach wieder 0660.
- **AC-2:** Ohne `keep_perms` (Standard) bleibt das Ergebnis 0600, auch wenn die bestehende Datei 0660 hatte.
- **AC-3:** Existiert die Zieldatei nicht, wird sie mit `keep_perms=True` mit 0600 angelegt; kein Fehler.
- **AC-4:** Wo `setfacl` verfügbar ist, bleibt ein benannter ACL-Eintrag (`u:<id>:rw`) der bestehenden Datei nach dem Ersetzen erhalten; fehlt die Unterstützung, wird der Test übersprungen und das Schreiben scheitert nie an ACL-Fehlern.
- **AC-5:** `_persist_env`, `_clear_shared_env` (workflow.py) und der Schreiber in `herdr_bridge.py` rufen mit `keep_perms=True` auf; Inhalt der Datei bleibt unverändert korrekt (JSON, `env`-Schlüssel).

## Test Plan

`tests/test_fix_1575_settings_local_modus_acl.py`: AC-1 bis AC-3 per tmp_path und `os.stat`; AC-4
per `setfacl`/`getfacl` (übersprungen ohne Werkzeug); AC-5 per Aufruf von `_persist_env` in einem
tmp-Projekt und Prüfung des Modus nach dem Schreiben. Zuerst rot, dann grün.

## Definition of Done

Neue Tests grün, Suite der betroffenen Dateien (`test_state_files_source_422.py` u. a.) grün,
Notizdatei `changes/1575-settings-local-modus-acl.md`, Auslieferung bis zur veröffentlichten Version.
