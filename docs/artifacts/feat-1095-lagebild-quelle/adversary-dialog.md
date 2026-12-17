# Adversary Dialog — feat-1095-lagebild-quelle
Spec: docs/specs/fast/feat-1095-lagebild-quelle.md
Datum: 2026-12-17 15:14

## Checkliste
- [x] **AC-1:** Given ein Dienstlauf mit mindestens einem Vorhaben / When der Lauf endet / Then steht in `lagebild.json` je Vorhaben jede Aufgabe genau einmal mit Kennung, Titel, Zustand, Phase, Modell, Rechner und Beginn des Zustands, dazu Zeitpunkt, Rechner mit freien Plätzen und Ereignisse.
- [x] **AC-2:** Given der Fall #885, also eine Sitzung ohne Kennung oder nur eine Registrierung an der Aufgabe / When der Dienst läuft / Then steht die Aufgabe im Lagebild und in `stand.json` nicht unter „als Nächstes", und der Dienst startet sie nicht; mit arbeitender Sitzung lautet ihr Zustand `arbeitet`.
- [x] **AC-3:** Given beliebige Sitzungen, Registrierungen und frische Starts / When der Dienst Starts plant / Then stammt jeder Start aus den Zeilen mit Zustand `als_naechstes` derselben Zuordnung, die auch ins Lagebild geht, und eine in diesem Lauf gestartete Aufgabe steht danach als `arbeitet` mit ihrem Rechner darin.
- [x] **AC-4:** Given eine Aufgabe wartet auf eine andere offene Aufgabe / When der Dienst läuft / Then nennt ihre Zeile diese Aufgabe in `wartet_auf`; gehört die andere Aufgabe zu keinem laufenden Vorhaben, lautet der Zustand `haengt_fest`.
- [x] **AC-5:** Given eine Aufgabe hat eine Kennung / When weitere Läufe folgen, Aufgaben dazukommen oder fertig werden / Then behält sie ihre Kennung, und keine Kennung wird je ein zweites Mal vergeben.
- [x] **AC-6:** Given zwei aufeinanderfolgende Läufe / When sich ein Zustand ändert oder ein Vorhaben fertig wird und sich abmeldet / Then entsteht genau ein Ereignis; ohne Änderung entsteht keines, und es bleiben höchstens die letzten 50.
- [x] **AC-7:** Given GitHub oder herdr antwortet für ein Vorhaben nicht / When der Dienst läuft / Then behält dieses Vorhaben seine letzten Zeilen und deren Zeitpunkt und ist als `ausfall` gekennzeichnet; eine unlesbare alte Datei bricht den Lauf nicht ab.
- [x] **AC-8:** Given ein vorhandenes, ein fehlendes oder ein veraltetes Lagebild / When `dirigent.py lage` aufgerufen wird / Then zeigt es genau den Inhalt der Datei ohne Abfrage bei GitHub oder herdr, ab 6 Minuten Alter mit „VERALTET, Stand vor N Min", ab 15 Minuten mit „Dienst steht" und ohne Datei mit „Kein Lagebild vorhanden".
- [x] **AC-9:** Given die heutige Seitenleiste / When sie zeichnet / Then kommen alle Angaben aus `lagebild.json`, und es wird weder `gh` noch `herdr` noch `ssh` aufgerufen (Test mit Attrappen, die jeden Aufruf als Fehler werten).
- [x] **AC-10:** Given ein fehlendes, unlesbares oder veraltetes Lagebild / When die Seitenleiste zeichnet / Then steht das in der ersten Zeile unter dem Kopf mit denselben Texten wie in AC-8, und es gibt keinen Rückfall auf eigene Abfragen.
- [x] **AC-11:** Given eine Sitzung führt mehrere Vorhaben / When `auftrag add` aus ihrem Bereich heraus aufgerufen wurde / Then zeigt die Leiste dieses Bereichs alle diese Vorhaben ohne weiteren Befehl, dazu die beim Öffnen genannten, aber keine Vorhaben anderer Bereiche.
- [x] **AC-12:** Given eine Zeile mit Zustand `wartet` oder `haengt_fest` / When die Seitenleiste zeichnet / Then steht dort „wartet auf #N" bzw. „hängt fest: #N gehört zu keinem Vorhaben".

