# Mini-Spec: Warten auf den PO aus dem Workflow-Zustand melden (Issue #1205)

Teil von #1112, Voraussetzung für #1190. PO-Vorgabe 2026-12-18: Die Sitzung soll unter
„Needs you“ erscheinen, wenn sie auf den PO wartet, auch dann, wenn Claudes Antwort keine
„❗ Du: …“-Zeile trägt. Bisher klemmt das etwa jedes zweite Mal, weil die Erkennung
(`core/hooks/herdr_needs_you.py`, #1176) allein am Antworttext hängt.

## Regel vor Modell

Der Workflow-Zustand kennt Phase, Autonomie und Freigabe-Stand bereits und leitet daraus
die Fußzeile ab (`workflow.end_state`, Art `you` = PO am Zug). Genau diese Ableitung
liest der Stop-Hook jetzt selbst, statt den Antworttext zu parsen. Ohne Modell geht es,
weil Phase und Marker deterministisch vorliegen.

## Scope

- In: Stop-Hook `herdr_needs_you.py` fragt zuerst den Workflow-Zustand, danach (Rückfall)
  die Fußzeile; Doku (`docs/bedienung.md`), CHANGELOG, Version, Tests, automatisierte
  Messreihe mit Attrappe-`hc`.
- Out: der Leitstand je Projekt samt `hc send` an ihn (#1190, existiert noch nicht;
  eigener Schritt, sobald #1190 steht). Änderungen an der App `braucht-dich/modell.js`.
  Der Frage-Dialog (`AskUserQuestion`) braucht keinen Hook-Code: Claude Code meldet dabei
  selbst `blocked`; das wird in der Messreihe belegt (AC-6), nicht nachgebaut.
- Alternative (verworfen als Hauptweg): ein ausdrücklicher Befehl `warte-auf-po`, den der
  Agent aufruft; er hängt wieder am Modell. Würde gelten, falls sich zeigt, dass Wartestellen
  ohne Workflow (freie Fragen) nur so zuverlässig melden.

## Was ändert sich

- `herdr_needs_you.py`: neue Funktion `workflow_wartet() -> str | None`. Sie liest den
  aktiven Workflow (`workflow.read_active_workflow_fast`), bildet den Endzustand wie
  `workflow.py endstate` (ohne Netz: `end_state` mit `end_state_kwargs` und
  `queue_end_args`) und liefert bei Art `you` den Text hinter „❗ Du: “, gleich bereinigt
  und gekürzt wie `kurztext` (höchstens 100 Zeichen). Jeder Fehler und jeder andere
  Endzustand ergibt `None` (fail-open).
- `handle` bei Stop: Meldetext = `workflow_wartet()`, sonst `kurztext(letzte Antwort)`.
  Alles Weitere (Nachsender, Marke, Sperre, Räumen bei Prompt und Sessionende) bleibt.
- `docs/bedienung.md` (Absatz „Needs you“), CHANGELOG, Version 4.73.2.
- Keine neuen Abhängigkeiten, keine neue Berechtigung, keine neuen Schlüssel.

## Acceptance Criteria

- **AC-1:** Steht der aktive Workflow auf einer Freigabe-Wartestelle (Endzustand `you`,
  z. B. phase3_spec ohne Auto-Freigabe mit Wort `approved`), meldet der Stop-Hook
  `blocked` mit dem Kurzgrund aus dem Workflow, auch wenn die letzte Antwort keine
  „❗ Du:“-Zeile enthält.
- **AC-2:** Der Meldetext aus dem Workflow-Zustand ist wie bisher auf höchstens 100
  Zeichen gekürzt, ohne Steuerzeichen und ohne Backticks oder Fettdruck.
- **AC-3:** Steht der Workflow auf `waiting` oder `done` (Claude arbeitet selbst, oder
  fertig), meldet der Hook nichts aus dem Workflow; trägt die Antwort dann eine
  „❗ Du:“-Zeile, greift der Rückfall auf den Antworttext wie bisher (#1176 unverändert).
- **AC-4:** Gibt es keinen aktiven Workflow oder wirft das Lesen des Zustands eine
  Ausnahme, bleibt der Hook still beim Rückfall und endet mit Exit 0 ohne Ausgabe.
- **AC-5:** Sobald der PO antwortet (UserPromptSubmit) oder die Sitzung endet bzw.
  `/clear` kommt (SessionEnd), räumt der Hook den Eintrag wie bisher (`state=clear`);
  das gilt auch für eine aus dem Workflow gemeldete Wartestelle.
- **AC-6:** Messreihe mit Attrappe-`hc` und mindestens 20 gemischten Wartestellen
  (Freigaben mit und ohne Fußzeile, freie Fragen mit Fußzeile): jede erscheint als
  `blocked`, jede Antwort des PO räumt sie wieder; das Protokoll liegt als Testausgabe vor.
  Der Mitschnitt aus der echten neuen Herdr-App (`hc ls`, auch für den Frage-Dialog)
  folgt nach der Veröffentlichung auf einem eigenen Rechner; #1205 bleibt bis dahin offen.

## Nebenwirkungen

Geänderte Dateien: `core/hooks/herdr_needs_you.py`, `docs/bedienung.md`, `CHANGELOG.md`,
`.claude-plugin/plugin.json` (+ Versionsstellen), `tests/test_herdr_needs_you_1205.py`.
Gleicher Abschalter wie bisher (`OPENSPEC_KLARTEXT` nicht betroffen; Framework aus = kein
Hook). App-Code geschätzt unter 60 Zeilen.

## Test Plan

- Unit-Tests `tests/test_herdr_needs_you_1205.py` (zuerst rot): `workflow_wartet` mit
  gestubbtem Workflow-Zustand (you / waiting / done / kein Workflow / Ausnahme), `handle`
  bei Stop mit und ohne Fußzeile (AC-1 bis AC-4), Räumen bei Prompt und Sessionende (AC-5).
- Messreihe: 20 gemischte Wartestellen durch `handle` mit Attrappe-`hc`, Protokoll als
  Testausgabe (AC-6). Bestehende `tests/test_herdr_needs_you_1176.py` bleibt grün.

## Definition of Done

- Alle Acceptance Criteria erfüllt, Unit-Tests und bestehende Tests grün (venv, `-n 4`).
- Messreihe-Protokoll liegt vor; echter Mitschnitt aus der Herdr-App als Rest an #1205.
- `docs/bedienung.md`, CHANGELOG und Version aktualisiert; Auslieferung per PR.
