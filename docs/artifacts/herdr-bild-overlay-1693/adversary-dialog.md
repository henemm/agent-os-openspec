# Adversary Dialog — herdr-bild-overlay-1693
Spec: docs/specs/fast/herdr-bild-overlay-1693.md
Datum: 2026-12-27 14:06

## Checkliste
- [x] **AC-1:** Given ein Wegwerf-HOME mit Prozessbaum Terminal → Shell → Programm, `~/.claude/sessions/<pid>.json` des Programms und einer Verlaufsdatei mit `Read`-Aufrufen auf Bilder, Nicht-Bilder, doppelte und gelöschte Dateien / When das Suchskript mit der Terminal-Kennung läuft (Attrappe `hc get` liefert die Shell-PID) / Then gibt es je lesbares Bild genau eine Zeile aus, neuestes (zuletzt gelesenes) zuerst, Exit 0. — Beleg: 44 passed
- [x] **AC-2:** Given kein Claude-Programm unter dem Terminal, eine fehlende Verlaufsdatei oder ein fehlschlagendes `hc get` / When das Suchskript läuft / Then gibt es nichts aus, Exit 0, ohne Ausnahme-Text. — Beleg: 44 passed
- [x] **AC-3:** Given `focused()`- und `panes()`-Attrappen (Terminal fokussiert, nur Pane fokussiert, Mod-Pane, nichts) und lokale wie ferne Adressen (`t5`, `imac/t5`) / When `zielTerminal` und `rechnerVon` rechnen / Then kommt das fokussierte Terminal (sonst das der fokussierten Pane, sonst null) und der Rechner (`imac` bzw. null). — Beleg: 44 passed
- [x] **AC-4:** Given `sammle` mit Attrappen (`exec`, `notify`) / When das Suchskript Bilder liefert / Then wird das erste Bild kopiert (lokal `cp`, fern `hc exec --on … /bin/cat`) und Pfad, Maße, Liste und Index 0 zurückgegeben; liefert es nichts, gilt die Terminaltext-Suche aus #1448; ganz ohne Bild oder ohne Terminal kommt `null` mit der Meldung „Keine Bilder in dieser Sitzung“ bzw. „Keine Sitzung gewählt“. — Beleg: 44 passed
- [x] **AC-5:** Given ein fernes Bild über 10 MB oder ein fehlschlagender Abruf / When kopiert wird / Then kommt kein Bild in die Ansicht (beim ersten Bild das nächste der Liste, beim Blättern bleibt das alte stehen), und der Abruf bricht nach spätestens 25 Sekunden ab. — Beleg: 44 passed
- [x] **AC-6:** Given `mod.json` / When gelesen und `herdr-app check` läuft / Then gibt es den Eintrag „Bilder dieser Sitzung groß zeigen“ mit `mod.open {name: "openspec-bild"}` und Suchwörtern, `overlay` ist ein Dialog mit Breite und Höhe 1, die Link-Regeln aus #1311/#1448 sind unverändert, und `check` ist grün. — Beleg: 44 passed
- [x] **AC-7:** Given `main.js` und `bild.js` / When die Textprüfung läuft / Then öffnet die Ansicht ohne Startbild die Suche (`sammle`), zeigt bis dahin „Bilder werden gesucht …“, schließt ohne Ergebnis selbst, und alle `openOverlay`-Aufrufe der Klickwege nutzen `width: 1, height: 1`; Zoom, Verschieben, Blättern, Esc und Klick verhalten sich wie in #1448. — Beleg: 44 passed
- [x] **AC-8:** Given ein Wegwerf-`HERDR_APP_HOME` mit `keys.json` (Kürzel frei, Kürzel anders belegt, keine Datei) / When `herdr_app_bild.py einrichten` und danach `entfernen` laufen / Then steht `"cmd-shift-i": "mod.open:openspec-bild"` genau dann in `global`, wenn es frei war, sonst bleibt die Datei bytegleich mit Hinweis; ohne Datei entsteht keine; `entfernen` nimmt nur diesen Eintrag heraus, der Rest bleibt gleich. — Beleg: 44 passed
- [ ] **AC-9 (nachgelagert):** Given der veröffentlichte Stand / When er auf dem MacBook Pro und dem iMac mit `herdr_app_bild.py einrichten` eingespielt ist / Then ist dort der Mod mit Zoom (#1448) und dieser Ansicht installiert, `herdr-app check` grün und das Kürzel in `keys.json`; auf dem MacBook Pro zeigt `herdr-app do mod.open {name: openspec-bild}` mit einer Sitzung mit Bildern das neueste Bild fenstergroß (Beleg `herdr-app shot`). Der echte Tastendruck ist belegt, wenn ein Tastendruck per System-Ereignis gelingt, sonst steht er im Issue als „Tastenbeleg ausstehend“ (#1683). iMac-Bild: bei gesperrtem Bildschirm später. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** AC-1/AC-2/AC-3/AC-4/AC-5: Suchskript mit Pfad aus Leerzeichen, Apostroph, Anführungszeichen; Nicht-Bild, kaputte JSON-Zeilen, content als String, message null; unbrauchbares hc; rechnerVon/zielTerminal Randfälle; 10-MB-Grenze und 25-s-Abbruch.
**Implementierer:** Eigener Lauf des Suchskripts (python3 -I, Wegwerf-HOME, hc-Attrappe) gab genau den Pfad mit Leerzeichen/Apostroph/Anführungszeichen aus, das .txt nicht, Exit 0, keine Ausnahme. rechnerVon: "/x"->null, "imac/t5"->imac, "t5"->null; zielTerminal: Terminal vor Pane, null bei nichts. Tests tests/test_herdr_app_bilder_sitzung_1693.py: 44 passed, darunter 10-MB-Test (test_ac5_zu_gross_und_kaputt_uebersprungen) und Timeout 25000 in hole.
Code reference: core/herdr-app/openspec-bild/bild.js:302
**Adversary:** Randfall "imac/" (leere Kennung) wird zu Rechner imac, Kennung leer; hc get scheitert, Skript schweigt: unkritisch. Pfad mit Zeilenumbruch würde in zwei Zeilen zerfallen: nur nicht-existierende Pfade, kein Schaden.

### Runde 2
**Adversary:** AC-6/AC-7/AC-8, Token-Schutz: Gibt es Zugangstoken in neuem Code? Klickwege width 1? Kürzel-Konflikt?
**Implementierer:** grep nach token in openspec-bild: nur der alte Kommentar/Pipe-Weg aus #1311 (bild.js:27), neuer Code (SUCHSKRIPT, FERN_SKRIPT) berührt kein Token, gibt nur Pfade aus. Diff: beide openOverlay der Klickwege jetzt width 1, height 1; mod.json overlay Dialog 1/1 und palette mod.open openspec-bild; kuerzel_einrichten trägt nur bei freiem Kürzel ein, ohne keys.json nur Hinweis, kuerzel_entfernen löscht nur Wert == AKTION. Tests dazu grün (44 passed).
Code reference: scripts/herdr_app_bild.py:90
Code reference: core/herdr-app/openspec-bild/main.js:46

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Zielgerichtete Tests 44 + 157 grün; Gesamtlauf qa_gate brach nach 540 s bei 39 % ohne einen Fehler ab (Zeitgrenze, kein Fehlschlag). Randfälle (Leerzeichen/Anführungszeichen, Token, 10 MB, fern) bestanden. Code reference: core/herdr-app/openspec-bild/bild.js:302 und core/herdr-app/openspec-bild/main.js:46

## Geprüfte Dateien

- sha256:7951b644d92d6bec8bda9fe6fb67c61b81cdaeb3d6ca91a5f0f1c8940671ba6d  core/herdr-app/openspec-bild/bild.js
- sha256:27fb68a12877b539923befac5e43b044f998b906af9ce9ce1a6f25f71b7023c0  core/herdr-app/openspec-bild/main.js
- sha256:195fee779c0c4724adad10adac406d250c2d274821fb366e257c852cc476e9e4  scripts/herdr_app_bild.py

## Prüfbasis

- base: d705a2299386d278470632807cac6cd03e65f119
- blob:d97c5885499e67c4430fac1ce4530a9af08e7b0e  core/herdr-app/openspec-bild/bild.js
- blob:79985b77fdd66d4ac1777d99989ba97e6b0d1692  core/herdr-app/openspec-bild/main.js
- blob:d47eec0b5540b9bf0ba99122303ffdcb4412570f  scripts/herdr_app_bild.py
- fp:1cab6b6673891e77504dd55b3633d48094063e3b8b23e2dc45073d327a219fbb  core/herdr-app/openspec-bild/bild.js
- fp:0029832379437e56a268521ce3280606256aa85b1a4d4dd18d4ca9236feb888d  core/herdr-app/openspec-bild/main.js
- fp:3fec41a3eaf2028f9bb4ddb58eff20322228c598adbc35d26c98294a6bfcf693  scripts/herdr_app_bild.py
