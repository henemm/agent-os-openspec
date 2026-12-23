bump: patch

### Fixed — Keine Übernahme von Tickets, die eine Sitzung auf einem anderen Rechner hält (#1503)

- `workflow.py start … --uebernehmen` (und `claim nachholen … --uebernehmen`) prüft vor der Übernahme die Terminals aller erreichbaren Rechner (lokal `hc ls`, dazu per ssh die Rechner aus `issue_claim.rechner`). Läuft die Sitzung noch oder ist ein Rechner nicht erreichbar, wird nicht übernommen; die Meldung nennt den Grund und bietet `--uebernehmen` nicht erneut an.
- Nicht prüfbare Einträge (Cloud, Terminal) werden erst übernommen, wenn sie seit 12 Stunden nicht aktualisiert wurden.
- `workflow.py handoff` überspringt Issues, die eine andere Sitzung hält (Eintrag am Issue oder Label `openspec.ticket`), und nennt sie in der Zeile `BELEGT=`.
