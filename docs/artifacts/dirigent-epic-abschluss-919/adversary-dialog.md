# Adversary Dialog — dirigent-epic-abschluss-919
Spec: docs/specs/fast/dirigent-epic-abschluss-919.md
Datum: 2026-12-15 15:28

## Checkliste
- [x] **AC-1:** Given die Epic-Abnahme ergibt „erreicht" und alle Teile sind fertig / When der Dienst mehrmals läuft / Then startet genau eine Sitzung „Abschluss Epic #n" auf dem eigenen Rechner, und das Epic bleibt offen.
- [x] **AC-2:** Given der Auftragstext der Abschluss-Sitzung / When sie startet / Then verlangt er die vier Berichtsteile, eine vorbereitete Vorführung oder einen Satz zum Grund, den Kommentar vor der Frage an den PO und verbietet Aktionen auf seinen Geräten ohne sein Wort „jetzt ist ein Test möglich“.
- [x] **AC-3:** Given der Kommentar „Epic-Abschluss: vorgestellt" liegt vor / When der Dienst mehrmals läuft / Then ist das Epic geschlossen, der PO-Satz genau einmal gemeldet und die Sitzung weiter offen.
- [x] **AC-4:** Given der Bericht liegt vor, aber ein Teil ist wieder offen / When der Dienst läuft / Then bleibt das Epic offen, und nach Abschluss des Teils folgt eine neue Abnahme-Runde.
- [x] **AC-5:** Given „Epic-Abschluss: bestätigt" und die Sitzung ist idle oder done / When der Dienst läuft / Then ist ihr Arbeitsbereich geschlossen und das Epic bleibt geschlossen.
- [x] **AC-6:** Given „Epic-Abschluss: Einwände" mit neuen Teil-Issues / When der Dienst läuft / Then ist das Epic wieder offen, die Sitzung geschlossen, die Teile starten über den Plan, und nach ihrem Abschluss folgen Abnahme und ein neuer Bericht.
- [x] **AC-7:** Given die Sitzung war beim PO, steht danach 30 Minuten idle und schrieb keine Antwort / When der Dienst läuft / Then steht ihre letzte Ausgabe im Epic und sie ist geschlossen; stand sie nie beim PO, bleibt sie offen.
- [x] **AC-8:** Given der Bericht ist 7 Tage alt und der PO hat nicht geantwortet / When der Dienst läuft / Then ist die Sitzung geschlossen, auch im Zustand „wartet", und vor Ablauf der 7 Tage bleibt sie offen.
- [x] **AC-9:** Given kein Bericht und die Sitzung steht 30 Minuten idle oder ihre Pane ist weg / When der Dienst läuft / Then entsteht genau eine Störung `abschluss_ohne_bericht`, keine zweite Sitzung, und das Epic bleibt offen.
- [x] **AC-10:** Given Abfrage, Start, Schließen oder Öffnen scheitert / When der Lauf endet / Then laufen andere Aktionen weiter, der nächste Lauf versucht es erneut, und ein Abfragefehler schließt oder öffnet nie ein Epic.
- [x] **AC-11:** Given eine Abschluss-Sitzung ist offen / When Plan und Leiste rechnen / Then belegt sie keinen Platz, erhält keine Aktion, und die Leiste des Auftrags bleibt mit dem Eintrag „Abschluss" stehen, bis sie geschlossen ist.
- [x] **AC-12:** Given `dirigent.py abschluss <repo>#<Epic>` für ein registriertes geschlossenes Epic mit fertigen Teilen / When der Dienst läuft / Then startet genau eine Abschluss-Sitzung; ohne Auftrag oder mit offenen Teilen kommt eine Fehlermeldung und nichts startet.

## Dialog

### Runde 1
**Adversary:** Testlauf `pytest tests/test_dirigent*.py -q -n 4`: 229 passed, 6 skipped. Vollsuite (docs/artifacts/dirigent-epic-abschluss-919/test-run-output.txt, `qa_gate --run` mangels `qa_gate.test_command` nicht nutzbar, Suite direkt gestartet): 5448 passed, 13 skipped, **4 failed**. Alle 4 Fehler gehen auf `core/commands/dirigent.md` zurueck: 3884 Bytes (Basis) -> 4475 Bytes, Budget 3900; Summe 52709 > 52200.

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/dirigent.py:434
  Description: Aenderung an `core/commands/dirigent.md` (+4 Zeilen fuer den Befehl `abschluss`) sprengt das Befehlsbudget (4475 > 3900 Bytes, Gesamt 52709 > 52200).
  Spec requirement: Was darf sich nicht aendern / DoD — Tests gruen
  Conflict: test_commands_slim_674/678/740 und test_wortlaut_proben_817::test_ac4 schlagen fehl.
  Remediation: dirigent.md kuerzen (Text in skills/dirigent/SKILL.md oder Hook-Docstring) oder Budget bewusst anheben.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/dirigent_abschluss.py:372
  Description: `_laeuft` schliesst das Epic auch dann, wenn nur ein Kommentar `Epic-Abschluss: bestätigt` (ohne `vorgestellt`) vorliegt (bericht=None, `bericht_um` aus erg). Probe test_p2: Epic `closed`, kein PO-Satz, kein Bericht.
  Spec requirement: Verhalten 6 — Erst wenn der Bericht-Kommentar vorliegt, schliesst der Dienst das Epic
  Conflict: `bestätigt`/`Einwände` ohne vorherigen Bericht wird als Bericht behandelt.
  Remediation: `_epic_schliessen` nur bei `bericht is not None` aufrufen.

