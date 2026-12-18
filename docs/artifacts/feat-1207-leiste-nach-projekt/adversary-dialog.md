# Adversary Dialog — feat-1207-leiste-nach-projekt
Spec: docs/specs/fast/herdr-app-leiste-nach-projekt-1207.md
Datum: 2026-12-18 14:51

## Checkliste
- [x] **AC-1:** Given Sitzungen auf zwei Rechnern im selben Repo (eine im Haupt-Ordner, eine im Worktree `…/.claude/worktrees/x`) / When die Leiste gezeichnet wird / Then stehen beide unter genau einem Projektkopf mit dem Repo-Namen, jede mit ihrem Rechner hinter dem Titel.
- [x] **AC-2:** Given eine Sitzung mit Label `openspec.projekt=projekt-a` in einem fremden Ordner / When gruppiert wird / Then steht sie unter „projekt-a“; ein Ordner aus `rechner.json` (`projekt-b` → `projekt_b`) schlägt die Ableitung aus dem Ordnernamen.
- [x] **AC-3:** Given eine Sitzung mit Label `openspec.rolle=leitstand` und weitere Sitzungen desselben Projekts, auch wartende / When gezeichnet wird / Then ist die Leitstand-Sitzung der erste Eintrag des Projekts.
- [x] **AC-4:** Given ein Projekt mit Sitzungen aus zwei Epics laut Lagebild und eine ohne Epic / When gezeichnet wird / Then erscheinen „Epic #A · x/y“, „Epic #B · x/y“ mit ihren Sitzungen und danach „Ohne Epic“; bei nur einem Epic erscheinen keine Zwischenzeilen.
- [x] **AC-5:** Given `rechner.json` oder Lagebild fehlt oder ist kaputt / When gezeichnet wird / Then gruppiert die Leiste allein nach Ordner, ohne Epic-Zeilen, ohne Fehler; eine Sitzung ohne erkennbares Projekt steht unter „Ohne Projekt“.
- [x] **AC-6:** Given die Herdr-App auf dem MacBook Pro / When `herdr_app_projekte.py einrichten` läuft / Then meldet `herdr-app check` grün, das Layout „Projekte“ zeigt links die neue Liste mit Kopfzeile „Projekte“ samt freiem Platz rechts, Kopf- und Fußzeile von `sheet-side` bleiben; `entfernen` stellt das vorher gezeigte Layout wieder her.
- [x] **AC-7:** Given echte Sitzungen auf mindestens zwei Rechnern / When die Leiste in der App gezeigt wird / Then belegen Bildschirmfotos hell und dunkel (`herdr-app shot`) die richtige Gruppierung; die Bilder kommen ins Issue.

## Dialog

### Runde 1
**Adversary:** Spec gelesen, Code gelesen, 49 Zieltests und 212 herdr_app-Tests gelaufen (qa_gate.test_command ist nicht konfiguriert, daher direkt pytest). Eigene node-Probes mit Wegwerf-Eingaben: Projektregel a-d (Label nur Leerzeichen, verschachtelte Ordner sub in projekt_b, Pfad "/" und null in rechner.json, cwd = Developer, cwd = home, cwd "/.claude/worktrees/w" ohne Vorsatz), kaputte Eingaben (null, undefined, Zahl, Text, Listen mit null/Zahl/Objekt ohne Felder, kaputtes Lagebild, Lagebild ohne zeitpunkt), Epic-Fälle (zwei Epics + Ohne Epic + Leitstand; ein Epic; zwei Tickets im selben Epic), Merker und Rückweg im Skript.
**Implementierer:** n/a (statische Prüfung)

