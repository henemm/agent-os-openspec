# Adversary Dialog — dirigent-epic-abnahme-916
Spec: docs/specs/fast/dirigent-epic-abnahme-916.md
Datum: 2026-12-15 14:03

## Checkliste
- [x] **AC-1:** Given ein Epic-Auftrag mit offenem Epic, dessen letztes Teil-Issue abgenommen ist / When der Dienst mehrmals läuft / Then startet genau eine Epic-Abnahmesitzung.
- [x] **AC-2:** Given ein Teil ist offen oder noch nicht abgenommen, das Epic ist schon geschlossen, hat keine Teile oder der Auftrag ist eine Kette / When der Dienst läuft / Then startet keine Epic-Abnahme.
- [x] **AC-3:** Given die Sitzung kommentiert „Epic-Abnahme: erreicht" mit PO-Satz / When der Dienst läuft / Then ist das Epic geschlossen, der PO-Satz genau einmal gemeldet und die fertige Sitzung geschlossen.
- [x] **AC-4:** Given „erreicht" liegt vor, aber ein Teil-Issue ist wieder offen / When der Dienst läuft / Then bleibt das Epic offen, und nach Abschluss des Teils folgt eine neue Runde.
- [x] **AC-5:** Given „nicht erreicht" und neue Teil-Issues / When der Dienst läuft / Then bleibt das Epic offen, die Teile starten über den normalen Plan, und nach ihrem Abschluss startet die nächste Runde.
- [x] **AC-6:** Given „nicht erreicht", aber 30 Minuten später weder ein neues noch ein offenes Teil-Issue / When der Dienst läuft / Then entsteht genau eine Störung `epic_ohne_luecken`.
- [x] **AC-7:** Given „warten bis" mit gültigem Zeitpunkt / When der Dienst davor und danach läuft / Then startet erst danach eine neue Sitzung; ein ungültiger Zeitpunkt zählt nicht als Ergebnis.
- [x] **AC-8:** Given das dritte „nicht erreicht" oder das dritte „warten" in Folge / When der Dienst läuft / Then startet keine weitere Runde, das Epic steht in `wartet.json`, und `abnahme neu` gibt es frei.
- [x] **AC-9:** Given die Sitzung steht 30 Minuten idle oder ihre Pane ist weg, ohne Ergebnis / When der Dienst läuft / Then entsteht genau eine Störung und keine zweite Epic-Sitzung.
- [x] **AC-10:** Given Abfrage, Start, Schließen oder Kommentar scheitert / When der Lauf endet / Then laufen andere Aktionen weiter und der nächste Lauf versucht es erneut; ein Abfragefehler schließt nie ein Epic.
- [x] **AC-11:** Given eine Epic-Abnahmesitzung läuft / When der Plan rechnet / Then belegt sie keinen Umsetzungsplatz und erhält keine Aktion; es läuft nie mehr als eine gleichzeitig.
- [x] **AC-12:** Given dieselbe Ausfallmeldung in 355 Läufen, auch aus zwei Aufträgen / When der Dienst läuft / Then entsteht ab dem 10. Lauf genau eine Störung `wiederholung` mit genau einer Fragesitzung.
- [x] **AC-13:** Given `melden_wartet`, `melden_steht` oder eine erfolgreiche Seitenleiste wiederholen sich beliebig oft / When der Dienst läuft / Then entsteht keine Störung `wiederholung`.
- [x] **AC-14:** Given dasselbe Issue wird zum dritten Mal gestartet, je weniger als 60 Minuten auseinander / When der Dienst läuft / Then entsteht die Störung; liegen mehr als 60 Minuten dazwischen, beginnt die Zählung neu.

## Dialog

