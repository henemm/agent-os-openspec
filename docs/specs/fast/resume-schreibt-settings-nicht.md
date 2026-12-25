# Mini-Spec: resume-schreibt-settings-nicht (Issue #1576)

`workflow.py resume`/`switch` im Hauptordner schreibt über `_persist_env` den Eintrag
`env.OPENSPEC_ACTIVE_WORKFLOW` in `.claude/settings.local.json`. Ist diese Datei im Projekt
versioniert (z. B. henemm-infra), gilt der Hauptordner als verändert und die automatische
Auslieferung wartet (henemm-infra#444). Außerdem schreibt der Schreiber die Datei ohne
abschließendes Zeilenende, das Entfernen stellt den Inhalt also nicht bytegenau her.

## Scope

- In: `_persist_env` (Zweig Hauptordner) lässt eine von git verfolgte `settings.local.json`
  unberührt, sobald der Zeiger je Sitzung (#1031) geschrieben ist; `_write_own_pointer`
  meldet dazu, ob er geschrieben hat. Beim Schreiben und beim Entfernen von `env` bleibt das
  abschließende Zeilenende der bestehenden Datei erhalten (`_clear_shared_env` und `_persist_env`).
- Out: Neustart nach dem Leeren in der Arbeitskopie (eigenes Thema), unversionierte Dateien
  (Verhalten bleibt), Zustandsdateien des Plugins.

## Acceptance Criteria

- **AC-1:** Hauptordner, `settings.local.json` versioniert und sauber: `workflow.py switch <name>` (und damit `resume`) mit Sitzungskennung lässt `git status --porcelain --untracked-files=no` leer; der Zeiger je Sitzung zeigt auf den Workflow.
- **AC-2:** Hauptordner, `settings.local.json` nicht versioniert: `switch` schreibt `env.OPENSPEC_ACTIVE_WORKFLOW` wie bisher.
- **AC-3:** Ohne Sitzungskennung (kein Zeiger möglich) wird die Datei auch bei versionierter Datei wie bisher geschrieben (der Workflow bleibt auffindbar).
- **AC-4:** Eine Datei mit abschließendem Zeilenende hat dieses nach `_persist_env(name)` und nach dem Entfernen des Eintrags weiterhin; eine ohne bekommt keines hinzu.
- **AC-5 (bytegenau):** Eine Datei im Format des Schreibers (JSON, Einrückung 2, abschließendes Zeilenende), die per `_persist_env(name)` ergänzt und per `_persist_env(None)` bereinigt wird, ist danach Byte für Byte der Ausgangsinhalt (`git status --porcelain` leer).

## Klarstellungen

- Im Hauptordner mit versionierter Datei (der Fall aus dem Ticket) wird die Datei gar nicht angefasst: bytegenau trivial erfüllt.
- Bytegenau gilt für das Schreiber-Format. Eine von Hand anders eingerückte Datei wird beim Schreiben im Schreiber-Format neu ausgegeben; Zeilenende bleibt (AC-4). Entscheidung des Tech Leads, kein Produktumfang.

## Test Plan

`tests/test_fix_1576_resume_settings_sauber.py`: tmp-Git-Projekt, `workflow.py switch` als Subprozess mit gesetzter Sitzungskennung (`CLAUDE_CODE_SESSION_ID`), Prüfung per `git status --porcelain`. Zuerst rot, dann grün.

## Definition of Done

Neue Tests grün, `test_fix_1575_*`, `test_main_folder_owner_1031.py` grün, Notizdatei
`changes/1576-resume-schreibt-settings-nicht.md`, Auslieferung bis zur veröffentlichten Version.
