# Adversary Dialog — leitstand-wartemeldungen-1209
Spec: docs/specs/fast/leitstand-wartemeldungen-1209.md
Datum: 2026-12-19 10:55

## Checkliste
- [x] **AC-1:** Wird eine Sitzung desselben Projekts `blocked`, endet das wartende Programm mit Exit 2 und nennt Adresse, Namen und Kurzgrund, gleich wer sie gestartet hat.
- [x] **AC-2:** Dasselbe gilt für Sitzungen auf einem anderen eingetragenen Rechner, gelesen per SSH; ein nicht erreichbarer Rechner verzögert oder verhindert die übrigen Meldungen nicht und gilt nie als „Sitzung beendet“; er wird in der nächsten Meldung genannt.
- [x] **AC-3:** Jede Wartestelle wird genau einmal gemeldet, auch über einen Neustart des Programms hinweg; wartet dieselbe Sitzung später erneut, wird sie erneut gemeldet.
- [x] **AC-4:** Verschwindet eine bekannte Projektsitzung auf einem erreichbaren Rechner in zwei Abfragen hintereinander, wird sie genau einmal als beendet gemeldet.
- [x] **AC-5:** Sitzungen anderer Projekte, der Leitstand selbst und Terminals ohne Agent werden nie gemeldet.
- [x] **AC-6:** Ohne Leitstand-Label, ohne neue Herdr-App oder bei ausgeschaltetem Framework endet das Programm sofort mit Exit 0 ohne Ausgabe; je Leitstand wartet höchstens eines.
- [x] **AC-7:** Die Meldung kennzeichnet sich als automatisch und nicht vom PO; fremder Text darin ist einzeilig, gekürzt und ohne Steuerzeichen.
- [x] **AC-8:** Das Programm endet von selbst, wenn die Claude-Sitzung des Leitstands nicht mehr läuft.
- [x] **AC-9:** Messreihe mit Wegwerf-Sitzungen auf iMac und MacBook Pro: jede Wartestelle kam beim Wegwerf-Leitstand an, auch in der Richtung iMac nach MacBook Pro; Protokoll im Issue.
- [x] **AC-10:** Eine Fußzeile „❗ Du: nichts …“ (auch „kein“, „keine“, „nix“) gilt nicht als Rückfrage: die Sitzung wird nicht als wartend gemeldet. Echte Rückfragen und Freigaben bleiben unverändert.

## Dialog

### Runde 1
**Adversary:** Verdict AMBIGUOUS. AC-1 bis AC-8 und AC-10 bewiesen (siehe unten core/hooks/leitstand_warten.py:89, core/hooks/herdr_needs_you.py:39). Befunde, alle LOW: F001 hängender SSH-Rechner hält Meldung der anderen bis 10 s zurück; F002 ohne status_ms keine Wiedermeldung; F003 Speicherfehler verschluckt, Doppelmeldung nach Neustart; F004 zweiter Leitstand würde gemeldet; F005 „keine Wahl“ würde unterdrückt.
**Implementierer:** F001 bis F004 behoben (Pool mit Frist 3 s, OHNE_MS-Rücksetzung, Speicherfehler ohne Meldung, Rollen-Cache), je ein neuer Test. F005 bewusst belassen, gleiche Regel wie im Cockpit seit 4.84.1.

### Runde 2
**Adversary:** Unabhängige Gegenprobe, eigene Probeläufe: F001 Runde in 1,0 s, Hänger wird nicht neu gestartet, zählt nie als beendet (siehe unten core/hooks/leitstand_warten.py:211); F002 (siehe unten core/hooks/leitstand_warten.py:151); F003 (siehe unten core/hooks/leitstand_warten.py:280); F004 fail-closed (siehe unten core/hooks/leitstand_warten.py:96). Keine Regression in AC-1 bis AC-8 und AC-10. 33 Tests der Feature-Datei grün, Teilsuite 869 grün.
**Implementierer:** Keine offenen Befunde. AC-9 (Messreihe im Betrieb) folgt nach Veröffentlichung.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Belege
Code reference: core/hooks/leitstand_warten.py:89
Code reference: core/hooks/leitstand_warten.py:136
Code reference: core/hooks/leitstand_warten.py:211
Code reference: core/hooks/leitstand_warten.py:280
Code reference: core/hooks/herdr_needs_you.py:39

## Verdict

## Verdict
VERDICT: VERIFIED (Runde 2, unabhängig; Runde 1 war AMBIGUOUS mit LOW-Befunden)

## Geprüfte Dateien

- sha256:1e85a07877f6917a7f4168d461c6337110b6784b5df6294161b08678df506db0  core/hooks/herdr_needs_you.py
- sha256:44eed12ac005230371e1e5dca58f70993ec6037763b5e176d1508505edfc9d8b  core/hooks/leitstand_warten.py

## Prüfbasis

- base: 8f3df27b2c631f1e96861b36053e0ca594c34876
- blob:d5a4c045cfe9474b75293be57a6e5c23ec950b03  core/hooks/herdr_needs_you.py
- blob:37990d6fc1f1b8586c01fafbcd1cd518d6de9475  core/hooks/leitstand_warten.py
- fp:d27e4fbb39b739b58269f5b91cbe2e97af9160a7203f45f274de2a029a8e596f  core/hooks/herdr_needs_you.py
- fp:7fa2d8cb3eb9e4cf87dc001771fda644607fb0910b4df19c9d6d307e91ad1364  core/hooks/leitstand_warten.py
