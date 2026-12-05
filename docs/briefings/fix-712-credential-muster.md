---
spec_file: docs/specs/fast/fix-712-credential-muster.md
spec_sha256: 05dabfb152ce90e1e7967d259f9547f9077ffb9d3680de95da8b09f7a5b37eb4
spec_frozen_sha256: aa20ab2149a085109e6bbf11e3f8214702c9b7f59f0f53baf837c895311a4271
---

# PO-Briefing: fix-712-credential-muster

- **Spec:** docs/specs/fast/fix-712-credential-muster.md
- **Issue:** #712
- **Erstellt:** 2026-12-05

## Was gebaut wird

Die Schlüssel-Prüfung hält Befehle an, in denen ein Anthropic- oder AWS-Schlüssel fest eingetragen ist.

## Definition of Done

Ein Befehl mit echtem Anthropic- oder AWS-Schlüssel wird angehalten, Platzhalter und Variablen wie $ANTHROPIC_API_KEY bleiben unbehelligt.

## Wie geprüft wird

Automatische Tests belegen Treffer, Gegenproben und das Verhalten bei leerer Musterliste; echte Schlüssel anderer Formate werden nicht geprüft.

## Kritische Anmerkungen

- Nicht verlangt: Die mitgelieferte Einstellung hatte die Prüfung bisher komplett abgeschaltet; die Spec schaltet sie wieder ein, was neue Stopps auslösen kann.

## Freigabe-Frage

Soll die bisher faktisch abgeschaltete Schlüssel-Prüfung mit diesem Ticket wieder eingeschaltet werden, obwohl das Ticket nur zwei neue Muster verlangt?

## Ampel

Ampel: rot
