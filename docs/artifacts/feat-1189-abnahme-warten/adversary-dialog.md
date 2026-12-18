# Adversary Dialog — feat-1189-abnahme-warten
Spec: docs/specs/fast/abnahme-warten-1189.md
Datum: 2026-12-18 18:37

## Checkliste
- [x] **AC-1:** Given eine Prüfung mit Startmarke und danach ein Kommentar eines Autors mit Schreibrecht, dessen erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` lautet / When `jetzt` vor diesem Zeitpunkt liegt / Then ist der Stand `wartet`: kein neuer Start, keine Meldung „ohne Ergebnis“ und keine Meldung „keine Aufgabe startbar“.
- [x] **AC-2:** Given derselbe Kommentar / When `jetzt` auf oder nach dem Zeitpunkt liegt und kein Urteil folgt / Then ist der Stand `pruefen`: der Dirigent schreibt eine neue Startmarke und startet eine frische Prüfsitzung ohne Handarbeit; der alte Warte-Kommentar zählt danach nicht mehr.
- [x] **AC-3:** Given Stand `wartet` und eine noch lebende, ruhende Prüfsitzung / When die Runde läuft / Then wird sie als „Urteil liegt vor“ beendet; eine nicht ruhende Sitzung bleibt unberührt.
- [x] **AC-4:** Given ein Kommentar `Abnahme: warten bis …` von einem Autor ohne Schreibrecht, mit Zeit ohne Zone oder mit unlesbarer Zeit / When die Runde läuft / Then wird er ignoriert (Stand wie ohne Kommentar: „ohne Ergebnis“ nach 30 Minuten).
- [x] **AC-5:** Given ein Urteil `Abnahme: erreicht` oder `nicht erreicht` nach der Startmarke / When zugleich ein Warte-Kommentar existiert / Then gilt das Urteil, nicht das Warten.
- [x] **AC-6:** Given der Auftrag der Prüfsitzung / When `dha.auftrag` ihn baut / Then enthält er die Option: Ist der Nachweis erst ab einem Zeitpunkt möglich, als erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` kommentieren statt eines Urteils; `da.auftrag_text` selbst bleibt unverändert.
- [x] **AC-7:** Given Stand `wartet` / When der Lagebericht entsteht / Then zählt die Aufgabe als offen (das Epic endet nicht), und es erscheint ein Hinweis „Abnahme von #N wartet bis <Zeit>“ unter den Gründen, nicht unter „Needs you“.

## Dialog

### Runde 1
**Adversary:** Suite `tests/test_dirigent_herdr_1152.py`: 42 passed. Eigene Probeläufe gegen `_auswerten` (Startmarke 200, Warte-Kommentar 300): Zeit exakt gleich -> `pruefen`; 1 s davor -> `wartet`; Zone `Z` -> `wartet`; nur Datum / `nan` / Kleinschreibung -> ignoriert (`laeuft`); Mehrzeiler (Grund in Zeile 2) -> `wartet`; Warte-Kommentar vor der Startmarke -> ignoriert; Urteil vor oder nach dem Warte-Kommentar -> Urteil gilt (`laeuft` mit Wert), nie `wartet`; zwei Warte-Kommentare -> der jüngste gilt; neue Startmarke nach Warte-Kommentar -> Warten zählt nicht mehr; Jahr 0001 / 9999 mit Zone -> kein Absturz.
**Implementierer:** Code: `core/hooks/dirigent_herdr_abnahme.py:72-95` (`_warten_bis`), `:116-119` (Stand), `:128` (`jetzt` durchgereicht), `:165-171` (Lage mit `bis`).

