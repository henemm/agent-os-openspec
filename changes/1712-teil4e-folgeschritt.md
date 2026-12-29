bump: patch

### Removed — Folgeschritt aus dem Workflow-State entfernt (#1712, Teil 4e)
- `workflow.py`: die Kette „nächster Pflicht-Schritt“ (`next_step`, `expected_footer_command`, Ampel-, Briefing- und Eskalationsschritte) ist weg; die Phasen-Befehle, auf die sie zeigte, gibt es nicht mehr.
- `handoff --same`: der Weg über einen Workflow-State mit Folgebefehl entfällt. In der Herdr-App leert sich die Sitzung wie bisher selbst und setzt mit dem gesicherten Stand fort; ohne App `HANDOFF=none`, `NEXT=none`.
- `session_banner.behind_lines` (unbenutzt) entfernt; Tests der entfernten Teile gelöscht.
