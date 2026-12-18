---
spec_file: docs/specs/fast/fix-1205-po-warten-melden.md
spec_sha256: 1b4369e04d73727351c32b50dd49984b3d2988e8e246ae257d9a89a314afd734
spec_frozen_sha256: 69357f8d7d59b41941799033d8f9cdcdf19c236957416fca33108af9d691d23c
---

# PO-Briefing: fix-1205-po-warten-melden

- **Spec:** docs/specs/fast/fix-1205-po-warten-melden.md
- **Issue:** #1205
- **Erstellt:** 2026-12-18

## Was gebaut wird

Wartet eine Sitzung auf eine Freigabe, erscheint sie unter „Needs you“, auch wenn die Antwort keine Du-Zeile trägt.

## Definition of Done

Alle Kriterien erfüllt, Tests und Messreihe mit 20 gemischten Wartestellen grün, Doku und Version aktualisiert; echter Herdr-Mitschnitt folgt später.

## Wie geprüft wird

Automatische Tests und eine Messreihe mit Attrappe belegen Meldung und Räumen; das echte Verhalten in Herdr, auch beim Frage-Dialog, bleibt ungeprüft.

## Kritische Anmerkungen

- Freie Fragen ohne Workflow und ohne Du-Zeile sind nicht getestet; sie hängen allein am Frage-Dialog, Beleg folgt erst später.
- Meldung an den Leitstand (#1190) fehlt bewusst, da es ihn noch nicht gibt; #1205 bleibt offen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
