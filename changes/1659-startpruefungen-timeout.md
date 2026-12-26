bump: patch

### Fixed — Startprüfungen halten auch unter extremer Last (#1659)
- Die Prüfungen gegen Geheimnis-Abfluss (`secret_egress_guard.py`) und Mehrfach-Sitzungen (`session_singleton_guard.py guard`) haben jetzt 30 statt 5 Sekunden Zeit. Bisher konnte ein Teilagenten-Start bei stark belastetem Rechner daran scheitern.
