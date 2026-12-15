# Adversary Dialog — dirigent-keine-fenster-936
Spec: docs/specs/fast/dirigent-stand-ohne-fenster-936.md
Datum: 2026-12-15 18:51

## Checkliste
- [x] **AC-1:** Ein Lauf des Dienstes legt nie einen herdr-Arbeitsbereich an: kein `workspace create` und kein Aufruf des Leisten-Skripts, weder bei neuem noch bei laufendem Auftrag, Kette oder Epic.
- [x] **AC-2:** Stehen in `zustand.json` unter `leisten` noch „Dirigent …“-Bereiche, schließt der nächste Lauf jeden einmal (`workspace close`), leert `leisten` und schreibt je Bereich eine Protokollzeile; weitere Läufe schließen nichts mehr. Fremde Bereiche ohne Label-Präfix `Dirigent ` werden nie geschlossen.
- [x] **AC-3:** Je Auftrag schreibt jeder Lauf in `stand.json` (Ordner des Dienstes, ein Eintrag je Auftragsschlüssel) die Felder: Vorhaben (Text), fertig, von, läuft (Issue-Liste), als Nächstes (Issue-Liste), wartet auf PO (Issue-Liste), abschluss (Wahrheitswert) und Zeitpunkt. Die Datei wird atomar geschrieben; ein Schreibfehler ist nur eine Protokollzeile und lässt den Lauf nicht scheitern.
- [x] **AC-4:** „fertig“ zählt die Teile, die erledigt sind (geschlossen und abgenommen), „von“ alle Teile des Auftrags; „läuft“ sind die Teile mit offener Sitzung, „als Nächstes“ die bereiten Teile ohne Sitzung in Plan-Reihenfolge, „wartet auf PO“ die gemeldeten wartenden Sitzungen.
- [x] **AC-5:** Ist ein Auftrag erledigt, meldet der Dienst ihn selbst ab (Eintrag aus der Auftragsliste und aus `stand.json` entfernt, eine Protokollzeile): Kette, wenn alle Glieder erledigt sind; Epic, wenn alle Teile erledigt sind, das Epic selbst geschlossen ist und keine Abschluss-Sitzung (#919) mehr offen ist. Davor bleibt der Auftrag mit seinem Stand bestehen.
- [x] **AC-6:** Scheitert das Abfragen von Soll/Ist, bleibt der letzte Stand in `stand.json` stehen und der Auftrag wird nicht abgemeldet.
- [x] **AC-7:** Alle übrigen Abläufe (Starten, Anstoßen, Abnahme #915, Epic-Abnahme #916, Abschluss #919, Störungen #897) bleiben unverändert; die zugehörigen Tests bleiben grün.

## Dialog

### Runde 1
**Adversary:** Suite gelaufen (237 passed, 6 skipped, nur Altbestand). Diff gelesen. Angriffe: kaputte/Nicht-Dict-`stand.json`, Leisten mit Labeln `Dirigenten ...`, `dirigent x`, leere Auftragsliste (Probeskript, Scratchpad), Soll/Ist-Ausfall, Kette mit Gliedern, Epic geschlossen mit offener oder angeforderter Abschluss-Sitzung.
**Implementierer:** (nicht beteiligt)

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_leiste.py:36
  Evidence: bereich/label/argumente und Leisten-Skript-Aufruf sind entfernt, nur herdr und schliessen bleiben; Tests test_ac1_* gruen; kein `workspace create` im Code.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:366
  Evidence: Probelauf: Leisten {Dirigent Kette x, Dirigenten Kette, dirigent x} -> genau ein `workspace close w1`, leisten danach {}, zweiter Lauf ohne Aufruf (schliessen prueft startswith("Dirigent "), dirigent_leiste.py:44).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:411
  Evidence: atomar ueber _schreiben (tmp + os.replace), OSError nur Protokollzeile plus tmp-Aufraeumen; Felder in _stand_eintrag (:389). Kaputte stand.json ([ ] oder Muell) -> Vorgabe {}, Lauf Exit 0 (Probelauf).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:389
  Evidence: fertig via dirigent._erledigt (closed und abnahme None/erreicht), laeuft = Sitzungen + frisch gestartet, als_naechstes = dirigent._bereit in Plan-Reihenfolge, wartet aus melden_wartet-Aktionen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:422
  Evidence: Kette: alle Glieder erledigt; Epic zusaetzlich abschluss-frei und Epic geschlossen, Abfragefehler -> nicht erledigt; leere Soll -> nie erledigt (kein Abmelden einer leeren Kette). Abmelden :438 entfernt aus auftraege.json und stand.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:536
  Evidence: Ausfall in Soll/Ist gibt vor _auftrag_ende zurueck; stand wird aus alter Datei gelesen (:406) und unveraendert zurueckgeschrieben, kein Abmelden. Test test_ac6 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_dienst.py:567
  Evidence: 237 passed in tests/test_dirigent*.py und test_dienst_serverstart_918.py; Ablaeufe der Aktionen unveraendert. `_abschluss_angefordert` (:581) ist ueber AC-5 hinaus noetig und gefahrlos: wirkt nur lesend, nur fuer Epics, haelt den Auftrag hoechstens laenger (nie kuerzer); ein stehengebliebenes "angefordert" wird von dirigent_abschluss._starten/_verwerfen (:176) aufgeloest, der Auftrag also nicht dauerhaft blockiert.
  Status: CONFIRMED

### Runde 2
**Adversary:** Zweiter Blick auf Wechselwirkung mit Epic-Abnahme #916 und Abschluss #919: `abnahme["epics"]` wird nur aus laufenden Auftraegen gefuellt (dirigent_dienst.py:547). Wird ein Epic vom PO manuell geschlossen, waehrend alle Teile erledigt sind und eine Epic-Abnahme/Abschluss noch nicht angefordert ist, meldet sich der Auftrag im selben Lauf ab; _epic_lauf/_abschluss_lauf laufen in diesem Lauf noch, danach nicht mehr. Das ist durch die Spec (AC-5: Epic geschlossen = erledigt) gedeckt, kein Verstoss.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:422
  Description: Ein vom PO manuell geschlossenes Epic mit allen Teilen erledigt wird abgemeldet; eine noch ausstehende Epic-Abnahme (#916, Status po) wird danach nicht mehr vom Dienst weiterverfolgt.
  Spec requirement: AC-5 — Epic gilt als erledigt, wenn alle Teile erledigt, Epic geschlossen, keine Abschluss-Sitzung offen.
  Conflict: Kein Widerspruch zur Spec; nur Hinweis auf Folgewirkung. Nicht blockierend.
  Remediation: Optional: Abmelden zusaetzlich an offene Epic-Abnahme (epic_abnahmen.json status po) koppeln.

**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 237 passed, 0 failed, 6 uebersprungen (Altbestand)
Checklist: 7/7 proven; F001 LOW nicht blockierend.

## Geprüfte Dateien

- sha256:de19f3f70377f0c4b723f9d576393006d94dee4e9fea8d953a5bc0bfa2c87d3b  core/hooks/dirigent_dienst.py
- sha256:879e7fea1f96d3159f48e341089bbcf2721f4280b05fe80487900510ad253689  core/hooks/dirigent_leiste.py

## Prüfbasis

- base: 331c421ccd362f8dee26a933352d967550d956a3
- blob:93a607f10f8ed482e41a1de18120c3d93c90d44c  core/hooks/dirigent_dienst.py
- blob:485f98106b7900f6adf01abe0d2604b2456aaa34  core/hooks/dirigent_leiste.py
- fp:78f95d1fe3004e458d2a3f545da69b38da298ae05c1a1953d46e18aff33ee414  core/hooks/dirigent_dienst.py
- fp:a8b60d2fa62335ec6193084afb114570c71eb192c0c93e6b4ef521111db34580  core/hooks/dirigent_leiste.py

## Geprüfte Dateien

- sha256:de19f3f70377f0c4b723f9d576393006d94dee4e9fea8d953a5bc0bfa2c87d3b  core/hooks/dirigent_dienst.py
- sha256:879e7fea1f96d3159f48e341089bbcf2721f4280b05fe80487900510ad253689  core/hooks/dirigent_leiste.py

## Prüfbasis

- base: 331c421ccd362f8dee26a933352d967550d956a3
- blob:93a607f10f8ed482e41a1de18120c3d93c90d44c  core/hooks/dirigent_dienst.py
- blob:485f98106b7900f6adf01abe0d2604b2456aaa34  core/hooks/dirigent_leiste.py
- fp:78f95d1fe3004e458d2a3f545da69b38da298ae05c1a1953d46e18aff33ee414  core/hooks/dirigent_dienst.py
- fp:a8b60d2fa62335ec6193084afb114570c71eb192c0c93e6b4ef521111db34580  core/hooks/dirigent_leiste.py
