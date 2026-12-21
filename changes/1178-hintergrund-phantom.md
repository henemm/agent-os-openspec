bump: patch

### Fixed — Leeren mit Fortsetzung hängt nicht mehr an Phantom-Hintergrundaufgaben (#1178)

- Der Stop-Hook leert eine Bausitzung jetzt auch dann, wenn `background_tasks` nur fertige Aufgaben enthält oder laufende, die das aktuelle Gespräch nicht gestartet hat (Reste aus dem Gespräch vor `/clear`). Diese Einträge stehen im Fortsetzungsauftrag, ohne Kennung.
- Hintergrundbefehle und Teilagenten gelten nur als gestartet, wenn das Gesprächsprotokoll oder ein Teilagenten-Protokoll (`subagents/agent-*.jsonl`) ihren Start strukturiert belegt (Hintergrundbefehl, asynchroner Agent-Start, Fortsetzung per SendMessage). Bloße Erwähnungen, etwa im gesicherten Stand, in Fertigmeldungen oder in Befehlsausgaben, zählen nicht.
- Laufende Aufgaben des aktuellen Gesprächs halten das Leeren weiter auf, auch wenn ein Teilagent sie gestartet hat; ebenso laufende ohne Kennung oder bei unlesbarem Protokoll.
- Die Protokollzeile nennt Art, Status und Kennung der aufhaltenden Aufgaben (höchstens fünf), z. B. `Hintergrundbefehle laufen (shell/running/b7y5ugb30)`.
- Scheitert `hc keys /clear`, enthält die Protokollzeile Exit-Code und Fehlertext.