## Dialog

### Runde 1 (erste Prüfung, Stand vor der Behebung)
**Adversary:** BROKEN mit F001 bis F011 (2 CRITICAL, 3 HIGH, 4 MEDIUM, 2 LOW).
**Implementierer:** Befunde behoben (red-fix.txt, green-targeted.txt).

### Runde 2 (Nachprüfung)
**Adversary:** Ursprüngliche Probeläufe wiederholt: F001 (wartet, Startsperre, kein Ereignis), F002 (Zeile bleibt, ausfall, kein Doppel), F003 (beide Fälle wartet), F004 (A1/A2 bleiben), F005 (letzte Rechnerliste bleibt), F006 (kein vorhaben_fertig nach remove), F007 (Ereignis fertig je Aufgabe), F008 (bereich gespeichert), F009 ("Lagebild nicht lesbar"), F010 (Datei heilt; mein alter Probelauf scheiterte nur, weil er die nun fehlende Fehlerzeile suchte), F011 (ein Ereignis, ein Bildschirmlesen): alle behoben. Zusätzliche Probeläufe zu halten, Abmelden und Selbstheilung: F012 bis F017. Kein Doppelstart, keine dauerhafte Blockade nach Rückkehr des Rechners.
**Implementierer:** nicht beteiligt (isolierte Prüfung).

### Runde 3 (neuer Code: Seitenleiste in henemm-infra, Kopie per ssh)
**Adversary:** Leiste 41/41 Tests grün; eigene Kette Dienst-Lauf -> lagebild.json -> seitenleiste.py mit gh/herdr/ssh-Attrappen (kein Aufruf, beide Vorhaben des Bereichs, "wartet auf #11", "hängt fest: #99 ..."). Zielbefehl der Kopie unter erfundenem HOME mit sh, zsh, bash: Inhalt unverändert, kein Rest. F012 und F015 halten (Probe). Tests rufen kein echtes ssh (conftest setzt OPENSPEC_LAGEBILD_VERTEILEN=0, neue Tests nutzen Attrappen). Neuer Befund F018.
**Implementierer:** nicht beteiligt (isolierte Prüfung).

### Runde 4 (Zusatzprüfung, vom PO freigegeben: nur F018 und Folgen der Behebung)
**Adversary:** Probe über 12 Läufe wiederholt. Ausgeschaltete MacBooks: kein ssh-Versuch, keine Fehlerzeile, keine Wiederholung, keine Sitzung. Erreichbarer Rechner mit dauerhaft scheiterndem ssh: 12 Fehlerzeilen, keine Sitzung. Die zwei neuen Tests waren vorher rot (red-f018.txt), jetzt grün. F018 behoben. Folge: F022 (LOW). Ein dauerhaft kaputter ssh-Zugang steht nur noch im Protokoll; die Leiste dort meldet dann "Dienst steht".
**Implementierer:** nicht beteiligt (isolierte Prüfung).

## Befunde

Finding:
  ID: F013
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:246
  Description: Weiter offen: ein Vorhaben ohne Zeilen (Epic ohne Unteraufgaben, dauerhaft scheiternd) schaltet `haengt_fest` für alle ab (Probe).
  Spec requirement: AC-4
  Conflict: `haengt_fest` bleibt aus.
  Remediation: Lücke enger fassen.

Finding:
  ID: F014
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:329
  Description: Weiter offen: vorübergehender Schreibfehler -> zweiter Versuch ohne alte Datei, Ereignisse und Zeilen ausgefallener Vorhaben weg (Probe).
  Spec requirement: AC-7
  Conflict: Verlauf geht verloren.
  Remediation: Nur bei Aufbaufehler ohne alte Datei bauen.

