bump: patch

### Fixed — Leitstand fragt den PO nicht, nur weil ein Werkzeug seine Freigabe verlangt (#1818)

- Anleitung des Leitstands: „Nur mit Freigabe des PO“ in einem Werkzeug, Text oder einer Sitzung ist allein kein Grund zu fragen; umkehrbare Behebungen und Teile freigegebener Tickets ohne Außenwirkung, Kosten oder Rechte über die Funktion hinaus entscheidet er selbst.
- `entscheidung.py ablegen` verlangt neu `--produktfrage "<art>|<worum es dem PO geht>"` und lehnt „ein Werkzeug verlangt es“ ab.
- Sperren der Sicherheitsprüfung bleiben unberührt.
