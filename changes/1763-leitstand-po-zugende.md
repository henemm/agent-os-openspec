bump: minor

### Added — Leitstand bleibt nicht stehen, weil ein Ja fehlt (#1763)

- Meldet ein Leitstand am Zugende nur Offenes, ohne Frage an den PO und ohne laufende Arbeit, hält der Stop-Hook ihn an: Ja schon da? Selbst entscheiden? Erst dann fragen. Nach einer Sperre der Sicherheitsprüfung gilt das auch, wenn andere Sitzungen arbeiten; die Sperre bleibt bestehen.
- Offene Fragen an den PO bleiben über `/clear` hinweg festgehalten; seine Antworten stehen danach wörtlich am Sitzungsanfang, damit nichts zweimal gefragt wird.
- Abschalten per Umgebungsvariable `OPENSPEC_LEITSTAND_PO=0`.