Finding:
  ID: F016
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:44
  Description: Weiter offen: gehaltene Aufgabe ohne andere Arbeit -> Stillstand-Fragesitzung (Probe).
  Spec requirement: AC-7
  Conflict: Zusätzliche Rückfrage.
  Remediation: `gehalten` in `dirigent_po._steht` werten.

Finding:
  ID: F017
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:420
  Description: Weiter offen: `lage` zeigt "None von 5 frei" (Probe).
  Spec requirement: AC-8
  Conflict: Unschöne Ausgabe.
  Remediation: "unbekannt" ausgeben.

Finding:
  ID: F019
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:343
  Description: Nur aus dem Code, nicht nachgestellt: Bricht die Verbindung mitten in der Übertragung ab, endet `cat` mit 0 und `mv` kann eine halbe Datei einsetzen.
  Spec requirement: AC-10
  Conflict: Leiste zeigte bis zur nächsten Kopie "Lagebild nicht lesbar".
  Remediation: Länge oder JSON vor `mv` prüfen.

Finding:
  ID: F020
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:371
  Description: Nur aus dem Code: Kopien laufen nacheinander unter der Laufsperre, je bis 20 s.
  Spec requirement: Dienstlauf
  Conflict: Lauf kann sich um bis zu 20 s je hängendem Rechner verzögern.
  Remediation: Parallel oder kürzere Grenze.

Finding:
  ID: F021
  Severity: LOW
  Category: edge_case
  Code reference: /Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py:165
  Description: Nur aus dem Code: Bei `haengt_fest` nennt der Text alle Einträge aus `wartet_auf` als "gehört zu keinem Vorhaben", auch solche, die zu einem gehören (ebenso dirigent_lagebild.py `_zeile_text`).
  Spec requirement: AC-12
  Conflict: Ungenau bei mehreren Vorgängern.
  Remediation: Nur die fremden nennen.

