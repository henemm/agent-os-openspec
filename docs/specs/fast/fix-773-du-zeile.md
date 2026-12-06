# Spec: Keine „❗ Du: /NN-…“-Zeile, wenn die Sitzung den Schritt selbst ausführt (#773)

## What
`end_state` (`core/hooks/workflow.py`) liefert im Autonomie-Modus `auto` für offene Phasen mit Slash-Schritt (ausgenommen `/00-intake`) „⏳ Läuft noch: Claude führt /NN-… selbst aus. Du musst nichts tun“ statt „❗ Du: /NN-… — …“. Betrifft Plan-Fenster, Schlusszeile (`endstate`) und Seitenleisten-Token `state`.

## Acceptance Criteria
- AC-1: Modus auto, Phase vor 8, Schritt `/20-analyse` (o. ä.) → Art `waiting`, Zeile ohne „Du:“.
- AC-2: Modus manual (auto_mode False) → unverändert „❗ Du: /NN-…“.
- AC-3: Freigabe-Schritt (`approved`) bleibt im Modus auto ❗ (echter PO-Punkt); `/00-intake` bleibt ❗.
- AC-4: `render_plan` mit `queue={"auto_mode": True}` zeigt dieselbe ⏳-Schlusszeile.
- AC-5: Bestehende Tests (#550, #555, #612) bleiben grün; CHANGELOG + Version-Bump.

## Out of Scope
- Fehlgeschlagene Auslieferung/Deploy (echter PO-Punkt) und `/70-deploy` ohne `deploy.autonomous`.
