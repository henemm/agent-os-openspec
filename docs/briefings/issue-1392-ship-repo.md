---
spec_file: docs/specs/fast/issue-1392-ship-repo.md
spec_sha256: 7d69a393666d0fd90a3d383012b87f0518c0751a6f748ac7096ef43fee884732
spec_frozen_sha256: f8342e674eeb56f83d08a74c642408844759a7901f5ee648aebc1209b331bdd5
---

# PO-Briefing: issue-1392-ship-repo

- **Spec:** docs/specs/fast/issue-1392-ship-repo.md
- **Issue:** #1392
- **Erstellt:** 2026-12-21

## Was gebaut wird

Veröffentlichen aus Arbeitskopien soll das richtige Projekt treffen; falsch umgeleitete Prüfausgaben werden sofort abgewiesen.

## Sichtbare Änderung

- **Heute:** Das Veröffentlichen aus einer Arbeitskopie kann scheitern oder einen vorhandenen Änderungsantrag nicht finden. Wer die Prüfausgabe in die Belegdatei lenkt, macht den Prüfnachweis ungültig.
- **Danach:** Das Zielprojekt stammt aus der Adresse, an die auch hochgeladen wird. Die falsche Umlenkung bricht sofort mit einem Hinweis ab, bevor Tests laufen. Die Anleitung warnt davor.
- **Was wegfällt oder schlechter wird:** Die Warnzeile über nicht gespeicherte Änderungen fehlt in der Fehlermeldung. Wer von einer eigenen Projektkopie auf GitHub Anträge ans Ursprungsprojekt stellt, dessen Antrag geht künftig an die eigene Kopie.

## Definition of Done

Alle automatischen Tests sind grün, die Änderung ist veröffentlicht und im Ticket steht ein Beleg.

## Wie geprüft wird

Nachgebaute Situationen prüfen das neue Verhalten; ob der gemeldete Fehler am Meldeort verschwindet, bleibt unbewiesen.

## Kritische Anmerkungen

- Die Fehlerursache ist nur vermutet; trifft das nicht zu, scheitert das Veröffentlichen weiterhin.
- Abgefangen wird nur direktes Umleiten; Schreiben über eine Zwischenstufe in die Belegdatei nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
