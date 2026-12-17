# Adversary Dialog — sitzung-anmelden
Spec: docs/specs/modules/dirigent_sitzung_ohne_kennung.md
Datum: 2026-12-17 14:57

## Checkliste
- [x] **Input:** `agent list` und `workspace list` von herdr, Soll aus den Issues, `zustand.json`.
- [x] **Output:** Kein zweiter Start; einmalige Meldung "Sitzung ohne Kennung".
- [x] **Side effects:** Neuer Schlüssel `ohne_kennung` in `zustand.json`. Fehlt er, gilt er als leer
- [x] **AC-1:** Given eine Sitzung ohne Token mit Bereichs-Label "#60 Fundament · #85", Arbeitsordner auf `issue-12` und Titel "#13 X" / When die Sitzungsliste gelesen wird / Then gilt die Ersatznummer 85.
- [x] **AC-2:** Given Sitzungen mit den Labels "Fundament #85" und "#60 Teil von #85" und eine mit Label "Fundament #85" im Ordner `issue-12` / When die Sitzungsliste gelesen wird / Then gelten in dieser Reihenfolge 85, 60 und 12; ein Titel "Etwas #78" ohne Label liefert keine Nummer.
- [x] **AC-3:** Given #85 ist offen und bereit und eine Sitzung ohne Token läuft im Bereich "Fundament #85" / When der Plan berechnet wird / Then gibt es keine Aktion `starten` für #85 und genau eine Aktion `melden_ohne_kennung` mit Rechner, Fenster und dem oben wörtlich festgelegten Text.
- [x] **AC-4:** Given eine Sitzung ohne Token mit Ersatznummer N, und N ist frisch gestartet, registriert, durch eine Sitzung mit Token belegt, geschlossen, zurückgestellt, wartet auf einen Vorgänger oder ist nach Fehlstarts gesperrt (je ein Fall) / When der Plan berechnet wird / Then gibt es keine Aktion `melden_ohne_kennung`.
- [x] **AC-5:** Given eine Sitzung ohne Token mit Bereichs-Label "Fundament · #85" / When der Plan für das bereite #85 berechnet wird / Then gibt es weder `starten` noch `melden_ohne_kennung`.
- [x] **AC-6:** Given eine Sitzung ohne Kennung bleibt über mehrere Dienstläufe bestehen / When der Dienst zweimal läuft / Then steht genau eine Meldungszeile in `dirigent.log` und `zustand.json` führt Fenster und Aufgabe unter `ohne_kennung`; ein zweites Fenster oder eine andere Aufgabe im selben Fenster erzeugt je eine weitere Zeile.
- [x] **AC-7:** Given eine neue Meldung "Sitzung ohne Kennung" / When der Dienstlauf sie verarbeitet / Then wird keine Fragesitzung gestartet und kein Störungseintrag angelegt.
- [x] **AC-8:** Given eine ruhende Sitzung ohne Token im Bereich "Fundament #41" bzw. "Fundament · #41" in einem bekannten Projekt und #41 ist geschlossen / When der Schliesslauf länger als 10 Minuten beobachtet / Then wird kein Fenster geschlossen.
- [x] **AC-9:** Given eine Sitzung ohne Token im Bereich "Fundament #85" / When die Plan-Fenster-Übersicht erzeugt wird / Then erscheint dort keine Aufgabe #85.
- [x] **AC-10:** Given die Anleitung / When der Nutzer in `docs/dirigent.md` nachliest / Then findet er "Sitzung ohne Kennung" samt der Abhilfe (Marke "· #N" anhängen oder Sitzung schliessen).

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt verlangt. Testlauf `tests/test_dirigent*.py tests/test_herdr_sidebar_466.py -n 4`: 892 passed, 8 skipped. Gezielter Lauf (1061, 938, 1075, 1071, Release-Tests): 184 passed, 0 skipped (`adversary-test-output.txt`). Keine Vollsuite und kein `qa_gate.py --run` (Vorgabe des Auftrags).
**Implementierer:** (nicht befragt; Antworten ergeben sich aus den Code-Belegen.)

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent.py:621
  Evidence: `angemeldet` stammt aus agent/workspace list; Soll und zustand.json gehen über `_kandidaten` bzw. `_vorbereiten` ein.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/dirigent.py:395
  Evidence: Gemeldet wird nur, was ohne die Sitzungen ohne Token bereit wäre; mit ihnen ist die Nummer belegt, also kein Start (test_ac3, test_ac6).
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/dirigent_dienst.py:263
  Evidence: Fehlender oder kaputter Schlüssel wird `{}`; Schlüssel wird durchgereicht und überlebt den nächsten Lauf (test_ac6).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/lage_uebersicht.py:197
  Evidence: Marke vor Pfad, Titel, Label-Anfang; test_ac1 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:205
  Evidence: Label-Ende nur als letzte Stufe; test_ac2 grün. Probe: "PR#12" -> 12 (bekannte Grenze), "x · #85 (alt)" -> keine Nummer.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:402
  Evidence: Aktion mit issue, rechner, pane, Wortlaut (Zeile 35) identisch zur Spec; test_ac3 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:394
  Evidence: `rest` entfernt nur Sitzungen ohne Token; Fehlstart-Eintrag (ohne `ohne_token`) bleibt belegt; alle parametrisierten Fälle grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:391
  Evidence: `angemeldet` schließt die Meldung aus, die Nummer bleibt belegt; test_ac5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:416
  Evidence: Merker je `rechner|pane` mit issue; test_ac6 grün (zweimal, zweites Fenster, andere Aufgabe). Der nach RED ergänzte Schritt `_abnahme_erreicht` stellt nur die Vorbedingung her (#86 folgt #85 in der Kette), die Erwartung ist unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_stoerung.py:23
  Evidence: Art in KLARE_ARTEN, `ist_unklar` False; test_ac7 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/lage_uebersicht.py:47
  Evidence: `dirigent_fenster._nummer` nutzt unverändert nur den Label-Anfang; test_ac8 (beide Labels) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/lage_uebersicht.py:241
  Evidence: Anzeige nutzt nur das Token; test_ac9 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: docs/dirigent.md:74
  Evidence: Abschnitt "Sitzung ohne Kennung" mit Marke "· #N" und Schließen; test_ac10 grün.
  Status: CONFIRMED

### Runde 2
**Adversary:** Bruchversuche per Sonde gegen `plan`/`_ersatz_nummer`: Rechner-/Repo-Verwechslung, Merker über Läufe und Aufträge, Limit-Pause, #1075, Label-Randfälle, eigene Sondersitzungen, Schließen. Ergebnis: ein kleiner Fehler (F001), drei Randnotizen; kein AC widerlegt.
**Implementierer:** (nicht befragt.)

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:372
  Description: `_eigene_meldung(a, a, ...)` bekommt die Aktion statt der Sitzung; der Aktion fehlt `repo`, also zählt nur die Nummer. Die #1075-Meldungen (Zeile 369) prüfen dagegen Repo und Nummer.
  Spec requirement: "Bei mehreren Aufträgen meldet nur der zuständige (`_eigene_meldung`, wie bei allen `melden_*`)".
  Conflict: Probe A: eigene={(y,85),(x,12)}, Sitzung aus Repo x mit #85, Soll y#85 -> Meldung. Trifft nur Ketten über mehrere Repos mit gleicher Nummer; die Besetzt-Regel selbst vergleicht schon seit #938 nur Nummern.
  Remediation: Sitzung mitführen und `_eigene_meldung(a, b, ...)` aufrufen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:416
  Description: Der Merker wird nur im Speicher gesetzt und erst später mitgeschrieben (nächster Auftrag bzw. Laufende), `angestossen` dagegen sofort. Bricht der Lauf dazwischen ab (oder wirft `dirigent_limit.abschluss`), erscheint die Zeile erneut.
  Spec requirement: AC-6 (einmalig); im Normalablauf erfüllt.
  Conflict: Nur bei Abbruch.
  Remediation: Nach dem Setzen `_zustand_sichern(zustand)` aufrufen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:675
  Description: `_runde` (CLI `plan`/`warten`) filtert Sondersitzungen nicht (kein `_ohne_fragesitzungen`). Deren Labels "Frage #N" und "Abnahme #N" liefern jetzt am Label-Ende eine Nummer; die CLI kann das eigene Fenster als "Sitzung ohne Kennung" melden. Der Dienstlauf filtert sie (offene Panes). `dirigent_registrierung` hält ihretwegen die Registrierung, solange das Fenster lebt.
  Spec requirement: keines (Known Limitations nennt nur fehlenden Merker in `plan`/`warten`).
  Conflict: Nur Diagnose-Ausgabe bzw. Verzögerung; kein Dienstverhalten betroffen.
  Remediation: Optional Sondersitzungen auch in `_runde` ausfiltern.

Randnotizen (spec-konform, keine Befunde):
- Merker hält je Fenster nur die letzte Aufgabe: 85 -> 86 -> 85 meldet 85 erneut (Datenformat laut Spec).
- Limit-pausierte Sitzung: `melden_pausiert` und `melden_ohne_kennung` nebeneinander; offene Frage: `melden_wartet` und `melden_ohne_kennung` nebeneinander. Beides widerspruchsfrei.
- "#60 Fundament · #85": #1071 ordnet das Fenster weiter #60 zu (Label-Anfang), wie vor der Änderung; die Spec lässt `dirigent_fenster.py` bewusst unverändert.
- Der 1075-Testhelfer blendet nach RED `melden_ohne_kennung` aus; berechtigt, weil die Aktion zusätzlich kommt. Die Datei fehlt in der Spec-Tabelle "Affected Files".

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 892 passed, 0 failed, 8 übersprungen (gezielte Dirigent-Tests, keine Vollsuite)
Checklist: 13/13 Punkte belegt
Offen: F001 bis F003 (alle LOW), nicht blockierend

## Geprüfte Dateien

- sha256:e7d7dd14717419ea0166463cf4ecb7e46f3015013024f82dab330cab77e9688e  core/hooks/dirigent.py
- sha256:8ba1dc1c88c13759138cc2f319501ad2dc89f65ad27ce739be8d367b172083a5  core/hooks/dirigent_dienst.py
- sha256:76ffe202f405369fab8cac743865bdcc465b5caaccfb9696f196fcd902c66d17  core/hooks/dirigent_stoerung.py
- sha256:62fe623ce795e2d48828a56f8e37f18245e48d356e061641817e749f67b0588c  core/hooks/lage_uebersicht.py
- sha256:4eb6eb800b47f72e425a1a83e565eedf3d89a7b686d0f60db77bfcf8a6d07bde  docs/dirigent.md

## Prüfbasis

- base: 6ac656d6c5101d7679357319e2ca016495f3fa22
- blob:4e5040c64ff06d9ca8b10a02acfe58d799a53916  core/hooks/dirigent.py
- blob:804b92f530ca7c13e61694252f63f8cf0552adc9  core/hooks/dirigent_dienst.py
- blob:02cd5007a4241ee5ffe7bd6d8b826a9f848455d8  core/hooks/dirigent_stoerung.py
- blob:1a0bf5fbe0c60b411efc78c25077805b2bb130c5  core/hooks/lage_uebersicht.py
- blob:68ed5e18b7fdab08f87a3b14212d17c2f167a402  docs/dirigent.md
- fp:d8d411180757c675f8768da627607a8209d6db8e7fcc7d0a83a2300e780f4033  core/hooks/dirigent.py
- fp:03ce65888462d4e8c69d7466c6118cc2c049a0baa7a793a40a298fc080853868  core/hooks/dirigent_dienst.py
- fp:56972daf4a2cc8e7bfc08cafbe6fe2de6b4786ce81450e3ee59febd991283f9d  core/hooks/dirigent_stoerung.py
- fp:c76f05fa2ad046ad1e9aeb7ed67eda21f18bbf3c9c67884b891383d20776ea64  core/hooks/lage_uebersicht.py
- fp:6c8246ed3e6699ced5509028c05c9a33dd86db9bf711b961f7db7d8a0a9f39a9  docs/dirigent.md

## Geprüfte Dateien

- sha256:e7d7dd14717419ea0166463cf4ecb7e46f3015013024f82dab330cab77e9688e  core/hooks/dirigent.py
- sha256:8ba1dc1c88c13759138cc2f319501ad2dc89f65ad27ce739be8d367b172083a5  core/hooks/dirigent_dienst.py
- sha256:76ffe202f405369fab8cac743865bdcc465b5caaccfb9696f196fcd902c66d17  core/hooks/dirigent_stoerung.py
- sha256:62fe623ce795e2d48828a56f8e37f18245e48d356e061641817e749f67b0588c  core/hooks/lage_uebersicht.py
- sha256:4eb6eb800b47f72e425a1a83e565eedf3d89a7b686d0f60db77bfcf8a6d07bde  docs/dirigent.md

## Prüfbasis

- base: 6ac656d6c5101d7679357319e2ca016495f3fa22
- blob:4e5040c64ff06d9ca8b10a02acfe58d799a53916  core/hooks/dirigent.py
- blob:804b92f530ca7c13e61694252f63f8cf0552adc9  core/hooks/dirigent_dienst.py
- blob:02cd5007a4241ee5ffe7bd6d8b826a9f848455d8  core/hooks/dirigent_stoerung.py
- blob:1a0bf5fbe0c60b411efc78c25077805b2bb130c5  core/hooks/lage_uebersicht.py
- blob:68ed5e18b7fdab08f87a3b14212d17c2f167a402  docs/dirigent.md
- fp:d8d411180757c675f8768da627607a8209d6db8e7fcc7d0a83a2300e780f4033  core/hooks/dirigent.py
- fp:03ce65888462d4e8c69d7466c6118cc2c049a0baa7a793a40a298fc080853868  core/hooks/dirigent_dienst.py
- fp:56972daf4a2cc8e7bfc08cafbe6fe2de6b4786ce81450e3ee59febd991283f9d  core/hooks/dirigent_stoerung.py
- fp:c76f05fa2ad046ad1e9aeb7ed67eda21f18bbf3c9c67884b891383d20776ea64  core/hooks/lage_uebersicht.py
- fp:6c8246ed3e6699ced5509028c05c9a33dd86db9bf711b961f7db7d8a0a9f39a9  docs/dirigent.md
