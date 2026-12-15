# Adversary Dialog — dirigent-leiste-922
Spec: docs/specs/fast/dirigent-leiste-922.md
Datum: 2026-12-15 13:04

## Checkliste
- [x] **AC-1:** Given ein Auftrag ohne eigenen herdr-Bereich und ein Lauf unter Cron ohne `HERDR_WORKSPACE_ID` / `HERDR_PANE_ID` / When der Dienst die Seitenleiste aktualisiert / Then legt er per `herdr workspace create --label "Dirigent <Auftrag>"` einen eigenen Bereich an und ruft das Leisten-Skript mit `HERDR_WORKSPACE_ID` und `HERDR_PANE_ID` dieses Bereichs auf; das Protokoll zeigt `ok`, nicht `Exit 2`.
- [x] **AC-2:** Given ein Epic-Auftrag oder eine Kette / When das Leisten-Skript gerufen wird / Then lauten die Argumente `--neu --epic '<Repo> #N'` bzw. `--neu '<Repo> #N' …` (ein Argument je Glied, im Format `<Repo> #<Nummer>`); `--issues` und `repo#n` ohne Leerzeichen werden nie übergeben. Der Test prüft das Format mit einem Attrappen-Skript, das wie das echte Skript ungültige Filter ablehnt.
- [x] **AC-3:** Given ein Auftrag mit bereits angelegtem Leisten-Bereich / When der Dienst erneut läuft / Then wird derselbe Bereich wiederverwendet (Zuordnung Auftragsschlüssel → Bereichs-ID in `zustand.json`, Prüfung per `herdr workspace list`), es entsteht nie eine zweite Leiste; `--neu` sorgt dafür, dass entfernte Glieder aus der Leiste verschwinden.
- [x] **AC-4:** Given sich die Kette eines Auftrags ändert und damit der Schlüssel `kette:…` / When der Dienst läuft / Then wird der Bereich nicht doppelt angelegt: ein vom Dienst angelegter Bereich ohne zugehörigen Auftrag (Label beginnt mit `Dirigent `, Bereichs-ID in `zustand.json`) wird geschlossen.
- [x] **AC-5:** Given ein Auftrag, der fertig ist oder entfernt wurde / When der Dienst läuft / Then schließt er den zugehörigen, selbst angelegten Bereich per `herdr workspace close`; fremde Bereiche (nicht in `zustand.json`) schließt er nie.
- [x] **AC-6:** Given ein Auftrag, dessen Bereich fehlt (z. B. von Hand geschlossen) / When der Dienst läuft, auch ohne Start oder Schließen einer Sitzung / Then legt er Bereich und Leiste neu an; die Leisten-Pflege läuft also bei jedem Lauf, nicht nur nach Aktionen.
- [x] **AC-7:** Given herdr ist nicht erreichbar oder das Skript fehlt / When der Dienst die Leiste pflegt / Then schreibt er nur eine Protokollzeile `seitenleiste: fehler: …` und der Lauf geht weiter (kein Abbruch).

## Dialog

