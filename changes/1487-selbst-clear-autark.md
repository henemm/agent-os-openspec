bump: patch

### Fixed — Selbst-Leeren nicht wegen einer Freigabe ohne Briefing blockieren (#1487)

- Im Auto-Modus ist ein Workflow in `phase3_spec` mit Spec, aber ohne registriertes PO-Briefing nicht mehr „PO ist dran“: der Endzustand lautet „⏳ Läuft noch: Claude schreibt das PO-Briefing“ statt „❗ Du: Freigabe der Spec“.
- Damit setzt die Herdr-App `openspec.turn` nicht mehr auf `du`, und der Stop-Hook von `herdr_kontext.py` leert den Kontext an dieser Phasengrenze wieder selbst.
- Mit registriertem Briefing ohne greifende Auto-Freigabe und im manuellen Modus wartet der Workflow wie bisher auf die Freigabe „approved“.
