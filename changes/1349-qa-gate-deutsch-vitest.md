bump: patch

### Fixed — Prüfgate erkennt deutsche Zusammenfassungen und Vitest (#1349, #878)
- `qa_gate.py` wertet Schlusszeilen wie `Selbsttest: 14 ok, 0 Fehler` und `41 Prüfungen bestanden, 0 fehlgeschlagen` sowie Vitest-Zusammenfassungen (`Test Files … passed`, `Tests … passed`) als grün aus; `auto-green` verlangt dafür kein Freigabewort mehr.
- Rot gewinnt immer: Zahl > 0 bei `fehlgeschlagen`/`Fehler`/`failed` oder eine Zeile `exit N` mit N ≠ 0 in der Testausgabe macht sie nie grün.
