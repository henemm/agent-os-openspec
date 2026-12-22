# Adversary Dialog — leitstand-selbststart-1381
Spec: docs/specs/issue-1381-leitstand-selbststart.md
Datum: 2026-12-22 08:55

## Checkliste
- [x] **AC-1:** Given kein Leitstand des Projekts läuft auf eigenem Rechner oder in der Rechnerliste / When `sicherstellen` aufgerufen wird / Then wird genau ein Leitstand per `hc run --bg --no-parent --keep` gestartet und `ERGEBNIS=gestartet` ausgegeben.
- [x] **AC-2:** Given ein Leitstand des Projekts existiert, auch im Zustand blocked oder mit Rolle ohne Projektlabel und passendem Arbeitsordner / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet und `ERGEBNIS=vorhanden` ausgegeben.
- [x] **AC-3:** Given nur der Leitstand eines anderen Projekts läuft / When `sicherstellen` für dieses Projekt aufgerufen wird / Then wird ein neuer Leitstand gestartet.
- [x] **AC-4:** Given der Leitstand des Projekts läuft auf einem anderen Rechner der Liste / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet.
- [x] **AC-5:** Given ein Rechner der Liste ist nicht erreichbar / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet, `ERGEBNIS=nicht-erreichbar` ausgegeben und der Grund geloggt.
- [x] **AC-6:** Given zwei gleichzeitige Aufrufe für dasselbe Projekt / When beide den Claim versuchen / Then startet genau einer, der andere meldet `anderer-startet`.
- [x] **AC-7:** Given ein Claim ist älter als 120 s / When `sicherstellen` aufgerufen wird / Then gilt er als verwaist, wird übernommen und der Start läuft.
- [x] **AC-8:** Given für das Projekt lief vor weniger als 60 s eine Prüfung auf dem eigenen Rechner / When der Hook erneut auslöst / Then findet keine weitere Prüfung statt (Entprellung).
- [x] **AC-9:** Given der Stop-Hook einer Sitzung / When sie wartet und selbst kein Leitstand ist / Then ruft er `leitstand_start.py sicherstellen` losgelöst auf; bei einer Leitstand-Sitzung, bei `OPENSPEC_LEITSTAND_SELBSTSTART=0`, bei `framework_disabled()` und im Druckmodus ruft er nichts auf; Exit 0, keine Ausgabe.
- [x] **AC-10:** Given die Ortsabfrage liefert keinen Ort oder `ZIEL=keins`, oder die Agent-JSON fehlt auf dem Ziel / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet und der Grund geloggt (`kein-ort` bzw. `fehler`).
- [x] **AC-11:** Given ein Start / When der Befehl gebaut wird / Then enthält er `--bg`, `openspec.rolle=leitstand` und `openspec.projekt=<repo>`, und weder `herdr-app` noch `space.new`.
- [x] **AC-12:** Given jede Entscheidung von `sicherstellen` / When sie fällt / Then steht in `selbststart.log` genau eine Zeile mit Zeit, Projekt und Ergebnis.
- [x] **AC-13:** Given Anleitung und Agent-Definition / When sie gelesen werden / Then nennt `docs/bedienung.md` (Leitstand je Projekt) den Selbststart samt Schalter, und `core/agents/leitstand.md` weist darauf hin, dass der Leitstand automatisch gestartet sein kann.
- [x] **AC-14:** Given ein Wegwerf-Projekt in einem Temp-Ordner auf dem MacBook Pro / When `sicherstellen` real läuft, ohne Fenster und ohne Tasten / Then belegen Log und `hc ls --label` genau einen gestarteten Leitstand, ein zweiter Aufruf meldet `vorhanden`, und der Echtlauf stoppt nur sein eigenes Terminal.

## Dialog

### Runde 1
**Adversary:** BROKEN. F001 HIGH: der Hook übergab das Projekt normalisiert (agent_os_openspec); `sitzung-starten.sh --ort agent_os_openspec` liefert "Unbekanntes Projekt", `--ort agent-os-openspec` kennt es. Folge: für Projekte mit Bindestrich nie ein Start (Code reference: core/hooks/herdr_needs_you.py:425, core/hooks/leitstand_warten.py:147, core/hooks/leitstand_start.py:134). F002 LOW: Claim-Übernahme nicht atomar (core/hooks/leitstand_start.py:51). F003 LOW: Claim-Freigabe im finally ohne Schutz (core/hooks/leitstand_start.py:169). F004 LOW: Entprellstempel vor der Prüfung, entprellter Aufruf ohne Logzeile, laut Spec zulässig. AC-1 bis AC-13 CONFIRMED (Code reference: core/hooks/leitstand_start.py:147, :93, :118, :34, :128, :83, :187; core/hooks/herdr_needs_you.py:414). Tests 23 passed, 1 skipped.
**Implementierer:** F001 behoben: `repo_ordner(cwd)` liefert den echten Ordnernamen, Normalisierung nur beim Vergleich; F002: Übernahme per os.rename; F003: Freigabe in try/except; F004 bewusst unverändert. Neue Tests: test_hook_uebergibt_echten_ordnernamen, test_echter_name_ortsabfrage_und_vergleich. AC-14: Echtlauf auf dem MacBook Pro belegt (Log: wegwerf_selbststart_dda7d98d gestartet, danach vorhanden; nur das eigene Wegwerf-Terminal beendet; danach kein Terminal mit wegwerf-Label).

