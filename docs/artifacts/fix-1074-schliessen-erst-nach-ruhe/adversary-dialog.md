# Adversary Dialog — fix-1074-schliessen-erst-nach-ruhe
Spec: docs/specs/fast/fix-1074-schliessen-erst-nach-ruhe.md
Datum: 2026-12-17 22:40

## Checkliste
- [x] **AC-1:** Given eine Sitzung mit Workflow, deren Aufgabe geschlossen ist, und die arbeitet / When der Dienst beliebig viele Läufe ausführt / Then wird ihr Fenster nicht geschlossen, und nach Ende der Arbeit beginnt die Zehn-Minuten-Frist neu.
- [x] **AC-2:** Given eine solche Sitzung mit Hintergrundlauf / When der Dienst auch nach mehr als 600 Sekunden läuft / Then bleibt das Fenster offen.
- [x] **AC-3:** Given eine solche Sitzung mit offener Frage oder Wartevermerk / When der Dienst auch nach mehr als 600 Sekunden läuft / Then bleibt das Fenster offen.
- [x] **AC-4:** Given eine solche Sitzung, die 600 Sekunden ununterbrochen ruht / When der Lauf kommt / Then wird genau dieser Arbeitsbereich einmal geschlossen, ein Protokolleintrag `schliessen` geschrieben und die Registrierung zur Freigabe vorgemerkt.
- [x] **AC-5:** Given das Fenster ist vorgemerkt und der Auftrag inzwischen abgemeldet / When die Sitzung danach 600 Sekunden ruht / Then wird das Fenster trotzdem geschlossen.
- [x] **AC-6:** Given ein vorgemerktes Fenster, dessen Sitzung inzwischen eine andere, offene Aufgabe bearbeitet oder dessen Aufgabe wieder geöffnet wurde / When die Ruhefrist um ist / Then wird nichts geschlossen.
- [x] **AC-7:** Given das Schließen eines vorgemerkten Fensters scheitert / When der Lauf endet / Then ist der Exit-Code 1, der Fehler steht im Protokoll und der nächste Lauf versucht es erneut.
- [x] **AC-8:** Given ein vorgemerktes Fenster, dessen Name eine frühere Aufgabennummer nennt, während die Sitzung laut Workflow die geschlossene Aufgabe führt / When sie 600 Sekunden ruht / Then wird es geschlossen.

## Dialog

### Runde 1
**Adversary:** Diff gelesen, Suite gesamt 7191 bestanden, 0 Fehler, 43 uebersprungen (`-n 4`); Dirigent-Tests 1047/0/20. qa_gate --run entfaellt (test_command leer).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_fenster.py:284
  Evidence: Status ausser idle/done liefert keinen Ruhestand, Uhr beginnt danach neu; test_ac1 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_fenster.py:295
  Evidence: hintergrund_aus_text im Bildschirm verhindert den Ruhestand; test_ac2 mit Gegenprobe gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_fenster.py:285
  Evidence: wartet/wartet_bis/state du und _rueckfrage (Zeile 310) halten offen; test_ac3 (3 Faelle) gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fenster.py:241
  Evidence: Ein Schliessaufruf, Protokoll art=schliessen, registrierung.vormerken; Vormerken ohne Protokoll (core/hooks/dirigent_dienst.py:433); test_ac4 gruen, Sonde Rechner iMac schliesst mit --machine iMac.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fenster.py:92
  Evidence: Schliesslauf arbeitet auf fenster.json ohne Auftrag; test_ac5 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_fenster.py:160
  Evidence: Andere Aufgabe im Token entfernt zu; wieder offen setzt Ruhe neu (Zeile 238); beide test_ac6 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_fenster.py:242
  Evidence: Fehlschlag liefert False (Exit 1), Protokoll fehler, Eintrag bleibt; test_ac7 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_fenster.py:278
  Evidence: Bei zu wird die Bereichsnummer nicht verglichen; test_ac8 (2 Faelle) gruen.
  Status: CONFIRMED

**Implementierer:** Keine Antwort (nicht Teil des Laufs); Belege stammen aus Code und Tests.

