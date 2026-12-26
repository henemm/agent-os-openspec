bump: patch

### Fixed — Freigabe per Nachricht setzt genau eine frische Sitzung fort (#1676)

- Kommt die Freigabe als Nachricht (etwa vom Leitstand), bleibt sie nicht mehr in der Eingabezeile stehen: der Helfer löscht genau dieses Freigabe-Wort und leert die Sitzung sofort, statt zehn Minuten zu warten und eine Ersatzsitzung zu starten. Angefangener Text des PO bleibt wie bisher unberührt.
- Ist das Terminal schon geschlossen, hört der Helfer auf und startet keine Ersatzsitzung mehr; solange das Selbst-Leeren aussteht, hält die Befehlsprüfung `hc kill` auf das eigene Terminal an (`SCHLIESSEN=nichts`).