Finding:
  ID: F003
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_abschluss.py:466
  Description: `anfordern` ueberschreibt `e["abschluss"]` bedingungslos, auch bei status `laeuft` mit offener Pane. Probe test_p1: zweiter Lauf startet eine zweite Sitzung `Abschluss Epic #950`, die erste Pane (p2) bleibt verwaist offen.
  Spec requirement: Verhalten 2 / AC-1 / AC-12 — genau eine Sitzung je Anforderung, ohne Auftrag/offene Teile kein Start
  Conflict: Doppelstart, verwaiste Sitzung ohne Aufsicht und ohne Platzausschluss-Eintrag.
  Remediation: bei status laeuft mit pane Fehlermeldung ("Abschluss laeuft schon") oder erst die alte Pane schliessen.

**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Weitere Angriffe, alle ohne Befund (Probeskript scratchpad/test_probe.py): doppelter Bericht-Kommentar -> PO-Satz genau einmal gemeldet (p3); `Einwände` bei geschlossenem Epic plus Statusabfragefehler -> kein Oeffnen (p4, `_schritt` gibt bei Abfragefehler True zurueck, dirigent_abschluss.py:389-392); `bestätigt` nach `vorgestellt` -> Sitzung zu (p5); Kommentare ohne Schreibrecht (NONE/CONTRIBUTOR) ignoriert (p6, :103); Einwände mehrere Laeufe -> genau ein Oeffnen (p7, `epic_offen`-Marke :333). `dirigent.plan()` unveraendert (Diff dirigent.py nur CLI-Zweig + Docstring; Plan-Eingabe wird ueber `_ohne_fragesitzungen` gefiltert, dirigent_dienst.py:433). Race Epic-Abnahme/Abschluss: `dirigent_epic.lauf` speichert vor `abschluss.lauf`, das `ablage()` frisch liest (dirigent_dienst.py:587-589); `_naechste_runde` gibt bei Status `abschluss` False (dirigent_epic.py:333), keine zweite Abnahme-Runde. Restrisiko (nicht bewertet, LOW): CLI `anfordern` schreibt ohne Sperre parallel zum Dienstlauf (Fenster klein, Ablage wird je Lauf komplett geschrieben).
**Implementierer:** (nicht beteiligt)

### Bestaetigungen
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_epic.py:250
  Evidence: `_erreicht` setzt Status `abschluss` und Feld `abschluss`, schliesst nicht; Tests test_ac1_*; Probe ueber 4 weitere Laeufe: 1 Start.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_abschluss.py:151
  Evidence: `auftrag_text` nennt 4 Berichtsteile, Vorfuehrung/Grund, Kommentar vor Frage (Schritt 3 vor 4), Geraeteverbot mit Wort „jetzt ist ein Test möglich".
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_abschluss.py:261
  Evidence: `_epic_schliessen` + `gemeldet`-Marke; Probe p3 und test_ac3: einmal gemeldet, Sitzung offen. (Einschraenkung F002)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_abschluss.py:266
  Evidence: nicht fertig -> `_verwerfen` (Status offen, neue Runde); test_ac4.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_abschluss.py:306
  Evidence: bestaetigt + idle/done -> `_zu`; Epic wird nicht geoeffnet; test_ac5, Probe p5.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_abschluss.py:329
  Evidence: `_einwaende` oeffnet Epic einmal, schliesst Sitzung, setzt `nicht_erreicht`; Wiederholung bei Fehlschlag; Probe p7, test_ac6.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_abschluss.py:310
  Evidence: `beim_po` + 30 min idle -> `_letzte_ausgabe` -> `_zu`; ohne `beim_po` bleibt offen; test_ac7.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_abschluss.py:308
  Evidence: FRIST_S ab `bericht_um` vor Idle-Pruefung, damit auch im Zustand wartet; test_ac8.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_abschluss.py:363
  Evidence: `ohne_bericht` einmal gesetzt, `_stoerungen` (:401) -> Fragesitzung; kein Neustart (Status laeuft); test_ac9.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_abschluss.py:434
  Evidence: Ausnahmen je Epic gefangen, Erfolg False, Abfragefehler True (:355, :390); `_abschluss_lauf` (dirigent_dienst.py:610) wirft nie; Probe p4, tests test_ac10_*.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_dienst.py:433
  Evidence: `offene_panes` in `_ohne_fragesitzungen` (kein Platz/keine Aktion); `_mit_abschluss` (dirigent_dienst.py:554) haelt Leiste, `argumente` (core/hooks/dirigent_leiste.py:61) haengt `:Abschluss` an; wartet.json aus `wartend` (:361).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent.py:434
  Evidence: CLI prueft Auftrag und `_fertig`, Fehlermeldung Exit 1 ohne Start; Stoerungs-Entscheidung `abschluss_ohne_bericht` in core/hooks/dirigent_stoerung.py:37. (Einschraenkung F003)
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)



