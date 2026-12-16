# Mini-Spec: endstand-nach-auslieferung-1015 (Issue #1015)

Ist eine Änderung ausgeliefert (`ship_status: done`), der Workflow aber noch nicht in Phase 8, meldet die
Fußzeile im Auto-Modus dauerhaft „Läuft noch … ich melde mich“, auch wenn keine Sitzung mehr daran arbeitet.
`end_state()` betrachtet `ship_status` vor Phase 8 nicht. Teil von Epic #431, Folge zu #1011.

## Scope

- In: `core/hooks/workflow.py` (`_end_state_open`), Tests, CHANGELOG, Patch-Version.
- Out: automatischer Abschluss, Überspringen einer Phase, Gates, `scripts/ship.py`, `ship_status`-Ermittlung,
  Verhalten bei `open`, `running`, `failed`, `skipped`.

## Was ändert sich

Vor Phase 8 und bei `ship_status: done` wird aus jedem ⏳ „Läuft noch“ (Auto-Modus, autarker Auftrag,
Auto-Freigabe, Direkt-Weg) eine ❗-Zeile mit dem nächsten Befehl und der Begründung
„ausgeliefert, der Workflow ist aber noch nicht abgeschlossen“. Befehl ist der nächste Schritt mit
Issue-Nummer (z. B. `/60-validate #1015`); hat der Schritt keinen Befehl, `/00-intake #N`.
Plan, Seitenleiste und Fußzeilen-Prüfung nutzen dieselbe Funktion und folgen damit ohne eigene Änderung.

Verworfene Alternativen: als ✅ melden oder automatisch abschließen; beides verdeckt die offene Prüfung.

## Acceptance Criteria

- **AC-1:** Given ein Workflow in phase7 im Auto-Modus / When `ship-status done` läuft und danach `endstate` / Then erscheint die ❗-Zeile mit `/60-validate #N` und dem Hinweis „ausgeliefert“, nicht „Läuft noch“.
- **AC-2:** Given derselbe ausgelieferte Stand in einer früheren Phase wie phase6 / When `endstate` läuft / Then nennt die ❗-Zeile den dort nächsten Schritt statt eines wartenden Zustands.
- **AC-3:** Given derselbe ausgelieferte Stand / When danach `waiting "Warten auf die Prüfung"` gesetzt wird / Then zeigt `endstate` diesen neuen Vermerk weiterhin als „Läuft noch“ an.
- **AC-4:** Given ein Workflow in phase7 im Auto-Modus ohne Auslieferung oder mit `ship_status` running / When `endstate` läuft / Then bleibt die Ausgabe wie bisher „Läuft noch“.
- **AC-5:** Given ein ausgelieferter Workflow, der in eine frühere Phase zurückgesetzt wird / When `endstate` läuft / Then gilt er nicht mehr als ausgeliefert und zeigt wieder den gewohnten Stand.
- **AC-6:** Given derselbe ausgelieferte Stand in phase7 / When Seitenleiste und Planansicht ihren Stand bilden / Then stehen beide auf „du bist dran“ und keine zeigt den wartenden Zustand.

## Known Limitations

- Eine Sitzung, die nach der Auslieferung noch selbst an der Prüfung arbeitet, sieht ebenfalls die ❗-Zeile.
  Wartet sie auf etwas, setzt sie wie gewohnt `waiting`, das Vorrang hat. Ob eine Sitzung noch lebt, wird
  nicht geprüft.

## Test Plan

- Echter Ablauf über die Befehlszeile (Vorbild `tests/test_ship_waiting_1011.py`), Autonomie `auto`:
  `ship-status done` in phase7 → `endstate` (AC-1), in phase6 (AC-2), danach `waiting` (AC-3).
- Gegenprobe ohne Marker und mit `running` (AC-4); `phase` zurück nach `ship-status done` (AC-5).
- Seitenleiste und Planansicht mit demselben Stand (AC-6).
- Keine manuellen Schritte für den PO.

## Definition of Done

- Alle AC durch automatisierte Tests belegt (zuerst rot, dann grün), gesamte Testsuite grün.
- CHANGELOG und Patch-Version im selben PR, Version veröffentlicht, Issue #1015 geschlossen.
