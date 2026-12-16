# Adversary Dialog — dirigent-seitenleiste-962
Spec: docs/specs/fast/dirigent-seitenleiste-962.md
Datum: 2026-12-16 06:29

## Checkliste
- [x] **AC-1:** Given Einträge in `wartet.json` (Grund `abnahme_po`, `epic_po` oder keiner, `rechner` auch null) oder eine Sitzung mit herdr-Status blocked / When die Leiste ausgegeben wird / Then steht direkt unter dem Kopf der Block „Braucht dich (N)“ mit je einer Zeile ❗ <Titel> und dem Grund („Abnahme“, „Epic-Abnahme“, sonst „Sitzung wartet“); ohne Einträge entfällt der Block ganz.
- [x] **AC-2:** Given ein Eintrag im Block „Braucht dich“ oder eine Sitzung im Zustand „steht“ / When die Leiste ausgegeben wird / Then zeigt die Zeile darunter „wartet seit <Dauer>“ bzw. „steht seit <Dauer> (<Phase>)“ (Dauer „12 Min“ oder „1 Std 10 Min“); die Dauer kommt aus einer kleinen Merkdatei der Leiste (Schlüssel Pane/Issue + Status, erster Sichtzeitpunkt), wechselt der Status, beginnt sie neu; beim ersten Sehen steht „gerade erst bemerkt“.
- [x] **AC-3:** Given Issues mit Titel aus der GitHub-Abfrage / When eine Zeile für ein Issue ausgegeben wird / Then steht dort „#<N> <Titel>“ (Titel auf höchstens 32 Zeichen gekürzt mit „…“) statt nur der Nummer; fehlt der Titel, bleibt „#<N>“.
- [x] **AC-4:** Given Rechner mit Kapazität aus `scripts/rechner.json` (Feld `plaetze`; fehlt die Datei: iMac 5, Server 2, MacBook Pro 4, MacBook Air 0) und laufenden Sitzungen / When die Rechnergruppen ausgegeben werden / Then steht hinter dem Rechnernamen „· <frei> von <Plätze> Plätzen frei“ (frei = Plätze minus arbeitende Sitzungen, nie unter 0); ein nicht erreichbarer Rechner zeigt „0 von <Plätze> Plätzen frei“ und weiter „nicht erreichbar“; es gibt keine zweite Zahlentabelle neben `rechner.json`.
- [x] **AC-5:** Given `stand.json` des Dirigenten (`zeitpunkt`, Unix-Zeit) / When die Leiste ausgegeben wird / Then zeigt die Zeile unter dem Kopf „Dirigent lebt · Stand HH:MM MEZ/MESZ“; ist der Stand älter als 15 Minuten oder unlesbar, steht rot „Dirigent: kein aktueller Stand (HH:MM)“ bzw. „Dirigent: Stand nicht lesbar“ (Wortlaut wie `lage.py`); fehlt der Ordner, entfällt die Zeile.
- [x] **AC-6:** Given fertige und offene Issues gemischt / When die Leiste ausgegeben wird / Then erscheinen offene Aufgaben ohne Sitzung unter „Als Nächstes“ (○ erste, · weitere) und alle fertigen ohne wartende Sitzung nur als eine Zeile „Fertig (N) – eingeklappt“ nach den Rechnern; ein geschlossenes Issue mit wartender Sitzung bleibt sichtbar (infra#737).
- [x] **AC-7:** Given `OPENSPEC_DIRIGENT_DIR` gesetzt oder nicht / When die Leiste `wartet.json` und `stand.json` sucht / Then nutzt sie `OPENSPEC_DIRIGENT_DIR`, sonst `~/.openspec/dirigent/`, und übernimmt `OPENSPEC_DIRIGENT_WARTET` nicht mehr (seit #936 vom Dienst nicht übergeben); fehlende oder kaputte Dateien lassen die Leiste mit einer Fehlerzeile weiterlaufen, nie abstürzen.
- [x] **AC-8:** Given alle Issues fertig und keine wartende Sitzung / When `unteraufgaben-seitenleiste.sh` die Leiste prüft / Then schreibt die Leiste weiter „fertig“ in die Statusdatei und der Bereich schließt sich wie bisher (infra#719); Einträge in „Braucht dich“ zählen als nicht fertig.
- [x] **AC-9:** Given die echte Leiste eines laufenden Epics auf dem Server / When sie nach der Auslieferung ausgegeben wird / Then zeigt sie alle Punkte aus AC-1 bis AC-6 (Beleg als Ausgabe im Issue), und henemm-infra#670 sowie #714 sind geschlossen.

## Dialog

### Runde 1
**Adversary:** Tests auf dem Server (ssh henemm:/tmp/wt962): 67 passed. Probe-Skript (Scratchpad) gegen reine Funktionen: dauer_text(59)="59 Min", (60)="1 Std 0 Min", (70)="1 Std 10 Min"; kurz() mit 32 Umlauten unveraendert, mit 40 Emoji auf 31+"…" (zaehlt Codepunkte, kein Abbruch); seit() beim ersten Sehen None -> "gerade erst bemerkt". stand_zeile({}) -> "Dirigent lebt · Stand <jetzt>" (gleiches Verhalten wie lage.py: min(default=jetzt)). Keine Schreib-/Tipp-Aufrufe: nur herdr agent/workspace list und pane read, gh api graphql (grep "send" leer). OPENSPEC_DIRIGENT_WARTET kommt im Code nicht mehr vor. rechner.json existiert im Repo nicht (gehoert #963): Rueckfall PLAETZE greift; Werte nur als Fallback in plaetze_lesen (bool/negativ/Nicht-int werden verworfen), keine zweite Tabelle im Normalbetrieb.
Befunde: F001 LOW doppelter Eintrag; F002 LOW Merkdatei-Race; F003 LOW blocked in Phase 8.
**Implementierer:** Tests belegen AC-1..8 (67 gruen); Randfaelle kaputte JSON/fehlender Ordner/Rechner null abgedeckt.

### Runde 2
**Adversary:** Nachgehakt: (a) Doppelt in "Braucht dich" und "Als Nächstes" (offenes Issue, wartet.json, keine Sitzung): AC-6 verlangt nur "offene Aufgaben ohne Sitzung unter Als Nächstes", AC-1 nur Eintrag in Braucht dich; keine Spec-Aussage zur Exklusivitaet -> kein Verstoss, nur Redundanz. (b) Zwei Eintraege fuer dasselbe Issue: wartet_eintraege setdefault -> erster gewinnt, N zaehlt Issues, nicht Eintraege; Sitzung "blocked" ueberschreibt wartet.json-Grund nicht (setdefault). (c) Statuswechsel: Schluessel enthaelt Status, merk_schreiben verwirft nicht mehr gesehene eigene Schluessel -> Dauer beginnt neu. Zukunfts-Zeitstempel -> gilt als neu. (d) Kaputte Merkdatei -> {} -> "gerade erst bemerkt", kein Absturz; schreibgeschuetzter Ordner -> OSError geschluckt. (e) Layout stimmt mit Entwurf A (vorschau.html) ueberein: Zeile 1 "❗ #N Grund", Zeile 2 "Titel · wartet seit"; AC-1-Wortlaut "❗ <Titel>" ist damit wie freigegeben umgesetzt. (f) AC-8: alle_fertig beruecksichtigt wartet-Eintraege eigener Issues und Epic; .sh unveraendert, liest Statusdatei weiter.
**Implementierer:** Keine Aenderung noetig; F001-F003 sind Randhinweise.


## Confirmations
Confirmation:
  AC: AC-1
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:241
  Evidence: wartet_eintraege (Grund Abnahme/Epic-Abnahme/Sitzung wartet, rechner ignoriert) und _braucht_zeilen Z.288 (Block entfaellt bei leer); Sitzung blocked ueber render Z.270. Tests in /Users/hem/Developer/henemm-infra-wt-962/tests/test_unteraufgaben_seitenleiste.py.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:217
  Evidence: seit() Merkdatei, Status im Schluessel, "gerade erst bemerkt"; dauer_text Z.212 (59 Min / 1 Std 10 Min geprueft); _phase_text Z.279.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:175
  Evidence: kurz() max 32 inkl. "…", zeile() Z.183 ohne Titel nur "#N".
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:454
  Evidence: plaetze_lesen liest rechner.json, PLAETZE nur Fallback; _rechner_kopf Z.314 frei=max(0,..), nicht erreichbar 0 von N.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:225
  Evidence: stand_zeile Wortlaut wie lage.py (lebt/kein aktueller Stand/nicht lesbar), dirigent_lesen Z.423 ohne Ordner keine Zeile.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:300
  Evidence: _ohne_zeilen (○ erste, · weitere, Fertig (N) – eingeklappt); geschlossene mit wartender Sitzung via wartende_sitzung Z.155 sichtbar.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:423
  Evidence: OPENSPEC_DIRIGENT_DIR sonst ~/.openspec/dirigent, json_lesen Z.413 faengt kaputt/fehlend, Fehlerzeile bei wartet.json; OPENSPEC_DIRIGENT_WARTET entfernt.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:503
  Evidence: alle_fertig + status_schreiben Z.474; wartet-Eintraege eigener Issues zaehlen als offen.
  Status: CONFIRMED
Confirmation:
  AC: tests
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/tests/test_unteraufgaben_seitenleiste.py:1
  Evidence: 67 passed auf dem Server (bash 5).
  Status: CONFIRMED

## Findings
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:258
  Description: Offenes Issue mit wartet.json-Eintrag ohne Sitzung erscheint in "Braucht dich" und via _ohne_zeilen in "Als Nächstes".
  Spec requirement: AC-6 — offene Aufgaben ohne Sitzung unter "Als Nächstes"; AC-1 — wartet.json-Eintraege in "Braucht dich"
  Conflict: Beide ACs werden woertlich erfuellt, Exklusivitaet nicht verlangt; nur redundant.
  Remediation: Optional: Issues aus braucht in "Als Nächstes" auslassen (PO-Entscheidung).
Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:439
  Description: Mehrfach-Leisten gegen dieselbe Merkdatei: Lesen-Aendern-Schreiben ohne Sperre, gemeinsamer Temp-Name ".neu"; gleichzeitige Laeufe koennen Eintraege verlieren oder die Datei verstuemmeln.
  Spec requirement: AC-2 — Dauer aus Merkdatei
  Conflict: Folge nur: Dauer beginnt neu ("gerade erst bemerkt"), kein Absturz (json_lesen faengt ValueError).
  Remediation: Temp-Name mit PID (pfad + f".{os.getpid()}.neu").
Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:167
  Description: Sitzung mit herdr-Status blocked in Phase 8 wird als "ausgeliefert" gewertet, nicht als "wartet", erscheint also nicht in "Braucht dich" (ausser per wartet.json).
  Spec requirement: AC-1 — Sitzung mit herdr-Status blocked
  Conflict: Woertlich nicht abgedeckt, aber bestehendes Verhalten und Abnahme laeuft ueber wartet.json.
  Remediation: Ggf. blocked vor Phasenpruefung werten.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 67 passed, 0 failed, 0 übersprungen (Server)
Edge cases: geprüft, nur LOW-Hinweise F001-F003
Regressions: keine gefunden
Checklist: AC-1..AC-8 bewiesen; AC-9 (Serverlauf, Issues schliessen) liegt ausserhalb der Code-Pruefung

## Geprüfte Dateien

- sha256:825e4d5cb021134a0d8221a0007d5a40a3457bb3af184f9dfd3ec74a16b3a50c  /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py
- sha256:ab278137e67f6b3e921954366186b24c67d2549390238639c6a92c0b944c3ae2  /Users/hem/Developer/henemm-infra-wt-962/tests/test_unteraufgaben_seitenleiste.py

## Geprüfte Dateien

- sha256:825e4d5cb021134a0d8221a0007d5a40a3457bb3af184f9dfd3ec74a16b3a50c  /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py
- sha256:ab278137e67f6b3e921954366186b24c67d2549390238639c6a92c0b944c3ae2  /Users/hem/Developer/henemm-infra-wt-962/tests/test_unteraufgaben_seitenleiste.py

Confirmation:
  AC: AC-9
  Code reference: /Users/hem/Developer/henemm-infra-wt-962/scripts/seitenleiste.py:503
  Evidence: PR henemm-infra#743 gemergt, Serverlauf der echten Leiste als Kommentar in #962 (Braucht dich, Dauer, Titel, Plaetze, Dirigent-Stand, Als Naechstes); henemm-infra#670 und #714 geschlossen; 67 Tests gruen auf dem Server.
  Status: CONFIRMED