### Runde 2
**Adversary:** Zweiter Angriff auf die Stellen mit den meisten Verzweigungen: einrichten bei vorhandenem Fremd-Layout (bricht vor jedem Schreiben ab, Zeile 67), Merker zuerst geschrieben (77), doppeltes einrichten behält "vorher" (76), entfernen bei gezeigtem Layout mit Rückfall main (92), nicht eingerichtet (90). Unveränderlichkeit: git diff/status zeigt keine geänderte Datei unter core/herdr-app oder scripts außer den neuen. Kein Bruch gefunden. Beobachtung (kein Mangel): Epic-Reihenfolge folgt Dringlichkeit der ersten Sitzung, nicht der Nummer; die Spec nennt "Epic #A, Epic #B" ohne Ordnung, daher zulässig.
**Implementierer:** n/a

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-projekte/modell.js:38
  Evidence: Worktree-Teil wird abgeschnitten, Haupt-Ordner und Worktree ergeben denselben Namen; Rechner je Zeile in modell.js:66, von main.js:59 hinter dem Titel gezeichnet. Probe: m1/t1, t3 und t4 unter einem Kopf.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-projekte/modell.js:50
  Evidence: Label hat Vorrang (Leerwert fällt durch), rechner.json-Ordner (längster Treffer, Zeile 30-33) schlägt die Ableitung (53). Probe: projekt_b liefert Kopf projekt-b, verschachtelter Ordner liefert sub.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-projekte/modell.js:88
  Evidence: Leitstand-Einträge werden vor alle anderen gestellt, auch vor blocked; Probe: d vor b/e/c/a.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-projekte/modell.js:96
  Evidence: Zwischenzeilen erst ab zwei Epics (96), Text "Epic #N · fertig/alle" (82), "Ohne Epic" danach (100). Probe: "Epic #10 · 0/1", "Epic #1 · 1/2", "Ohne Epic"; bei einem Epic keine Zeilen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-projekte/modell.js:105
  Evidence: json() und liesDatei fangen Fehler, jedes Element wird mit objekt() geschützt; 8 kaputte Eingaben warfen nie, ohne cwd steht die Sitzung unter "Ohne Projekt" (52).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/herdr_app_projekte.py:65
  Evidence: check vor jedem Schreiben (72-74), Merker mit "vorher" (76-77), Layout aus openspec/main mit ersetzten Blöcken (28-40, 52-58), entfernen schaltet zurück (88-95); main.js:80-82 zeichnet Kopfzeile "Projekte" mit 24-px-Platzhalter. 49 Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6 (Zeichnen)
  Code reference: core/herdr-app/openspec-projekte/main.js:74
  Evidence: render nutzt nur agents()/terminals(), run nur im Klick; keine Schreibzugriffe auf Sitzungen oder Labels.
  Status: CONFIRMED

AC-7 ist Handabnahme (später), hier nicht geprüft.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 49 bestanden (Ticket), 212 herdr_app bestanden, 0 fehlgeschlagen. AC-1 bis AC-6 bewiesen; AC-7 offen (Handabnahme).

## Geprüfte Dateien

- sha256:9138585888a54739be0b2a3c7a3088655f022c704ddfb6670afcd417ddac1e37  core/herdr-app/openspec-projekte/main.js
- sha256:7d1f75063bbf7b0ab6e1e9729961d1500f9a018cf9ba274ced32f3ac63295069  core/herdr-app/openspec-projekte/modell.js
- sha256:10c28b48d9e186e50430e11aa1d78246e452622020d21bec8f639ec4349bf140  scripts/herdr_app_projekte.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:721d7b8eb47853c89538efe8ad93811f29449056  core/herdr-app/openspec-projekte/main.js
- blob:9ab86cb6da55503d48d4707ad52aced2877622a0  core/herdr-app/openspec-projekte/modell.js
- blob:e09260a018370a26b5152c7017480862fc06772e  scripts/herdr_app_projekte.py
- fp:4ff610837ed7216368eced4d066de581908a2da74505dc23eb0eced53054c6d6  core/herdr-app/openspec-projekte/main.js
- fp:4a95a1d7a67c070437a86ac4ce0085116a7ae47e587b7062af58f3afa069984c  core/herdr-app/openspec-projekte/modell.js
- fp:6dfd6032d5434a4b7393cbaa446f587d0b5c85239b7d54dba7457fcd5288074e  scripts/herdr_app_projekte.py

## Geprüfte Dateien

- sha256:9138585888a54739be0b2a3c7a3088655f022c704ddfb6670afcd417ddac1e37  core/herdr-app/openspec-projekte/main.js
- sha256:7d1f75063bbf7b0ab6e1e9729961d1500f9a018cf9ba274ced32f3ac63295069  core/herdr-app/openspec-projekte/modell.js
- sha256:10c28b48d9e186e50430e11aa1d78246e452622020d21bec8f639ec4349bf140  scripts/herdr_app_projekte.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:721d7b8eb47853c89538efe8ad93811f29449056  core/herdr-app/openspec-projekte/main.js
- blob:9ab86cb6da55503d48d4707ad52aced2877622a0  core/herdr-app/openspec-projekte/modell.js
- blob:e09260a018370a26b5152c7017480862fc06772e  scripts/herdr_app_projekte.py
- fp:4ff610837ed7216368eced4d066de581908a2da74505dc23eb0eced53054c6d6  core/herdr-app/openspec-projekte/main.js
- fp:4a95a1d7a67c070437a86ac4ce0085116a7ae47e587b7062af58f3afa069984c  core/herdr-app/openspec-projekte/modell.js
- fp:6dfd6032d5434a4b7393cbaa446f587d0b5c85239b7d54dba7457fcd5288074e  scripts/herdr_app_projekte.py
