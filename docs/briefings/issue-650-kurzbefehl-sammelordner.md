---
spec_file: docs/specs/fast/kurzbefehl-sammelordner-650.md
spec_sha256: c8f922e792460c3d7cb006e27100781de7465bfa403578249f9baa4bd95e96e7
spec_frozen_sha256: bd9e2eb41e4d2b46de814402e9e7a41e5c2d0328c089a1836facbf7fe4c38bb5
---

# PO-Briefing: issue-650-kurzbefehl-sammelordner

- **Spec:** docs/specs/fast/kurzbefehl-sammelordner-650.md
- **Issue:** #650
- **Erstellt:** 2026-12-21

## Was gebaut wird

Kurzbefehle funktionieren auch, wenn die Sitzung in einem Sammelordner mit mehreren Projekten startet.

## Sichtbare Änderung

- **Heute:** Im Sammelordner stoppt `/00-intake` mit „BEFEHLSTEXT FEHLT“, obwohl der Text in einem Unterordner liegt.
- **Danach:** Der Befehl läuft, zum Beispiel mit dem Text aus dem Unterordner „agent-os-openspec“. Bei widersprüchlichen Fundstellen stoppt er und nennt sie.
- **Was wegfällt oder schlechter wird:** Ohne vorhandene Reparaturdatei erscheint kein Hinweis mehr, sie erneut auszuführen.

## Definition of Done

Im Sammelordner liefert der Kurzbefehl den Befehlstext; ohne Treffer stoppt er ohne irreführenden Reparaturhinweis.

## Wie geprüft wird

Nachgebaute Sammelordner prüfen Treffer, Mehrdeutigkeit und Stopp-Meldung; eine echte Cloud-Sitzung wird nicht getestet.

## Kritische Anmerkungen

- Ein Framework-Ordner hat Vorrang, auch wenn Nachbarprojekte einen anderen Stand festgeschrieben haben.
- Ein bestehender Testaufbau wird angepasst: Er bekommt eine Reparaturdatei.
- Ob die alten Tests auch die neu erzeugten Kurzbefehle prüfen, sagt die Spec nicht ausdrücklich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
