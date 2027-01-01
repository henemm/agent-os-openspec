bump: patch

### Fixed — `override` gilt auch bei abgeschalteter Steuerung (#1762)
- In Projekten mit `framework.enabled: false` (oder `OPENSPEC_FRAMEWORK=off`) wertet `phase_listener.py` die Eingabe `override` jetzt aus. Bisher liefen die Schutzsperren dort weiter und nannten `override` als Ausweg, die Eingabe blieb aber wirkungslos.
- Unverändert: automatische Meldungen und Nachrichten anderer Sitzungen lösen nie eine Ausnahme aus, der Stop-Lock bleibt bei abgeschalteter Steuerung aus.
