bump: patch
### Fixed — Test hc templates (Leitstand) auf dem Server (#1245)
- Ursache: Unter Linux legt `hc` Socket und Vorlagen nach `XDG_*` ab, nicht nach `HOME`; der Test fragte deshalb den echten Kern des Servers (leere Vorlagenliste). Der Test setzt jetzt eigene `XDG_*`-Ordner und beendet seinen Wegwerf-Kern am Ende.