Finding:
  ID: F022
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:364
  Description: Ohne Vorhaben bleibt die Rechnerliste vom letzten Lauf stehen. Ein damals ausgeschalteter Rechner bekommt nach der Rückkehr keine Kopie, bis wieder ein Vorhaben läuft (Probe).
  Spec requirement: AC-10
  Conflict: Seine Leiste zeigt solange "Dienst steht"; Vorhaben gibt es dann keine.
  Remediation: Erreichbarkeit auch ohne Vorhaben ermitteln, oder so belassen.

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_lagebild.py:111
  Evidence: Alle Felder je Zeile; Tests test_ac1_* grün; Kette bis zur Leiste nachgestellt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:423
  Evidence: Starts nur aus `als_naechstes`; test_ac2_885_* grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:538
  Evidence: stand.json aus denselben Zeilen; test_ac3_* grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_lagebild.py:246
  Evidence: `wartet_auf` und `haengt_fest` belegt; Einschränkung F013.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_lagebild.py:264
  Evidence: Kennungen stabil (Probe Runde 2), Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_lagebild.py:278
  Evidence: Ein Ereignis je Wechsel, höchstens 50; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_lagebild.py:101
  Evidence: Ausfall behält Zeilen; geschlossene Aufgabe wird nicht gehalten (F012), alte Zeile ohne `pane` bricht nichts ab (F015).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_lagebild.py:382
  Evidence: Texte und Grenzen durch Tests belegt; F017.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: /Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py:281
  Evidence: Nur Datei lesen, kein subprocess; eigene Kette mit Attrappen: kein Aufruf; 41 Tests grün. Der herdr-Aufruf in unteraufgaben-seitenleiste.sh gehört zum Lebenszyklus der Leiste (#757), nicht zum Zeichnen.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: /Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py:72
  Evidence: Fehlt, unlesbar, veraltet, Dienst steht in der ersten Zeile unter dem Kopf; kein Rückfall; test_ac10_* grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_dienst.py:93
  Evidence: Dienst speichert `bereich`; Leiste (/Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py:116) zeigt eigene und genannte; eigene Kette zeigt beide Vorhaben des Bereichs, test_ac11_* grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: /Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py:152
  Evidence: `wartet auf #N` und `hängt fest: #N gehört zu keinem Vorhaben` (test_ac12_*, eigene Kette); F021.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_wiederholung.py:37
  Evidence: F018 behoben: `verteilen` zählt nicht als Wiederholung; zusammen mit core/hooks/dirigent_lagebild.py:364 (nur erreichbare Rechner) in der 12-Läufe-Probe keine Störungs-Sitzung.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: AMBIGUOUS

F018 behoben, keine offenen CRITICAL- oder HIGH-Befunde. AC-1 bis AC-12 belegt. Offen: F013, F014, F016 (MEDIUM), F017, F019 bis F022 (LOW). Nicht VERIFIED, weil der Gesamtlauf hier nicht grün ist: die Linux-Datei soll die CI belegen, ein CI-Lauf über diesen uncommitteten Stand liegt noch nicht vor.
Tests: 6866 passed, 16 failed (alle test_volllauf_sperre_1033.py), 14 übersprungen; Seitenleiste 41 passed.

## Geprüfte Dateien

- sha256:c87cfcce1a0b64ae63dcb2bb2ebc0405d8609598d47546ce6134153693f76d5a  /Users/hem/Developer/henemm-infra/.claude/worktrees/lagebild-leiste-1095/scripts/seitenleiste.py
- sha256:009f8f149a369861200c9e8e7e9284da7c9e5c828a8353f19c0782d5d8b8a06a  core/hooks/dirigent.py
- sha256:6a3b1007fc3b57abd1d672c9af2e4ee50c39d05ec5d13705486bf520d3b4bc28  core/hooks/dirigent_dienst.py
- sha256:53c2814ea45ba9455f7aecb5d255747dc093519118e24e3fb5be7372206975c1  core/hooks/dirigent_lagebild.py
- sha256:77dc69790c4eaf8b47de4a0de1f3226a0c01804ee32ca1a13f253a6cf74669f7  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: 03d0807f74c269161a3fea8ef6e93bc790478f61
- blob:ff6a1bd331ec0a006f462e51b25f1d627582e2f6  core/hooks/dirigent.py
- blob:b89c79f100c70b1201aab6d1efeaf0cf1fb7d5c4  core/hooks/dirigent_dienst.py
- blob:2ce8ef34303ba8b8ae4c6ebea66508be5de94c27  core/hooks/dirigent_lagebild.py
- blob:4600932cfeedf6351ab2ea90ae7240db3a62ac5c  core/hooks/dirigent_wiederholung.py
- fp:597ced08ad05a780905f389905555d78fcabe9bead3c03e6b68d0a3cb69f263c  core/hooks/dirigent.py
- fp:b3579978c3ccf22302cd38459cb251d539c8baaa361df8635f776fb33ed692d1  core/hooks/dirigent_dienst.py
- fp:0ea268d30d343b0c4610cc994399f35b716ed870e8f87804046fbe42d4287535  core/hooks/dirigent_lagebild.py
- fp:477348bf2d979cb143b5e2ccd2f553c533070050a68546b62b2e5acf9a4f8bda  core/hooks/dirigent_wiederholung.py

## Freigabe trotz AMBIGUOUS

PO 2026-12-17: beheben, kurz nachpruefen, dann veroeffentlichen. Einzig offen fuer VERIFIED: test_volllauf_sperre_1033.py laeuft nur unter Linux, belegt durch die CI; keine CRITICAL/HIGH-Befunde.

(workflow.py override-ambiguous, 2026-12-17T17:24:10)
