# Adversary Dialog — herdr-bildansicht-1311
Spec: docs/specs/fast/herdr-app-bildansicht-1311.md
Datum: 2026-12-20 06:18

## Checkliste
- [x] **AC-1:** Given Links der Form `https://github.com/user-attachments/assets/<id>`, `https://private-user-images.githubusercontent.com/…` und `https://github.com/<owner>/<repo>/assets/…` / When die Link-Regeln in `mod.json` und `istBild` geprüft werden / Then treffen alle drei; andere Adressen (Issue-Seite, andere Hosts, `githubusercontent.com` ohne `private-user-images`, ähnlich klingende Hosts) treffen nicht.
- [x] **AC-2:** Given ein Bild-Link / When das Ladekommando läuft (mit Attrappen für `gh`, `curl`, `sips`) / Then liegt das Bild im Zwischenspeicher unter einem festen, aus der Adresse abgeleiteten Dateinamen, die Maße werden ausgegeben, und das Zugangstoken taucht weder in der Ausgabe noch in einer Datei noch in den Argumenten auf; ein zweiter Aufruf lädt nicht erneut.
- [x] **AC-3:** Given `curl` oder `gh` scheitert / When das Ladekommando läuft / Then endet es mit Fehlercode und hinterlässt keine halbe Datei im Zwischenspeicher (Browser-Rückfall im Mod).
- [x] **AC-4:** Given Bildmaße und Fensterfläche / When `passt` rechnet / Then wird das Bild nie größer als seine Pixelmaße und nie größer als die Fläche, das Seitenverhältnis bleibt; ohne Fläche oder Maße ein sicherer Wert.
- [x] **AC-5:** Given `link.js` / When `herdr-app check` und die Textprüfung laufen / Then exportiert es `handleLink`; bei Nicht-Treffer, Lade- oder Maßfehler gibt es `"pass"` (Browser) samt Meldung, sonst öffnet es den Dialog `openspec-bild` und gibt `"handled"`; `main.js` schließt mit Esc und Klick.
- [x] **AC-6:** Given das Einrichtskript gegen einen Wegwerf-Ordner / When `einrichten` und `entfernen` laufen / Then wird der Mod kopiert und in `link_handlers` eines vorhandenen persönlichen Layouts ergänzt (einmalig), `entfernen` nimmt beides zurück; ein fremder gleichnamiger Ordner wird nicht überschrieben.

## Dialog

### Runde 1
**Adversary:** Tests 48 passed (tests/test_herdr_app_bild_1311.py). Eigene Proben: Regeln gegen 12 Adressen (Nachsilbe-Host .evil.com, http, Leerzeichen, Zeilenumbruch, Pfad ohne Ziffern) korrekt; Shell-Injektion ($(), Backticks, Semikolon, Leerzeichen in der Adresse) mit Attrappen: kein PWNED, Adresse nur als Argument nach `--`; Token nur in der Pipe (STDIN der Attrappe), nicht in Argumenten/Ausgabe/Zwischenspeicher; Nicht-github.com-Host ohne Kopfzeile; curl-Fehler: Code 1, Zwischenspeicher leer; Wiederholung ohne neuen curl-Aufruf; einrichten/entfernen gegen Wegwerf-Ordner (kaputtes JSON, Nicht-Objekt, fremder Ordner, doppeltes Einrichten).

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-bild/bild.js:3
  Evidence: REGELN buchstabengleich mit mod.json:4-6; Probe: Treffer nur fuer die drei Formen, evil-Host, http, Schraegstrich-Ende, Zeilenumbruch treffen nicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-bild/bild.js:29
  Evidence: Token nur per printf-Pipe an `curl -H @-` (Zeile 39), Name aus Adresse ohne Abfrage (Zeile 21), `-s`-Pruefung Zeile 32 verhindert Neuladen; Probe bestaetigt. curl entfernt eigene Authorization-Kopfzeile bei Host-Wechsel (curl >= 7.58).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-bild/bild.js:33
  Evidence: mktemp + trap EXIT rm, mv erst nach -s-Pruefung (Zeile 43); Probe mit curl-Fehler: Code 1, Ordner leer.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-bild/bild.js:67
  Evidence: min(1, Flaeche/Mass), Rundung; Proben (100x50 in 1000: 100x50; 2000x1000 in 500: 500x250; ungueltig: 0x0).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-bild/link.js:6
  Evidence: handleLink delegiert an behandle (bild.js:78): pass bei Nicht-Treffer, bei Fehler mit notify, sonst openOverlay + "handled".
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-bild/main.js:24
  Evidence: on_key_down escape (Zeile 28) und on_click (Zeile 29) rufen closeOverlay; Dialog-Aufruf mit mod "openspec-bild" passt zu mod.json. Laufende App auf Linux nicht pruefbar: nur Hinweis.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/herdr_app_bild.py:65
  Evidence: Marker-Pruefung gegen fremden Ordner (Zeile 68), Idempotenz (Zeile 78), entfernen nimmt Eintrag und Ordner zurueck; kaputte Layouts unberuehrt.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: scripts/herdr_app_bild.py:76
  Description: Ist `link_handlers` in einem Layout kein Array (z. B. "x"), wird es beim Einrichten still durch eine neue Liste ersetzt. Enthaelt ein Layout schon vor dem Einrichten genau ["openspec-bild"], loescht `entfernen` den ganzen Schluessel `link_handlers` (Probe: d.json wurde `{}`).
  Spec requirement: AC-6 — entfernen nimmt zurueck, fremde Layouts nicht beschaedigen
  Conflict: Rueckbau stellt den Ausgangszustand in diesen Randfaellen nicht her; Praxisrelevanz gering.
  Remediation: Nicht-Liste unveraendert lassen und Hinweis ausgeben.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-bild/bild.js:34
  Description: Bei hartem Abbruch (SIGKILL durch exec-Zeitgrenze) laeuft der EXIT-Trap nicht; `.laden.XXXXXX` bleibt im Zwischenspeicher. Es ist kein Bild unter dem festen Namen, also keine halbe Bilddatei, aber Abfall.
  Spec requirement: AC-3 — keine halbe Datei im Zwischenspeicher
  Conflict: Nur Restdatei mit Punktname, kein Fehlverhalten der Ansicht.
  Remediation: Beim Start `.laden.*` aelter als 1 Tag loeschen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-bild/bild.js:67
  Description: Extremes Seitenverhaeltnis (Bild 1x1000, Flaeche 1x1) liefert {breite 0, hoehe 1}; main.js:131 blendet das Bild dann aus (m.breite > 0). Ausserdem: Python-`$` trifft vor einem Schluss-Zeilenumbruch (JS/Rust nicht), betrifft nur Python-Gegenprobe der Regeln.
  Spec requirement: AC-4 — sicherer Wert
  Conflict: Unsichtbarer Dialog statt kleinstem Bild; unrealistisch.
  Remediation: Mindestens 1 Pixel.

