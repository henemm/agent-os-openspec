# Mini-Spec: wartevermerk-nach-auslieferung-1011 (Issue #1011)

`ship-status done` und `skipped` lassen den Wartevermerk (`waiting_on`) stehen. Er hat in `end_state`
Vorrang, deshalb meldet die Fußzeile nach der Auslieferung dauerhaft „Läuft noch“. Folge zu #927 und
#984, Teil von Epic #431.

## Scope

- In: `core/hooks/workflow.py` (`_ship_write`, `cmd_waiting`, Vermerk der Übergabe, `end_state`),
  `core/hooks/herdr_bridge.py` (Seitenleiste nutzt dieselbe Regel), Tests, CHANGELOG, Patch-Version.
- Out: `ship_status`-Ermittlung (#927, #947, #984), Verhalten bei `open`, `running`, `failed`.

## Was ändert sich

1. `_ship_write` entfernt bei `done` und `skipped` `waiting_on` und `waiting_until` (ein Schreibweg für
   `ship-status`, `ship-sweep` und den Abgleich in `endstate`).
2. Jeder neu gesetzte Vermerk (`waiting`, Übergabe) bekommt zusätzlich den Zeitpunkt `waiting_at`.
3. Altbestand: Steht `ship_status` auf `done`/`skipped` und hat der Vermerk kein `waiting_at`, gilt er
   als veraltet. Fußzeile, Plan und Seitenleiste zeigen ihn nicht. Der State wird dafür nicht umgeschrieben.

Folge von 3: Ein Vermerk, den eine noch ältere Version nach der Auslieferung gesetzt hat, wird ebenfalls
ausgeblendet. Ein ausstehender Deploy bleibt trotzdem sichtbar, er kommt aus `deploy_status`.

## Acceptance Criteria

- **AC-1:** Given ein Workflow in phase8 mit gesetztem Wartevermerk / When `ship-status running` und danach `ship-status done` laufen / Then nennt `endstate` den Vermerk nicht mehr und zeigt den Stand nach der Auslieferung.
- **AC-2:** Given ein Workflow mit gesetztem Wartevermerk / When `ship-status skipped` läuft / Then nennt `endstate` den alten Vermerk nicht mehr, und der State enthält weder `waiting_on` noch `waiting_until`.
- **AC-3:** Given eine bereits abgeschlossene Auslieferung / When danach `waiting "Warten auf den Deploy"` gesetzt wird / Then zeigt `endstate` diesen neuen Vermerk als wartenden Zustand an.
- **AC-4:** Given ein liegender Altstand mit `ship_status: done` oder `skipped` und Vermerk ohne `waiting_at` / When `endstate` ohne weiteren Handgriff aufgerufen wird / Then erscheint nicht mehr der wartende Zustand.
- **AC-5:** Given derselbe Altstand / When die Seitenleiste ihren Stand bildet / Then ist der Wert `wartet` leer und es wird keine Wartefrist aus dem veralteten Vermerk angezeigt.
- **AC-6:** Given eine Auslieferung im Stand `open`, `running` oder `failed` mit Wartevermerk / When `endstate` läuft / Then gilt der Vermerk unverändert wie bisher.

- **AC-7:** Given derselbe Altstand / When die Planansicht gezeichnet wird / Then steht in ihrer Schlusszeile nicht der veraltete Vermerk, sondern der Stand nach der Auslieferung.
- **AC-8 (nachgelagert):** Given die veröffentlichte Version auf den Rechnern mit den Fällen #912 (MacBook Pro) und #967 (iMac) / When dort `endstate 912` bzw. `endstate 967` läuft / Then zeigt keiner der beiden mehr den wartenden Zustand aus dem alten Vermerk; die Ausgabe wird im Issue belegt.

## Was darf sich nicht ändern

- Phasenwechsel leert den Vermerk wie bisher; kein Gate hängt an `waiting_on` oder `waiting_at`.
- Ein fehlgeschlagener Deploy behält Vorrang vor jedem Vermerk.

## Test Plan

- Echter Ablauf über die Befehlszeile: `waiting` → `ship-status running` → `ship-status done` → `endstate` (AC-1), ebenso `skipped` (AC-2).
- Vermerk nach abgeschlossener Auslieferung neu gesetzt → `endstate` zeigt ihn (AC-3).
- Altstand-Datei mit `done`/`skipped` und Vermerk ohne `waiting_at` → `endstate` und Seitenleiste (AC-4, AC-5).
- Gegenprobe mit `open`, `running`, `failed` (AC-6).
- Planansicht mit Altstand-Datei (AC-7).
- Nach der Veröffentlichung: `endstate 912` und `endstate 967` auf den beiden Rechnern ausführen und die Zeilen in Issue #1011 festhalten (AC-8, von Claude selbst).
- Keine manuellen Schritte für den PO.

## Definition of Done

- Alle AC durch automatisierte Tests belegt (zuerst rot, dann grün), gesamte Testsuite grün.
- CHANGELOG und Patch-Version im selben PR, Version veröffentlicht, Issue #1011 geschlossen.