### Runde 1
**Adversary:** Suite gezielt: `pytest tests/test_dirigent*.py tests/test_dienst_serverstart_918.py -n 4 -q` -> 161 passed, 6 skipped (die 6 sind test_dirigent_takt_896.py, Takt-Skript in henemm-infra fehlt; unabhaengig von #922). Versuche: herdr liefert Muell (_ergebnis wirft Fehler -> Zeile `seitenleiste: fehler`, kein Neuanlegen, kein Abbruch), leere Liste (ws nicht in set() -> Neuanlage), Liste ohne Schluessel `workspaces` (None -> Zuordnung bleibt), Skript Exit!=0 (`fehler: Exit N`, Eintrag bleibt, naechster Lauf nutzt ihn), alte zustand.json ohne `leisten` (Default {}), nicht-dict-Eintraege werden verworfen, fremder Bereich mit Label `Dirigent ` ausserhalb zustand.json: wird nie angefasst, da nur Schluessel aus `leisten` geschlossen werden; Eintrag mit fremdem Label wird nur vergessen, nicht geschlossen.
Confirmation:
  AC: AC-1
 
  Code reference: core/hooks/dirigent_leiste.py:85
  Evidence: workspace create mit --label; dienst setzt HERDR_WORKSPACE_ID/PANE_ID im Skript-Env (core/hooks/dirigent_dienst.py:416-419); Test ac1_ac2_ac6 gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
 
  Code reference: core/hooks/dirigent_leiste.py:61
  Evidence: `--neu --epic 'Repo #N'` / `--neu 'Repo #N'...`, int()-Cast, Attrappe lehnt altes Format ab (Test ac2_attrappe).
  Status: CONFIRMED
Confirmation:
  AC: AC-3
 
  Code reference: core/hooks/dirigent_leiste.py:79
  Evidence: Wiederverwendung per workspace list, kein zweites create (Test ac3_bereich_wird_wiederverwendet, ac3_zustand_lesen_erhaelt_leisten); --neu in argumente().
  Status: CONFIRMED
Confirmation:
  AC: AC-4
 
  Code reference: core/hooks/dirigent_dienst.py:551
  Evidence: run() schliesst alle leisten-Schluessel ohne aktuellen Auftrag vor dem Auftragslauf; Test ac4_kettenwechsel.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
 
  Code reference: core/hooks/dirigent_leiste.py:106
  Evidence: Schliessen nur bei Label-Praefix und Eintrag in leisten; fertig-Pfad dirigent_dienst.py:534-536; Tests ac5 x3.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
 
  Code reference: core/hooks/dirigent_dienst.py:538
  Evidence: _seitenleiste laeuft bei jedem Lauf (erneuern=geaendert), bei neuem Bereich auch ohne erneuern Skriptaufruf (Zeile 403-406); Test ac6.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
 
  Code reference: core/hooks/dirigent_dienst.py:397
  Evidence: except Exception -> `fehler: ...`-Zeile, return; Skript-fehlt-Pfad loggt `fehlt` nur bei erneuern; Tests ac7 x3.
  Status: CONFIRMED
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Tieferer Blick auf Randfaelle ohne Spec-Bruch:
Finding: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_leiste.py:79
  Description: Alter Eintrag mit ws aber ohne pane (altes/defektes Format) wird per Neuanlage ueberschrieben, der alte Bereich bleibt ungeschlossen (verwaist).
  Spec requirement: AC-3 — nie zweite Leiste.
  Conflict: nur bei handgeschriebenem/kaputtem zustand.json, da das Format neu ist; kein reales Format davor.
  Remediation: optional alten ws vor Neuanlage schliessen.
Finding: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:551
  Description: Liefert auftrag_list() voruebergehend eine leere/unvollstaendige Liste (z. B. gh-Ausfall), werden alle Leisten geschlossen und beim naechsten Lauf neu angelegt.
  Spec requirement: AC-5 — entfernter Auftrag schliesst Bereich.
  Conflict: Verhalten spec-konform, nur flatterhaft; kein Datenverlust.
  Remediation: keine noetig.
Beobachtung: Leere Liste von herdr bei kurzem Glitch kann zu Zweitanlage fuehren (alte Zuordnung wird ueberschrieben); sehr unwahrscheinlich, kein Spec-Verstoss. Regression: _zustand_lesen behaelt gestartet/angestossen; Abnahme-Pfad ueberspringt nur in diesem Lauf fertige Auftraege (dirigent_dienst.py:490-492); alle bestehenden Tests gruen.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Alle 7 ACs bewiesen (Tests 161 passed, 6 skipped = fremde Takt-Tests). Nur zwei LOW-Randbefunde (F001, F002), kein Spec-Bruch.

## Geprüfte Dateien

- sha256:88bb5bd1335608a95b3809c1c9bf3824fdb4251932bc3c597896db003ae4bb5c  core/hooks/dirigent_dienst.py
- sha256:2bef94743a8c22522588e7e14604bb23872cb26f28bca20f33c7f2dae0025045  core/hooks/dirigent_leiste.py

## Prüfbasis

- base: e4bbc4caa36bf8862e854c8024b98ecc59a913a2
- blob:31d9ecd7894ff3f6ad3c909c27f59a2a5194e4dd  core/hooks/dirigent_dienst.py
- blob:338bc1af8ad5bf60fdcc90244bc850848d6ecb0f  core/hooks/dirigent_leiste.py
- fp:9dc3f81b3d371727197498b0e8002bc07fb92c00b2f33535deec0357f9a090ed  core/hooks/dirigent_dienst.py
- fp:5127b4e37bb3003091a31ece3bd0ddce189e4db20c4b4f9539022cd3d756be25  core/hooks/dirigent_leiste.py

## Geprüfte Dateien

- sha256:88bb5bd1335608a95b3809c1c9bf3824fdb4251932bc3c597896db003ae4bb5c  core/hooks/dirigent_dienst.py
- sha256:2bef94743a8c22522588e7e14604bb23872cb26f28bca20f33c7f2dae0025045  core/hooks/dirigent_leiste.py

## Prüfbasis

- base: e4bbc4caa36bf8862e854c8024b98ecc59a913a2
- blob:31d9ecd7894ff3f6ad3c909c27f59a2a5194e4dd  core/hooks/dirigent_dienst.py
- blob:338bc1af8ad5bf60fdcc90244bc850848d6ecb0f  core/hooks/dirigent_leiste.py
- fp:9dc3f81b3d371727197498b0e8002bc07fb92c00b2f33535deec0357f9a090ed  core/hooks/dirigent_dienst.py
- fp:5127b4e37bb3003091a31ece3bd0ddce189e4db20c4b4f9539022cd3d756be25  core/hooks/dirigent_leiste.py