### Runde 2
**Adversary:** Nachgefragt: Token-Weiterleitung (curl entfernt benutzerdefinierte Authorization bei Host-Wechsel, nur mit --location-trusted nicht), Parallelaufruf (mktemp einmalig, mv atomar), Rueckfall bei sips-Fehler (Datei wird geloescht, Code 1). Nichts weiter gefunden; keine Funde ueber LOW.
**Implementierer:** keine Antwort noetig.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Tests: 48 passed, 0 failed, 0 uebersprungen. Funde F001 bis F003 nur LOW. Laufende Herdr-App (main.js/link.js gegen echte API) auf Linux nicht verifizierbar: Hinweis, nicht BROKEN.

## Geprüfte Dateien

- sha256:760fc5736bf7b10595b22cb981ccac6bafe4e58f7689d4d261a88c9e3f08702d  core/herdr-app/openspec-bild/bild.js
- sha256:cee9b0c873129061d11c73f010337e4e3196d18f968255dc03f6839514610805  core/herdr-app/openspec-bild/link.js
- sha256:c8b797ee63c12b047d51c3bf074409c969f1fc77c07d8856c0674e5d36810312  core/herdr-app/openspec-bild/main.js
- sha256:646419c19805733e9d3aa24d3a6d31741b31608cf35e6d226991fa2af7a89d45  scripts/herdr_app_bild.py

## Prüfbasis

- base: a04f598cb57582e5b89bdd839f2bb3c5ff9d40ae
- blob:ed74ee91db8d4b3ea8d241fb663f46ca10f5d0c9  core/herdr-app/openspec-bild/bild.js
- blob:3beca366023044c5d903db0a5ccce1e4b7b500a2  core/herdr-app/openspec-bild/link.js
- blob:c306102b188e72aac9f9875c3632870f81381819  core/herdr-app/openspec-bild/main.js
- blob:3ba9bad1ec76d5077954b8d8bfd4f15dd4779d2e  scripts/herdr_app_bild.py
- fp:cb77a2861928f50eacef3f1ce75405419e29d2fb2dcad47b488da13b6c4e8d78  core/herdr-app/openspec-bild/bild.js
- fp:6df325dd81f64fa25cf120ed0e441a25e0340f2e81e4f9b886f8f68823d7318c  core/herdr-app/openspec-bild/link.js
- fp:93bab36b6550a72c5c60e11723f1423c5fdcd8d00e901ba76993223d79cdfedb  core/herdr-app/openspec-bild/main.js
- fp:272f1ca1fddf9e668698ff8472019aa3bf0cac6b4b099fb4b159fd2e99411382  scripts/herdr_app_bild.py

## Geprüfte Dateien

- sha256:760fc5736bf7b10595b22cb981ccac6bafe4e58f7689d4d261a88c9e3f08702d  core/herdr-app/openspec-bild/bild.js
- sha256:cee9b0c873129061d11c73f010337e4e3196d18f968255dc03f6839514610805  core/herdr-app/openspec-bild/link.js
- sha256:c8b797ee63c12b047d51c3bf074409c969f1fc77c07d8856c0674e5d36810312  core/herdr-app/openspec-bild/main.js
- sha256:646419c19805733e9d3aa24d3a6d31741b31608cf35e6d226991fa2af7a89d45  scripts/herdr_app_bild.py

## Prüfbasis

- base: 6387a58e115f6b2b412e49fefe04fc7238a0039d
- blob:ed74ee91db8d4b3ea8d241fb663f46ca10f5d0c9  core/herdr-app/openspec-bild/bild.js
- blob:3beca366023044c5d903db0a5ccce1e4b7b500a2  core/herdr-app/openspec-bild/link.js
- blob:c306102b188e72aac9f9875c3632870f81381819  core/herdr-app/openspec-bild/main.js
- blob:3ba9bad1ec76d5077954b8d8bfd4f15dd4779d2e  scripts/herdr_app_bild.py
- fp:cb77a2861928f50eacef3f1ce75405419e29d2fb2dcad47b488da13b6c4e8d78  core/herdr-app/openspec-bild/bild.js
- fp:6df325dd81f64fa25cf120ed0e441a25e0340f2e81e4f9b886f8f68823d7318c  core/herdr-app/openspec-bild/link.js
- fp:93bab36b6550a72c5c60e11723f1423c5fdcd8d00e901ba76993223d79cdfedb  core/herdr-app/openspec-bild/main.js
- fp:272f1ca1fddf9e668698ff8472019aa3bf0cac6b4b099fb4b159fd2e99411382  scripts/herdr_app_bild.py
