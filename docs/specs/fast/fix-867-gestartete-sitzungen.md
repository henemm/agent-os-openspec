# Mini-Spec: Übersicht zeigt gestartete Sitzungen (#867)

## Problem

Eine steuernde Sitzung (z. B. „Paula plant“ in event-planer) startet andere Sitzungen
über `herdr_bridge.start_session(..., workspace=True)` bzw. `start_session_remote`.
Die Übersicht rechts (#765) öffnet sich nur bei einem Auftrag mit offenem Issue. Die
gestarteten Issues landen aber nicht im Auftrag, also bleibt das Fenster zu und die
gestarteten Sitzungen fehlen.

Eingeschränkt durch Henning (Issue-Kommentar 9.12.2026): Die Übersicht bleibt auf das
eigene Projekt beschränkt; Sitzungen in fremden Repos entfallen.

## Scope

Dateien: `core/hooks/herdr_bridge.py` (nach erfolgreichem Start Issue eintragen und
Fenster anstoßen), `core/hooks/hook_utils.py` (Issue unter Sperre in den eigenen Auftrag
aufnehmen). Dazu Tests, CHANGELOG, Version.
Nicht im Scope: fremde Repos; Starts per Hand über `herdr workspace create` +
`herdr agent start` (ohne Framework-Aufruf kein Eintrag); `handoff --same` (Übergabe
desselben Workflows); Änderungen an der Übersicht selbst.

## Lösung (Regelweg, ohne Modell)

1. Nach jedem erfolgreichen `start_session` / `start_session_remote` leitet die startende
   Sitzung das Issue ab: aus dem Label `#N …`, sonst aus `/00-intake #N` im Startauftrag.
2. Gehört der Startordner zum eigenen Projekt (Repo-Name aus dem Pfad gleich, Worktree-
   und Mac-Pfad berücksichtigt wie in `lage_uebersicht.repo_from_path`), wird das Issue
   als offenes Issue in den eigenen Auftrag aufgenommen (legt ihn bei Bedarf an; schon
   vorhanden: unverändert, auch wenn erledigt). Fremdes Projekt oder kein Issue: nichts.
3. Danach wird das Plan-Fenster angestoßen (wie bei `queue add`); der Runner öffnet die
   Übersicht, weil jetzt ein offenes Issue im Auftrag steht.
4. `handoff --same --start` trägt nichts ein (eigener Workflow, kein steuernder Start).
5. Fail-open: Kill-Switch `auftrag.enabled: false` oder Schreibfehler ändern das
   Start-Ergebnis nie.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung ohne Workflow und ohne Auftrag / When sie `start_session(..., workspace=True)` mit Label `#N …` für einen Ordner des eigenen Projekts (auch Worktree) erfolgreich aufruft / Then steht #N als offenes Issue im eigenen Auftrag und das Plan-Fenster wird angestoßen.
- **AC-2:** Given ein Start ohne `#N` im Label, aber mit `/00-intake #N` im Startauftrag / When der Start gelingt / Then wird #N genauso in den Auftrag aufgenommen.
- **AC-3:** Given ein Fernstart per `start_session_remote` auf einen Mac-Pfad `/Users/<u>/Developer/<eigenes-repo>` / When er gelingt / Then steht das Issue ebenfalls im eigenen Auftrag.
- **AC-4:** Given ein Start in einen Ordner eines anderen Projekts / When der Start gelingt / Then bleibt der Auftrag unverändert (kein Eintrag, keine Datei angelegt).
- **AC-5:** Given der Auftrag enthält #N schon (offen oder erledigt) / When #N erneut gestartet wird / Then bleibt der Eintrag unverändert und es entsteht kein Duplikat.
- **AC-6:** Given `handoff --same --start` / When die Nachfolgerin startet / Then wird kein Issue in den Auftrag aufgenommen.
- **AC-7:** Given ein gescheiterter Start, Kill-Switch `auftrag.enabled: false` oder ein Schreibfehler / When `start_session` läuft / Then bleibt das Rückgabe-Ergebnis des Starts unverändert und bei Kill-Switch bzw. gescheitertem Start wird nichts geschrieben.

- **AC-8:** Given die Healthy-Habits-Sitzung auf dem iMac (Projekt `/Users/hem/Developer/Meditationstimer/Meditationstimer`, auch aus einem Worktree darunter) / When sie per `start_session` lokal eine Sitzung für `#N` in diesem Projekt startet / Then steht #N als offenes Issue in ihrem Auftrag und ihr Plan-Fenster wird angestoßen (gleiche Regel, Mac-Pfad mit verschachteltem Projektordner).

## Was darf sich nicht ändern

- Start-Ergebnis und Rückfallkette von `start_session` (Arbeitsbereich → Tab → Split).
- Bestehende Auftragsfelder (`issues`, `autark`, `note`, `spur`, `handoff`).
- Übersicht nur lesend und nur eigenes Projekt; es wird nie in eine Sitzung getippt.
- Aufräumen der Plan-Fenster (Sweep) unverändert.

## Test Plan

- Unit-Tests mit gefälschtem herdr-Binary (Muster `tests/test_handoff_workspace_743.py`,
  `tests/test_plan_uebersicht_765.py`): AC-1 bis AC-7.
- Zuerst rot (ohne Implementierung), dann grün; Gesamtlauf `pytest -n 4`.
- Nachweis am echten herdr (siehe unten), Ausgabe als Artefakt.

## Definition of Done

- Alle AC durch Tests belegt, Gesamtlauf grün, CI grün, ausgeliefert mit Versions-Bump.
- Nachweis am echten herdr auf dem Server und Prüfung Healthy Habits auf dem iMac im Issue.

## Nachweis am echten herdr

1. Aus einer Server-Sitzung ohne Workflow per `start_session(workspace=True)` eine
   Sitzung für ein Issue des eigenen Projekts starten: Issue steht im Auftrag, Übersicht
   rechts öffnet sich und zeigt die Sitzung mit Zustand.
2. iMac (Healthy Habits): Befund 9.12.: Plugin 4.48.28, die steuernde Sitzung w52 hat
   keinen offenen Auftrag, ihre gestarteten Sitzungen (#229) standen nie darin: dieselbe
   Ursache. Nach Auslieferung zieht der iMac die neue Version; Nachweis dort mit einer
   echten Start-Probe (Wegwerf-Arbeitsbereich, sofort wieder geschlossen): Issue im
   Auftrag, Plan-Fenster offen.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Issue-Ableitung aus Label und Startauftrag
- [ ] Eigenes Projekt (Haupt-Ordner, Worktree, Mac-Pfad) vs. fremdes Projekt
- [ ] Kein Duplikat, erledigt bleibt erledigt
- [ ] `--same` trägt nichts ein; Kill-Switch und gescheiterter Start schreiben nichts
