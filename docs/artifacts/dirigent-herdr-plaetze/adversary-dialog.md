# Adversary Dialog — dirigent-herdr-plaetze
Spec: docs/specs/feat-1153-dirigent-plaetze.md
Datum: 2026-12-18 08:54

## Checkliste
- [x] **AC-1:** Given Rechner mit Plätzen in `rechner.json` und mehrere bereite Aufgaben / When die Runde läuft / Then starten so viele Sitzungen nebeneinander, wie freie Plätze da sind, in Dateireihenfolge der Rechner und in der Reihenfolge von `_bereit`.
- [x] **AC-2:** Given eine Aufgabe mit Label `ort:<Rechner>` oder ein Repo ohne `ordner`-Eintrag oder mit `ohne_repos` auf einem Rechner / When die Runde läuft / Then startet sie nur auf dem erlaubten Rechner und sonst nirgends, mit Zeile im Protokoll.
- [x] **AC-3:** Given Sitzungen anderer Dirigenten, sonstige arbeitende Claude-Terminals und Sitzungen des alten Dirigenten laut Lagebild / When Plätze gezählt werden / Then zählen sie mit, ohne doppelt, und fremde Sitzungen werden nie übernommen oder beendet.
- [x] **AC-4:** Given zwei Dirigenten oder zwei Starts mit unveränderter `hc ls`-Antwort / When beide auf denselben Rechner starten wollen / Then überbelegt keiner ihn, weil jeder Start unter `plaetze.lock` frisch zählt.
- [x] **AC-5:** Given ein Rechner führt `hc ls` nicht als `connected` / When die Runde läuft / Then startet und beendet dort nichts, Aufgaben mit bekanntem Ort starten nicht doppelt und nach der Rückkehr geht es ohne Doppelstart weiter.
- [x] **AC-6:** Given der Aufruf `hc run --on R` endet unklar / When der Rechner zurückkehrt / Then bleibt `zustand["ort"][n] = R` erhalten und die Aufgabe wird über ihr Label wiedergefunden statt neu gestartet.
- [x] **AC-7:** Given Messung kritisch oder voller Last für Rechner R / When die Runde läuft / Then starten dort keine neuen Sitzungen, laufende bleiben, und ohne mögliche Messung sperrt nichts.
- [x] **AC-8:** Given eine eigene ruhende Sitzung mit Limit-Meldung und Rücksetzzeit in der Zukunft / When die Runde läuft / Then startet auf diesem Rechner nichts Neues (auch keine Prüfsitzung), andere Rechner laufen weiter.
- [x] **AC-9:** Given die Rücksetzzeit ist plus `NACHLAUF_S` vorbei / When die Runde läuft / Then bekommt jede betroffene eigene Sitzung genau einmal `FORTSETZEN`, danach `RUHE_S` lang nichts, und der Rechner ist wieder frei.
- [x] **AC-10:** Given eine beim ersten Sehen schon abgelaufene Limit-Meldung / When die Runde läuft / Then wird der Rechner nicht gesperrt, und die ruhende Sitzung bekommt einmal `FORTSETZEN`.
- [x] **AC-11:** Given die Prüfsitzung aus #1152 / When die Runde läuft / Then läuft sie lokal und belegt dort einen Platz; fehlt er, startet sie nicht.
- [x] **AC-12:** Given keine `rechner.json` und die bestehenden Tests `_1150`, `_1151`, `_1152` / When die Suite läuft / Then bleiben alle grün (eigener Rechner, 1 Platz), und `dirigent.py` samt altem Dirigenten sind unverändert.

## Dialog

### Runde 1
**Adversary:** Angriff auf alle 12 ACs, Testlauf 161 passed, dirigent.py im Diff leer. Befunde: F001 MEDIUM docs/dirigent.md, CHANGELOG fehlen; F002 LOW Prüfsitzung nicht in gemerkt; F003 LOW Limit beobachtet nur Ticket-Sitzungen; F004 LOW ort-Eintrag erledigter Aufgabe; F005 LOW Rückfall-Erkennung per Konfig-Vergleich; F006 LOW Lagebild-Alter nur in _sperre geprüft.
Code reference: core/hooks/dirigent_herdr_limit.py:20
**Implementierer:** F001 danach durch Doku-Änderung (docs/dirigent.md, CHANGELOG) behoben; F002 bis F006 LOW bleiben als bekannte Grenzen.

### Runde 2
**Adversary:** Gegenprüfung: F001 real, F002 bleibt LOW, F003 bis F006 unverändert; alle 12 ACs PROVEN. Wörtlich: „Nach F001 ist VERIFIED gerechtfertigt.“
Code reference: core/hooks/dirigent_herdr.py:229
Code reference: core/hooks/dirigent_herdr_abnahme.py:240
Code reference: core/hooks/dirigent_herdr_limit.py:42
Code reference: core/hooks/dirigent_herdr_plaetze.py:119
**Implementierer:** Keine Code-Änderung nötig.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
VERDICT: AMBIGUOUS (Originalverdict des Adversary; einziger offener Punkt F001 ist inzwischen behoben)

## Geprüfte Dateien

