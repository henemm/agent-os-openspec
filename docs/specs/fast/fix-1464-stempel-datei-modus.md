# Mini-Spec: Datei-Stempel gilt in /60-validate, kein zweiter Gesamtlauf (#1464)

Ursache: `workflow.py _stamp_reason` weist jeden Stempel mit `source: "file"` ab ("Datei-Modus zählt nicht"),
auch wenn das Projekt den Datei-Modus erlaubt (`qa_gate.require_run` nicht `true`). `/60-validate` Step 1 liest
`QA_STAMP=stale` und startet einen vollen Gesamtlauf (~14 min), obwohl die Testausgabe zum Code-Stand passt.
Der Datei-Stempel trägt zudem kein `code_sha256`, ist also nie an den Code-Stand gebunden.

Lösung (Flow vor Abwehr, keine neue Härtung): Der Datei-Modus schreibt `code_sha256` und `valid` in den Stempel.
`_stamp_reason` akzeptiert einen Datei-Stempel, wenn `require_run` nicht `true` ist, die Ausgabe als gültig
befunden wurde, die Ausgabedatei unverändert ist und `code_sha256` zum aktuellen Stand passt. Mit `require_run: true`
bleibt alles wie bisher (Datei-Modus ist dort ohnehin abgeschaltet).

Abgrenzung #1456 (Doku-Umnummerierung macht Stempel ungültig): Ursache dort ist Projekt-Konfiguration
(`strict_code_gate.always_allowed_*` zählt `stand.md` als Prüfling), nicht Framework-Logik. Wird als Hinweis
im Issue #1456 benannt, hier nicht geändert.

## Scope
- `core/hooks/qa_gate.py` (`_file_mode`: zwei Felder im Stempel), `core/hooks/workflow.py` (`_stamp_reason`)
- neue Testdatei `tests/test_qa_stamp_file_mode_1464.py`, Notizdatei `changes/`

## Acceptance Criteria
- **AC-1:** Given ein Datei-Stempel mit gültiger Ausgabe, unverändertem Code-Stand und `require_run` nicht `true` / When `workflow.py qa-stamp` läuft / Then meldet es `QA_STAMP=ok`.
- **AC-2:** Given derselbe Datei-Stempel, aber Code seit dem Stempel geändert / When `qa-stamp` läuft / Then meldet es `QA_STAMP=stale` mit Grund Code-Stand.
- **AC-3:** Given ein Datei-Stempel ohne `valid: true` (ältere Stempel oder ungültige Ausgabe) / When `qa-stamp` läuft / Then bleibt `QA_STAMP=stale` mit dem bisherigen Grund "Datei-Modus zählt nicht".
- **AC-4:** Given `qa_gate.require_run: true` / When ein Datei-Stempel vorliegt / Then bleibt er abgewiesen (Gate unverändert).
- **AC-5:** Given der Datei-Modus von `qa_gate.py` mit gültiger Ausgabe / When er den Stempel schreibt / Then enthält der Stempel `valid: true` und `code_sha256`.

## Was darf sich nicht ändern
- `source: "run"`-Stempel und ihre Prüfung (exit_code, command_sha256, code_sha256).
- Die Abschaltung des Datei-Modus bei `require_run: true`.

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_qa_stamp_file_mode_1464.py`: AC-1 bis AC-5

## Test Plan
- Tests zuerst rot, dann grün; danach `pytest -n 4` über die betroffenen Stempel-Tests (`test_qa_stamp*`, `test_qa_gate*`).

## Definition of Done
- AC-1 bis AC-5 belegt, Version veröffentlicht, #1464 geschlossen, #1456 mit Abgrenzung kommentiert.
