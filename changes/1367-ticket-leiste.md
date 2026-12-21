bump: minor

### Changed — Ticket-Leiste zeigt das richtige Ticket oder den Projektstand (#1367)

- Herdr-App, Ansicht „Klassisch“: Die Leiste findet das Projekt über das GitHub-Ziel der Arbeitskopie, auch wenn `.git` ein Verweis (`gitdir:`) auf einen zweiten Arbeitsordner ist oder die Sitzung in einem Unterordner steht, auf jedem Rechner.
- Ohne GitHub-Ziel, Einstellung in `rechner.json` und bekanntes Repo fragt die App GitHub nicht mehr nach einem aus dem Ordnernamen geratenen Repo.
- Das Ticket kommt aus dem Label `openspec.ticket`, sonst aus Workflow, Zweig oder Sitzungsname (`#N`, `issue-N…`, `…-N`), jeweils nur, wenn es das Issue gibt; nach dem Workflow bleibt das zuletzt bearbeitete Ticket stehen.
- Leitstand-Sitzungen zeigen „Stand des Projekts“: „Wartet auf dich“, „Läuft“ und die Epics mit Balken.
- Ohne Ticket klappt die Leiste ohne Meldung und ohne „Ticket zeigen“ weg; ist GitHub nicht erreichbar, bleibt sie mit Meldung und letztem Stand stehen.
