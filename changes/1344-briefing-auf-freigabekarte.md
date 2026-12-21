bump: minor
### Added — Freigabe-Karte im Cockpit zeigt das PO-Briefing (#1344)
- Wartet eine Anforderung auf `approved`, meldet die Sitzung den absoluten Briefing-Pfad im Label `openspec.briefing` (sonst leer).
- Die Freigabe-Karte zeigt darüber „Was gebaut wird“, „Sichtbare Änderung“ (falls vorhanden), „Fertig, wenn“ und „Bedenken“; „Ganzes Briefing zeigen“ / „Nur Zusammenfassung“ schalten auf den vollen Text ohne Kopfdaten um.
- Fehlt das Briefing, ist es leer oder antwortet sein Rechner nicht, nennt ein Satz den Grund; der Freigabe-Knopf bleibt benutzbar. Entscheidungskarten mit JSON-Grundlage (#1297) bleiben unverändert.
