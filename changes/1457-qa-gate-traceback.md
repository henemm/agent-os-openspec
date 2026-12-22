bump: patch

### Fixed — qa_gate --run: verirrter Traceback kippt keinen grünen pytest-Lauf (#1457)
- Hat das Gate den Lauf selbst mit Exit 0 beendet und die Ausgabe enthält eine echte pytest-Schlusszeile, entscheidet diese Zeile; ein `Traceback (` allein (z. B. aus einem Hintergrund-Thread eines Test-Servers) macht den Lauf nicht mehr rot. Exit ≠ 0, `N failed`, `N errors` und Ausgaben ohne Runner-Zusammenfassung bleiben rot.
