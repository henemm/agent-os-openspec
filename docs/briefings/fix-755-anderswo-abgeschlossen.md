---
spec_file: docs/specs/fast/fix-755-anderswo-abgeschlossen.md
spec_sha256: ec2d74e3250321e81fdb04da0fc43c73350a579a08d6fe565ec678d7111456fc
spec_frozen_sha256: 91f9758184e648ff39d0351f82f02ea156be6ad11274515ef68ac6e03229be2d
---

# PO-Briefing: fix-755-anderswo-abgeschlossen

- **Spec:** docs/specs/fast/fix-755-anderswo-abgeschlossen.md
- **Issue:** #755
- **Erstellt:** 2026-12-09

## Was gebaut wird

Ein anderswo abgeschlossener Workflow lässt sich auf dem Quell-Rechner als „anderswo abgeschlossen“ archivieren, statt fälschlich als abgebrochen.

## Definition of Done

Bei geschlossenem Issue und gemergtem PR schlägt der Abgleich den neuen Befehl vor, der archiviert; Seitenleiste und Hook-Meldung verschwinden.

## Wie geprüft wird

Je ein Test pro Anforderung plus Durchlauf im Wegwerf-Projekt; nicht geprüft wird die Übernahme des Stands zwischen Rechnern.

## Kritische Anmerkungen

- Bewusst ausgeschlossen: Stand-Übertragung zwischen Rechnern (Wunsch a im Issue); das Problem wird erst nachträglich bereinigt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