- sha256:d47cc484cfede11193bc41a009f730fa47782355cfe7ac433cdafa39a82609b5  core/hooks/dirigent_herdr.py
- sha256:407992c5bb9c4090317ca75c5ef76babb55c2587a5c9ebb4af4ac7fd2c295a53  core/hooks/dirigent_herdr_abnahme.py
- sha256:85f810614a62a16815893143c10c9493753ee691b40d10f1498b031224b91db1  core/hooks/dirigent_herdr_limit.py
- sha256:c3f18e0aaf9bf498c7725421c32f4e9cf71031dacc160057233418f7da2cde93  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 27da0633e06c7c8795fd53d15814f1e5eea9f976
- blob:2ed912e700d5a2b8310ba3d877386017127f4bf8  core/hooks/dirigent_herdr.py
- blob:cf47d1ce562434a854bd76d67c57101285c39c65  core/hooks/dirigent_herdr_abnahme.py
- blob:d8276b723bc523eb208e62e8095b91a5b508fe25  core/hooks/dirigent_herdr_limit.py
- blob:dc0a1b05cef606619718acf7d6aaf44734aa03d4  core/hooks/dirigent_herdr_plaetze.py
- fp:8f7a3cc150f87f035f4263baf03a902d01c852953995e978a3b0eacf2d71573a  core/hooks/dirigent_herdr.py
- fp:b36d0556e4389c43fc09e079a30785396d38a623115855d7f599f90d2e0b5f12  core/hooks/dirigent_herdr_abnahme.py
- fp:91932fd5c4c1e589c9e93efef81a77a309ed309889da6924adabd3ccb1fb1976  core/hooks/dirigent_herdr_limit.py
- fp:f84ba3e1a5252229dced84be349e15ac9f964ed0d68bd6b03f76daff3269afc9  core/hooks/dirigent_herdr_plaetze.py

## Geprüfte Dateien

- sha256:d47cc484cfede11193bc41a009f730fa47782355cfe7ac433cdafa39a82609b5  core/hooks/dirigent_herdr.py
- sha256:407992c5bb9c4090317ca75c5ef76babb55c2587a5c9ebb4af4ac7fd2c295a53  core/hooks/dirigent_herdr_abnahme.py
- sha256:85f810614a62a16815893143c10c9493753ee691b40d10f1498b031224b91db1  core/hooks/dirigent_herdr_limit.py
- sha256:c3f18e0aaf9bf498c7725421c32f4e9cf71031dacc160057233418f7da2cde93  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 93f4e38bdc57e94bf852c57d5854eaaf927abf0d
- blob:2ed912e700d5a2b8310ba3d877386017127f4bf8  core/hooks/dirigent_herdr.py
- blob:cf47d1ce562434a854bd76d67c57101285c39c65  core/hooks/dirigent_herdr_abnahme.py
- blob:d8276b723bc523eb208e62e8095b91a5b508fe25  core/hooks/dirigent_herdr_limit.py
- blob:dc0a1b05cef606619718acf7d6aaf44734aa03d4  core/hooks/dirigent_herdr_plaetze.py
- fp:8f7a3cc150f87f035f4263baf03a902d01c852953995e978a3b0eacf2d71573a  core/hooks/dirigent_herdr.py
- fp:b36d0556e4389c43fc09e079a30785396d38a623115855d7f599f90d2e0b5f12  core/hooks/dirigent_herdr_abnahme.py
- fp:91932fd5c4c1e589c9e93efef81a77a309ed309889da6924adabd3ccb1fb1976  core/hooks/dirigent_herdr_limit.py
- fp:f84ba3e1a5252229dced84be349e15ac9f964ed0d68bd6b03f76daff3269afc9  core/hooks/dirigent_herdr_plaetze.py

## Freigabe trotz AMBIGUOUS

PO hat am 2026-12-18 ausdrücklich angenommen: einziger offener Punkt F001 ist behoben und per Test belegt, Vollsuite grün (7418 bestanden)

(workflow.py override-ambiguous, 2026-12-18T10:03:44)

## Geprüfte Dateien

- sha256:d47cc484cfede11193bc41a009f730fa47782355cfe7ac433cdafa39a82609b5  core/hooks/dirigent_herdr.py
- sha256:407992c5bb9c4090317ca75c5ef76babb55c2587a5c9ebb4af4ac7fd2c295a53  core/hooks/dirigent_herdr_abnahme.py
- sha256:85f810614a62a16815893143c10c9493753ee691b40d10f1498b031224b91db1  core/hooks/dirigent_herdr_limit.py
- sha256:c3f18e0aaf9bf498c7725421c32f4e9cf71031dacc160057233418f7da2cde93  core/hooks/dirigent_herdr_plaetze.py

## Prüfbasis

- base: 93f4e38bdc57e94bf852c57d5854eaaf927abf0d
- blob:2ed912e700d5a2b8310ba3d877386017127f4bf8  core/hooks/dirigent_herdr.py
- blob:cf47d1ce562434a854bd76d67c57101285c39c65  core/hooks/dirigent_herdr_abnahme.py
- blob:d8276b723bc523eb208e62e8095b91a5b508fe25  core/hooks/dirigent_herdr_limit.py
- blob:dc0a1b05cef606619718acf7d6aaf44734aa03d4  core/hooks/dirigent_herdr_plaetze.py
- fp:8f7a3cc150f87f035f4263baf03a902d01c852953995e978a3b0eacf2d71573a  core/hooks/dirigent_herdr.py
- fp:b36d0556e4389c43fc09e079a30785396d38a623115855d7f599f90d2e0b5f12  core/hooks/dirigent_herdr_abnahme.py
- fp:91932fd5c4c1e589c9e93efef81a77a309ed309889da6924adabd3ccb1fb1976  core/hooks/dirigent_herdr_limit.py
- fp:f84ba3e1a5252229dced84be349e15ac9f964ed0d68bd6b03f76daff3269afc9  core/hooks/dirigent_herdr_plaetze.py
