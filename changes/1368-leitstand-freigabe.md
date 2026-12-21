bump: minor

### Added — Freigabe der Spec durch den Leitstand zählt (#1368)

- Schickt der Leitstand des Projekts `approved` (Nachricht genau `<hc from="X">approved</hc>`, X mit den Labels `openspec.rolle=leitstand` und `openspec.projekt=<repo>`), gibt das die wartende Spec frei, im Handbetrieb wie im Auto-Modus. Briefing, ADR, Spec-Inhalt, Satzbau und Verneinung sperren wie beim PO.
- Absender auf anderen Rechnern löst der Hook über `hc get`, die Maschinenliste oder die SSH-Ziele aus `~/.openspec/leitstand.json` auf, innerhalb des Hook-Zeitlimits.
- Abgelehnt wird mit Grund: fehlendes Label (samt `hc label`-Befehl), Leitstand eines anderen Projekts, unbekannter oder nicht erreichbarer Rechner. Text neben dem Umschlag oder ein weiterer Umschlag wirken nicht. `override`, `go`, `stop` und `new ui` vom Leitstand wirken nie.
- `approvals` nennt den Freigeber: `leitstand` mit Terminal oder `po`.
- Wartet eine Spec auf Freigabe (Handbetrieb nach `set-briefing`, Auto-Modus nach `AUTO_APPROVE=human`), bekommt der Leitstand des Projekts per `hc send` Spec, Briefing, Terminal und Antwortbefehl; Fußzeile, „Needs you“ und Cockpit zeigen dann ⏳ „Leitstand gibt die Spec frei“. Ohne erreichbaren Leitstand bleibt die Aufforderung an den PO; Sitzungen mit „Leitstand“ im Namen ohne Rollen-Label werden genannt.
- Agent-Definition des Leitstands: Spec und Briefing gegen das Ticket prüfen und selbst freigeben; an den PO nur offene Produktfragen, nie `override`.
