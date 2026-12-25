bump: patch

### Fixed — Auslastungsprüfung des Leitstands bleibt stumm, wenn sich nichts ändert (#1642)
- `leitstand_warten.py`: die fällige Auslastungsprüfung weckt nur noch, wenn sich die Menge der startbaren Tickets (offene Issues ohne Epic-Label und ohne Sitzung mit `#N` im Namen) seit der letzten Prüfung geändert hat; die Signatur steht in der Datei `*.pruefung`.
- Ein Neuladen der Plugins (SessionStart) setzt die Frist nicht mehr zurück; ohne gespeicherte Prüfzeit ist die erste Prüfung weiter sofort fällig.
