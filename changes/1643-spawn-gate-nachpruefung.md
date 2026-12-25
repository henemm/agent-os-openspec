bump: patch

### Fixed — Fällige Nachprüfung nach VERIFIED trotz früherer BROKEN erlaubt (#1643)

- `agent_spawn_gate.limit_reached`: Ist das letzte Urteil VERIFIED und die Nachprüfung fällig (etwa nach einem Merge mit dem neuesten Hauptstand), darf die Gegenprüfung wieder starten, auch wenn sie vorher schon dreimal BROKEN ergeben hatte. Bisher half dann nur das PO-`override`.
- `workflow._recheck_open`: Die Auto-Nachprüfung wird bei VERIFIED zuletzt und fälliger Nachprüfung auch nach drei oder mehr BROKEN angeboten; die alte Drei-BROKEN-Sperre an dieser Stelle entfällt.
- Ohne fällige Nachprüfung bleibt die Sperre nach VERIFIED bestehen; drei BROKEN mit BROKEN zuletzt sperren weiterhin.