### Runde 2
**Adversary:** Wirkung auf Runde und Epic: `_sitzungen` (`dirigent_herdr_abnahme.py:195-197`) beendet nur eine ruhende Sitzung als „Urteil liegt vor“, eine nicht ruhende bleibt (None). `_gruende` (`:250`) schreibt den Hinweis in `abnahme_gruende`, nicht in „Needs you“; `dirigent_herdr.py:277` und `:252-253` zählen `wartet` als offen. Kein weiterer Ort in `core/hooks` wertet `abnahme` mit `pruefen`/`laeuft` aus (grep). `_wiederoeffnen` (`:211`) greift nur bei `laeuft` + `nicht_erreicht`, also nie bei `wartet`. Neustart ohne Zustand: Stand kommt nur aus Kommentaren, `wartet` wird nie in `abnahme_fest` abgelegt (`:176-179`). Version 4.78.0, CHANGELOG und docs vorhanden. Rest: `docs/dirigent.md:230` sagt weiter „Noch nicht enthalten: ... Nachweis erst ab einem Zeitpunkt (#1189)“.
**Implementierer:** Keine Gegenrede.

### Findings
Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/dirigent_herdr_abnahme.py:72
  Description: Kein Höchstzeitraum: ein Warte-Kommentar mit Zeitpunkt in ferner Zukunft (z. B. 2099) hält die Aufgabe und das Epic unbegrenzt offen, ohne Meldung unter „Needs you“.
  Spec requirement: AC-1 / AC-7 — Warten ist gewollt, Spec nennt keine Obergrenze
  Conflict: Nur Beobachtung, kein Verstoß; Spec verwirft ausdrücklich eine feste Wartefrist.
  Remediation: Optional später; Schreibrecht-Autor trägt die Verantwortung.

Finding:
  ID: F002
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/dirigent_herdr.py:277
  Description: `docs/dirigent.md:230` nennt #1189 weiter unter „Noch nicht enthalten“, obwohl die Funktion jetzt da ist (Doku widerspricht sich mit Zeile 197).
  Spec requirement: Definition of Done — docs/dirigent.md beschreibt das Verhalten
  Conflict: Veralteter Satz in der Doku.
  Remediation: „, Nachweis erst ab einem Zeitpunkt (#1189)“ aus Zeile 230 streichen.

## Bestätigungen
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_herdr_abnahme.py:119
  Evidence: vor dem Zeitpunkt `wartet`; `dirigent_herdr.py:252` verhindert „keine Aufgabe startbar“; Start nur bei `pruefen` (`:279`).
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_herdr_abnahme.py:119
  Evidence: `jetzt < bis` ist strikt, bei Gleichheit `pruefen`; neue Startmarke macht den alten Kommentar wirkungslos (Probe).
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_herdr_abnahme.py:195
  Evidence: `wartet` + ruhig -> „Urteil liegt vor“, sonst None.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_herdr_abnahme.py:80
  Evidence: Rolle, Zone (`tzinfo is not None`) und Lesbarkeit werden geprüft; Proben: Datum, nan, Kleinschreibung ignoriert.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_herdr_abnahme.py:115
  Evidence: `warten = None if wert else ...`; Probe mit Urteil vor und nach dem Warte-Kommentar.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_herdr_abnahme.py:46
  Evidence: `auftrag` hängt die Option an `da.auftrag_text(...)` an; `da` unverändert (git diff).
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_herdr.py:252
  Evidence: `leer` und `fertig` (`:277`) zählen `wartet` als offen; Hinweis in `_gruende` (`dirigent_herdr_abnahme.py:250`).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Tests: 42 passed, 0 failed, 0 übersprungen (Dirigent-Datei); Gesamtlauf nicht wiederholt, da vom Auftrag nicht verlangt.

## Geprüfte Dateien

- sha256:61fdfb1ed0d8e9be011d96acacb4559a4c5fa61fbaed8d1fac8b508a5903428a  core/hooks/dirigent_herdr.py
- sha256:7b7707385a902897e99b000adbed5d5a603ce69688fcdaa846a6dc7ca3fc80f9  core/hooks/dirigent_herdr_abnahme.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:4f76e3255e828cc47d1bfe9e2f3eb1a2eff8b3a5  core/hooks/dirigent_herdr.py
- blob:223c649cc1b9309d918d659a6ebce4298ac228d4  core/hooks/dirigent_herdr_abnahme.py
- fp:5c9bf9f0b07adc34b339ef8ac866d0e8eadd05f7954c1762e4e6588bea8d4b4b  core/hooks/dirigent_herdr.py
- fp:aea9137de0a18a3d6c625197115f10d47c4a981ffd537d462147d7af9d2529ee  core/hooks/dirigent_herdr_abnahme.py

## Geprüfte Dateien

- sha256:61fdfb1ed0d8e9be011d96acacb4559a4c5fa61fbaed8d1fac8b508a5903428a  core/hooks/dirigent_herdr.py
- sha256:7b7707385a902897e99b000adbed5d5a603ce69688fcdaa846a6dc7ca3fc80f9  core/hooks/dirigent_herdr_abnahme.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:4f76e3255e828cc47d1bfe9e2f3eb1a2eff8b3a5  core/hooks/dirigent_herdr.py
- blob:223c649cc1b9309d918d659a6ebce4298ac228d4  core/hooks/dirigent_herdr_abnahme.py
- fp:5c9bf9f0b07adc34b339ef8ac866d0e8eadd05f7954c1762e4e6588bea8d4b4b  core/hooks/dirigent_herdr.py
- fp:aea9137de0a18a3d6c625197115f10d47c4a981ffd537d462147d7af9d2529ee  core/hooks/dirigent_herdr_abnahme.py

## Geprüfte Dateien

- sha256:61fdfb1ed0d8e9be011d96acacb4559a4c5fa61fbaed8d1fac8b508a5903428a  core/hooks/dirigent_herdr.py
- sha256:7b7707385a902897e99b000adbed5d5a603ce69688fcdaa846a6dc7ca3fc80f9  core/hooks/dirigent_herdr_abnahme.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:4f76e3255e828cc47d1bfe9e2f3eb1a2eff8b3a5  core/hooks/dirigent_herdr.py
- blob:223c649cc1b9309d918d659a6ebce4298ac228d4  core/hooks/dirigent_herdr_abnahme.py
- fp:5c9bf9f0b07adc34b339ef8ac866d0e8eadd05f7954c1762e4e6588bea8d4b4b  core/hooks/dirigent_herdr.py
- fp:aea9137de0a18a3d6c625197115f10d47c4a981ffd537d462147d7af9d2529ee  core/hooks/dirigent_herdr_abnahme.py

## Geprüfte Dateien

- sha256:61fdfb1ed0d8e9be011d96acacb4559a4c5fa61fbaed8d1fac8b508a5903428a  core/hooks/dirigent_herdr.py
- sha256:7b7707385a902897e99b000adbed5d5a603ce69688fcdaa846a6dc7ca3fc80f9  core/hooks/dirigent_herdr_abnahme.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:4f76e3255e828cc47d1bfe9e2f3eb1a2eff8b3a5  core/hooks/dirigent_herdr.py
- blob:223c649cc1b9309d918d659a6ebce4298ac228d4  core/hooks/dirigent_herdr_abnahme.py
- fp:5c9bf9f0b07adc34b339ef8ac866d0e8eadd05f7954c1762e4e6588bea8d4b4b  core/hooks/dirigent_herdr.py
- fp:aea9137de0a18a3d6c625197115f10d47c4a981ffd537d462147d7af9d2529ee  core/hooks/dirigent_herdr_abnahme.py
