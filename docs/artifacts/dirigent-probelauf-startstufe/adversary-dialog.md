# Adversary Dialog — dirigent-probelauf-startstufe
Spec: docs/specs/modules/dirigent_probe.md
Datum: 2026-12-17 18:20

## Checkliste
- [x] **Input:** `<Repo>` und `'#<Epic>'`; Soll von GitHub, Sitzungen von herdr, vorhandene Dateien im Dirigent-Ordner (nur lesend), Rechnerdatei.
- [x] **Output:** Der Text aus Abschnitt 5 auf der Standardausgabe, Exit 0; bei Fehlern eine Zeile und Exit 1.
- [x] **Side effects:** Keine. Kein Start, kein Schließen, kein Anstoßen, kein Wecken, kein Issue-Kommentar, keine Datei.
- [x] **AC-1:** Given ein Dirigent-Ordner mit `auftraege.json`, `zustand.json`, `fehlstart.json`, `wiederholungen.json` und ein Repo mit `.claude/auftrag/dirigent-seit.state`, und eine Lage mit laufender Sitzung / When `probe <Repo> '#<Epic>'` läuft / Then sind alle Dateien im Dirigent-Ordner (auch versteckte und temporäre) Byte-gleich und `dirigent-seit.state` ist unverändert.
- [x] **AC-2:** Given der Dirigent-Ordner existiert nicht / When `probe` läuft / Then wird er nicht angelegt (auch keine Sperrdatei, kein Protokoll) und der Exit ist 0.
- [x] **AC-3:** Given eine Lage, in der der Dienst starten, ein Fenster schließen, anstoßen, wecken und melden würde / When `probe` läuft / Then wird kein Fernstart, kein Schließen, kein Anstoßen, kein Wecken und kein `gh`-Kommentar aufgerufen (Attrappen in `herdr_bridge` und `issue_kommentar` schlagen bei jedem Aufruf fehl) und `_ausfuehren` wird nicht aufgerufen.
- [x] **AC-4:** Given dieselbe Lage (Soll, Sitzungen, Plätze, Zustand) / When `probe` und danach ein Dienstlauf mit denselben Attrappen laufen / Then nennt die Probe genau die Starts (Aufgabe und Rechner), die der Dienstlauf ausführt; mit Fehlstart-Sperre, Ortsregel `ort:`, vollem Rechner und Auslastungssperre je ein Fall.
- [x] **AC-5:** Given eine Lage mit Aufgaben (offen, in Arbeit, erledigt, zurückgestellt, wartet auf Vorgänger, offener PR), einer erkannten Sitzung, einer Sitzung ohne Kennung, einem freien, einem vollen, einem gesperrten und einem nicht erreichbaren Rechner / When `probe` läuft / Then enthält die Ausgabe die Abschnitte `Aufgaben`, `Erkannte Sitzungen`, `Plätze`, `Geplant im nächsten Lauf` in dieser Reihenfolge mit den Zuständen und Zeilen aus Abschnitt 5; eine Lage ohne Aktion zeigt unter `Geplant im nächsten Lauf` die Zeile `  keine`.
- [x] **AC-6:** Given drei bereite Aufgaben und ein Rechner mit drei freien Plätzen, und als zweiter Fall eine bereite Aufgabe ohne freien Platz / When `probe` läuft / Then steht im ersten Fall eine Aufgabe unter `Geplant im nächsten Lauf` und zwei unter `Danach an der Reihe` mit dem festen Zusatz, im zweiten Fall die Aufgabe nur unter `Danach an der Reihe`; ohne solche Aufgabe fehlt der Abschnitt.
- [x] **AC-7:** Given eine Aufgabe mit Startsperre nach zwei Fehlstarts, eine mit Wiederholungssperre (`start_gesperrt`) / When `probe` läuft / Then steht je `würde #N nicht starten (zwei Fehlstarts, Start gesperrt)` bzw. `würde #N nicht starten (zu viele Starts kurz hintereinander, Start gesperrt)`, und keine `starten`-Zeile für sie; `fehlstart.json` und `wiederholungen.json` sind unverändert.
- [x] **AC-8:** Given kein angemeldeter Auftrag (`auftraege.json` fehlt) / When `probe <Repo> '#<Epic>'` läuft / Then zeigt sie die Lage wie bei einem angemeldeten Epic und legt keinen Auftrag an; ist dasselbe Epic schon angemeldet und der Dienst-Lauf aktiv (Sperre gehalten), läuft sie ebenfalls und `auftraege.json` bleibt gleich.
- [x] **AC-9:** Given falsche Argumente (keines, nur Repo, zwei Epics, Kettenform, `85` ohne `#`), ein Soll/Ist-Fehler und eine kaputte Rechnerdatei / When `probe` läuft / Then ist der Exit je 1 mit einer verständlichen Zeile (ohne Traceback) und es wurde keine Datei geschrieben, auch kein Protokoll.
- [x] **AC-10:** Given Aktionen aller Arten aus `plan` (`starten`, `schliessen`, `anstossen`, `wecken`, `melden_rechner`, `melden_wartet`, `melden_geplant`, `melden_steht`, `melden_haenger`, `melden_pausiert`, `melden_ohne_kennung`) und eine erfundene Art `xyz` / When die Ausgabe gebildet wird / Then steht für jede bekannte Art der Wortlaut aus Abschnitt 5 und für `xyz` `würde etwas tun, das der Probelauf nicht kennt: xyz`, ohne Absturz.
- [x] **AC-11:** Given jede Ausgabe des Probelaufs / When sie endet / Then ist die letzte Zeile genau der Schlusshinweis aus Abschnitt 5.
- [x] **AC-12:** Given ein Rechner mit pausierter Sitzung am Nutzungslimit und einer mit zu hoher Auslastung / When `probe` läuft / Then steht jeder Rechner als `gesperrt (Nutzungslimit erreicht)` bzw. `gesperrt (Auslastung zu hoch)`, es startet nichts dorthin, und `zustand.json` und `limit.json` sind unverändert.
- [x] **AC-13:** Given der Standardaufruf von `_seit`, `markieren`, `ist_sammeln` und ein Dienstlauf (`run`) wie bisher / When sie laufen / Then schreiben sie weiter `dirigent-seit.state`, die Abnahme-Ablage samt Protokollzeile und das Protokoll des Dienstes, und eine Attrappe von `_ist` oder `ist_sammeln` mit alter Signatur wird ohne den neuen Parameter aufgerufen.
- [x] **AC-14:** Given die Anleitung / When der Nutzer in `docs/dirigent.md` (Tabelle „Benutzen“) und `core/commands/dirigent.md` nachliest / Then steht dort `dirigent.py probe <Repo> '#<Epic>'` mit dem Hinweis, dass nichts ausgeführt oder geändert wird; das Generat `skills/dirigent/SKILL.md` stimmt mit der Quelle überein.