### Runde 2
**Adversary:** VERIFIED (enge Nachprüfung). F001: Code reference: core/hooks/herdr_needs_you.py:414 und :430; repo_ordner liefert agent-os-openspec für Worktree- und Normalpfad, ungültige Namen (Leerzeichen, Shell-Zeichen) werden von RECHNER_RE abgewiesen (core/hooks/leitstand_start.py:228). F002: Code reference: core/hooks/leitstand_start.py:34; 150 Runden mit 4 parallelen Prozessen, 0 Doppelte. F003: Code reference: core/hooks/leitstand_start.py:149. Tests 26 passed, 1 skipped. Hinweis N1 (LOW, µs-Fenster, akzeptiert).
**Implementierer:** keine weiteren Änderungen.

## Belege
Code reference: core/hooks/herdr_needs_you.py:414
Code reference: core/hooks/herdr_needs_you.py:430
Code reference: core/hooks/leitstand_start.py:34
Code reference: core/hooks/leitstand_start.py:149
Code reference: core/hooks/leitstand_start.py:228

## Verdict
**VERIFIED**
Offene Punkte: 0 / 14

## Geprüfte Dateien

- sha256:8654903c931effb34a900af0f9bfe37ee94aea329c8e11dcaeba9226fdb2033c  core/hooks/herdr_needs_you.py
- sha256:f9e3e0f63cb14e12af1b8f1a270c3e9521234405800b2dffdc9ad41b86c4e763  core/hooks/leitstand_start.py

## Prüfbasis

- base: fa912cea4d62e6c71f64185d26a56a0fb2d8e4e8
- blob:ff743cbc8c816dca3903ca8aae68dec2a8002bfb  core/hooks/herdr_needs_you.py
- blob:df07e7fb9f01577060a59d1d7a759a8b626eeb73  core/hooks/leitstand_start.py
- fp:aecb598b19112d478568f13bd45328a975254e981f5f0c140eda64f3c1c313ae  core/hooks/herdr_needs_you.py
- fp:51e2cdf4014b6aa6e04c613703a39f8627e4de369bd14d1d78f5a8ae15c522b2  core/hooks/leitstand_start.py

## Geprüfte Dateien

- sha256:8654903c931effb34a900af0f9bfe37ee94aea329c8e11dcaeba9226fdb2033c  core/hooks/herdr_needs_you.py
- sha256:f9e3e0f63cb14e12af1b8f1a270c3e9521234405800b2dffdc9ad41b86c4e763  core/hooks/leitstand_start.py

## Prüfbasis

- base: fa912cea4d62e6c71f64185d26a56a0fb2d8e4e8
- blob:ff743cbc8c816dca3903ca8aae68dec2a8002bfb  core/hooks/herdr_needs_you.py
- blob:df07e7fb9f01577060a59d1d7a759a8b626eeb73  core/hooks/leitstand_start.py
- fp:aecb598b19112d478568f13bd45328a975254e981f5f0c140eda64f3c1c313ae  core/hooks/herdr_needs_you.py
- fp:51e2cdf4014b6aa6e04c613703a39f8627e4de369bd14d1d78f5a8ae15c522b2  core/hooks/leitstand_start.py

## Geprüfte Dateien

- sha256:8654903c931effb34a900af0f9bfe37ee94aea329c8e11dcaeba9226fdb2033c  core/hooks/herdr_needs_you.py
- sha256:f9e3e0f63cb14e12af1b8f1a270c3e9521234405800b2dffdc9ad41b86c4e763  core/hooks/leitstand_start.py

## Prüfbasis

- base: fa912cea4d62e6c71f64185d26a56a0fb2d8e4e8
- blob:ff743cbc8c816dca3903ca8aae68dec2a8002bfb  core/hooks/herdr_needs_you.py
- blob:df07e7fb9f01577060a59d1d7a759a8b626eeb73  core/hooks/leitstand_start.py
- fp:aecb598b19112d478568f13bd45328a975254e981f5f0c140eda64f3c1c313ae  core/hooks/herdr_needs_you.py
- fp:51e2cdf4014b6aa6e04c613703a39f8627e4de369bd14d1d78f5a8ae15c522b2  core/hooks/leitstand_start.py
