bump: patch

### Fixed — Zeilengrenze zählt Nachweise und ADRs nicht mehr als App-Code (#1674)

- Die Zeilengrenze (`edit_gate`, Abschlussmessung `loc_delta_final`) klammert vom Workflow erzeugte Nachweise unter `docs/artifacts/` und Architektur-Entscheidungen unter `docs/adr/` ohne Projekt-Config aus; übrige Doku und gleichnamige Ordner tiefer im Baum zählen weiter, `scope_guard.exclude_framework_docs: false` zählt sie wieder mit.
