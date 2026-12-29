bump: patch

### Removed — Leitstand ohne Freigabe-Beleg aus alten Zustandsdateien (#1712, Teil 4j)

- `leitstand_warten.freigegeben()` entfernt: las PO-Freigaben (`approvals`) aus `.claude/workflows/*.json` der Projekte (#1379 AC-8); diese Dateien schreibt seit Teil 4f niemand mehr.
- `_thema_pruefen` merkt sich nur noch das Projekt der gebundenen Sitzung; Ticketabgleich (#1489) und Projektfilter (#1502) bleiben.
- Tests zum Freigabe-Beleg entfernt, neuer Test belegt: eine liegengebliebene PO-Freigabe erledigt kein Thema mehr.