## Round 3 (Nachpruefung der Fixes F001-F003)

F001 behoben: core/commands/dirigent.md 3342 Bytes, skills/dirigent/SKILL.md 5281 Bytes; `pytest tests/test_dirigent*.py` 231 passed, 6 skipped (skips vorbestehend); Vollsuite laut test-run-output.txt 5589 passed.
F002 behoben: core/hooks/dirigent_abschluss.py:363-371 wertet `einwaende` zuerst aus, ohne `vorgestellt` (`bericht is None`) schliesst nichts das Epic, auch nicht `bestaetigt`; Test test_f002 deckt es, spaeterer Bericht gilt weiter (AC-3 unveraendert).
F003 behoben: core/hooks/dirigent_abschluss.py:465 lehnt `anfordern` bei gesetzter `pane` ab; `_zu` entfernt `pane` erst nach erfolgreichem Schliessen (Zeile 231), danach ist der Befehl wieder moeglich.
Eigene Probe (Scratchpad, nicht im Repo): Einwaende ohne Bericht bei offenem Epic: Sitzung genau einmal geschlossen, Epic bleibt offen, nicht geschlossen, keine zweite Sitzung. Einwaende ohne Bericht bei geschlossenem Epic: genau eine Oeffnung ueber 3 Laeufe (Doppeloeffnung durch `epic_offen` verhindert). Nebenwirkungen auf AC-3/5/6/7/8/9: Tests gruen, Reihenfolge ohne_bericht (AC-9) nur bei `bericht is None` ohne Einwaende, AC-7/8 liegen hinter dem Bericht-Pfad unveraendert.
Restbeobachtung (LOW, kein Befund): fuer `einwaende` ohne Bericht gibt es keinen eigenen Test im Repo.

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
F001-F003 behoben, Nebenwirkungen nicht gefunden.
Tests: 231 passed (dirigent), Vollsuite 5589 passed, 0 failed

## Geprüfte Dateien

- sha256:cbb9f923bebe3d060f48181848294c66b5a87f44f00e7da1229dab384ecf504d  core/hooks/dirigent.py
- sha256:25e3d109b47ea639a1d4745027318c89f9a5b11b336e8d200daa70fe06dc1549  core/hooks/dirigent_abschluss.py
- sha256:88df0da46fcd9af8e8443268324efdd36b70e882974c853b71ede204f560a281  core/hooks/dirigent_dienst.py
- sha256:73222213945ab1de1ec3d038c55471f734d31bcdf69e714156e8be287bff23a3  core/hooks/dirigent_epic.py

## Prüfbasis

- base: ccd62f265b9b133a2a14fb0f5646fe8d06bfb16b
- blob:181a32d87084e04a6358470c78301b72dc7d8165  core/hooks/dirigent.py
- blob:4dd2d79f2807c7e95241234ad523e4a541d8d4a0  core/hooks/dirigent_abschluss.py
- blob:27fcdf5458da408049acada1757d27900ca0eeed  core/hooks/dirigent_dienst.py
- blob:ca89e59473433683278dc73981e8e52edc6c1fc3  core/hooks/dirigent_epic.py
- fp:527288fc4c2ecda7799b1490124269e89ac6a8e9628e1d0587a7fd43eff9bc65  core/hooks/dirigent.py
- fp:d39334cdc49c5e81bdd60d6b97c63328ad854daf0a47e3b40a74839e807870f4  core/hooks/dirigent_abschluss.py
- fp:99b7be0c54515d6d53ee9e96f0c762e40af062a548b7416320a50825b56b4ce8  core/hooks/dirigent_dienst.py
- fp:e3b5a989e6b989ef0e2ea72f5c595be32c962fdb708c1357afdb97684a059a96  core/hooks/dirigent_epic.py