### Runde 2
**Adversary:** Sonden mit erfundenen Daten: anderer Rechner (iMac) schliesst korrekt; Pane mit neuem Terminal verwirft den alten Eintrag; Vorgaenger-Pfad #1076 samt Vormerkung schliesst einmal (art fenster) und gibt die Registrierung frei; gh-Fehler haelt die Ruhe, naechster Lauf schliesst; Schliesslauf laeuft vor der Planung, die Freigabe #966 im Folgelauf; Schlussantwort mit `❗ Du: nichts` bleibt offen (Regel aus #1071, entspricht AC-3). Vier geringe Befunde, keiner verletzt ein AC.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:433
  Description: Geschlossene Aufgabe mit offener Frage: plan() liefert schliessen statt melden_wartet, das Vormerken protokolliert nichts. Das Fenster bleibt offen, der PO erfaehrt es vom Dienst nicht (Sonde: 7200 s, wartet.json leer). Vorher wurde sofort geschlossen.
  Spec requirement: AC-3 / Known Limitations
  Conflict: Kein Spec-Verstoss; stilles Offenbleiben.
  Remediation: Folge-Issue: solche Fenster als wartet-auf-dich melden.

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/dirigent_probe.py:26
  Description: Der Probelauf meldet weiter "wuerde das Fenster schliessen", der Dienst merkt aber nur vor.
  Spec requirement: keines (Probelauf nicht im Scope)
  Conflict: Anzeige weicht vom Dienstverhalten ab.
  Remediation: Text um "nach 10 Minuten Ruhe" ergaenzen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fenster.py:89
  Description: Verschwindet ein vorgemerktes Fenster vor Ablauf der Frist (von Hand geschlossen, Absturz), wird der Eintrag geloescht, ohne die Registrierung vorzumerken (Sonde: keine registrierung.json). Vorher war bei Aufgabenschluss sofort vorgemerkt.
  Spec requirement: AC-4 (Freigabe nur nach Schliessen durch den Dienst gefordert)
  Conflict: Registrierung an einer geschlossenen Aufgabe kann stehen bleiben; Abnahme-Wiederoeffnen merkt selbst vor (dirigent_abnahme.py:415), Oeffnen von Hand nicht.
  Remediation: Beim Loeschen eines Eintrags mit zu die Registrierung vormerken.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fenster.py:160
  Description: Token mit Phase, aber ohne Aufgabennummer entfernt die Vormerkung; das Fenster bleibt offen, solange das Token so steht (Sonde bestaetigt).
  Spec requirement: "Nennt das Token eine andere Aufgabe, entfaellt die Vormerkung"
  Conflict: Keine Aufgabe ist keine andere Aufgabe; in der Praxis unwahrscheinlich.
  Remediation: zu nur entfernen, wenn _issue_of eine Nummer liefert.

Nebenbefund: red.txt und green-targeted.txt im Artefaktordner enthalten absolute Heimverzeichnis-Pfade (per .gitignore nicht eingecheckt).

**Implementierer:** Keine Antwort; Befunde gehen an die Hauptsitzung.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 7191 passed, 0 failed, 43 übersprungen
Checklist: 8/8 points proven
Befunde: F001 bis F004, alle LOW, nicht blockierend.

## Geprüfte Dateien

- sha256:21ace5025029e9f6f0b127158cba1b9c1c4ae24fdf2bbb359f1a3a437a32a29c  core/hooks/dirigent_dienst.py
- sha256:f7ad27b0be3ac728a15a878da7398b422dcf7cc18e389b5b4783886439462b13  core/hooks/dirigent_fenster.py
- sha256:1d18d8707d60012b3e9c99c0121b1e8e751c4264d13367a90794dde049e180cd  core/hooks/dirigent_probe.py

## Prüfbasis

- base: 8d370dfbcc5ca3b0c83910ee6e86181916fc8e22
- blob:b6a67fa9592f478e6bf6355c040277292b33401b  core/hooks/dirigent_dienst.py
- blob:22d9432a435cc9dfaa8339128084483cc43af8a2  core/hooks/dirigent_fenster.py
- blob:a6bb65c0aa28e83b937cc8ec3226514d363e81aa  core/hooks/dirigent_probe.py
- fp:e4a1b5e61c09c73c1eeab9eeee08da6e2032ef2635a864e481d2a95d89a2ea97  core/hooks/dirigent_dienst.py
- fp:1fb939fb738e4e1af203521b83af1f4724e087e1fbf46cb15a3039c3aa22a829  core/hooks/dirigent_fenster.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_probe.py

## Geprüfte Dateien

- sha256:21ace5025029e9f6f0b127158cba1b9c1c4ae24fdf2bbb359f1a3a437a32a29c  core/hooks/dirigent_dienst.py
- sha256:f7ad27b0be3ac728a15a878da7398b422dcf7cc18e389b5b4783886439462b13  core/hooks/dirigent_fenster.py
- sha256:1d18d8707d60012b3e9c99c0121b1e8e751c4264d13367a90794dde049e180cd  core/hooks/dirigent_probe.py

## Prüfbasis

- base: 8d370dfbcc5ca3b0c83910ee6e86181916fc8e22
- blob:b6a67fa9592f478e6bf6355c040277292b33401b  core/hooks/dirigent_dienst.py
- blob:22d9432a435cc9dfaa8339128084483cc43af8a2  core/hooks/dirigent_fenster.py
- blob:a6bb65c0aa28e83b937cc8ec3226514d363e81aa  core/hooks/dirigent_probe.py
- fp:e4a1b5e61c09c73c1eeab9eeee08da6e2032ef2635a864e481d2a95d89a2ea97  core/hooks/dirigent_dienst.py
- fp:1fb939fb738e4e1af203521b83af1f4724e087e1fbf46cb15a3039c3aa22a829  core/hooks/dirigent_fenster.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_probe.py
