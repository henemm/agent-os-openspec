# Kontext: Seitenleiste der Herdr-App (#1117, Epic #1112)

## Auftrag
Mod und Layout für die neue Herdr-App zeigen je Claude-Sitzung Ticket, Phase und wer am Zug ist; Wartendes zuerst.
Jetzt nur Analyse und Vorschau, Bau nach #1114.

## Belegt (Herdr-App, 2026-12-17)
- `terminals()` aus dem Modul `herdr` liefert jedes Terminal samt `labels` und ist laut `herdr.d.ts` „Live“: kein Abfragen im Takt nötig. Der mitgelieferte Mod `sheet-side` liest so schon `labels["herdr.pinned"]`.
- `agents()` liefert Status (`blocked`, `done`, `working`, `idle`), `since`, Space-Name und Pane; Klick springt per `run("pane.focus", {pane})`.
- Die Liste „Agents“ ist im Layout `main` ein eigener Block (`agents`, Mod `sheet-side`, `part: agents`). In einer Layout-Kopie lässt sich nur dieser Block austauschen.
- Mitgelieferte Layouts und Mods werden bei jedem Start ersetzt; Kopien bleiben, erhalten aber keine Aktualisierungen.
- `herdr-app check <ordner>` prüft einen Mod außerhalb des laufenden Fensters.
- Farben aus den Themen `graphite` (dunkel) und `paper` (hell).

## Label-Werte (Absprache mit #1114)
`openspec.ticket=1114` (ohne #, kann fehlen) · `openspec.phase=6/8` · `openspec.step=CONTEXT|ANALYSE|SPEC|APPROVED|TDD-RED|IMPLEMENT|ADVERSARY|VALIDATE|SHIP|DEPLOY` · `openspec.next=/50-implement #1114|approved|auto` (kann fehlen) · `openspec.turn=du|claude|wartet`

## Risiken
- Label und App-Status können auseinanderlaufen (Label „du“, während Claude schon wieder arbeitet).
- Layout-Kopie veraltet bei App-Updates.
- Eigene Einstellungen und ein eigenes Layout des Benutzers dürfen nicht überschrieben werden.

## Analysis

**Art:** Feature. **Grenze:** höchstens 5 Dateien, 250 Zeilen App-Code (geschätzt 200 bis 240, nicht gebaut).

| | A: ersetzt die Liste „Agents“ | B: zusätzliche rechte Spalte |
|---|---|---|
| Platz | keine zusätzliche Fläche | rund 225 bis 270 px weniger für das Gespräch |
| Eindeutigkeit | eine Liste | „Agents“ zeigt links weiter „Done“, rechts steht „Du bist dran“ |
| Verlust | Helfer-Zeilen und Anheften der Agents-Liste | keiner |
| App-Code | etwa gleich | etwa gleich, plus Balken |

**Empfehlung: A.** Wählt der PO B, bleibt die mitgelieferte Liste unangetastet.

### Regel „wer ist am Zug“ (ohne Modell, reine Funktion)
1. App-Status `blocked` → du. 2. `working` → Claude. 3. sonst (`done`, `idle`) gilt `openspec.turn`. 4. Ohne Label → „Ohne Ticket“.
Reihenfolge: du, Claude, wartet, ohne; innerhalb der Gruppe am längsten Wartendes zuerst (`since`).

### Installation
- Layout `openspec` beim Einrichten aus dem aktuellen `main.json` der App ableiten (nur Block `agents` tauschen bzw. Spalte ergänzen), nicht fest mitliefern. Fehlt der Block: abbrechen, nichts schreiben.
- Eigene Marke an Layout und Mod; fremde Dateien nie überschreiben, beim Entfernen nur Markiertes löschen und vorher auf `main` zurückschalten.
- `settings.json` wird nicht direkt bearbeitet. Ob die Optionen (Abstände usw.) mitkommen, in der Spec klären (`layout.clone` kopiert sie).

### Nötig trotz Ersatz
Schmale Leiste, `setAgentOrder` (Tastatur springt in Anzeigereihenfolge), Klick springt zur Sitzung, Zustand der Helfer zählt zur Elternsitzung. Der Mod tippt nie in Sitzungen.

### Frühere Entscheidungen
- #1070, Variante A (Lagebild als Feld in Claude Code, PO 2026-12-17) ruht laut Epic #1112 bis zum Ergebnis der Probe; diese Leiste kippt sie nicht.
- #962 „Braucht dich“ bleibt für das alte herdr; die Regel „Wartendes zuerst“ wird übernommen.

### Offen für den Bau (nach #1114)
Live-Aktualisierung bei Label-Wechsel im laufenden Fenster belegen (bisher nur laut Doku und mitgeliefertem Mod).

## PO-Entscheidung 2026-12-17: B, eigene Spalte rechts
Verworfen: A (ersetzt „Agents“), auch A mit Balken. Folgen für die Spec:
- Linke Seite und mitgelieferte Mods bleiben unverändert; im abgeleiteten Layout kommt nur ein neuer Block rechts dazu (268 px, mit Phasenbalken aus 8 Abschnitten).
- Der Mod ruft `setAgentOrder` nicht auf: die Tastatur folgt weiter der linken Liste, sonst überschreiben sich beide.
- Schmale Leiste, Anheften und Helfer-Zeilen sind nicht zu ersetzen; Helfer erscheinen rechts nicht als eigene Zeile.
- Bekannte Folge, vom PO mit der Auswahl angenommen: links steht Wartendes weiter unter „Done“, das Gespräch wird schmaler.
