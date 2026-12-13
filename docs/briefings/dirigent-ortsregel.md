---
spec_file: docs/specs/fast/dirigent-ortsregel-888.md
spec_sha256: dd5d1531fed3757cf5250984f208c929ed31fb5438735f70aedd657d401b77a8
spec_frozen_sha256: 13887725e788c6045f54561a7e617f650085bdaf19e9fb8d3a3aa30f60023eea
---

# PO-Briefing: dirigent-ortsregel

- **Spec:** docs/specs/fast/dirigent-ortsregel-888.md
- **Issue:** #888
- **Erstellt:** 2026-12-13

## Was gebaut wird

Der Dirigent verteilt Sitzungen eines Projekts nur noch auf Rechner, auf denen dieses Projekt laut Projekttabelle laufen darf.

## Definition of Done

Für henemm-infra plant der Dirigent keinen Start auf dem iMac mehr, und ein gesperrter Rechner wird mit Fehlermeldung abgelehnt.

## Wie geprüft wird

Automatische Tests prüfen Platzverteilung, Ablehnung und Befehlstext; nicht geprüft wird ein echter Lauf mit mehreren Rechnern.

## Kritische Anmerkungen

- Regeltext für "nur iMac-Ordner" widerspricht sich bei den MacBooks (unverändert oder 0); gemeint ist wohl 0, nur Meditationstimer-Fall getestet.
- Fehlt die Tabelle oder das Projekt, gilt keine Begrenzung; das Problem kann dann stillschweigend wieder auftreten.
- Definition of Done enthält Zusatzschritt: danach Sitzung #891 starten, was die Anfrage nicht verlangt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
