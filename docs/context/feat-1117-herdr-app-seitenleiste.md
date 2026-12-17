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