## Dialog

### Runde 1
**Adversary:** Nachprüfung nach Rebase auf origin/main mit Lagebild (#1095). Geprüft: Zusammenspiel Probe und Dienst. 96 Fälle mit vorherigem Dienstlauf (lagebild.json vorhanden; Sitzung arbeitet, ruht, wartet oder ohne Kennung; frischer Start innerhalb und außerhalb der Frist; Fehlstart-Sperre, Registrierung, externer Vorgänger; alpha, beta oder keiner unerreichbar): Starts bei Probe und Dienst gleich, Dirigent-Ordner und Repo samt Änderungszeiten unverändert. Gegenprobe: ohne `halten` in der Probe weichen 36 Fälle ab, die Anpassung ist also nötig und die Fälle greifen. Frühere Matrix (90 Fälle) und Nachstellungen zu F002 bis F006 weiter gleich. `pruefen` gegen origin/main: 20000 Zufallsfälle ohne Abweichung.
**Implementierer:** nicht befragt (Kontext getrennt).

### Runde 2
**Adversary:** Nachweise je Punkt.

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent_probe.py:43
  Evidence: Argumente geprüft, Auftrag nur im Speicher.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/dirigent_probe.py:118
  Evidence: Abschnitte und Zeilen laut Spec; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/dirigent_probe.py:100
  Evidence: `halten` liest nur lagebild.json; `schreiben`, `verteilen`, kennungen.json werden vom Probelauf nicht erreicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_probe.py:85
  Evidence: 96 Fälle: Dateibaum unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:573
  Evidence: Rückkehr vor mkdir; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_probe.py:70
  Evidence: Schließen nur als Text; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:747
  Evidence: Dienst hält Aufgaben per `halten`; Probe tut dasselbe an gleicher Stelle (core/hooks/dirigent_probe.py:100), Startliste aus `plan` über dieselbe Zuordnung.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:593
  Evidence: Eigene Pane im Probelauf sichtbar; Belegung über `dirigent_lagebild.belegt`.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_probe.py:110
  Evidence: `danach` aus `_kandidaten`; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_probe.py:174
  Evidence: Sperren mit Grund; Test grün. LOW-Hinweis F008 aus der Vorrunde unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_probe.py:43
  Evidence: Kein Auftrag, keine Sperrdatei; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_probe.py:43
  Evidence: Fehlerzeilen ohne Traceback; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_probe.py:174
  Evidence: Vorlagen wie Spec; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_probe.py:118
  Evidence: Schlusshinweis letzte Zeile; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent_dienst.py:492
  Evidence: Änderungen nur an der Zustandskopie; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_fehlstart.py:262
  Evidence: Diff gegen origin/main in Dienstpfaden nur Schalter mit Standard False und herausgelöste reine Teile; `pruefen` identisch.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_abnahme.py:126
  Evidence: Standard nur_lesen=False unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_fehlstart.py:155
  Evidence: `entscheiden` ist der gemeinsame reine Teil.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/commands/dirigent.md:11
  Evidence: Probelauf erklärt; Sync- und Budgettests im Gesamtlauf grün.
  Status: CONFIRMED

**Implementierer:** nicht befragt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests (macOS, voller Lauf auf diesem Stand, selbst beobachtet): 6965 passed, 15 failed, 23 übersprungen; alle 15 in test_volllauf_sperre_1033.
Für diese 15: Linux-Nachweis der Vorrunde (vom Auftraggeber gemeldet, nicht selbst beobachtet, 58 passed auf dem Stand vor dem Rebase); core/hooks/volllauf_sperre.py, core/hooks/qa_gate.py und die Testdatei sind seit der damaligen Basis unverändert.
Noch offen: der volle Linux-Lauf auf diesem Stand, den der Auftraggeber selbst ausführt. Scheitert dort ein Test, gilt dieses Verdict nicht.

## Geprüfte Dateien

- sha256:33dcdf04cf2c957be6d155e6c24af7a7b9575f66093595e20fd84892eb8b443e  core/commands/dirigent.md
- sha256:17616d63c3dc80ef79aac20b234ccf528f8bc83df84d0a3a3073119aca3fbede  core/hooks/dirigent.py
- sha256:fe671929ecebe0c1f99aab7041c8c1177f67c75851dc8955313a5accc5144f4d  core/hooks/dirigent_abnahme.py
- sha256:e679a623b77b01be60c8651c99ed925b8f07b59c00777f78adc66f5ab6430b0e  core/hooks/dirigent_dienst.py
- sha256:5b3ee2587a80eb4bd5f12d0945e4564bf9f04c695b60311547f4fdffe9b40e5c  core/hooks/dirigent_fehlstart.py
- sha256:1d18d8707d60012b3e9c99c0121b1e8e751c4264d13367a90794dde049e180cd  core/hooks/dirigent_probe.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:2aec4da2cb06818e7dced53a783e139a68d2b84c  core/commands/dirigent.md
- blob:100114ab8a9d6f40bf20add67cc1ecac1d2b310d  core/hooks/dirigent.py
- blob:e8226fb201da1f70c3f022edab1ba311ac79db6a  core/hooks/dirigent_abnahme.py
- blob:9cfb57932ea3180884211979cd060ca01cb1ca07  core/hooks/dirigent_dienst.py
- blob:923f3c2e17f1ffbce25854744587325ae94f5290  core/hooks/dirigent_fehlstart.py
- blob:a6bb65c0aa28e83b937cc8ec3226514d363e81aa  core/hooks/dirigent_probe.py
- fp:e72142ccf28e551ab8f455f93b28a990462bc2ffd708cc039accfe7bb9b60e0a  core/commands/dirigent.md
- fp:c227799b5627c73e6f7d93f46d185dc96dcea09ede439c9881be40ddb0ea8b0b  core/hooks/dirigent.py
- fp:7d03fcb32c4af19b104a4e8dbe1edee6cee8f00e6d186e9f5f8647f476957b03  core/hooks/dirigent_abnahme.py
- fp:6862237bd53e72e938b42bd041af77a8bbad69f7e90812321aed1270b77a8132  core/hooks/dirigent_dienst.py
- fp:9fd45150dcd7617c8864bbd912be609d319733068be6b3100bb875b9a6523a68  core/hooks/dirigent_fehlstart.py
- fp:6b108d20dfce0854359ed7eb6b8710b8e38def95b79b2426238c9e0d04e99f28  core/hooks/dirigent_probe.py

## Geprüfte Dateien

- sha256:33dcdf04cf2c957be6d155e6c24af7a7b9575f66093595e20fd84892eb8b443e  core/commands/dirigent.md
- sha256:17616d63c3dc80ef79aac20b234ccf528f8bc83df84d0a3a3073119aca3fbede  core/hooks/dirigent.py
- sha256:fe671929ecebe0c1f99aab7041c8c1177f67c75851dc8955313a5accc5144f4d  core/hooks/dirigent_abnahme.py
- sha256:e679a623b77b01be60c8651c99ed925b8f07b59c00777f78adc66f5ab6430b0e  core/hooks/dirigent_dienst.py
- sha256:5b3ee2587a80eb4bd5f12d0945e4564bf9f04c695b60311547f4fdffe9b40e5c  core/hooks/dirigent_fehlstart.py
- sha256:1d18d8707d60012b3e9c99c0121b1e8e751c4264d13367a90794dde049e180cd  core/hooks/dirigent_probe.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:2aec4da2cb06818e7dced53a783e139a68d2b84c  core/commands/dirigent.md
- blob:100114ab8a9d6f40bf20add67cc1ecac1d2b310d  core/hooks/dirigent.py
- blob:e8226fb201da1f70c3f022edab1ba311ac79db6a  core/hooks/dirigent_abnahme.py
- blob:9cfb57932ea3180884211979cd060ca01cb1ca07  core/hooks/dirigent_dienst.py
- blob:923f3c2e17f1ffbce25854744587325ae94f5290  core/hooks/dirigent_fehlstart.py
- blob:a6bb65c0aa28e83b937cc8ec3226514d363e81aa  core/hooks/dirigent_probe.py
- fp:e72142ccf28e551ab8f455f93b28a990462bc2ffd708cc039accfe7bb9b60e0a  core/commands/dirigent.md
- fp:c227799b5627c73e6f7d93f46d185dc96dcea09ede439c9881be40ddb0ea8b0b  core/hooks/dirigent.py
- fp:7d03fcb32c4af19b104a4e8dbe1edee6cee8f00e6d186e9f5f8647f476957b03  core/hooks/dirigent_abnahme.py
- fp:6862237bd53e72e938b42bd041af77a8bbad69f7e90812321aed1270b77a8132  core/hooks/dirigent_dienst.py
- fp:9fd45150dcd7617c8864bbd912be609d319733068be6b3100bb875b9a6523a68  core/hooks/dirigent_fehlstart.py
- fp:6b108d20dfce0854359ed7eb6b8710b8e38def95b79b2426238c9e0d04e99f28  core/hooks/dirigent_probe.py