### Runde 1
**Adversary:** Suite einmal komplett (Venv-Python 3.12, -n 4): 5415 passed, 13 skipped, 1 failed
(`tests/test_commands_slim_678.py::test_total_within_83kb`: Summe core/commands/*.md = 52118 Bytes, Budget 51800).
Ursache: dirigent.md wuchs um 428 Bytes; die Budgets in test_commands_slim_674/740 wurden angehoben, das in 678 nicht.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_epic.py:187
  Evidence: `_starten` startet nur bei status offen/None und fertig; Status laeuft sperrt weitere Starts (Probe: 5 Laeufe, genau 1 Start). Opus, Label, track=False.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:520
  Evidence: Epic wird nur fuer art == epic mit abnahme_ok registriert (Kette nie); `_fertig` verlangt closed + abgenommen; geschlossenes Epic kehrt in `_schritt` vor dem Start zurueck.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_epic.py:258
  Evidence: close, dann status erreicht, PO-Satz einmal gemeldet (Probe: Meldung scheitert -> Epic bleibt zu, 3 Laeufe, keine zweite Meldung); fertige Sitzung wird in `_schritt` geschlossen (Pane weg).
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_epic.py:260
  Evidence: nicht fertig -> status offen, kein Close (Probe: Teil offen, Epic bleibt offen); neue Runde ueber `_naechste_runde` sobald fertig.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_epic.py:307
  Evidence: neue Teile = soll minus teile; Start erst wenn fertig; Plan startet die Teile normal.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_epic.py:315
  Evidence: ohne neue und ohne offene Teile nach 30 min ergebnis_um -> ohne_luecken, ueber `_stoerungen` genau eine Fragesitzung.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_epic.py:73
  Evidence: Probe: ohne Zone, Datum allein, Leerzeichen-Format, Vergangenheit, > 7 Tage -> None; +01:00, Z, +0100 gueltig, Zeit relativ zum Kommentar. Start erst `jetzt >= bis` (Zeile 304).
  Status: CONFIRMED
Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_epic.py:243
  Evidence: idle >= 30 min oder Pane weg -> Flag ohne_ergebnis einmal; Status bleibt laeuft, keine zweite Sitzung; blocked -> wartet.json.
  Status: CONFIRMED
Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_epic.py:358
  Evidence: Probe: kommentare/status/soll werfen -> Epic nie geschlossen; nach Wiederherstellung genau ein Close und eine Meldung. Fehler pro Epic gekapselt (lauf), Dienst kapselt `_epic_lauf`.
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_dienst.py:436
  Evidence: `dirigent_epic.offene_panes` geht in `_ohne_fragesitzungen`; `dirigent.plan` im Diff unberuehrt (rein).
  Status: CONFIRMED
Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent_wiederholung.py:35
  Evidence: melden_rechner-Schluessel nur nach Rechner, zaehlt je Lauf einmal (setdefault Zeile 70); Schwelle 10; Stoerung ueber stoerung.behandeln, eine Frage je Schluessel.
  Status: CONFIRMED
Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_wiederholung.py:24
  Evidence: NIE und fragesitzung* ausgeschlossen; Aktionen mit ok-Ergebnis ausserhalb GEZAEHLT geben None.
  Status: CONFIRMED
Confirmation:
  AC: AC-14
  Code reference: core/hooks/dirigent_wiederholung.py:75
  Evidence: starten ab 3 (Zeile 93), Verfall bei >= 60 min seit zuletzt (strikt < fuer Fortsetzung), danach beginn neu.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_epic.py:279
  Evidence: dritte gleichartige Runde -> status po, Kommentar, wartend-Eintrag, `neu` gibt frei (Zeile 428). ABER nur gleichartig (siehe F004).
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent.py:416
  Evidence: CLI `abnahme neu` versucht da.neu, dann de.neu.
  Status: CONFIRMED
Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent_dienst.py:595
  Evidence: `_wiederholung_lauf` am Laufende, Fehler gekapselt.
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_stoerung.py:29
  Evidence: ENTSCHEIDUNG kennt die drei neuen Stoerungen.
  Status: CONFIRMED
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Gezielte Angriffe (Probetests, danach geloescht):

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: tests/test_commands_slim_678.py:33
  Description: TOTAL_BUDGET = 51800; Summe core/commands/*.md ist mit der Aenderung 52118 Bytes. Die Budgets in test_commands_slim_674 und _740 wurden angehoben, in _678 nicht.
  Spec requirement: Test Plan / DoD — Bestehende Tests zu #881 bis #922 bleiben grün, Tests grün.
  Conflict: Volle Suite ist rot (1 failed), kein VERIFIED moeglich.
  Remediation: TOTAL_BUDGET in test_commands_slim_678.py um mindestens 320 Bytes anheben (mit #916-Kommentar) oder dirigent.md kuerzen.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_epic.py:363
  Description: Wird das Epic waehrend der Sitzung (Status laeuft) extern geschlossen, kehrt `_schritt` im closed-Zweig nur ueber `_pane(..., schliessen=False)` zurueck. Status bleibt laeuft, Pane wird nie geschlossen (Probe: Pane idle, nach 6 Laeufen weiter laeuft/idle).
  Spec requirement: AC-11 — hoechstens eine Epic-Abnahme gleichzeitig; Punkt 9 — fertige Sitzung schliessen.
  Conflict: `_starten` (Zeile 190) blockiert danach jedes andere Epic dauerhaft, weil ein Eintrag mit Status laeuft bleibt; die Sitzung wird nicht aufgeraeumt und belegt weiter offene_panes.
  Remediation: Im closed-Zweig Status laeuft auf erreicht/geschlossen setzen und Pane schliessen (schliessen=True).

Finding:
  ID: F003
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_epic.py:98
  Description: `_lesen` nimmt die zweite Zeile wortwoertlich nach splitlines; eine Leerzeile zwischen Kopf und `Für den PO:` (haeufig bei Markdown) ergibt po=None (Probe: Epic wird geschlossen, aber `meldungen` leer).
  Spec requirement: AC-3 — PO-Satz genau einmal gemeldet (Punkt 4: zweite Zeile).
  Conflict: Der PO-Satz geht bei geringer Formabweichung still verloren, ohne Protokollzeile.
  Remediation: Erste nichtleere Zeile nach dem Kopf lesen oder Zeile `Für den PO:` irgendwo im Kommentar suchen; fehlenden Satz protokollieren.

Finding:
  ID: F004
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/dirigent_epic.py:283
  Description: Zaehlung in Folge nur bei gleicher Art (`folge.get("art") == wert`). Abwechselnd nicht erreicht / warten setzt auf 1 zurueck (Probe: 6 Runden, 7 Sitzungen, nie Status po).
  Spec requirement: AC-8 / Punkt 8 — nach dem dritten nicht erreicht oder dem dritten warten in Folge startet keine weitere Runde.
  Conflict: Woertlich lesbar als gleichartig, aber die Grenze soll unbegrenzte Opus-Runden verhindern; gemischte Folge umgeht sie. Spec mehrdeutig.
  Remediation: Entscheiden (PO): 3 in Folge ohne erreicht, gleich welcher Art; oder Gesamtzaehler; Spec klarstellen. AMBIGUOUS.

**Implementierer:** (nicht beteiligt)

Geprueft ohne Befund: Zeitzonen (Z, +01:00, +0100, ohne Zone, Leerzeichen; Gueltigkeit am Kommentarzeitpunkt), Rolle CONTRIBUTOR ignoriert, Kommentar vor Sitzungsstart ignoriert, Abfragefehler schliesst nie, Meldefehler lässt Epic zu (keine Doppelmeldung), Schluesselgleichheit melden_rechner (nur Rechner), plan() ungeaendert, Epic-Zaehler getrennt von abnahmen.json.


### Runde 3 (zweite Adversary-Runde, Nachpruefung der Fixes)
**Adversary:** Fixes F001-F003 gegen den Code geprueft; Randfaelle fuer `extern_geschlossen`.

Confirmation:
  AC: F001 (Budget test_commands_slim_678)
  Code reference: tests/test_commands_slim_678.py:33
  Evidence: Volle Suite im Worktree: 5419 passed, 13 skipped, 0 failed (test-run-output.txt).
  Status: CONFIRMED

Confirmation:
  AC: F002 (extern geschlossenes Epic blockiert andere nicht)
  Code reference: core/hooks/dirigent_epic.py:367
  Evidence: laeuft + closed -> Status extern_geschlossen, Pane wird ueber _pane geschlossen; _starten (Z.189) sieht nur noch Status laeuft. Test test_f002 belegt zweiten Start, Pane-Schliessung, kein Dienst-Close. extern_geschlossen startet bei fertigem Soll wie offen eine neue Runde (Z.344), nur wenn Epic wieder offen ist; geschlossen bleibt er ruhig. Zaehler/`po`/`warten` unveraendert; Epics ausserhalb des Laufs (kein Auftrag) bleiben unberuehrt wie zuvor.
  Status: CONFIRMED

Confirmation:
  AC: F003 (PO-Satz nach Leerzeile)
  Code reference: core/hooks/dirigent_epic.py:98
  Evidence: _lesen sucht `Für den PO:` in allen Zeilen nach dem Kopf; Tests test_f003_po_satz_auch_nach_leerzeilen und ..._protokollzeile (kein Satz -> Protokollzeile, Epic trotzdem zu).
  Status: CONFIRMED

Confirmation:
  AC: Regression durch Status extern_geschlossen
  Code reference: core/hooks/dirigent_dienst.py:520
  Evidence: Statuswert wird nur in dirigent_epic geschrieben/gelesen (grep); _stoerungen, neu(), _naechste_runde behandeln ihn ohne Sonderfall; keine neue Abhaengigkeit in dirigent.py, dirigent_stoerung.py, dirigent_wiederholung.py.
  Status: CONFIRMED

Confirmation:
  AC: unveraenderte Dateien ohne Regression
  Code reference: core/hooks/dirigent.py:416
  Evidence: `abnahme neu` unveraendert, Suite gruen.
  Status: CONFIRMED

Confirmation:
  AC: Stoerungs- und Wiederholungspfad
  Code reference: core/hooks/dirigent_stoerung.py:29
  Evidence: unveraendert, Suite gruen.
  Status: CONFIRMED

Confirmation:
  AC: Wiederholung
  Code reference: core/hooks/dirigent_wiederholung.py:35
  Evidence: unveraendert, Suite gruen.
  Status: CONFIRMED

Confirmation:
  AC: Seitenleiste/Dienst
  Code reference: core/hooks/dirigent_dienst.py:595
  Evidence: unveraendert, Suite gruen.
  Status: CONFIRMED

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_epic.py:367
  Description: Epic wird ausserhalb des Laufs geschlossen und verschwindet aus `epics` (Auftrag beendet): Status laeuft bleibt dann stehen und blockiert andere (Z.189). Dienst loescht Auftraege nicht bei Epic-Schluss, daher nur theoretisch.
  Spec requirement: AC-8 Robustheit
  Conflict: Randfall ohne Beleg im Betrieb.
  Remediation: Optional; kein Blocker.

**Implementierer:** (nicht beteiligt)
F004 bleibt bewusst nach Spec-Wortlaut (vom Auftraggeber entschieden).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Fixes F001-F003 wirksam, keine Regression. F004 laut Auftraggeber kein Befund; F005 LOW, nicht blockierend.
Tests: 5419 passed, 0 failed, 13 skipped.

## Geprüfte Dateien

- sha256:7cda0f1cd1a36246087d0c11291f7950cc2522642a4869aa0a9312865516966c  core/hooks/dirigent.py
- sha256:67bfeb021d90070111ec6c666fe27b6d375cc7c0947e877f87d867eff7ebe9d2  core/hooks/dirigent_dienst.py
- sha256:687dab34fe844425263c4503a1d91f54ced690f7164d27fc8fb7729f515ea44a  core/hooks/dirigent_epic.py
- sha256:245069337c845861577b32870c486448156fa8b055e647e4e4af8d20225e18d3  core/hooks/dirigent_stoerung.py
- sha256:99a180c807a7530401730e0820120cdf4ac72f49325f743560a3210f7650c3d5  core/hooks/dirigent_wiederholung.py
- sha256:83c895de59ec038b3058b0c07b56e4b96e827790ee7a7106e139d4ead6909efa  tests/test_commands_slim_678.py

## Prüfbasis

- base: e328ecd3c2f53f9907d607e2727cdf32d77e178e
- blob:e34b2493c8e8da216238d4d2152c66ad47146241  core/hooks/dirigent.py
- blob:060c6233b215a1f6474bc587ba6a9fb2a799415d  core/hooks/dirigent_dienst.py
- blob:7844ec6d493aa4eb072efc13bb0df68ea05b0872  core/hooks/dirigent_epic.py
- blob:57b817bd4ad44552384ef9ca9e961f53e329e5fc  core/hooks/dirigent_stoerung.py
- blob:3c99295cc42238e0dc1b222c9e1f0cb4ad690092  core/hooks/dirigent_wiederholung.py
- blob:81c0ef199b40f539d29e429f07b183e482bc96fc  tests/test_commands_slim_678.py
- fp:35d3608c9fee694432b22fab1f65303877377352a82081ef99c3b2c14a47a65b  core/hooks/dirigent.py
- fp:983a420a404b3e2c5657825af212831702397ea13337df3478a82ed636ff6f44  core/hooks/dirigent_dienst.py
- fp:480b7eeeeaa31a66416c4d54879b92b5442234c120faa9f85333a7d937118e10  core/hooks/dirigent_epic.py
- fp:3732d315ab5ef143c46bbdc44987d6fd4eaa7af22790bee081f7b1e7feac15ab  core/hooks/dirigent_stoerung.py
- fp:d34c189cbd4485a28d4b98a5276bd2f570262dca0c0d31c0ded24cc04eed03cd  core/hooks/dirigent_wiederholung.py
- fp:fba8d02d842a9484da989a0d906ac13c12fb7c6df1ddae7838bc545926e53396  tests/test_commands_slim_678.py
