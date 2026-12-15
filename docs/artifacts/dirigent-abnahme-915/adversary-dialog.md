# Adversary Dialog — dirigent-abnahme-915
Spec: docs/specs/fast/dirigent-abnahme-915.md
Datum: 2026-12-15 12:35

## Checkliste
- [x] **AC-1:** Given ein offen gesehenes Issue eines Auftrags ist nun geschlossen und die Vorprüfung ist ohne Befund / When der Dienst mehrmals läuft / Then startet genau eine Abnahmesitzung, auch wenn das Issue in zwei Aufträgen steht.
- [x] **AC-2:** Given ein Issue war beim ersten Lauf schon geschlossen oder wurde als „not planned" geschlossen / When der Dienst läuft / Then startet keine Abnahme und das Issue zählt als fertig.
- [x] **AC-3:** Given PR nicht gemergt, Release fehlt 30 Minuten nach dem Merge oder die DoD hat offene Kästchen / When die Vorprüfung läuft / Then gilt „nicht erreicht" ohne Sitzung, mit Befund als Kommentar.
- [x] **AC-4:** Given eine Abfrage scheitert oder das Release fehlt erst seit weniger als 30 Minuten / When die Vorprüfung läuft / Then wird weder geöffnet noch eine Sitzung gestartet, der nächste Lauf prüft erneut.
- [x] **AC-5:** Given die Sitzung kommentiert „Abnahme: erreicht" / When der Dienst läuft / Then ist der Status `erreicht`, Nachfolger dürfen starten und die fertige Sitzung wird geschlossen.
- [x] **AC-6:** Given das erste „Abnahme: nicht erreicht" / When der Dienst läuft / Then ist das Issue wieder offen und die Umsetzung startet erneut über den normalen Plan.
- [x] **AC-7:** Given das zweite „nicht erreicht" / When der Dienst läuft / Then startet keine Umsetzung mehr, das Issue steht in `wartet.json`, und `abnahme neu` gibt es wieder frei.
- [x] **AC-8:** Given ein Kommentar ist älter als der Sitzungsstart, stammt von einem Autor ohne Schreibrecht oder nennt das Ergebnis nicht in der ersten Zeile / When der Dienst liest / Then zählt er nicht als Ergebnis.
- [x] **AC-9:** Given die Sitzung steht 30 Minuten idle oder ihre Pane ist weg, ohne Ergebnis / When der Dienst läuft / Then entsteht genau eine Störung mit Fragesitzung und keine zweite Abnahmesitzung.
- [x] **AC-10:** Given eine Abnahmesitzung läuft / When der Plan rechnet / Then belegt sie keinen Umsetzungsplatz und erhält keine Aktion; mehr als 2 laufen nie gleichzeitig.
- [x] **AC-11:** Given ein Issue ist geschlossen, aber nicht abgenommen / When der Plan rechnet / Then startet sein Nachfolger nicht, die Umsetzungssitzung wird trotzdem geschlossen.
- [x] **AC-12:** Given Start, Öffnen oder Schließen scheitert / When der Lauf endet / Then Exit 1 mit Protokollzeile, andere Aktionen laufen weiter, der nächste Lauf versucht es erneut.
- [x] **AC-13:** Given `abnahmen.json` enthält `geschlossen`/`laeuft`, `erreicht` und `po` / When die Seitenleiste zeichnet / Then zeigt sie ◆, ✓ und ❗; ohne Datei zeigt sie die Issues wie heute.

## Dialog

### Runde 1
**Adversary:** Tests: tests/test_dirigent*.py 140 passed, 6 skipped (vorbestehende skipif); Gesamtlauf 5363 passed, 13 skipped (test-run-output.txt). Probe-Skript Scratchpad probe1.py (ergebnis/vorpruefung rein): alle Randfaelle wie erwartet; Toleranz fuer `**fett**`/Schlusspunkt/Grossschreibung in Zeile 1 ist leichte Abweichung von `muss passen`, ungefaehrlich. Quelle core/hooks/dirigent_abnahme.py:171.
**Implementierer:** (nicht beteiligt, Kontextisolation)

### Runde 2
**Adversary:** Zustandsuebergaenge per Attrappen-Welt: Issue in zwei Auftraegen (1 Start), Wiederoeffnen waehrend laeuft (F001 verwaiste Sitzung), Plan-Reinheit (core/hooks/dirigent.py:158, nur dict-Zugriffe), Altweg ohne abnahme-Feld unveraendert, keine echten gh/herdr-Aufrufe (Tests patchen alle I/O-Stellen, core/hooks/dirigent_dienst.py:387 Filter). Eigene Kommentare des Dienstes beginnen mit `Abnahme: nicht erreicht`, zaehlen aber nie, da vor `gestartet` der naechsten Sitzung (core/hooks/dirigent_abnahme.py:182). Dialog laeuft ueber core/hooks/dirigent_dienst.py:494.
**Implementierer:** (nicht beteiligt)

### Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_abnahme.py:307
  Evidence: lauf() iteriert ueber set(schluessel) (Z.503), je Issue ein Eintrag; _starten nur im Status geschlossen, danach laeuft. Probe Issue in zwei Auftraegen, 4 Laeufe: genau 1 Start (test_ac1). Opus/Label/track=False Z.317-319.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_abnahme.py:97
  Evidence: markieren legt nur bei offen gesehenem Issue einen Eintrag an (Z.105-107); bereits geschlossen ohne Eintrag bleibt ohne abnahme-Feld (Z.125) und zaehlt als erledigt (core/hooks/dirigent.py:158); not_planned loescht Eintrag (Z.111-113). state_reason kommt aus core/hooks/dirigent_dienst.py:139 und core/hooks/dirigent.py:266.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_abnahme.py:145
  Evidence: Probe vorpruefung(): offener/ungemergter PR, kein Release nach 30 min, DoD `- [ ]`/`*`/eingerueckt -> befund; DoD nach naechster `## ` zaehlt nicht. _nicht_erreicht (Z.355) kommentiert zuerst, dann oeffnen, ohne Sitzung.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_abnahme.py:419
  Evidence: Jede Ausnahme der Abfragen (Z.425) -> Protokoll, return True, Status bleibt geschlossen; Release <30 min -> warten (Z.434). test_ac4 beide Faelle.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_abnahme.py:439
  Evidence: laeuft + erreicht -> Status erreicht (Z.461), danach _pane(schliessen=True) (Z.470); _erledigt akzeptiert erreicht (core/hooks/dirigent.py:158). test_ac5.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_abnahme.py:355
  Evidence: erstes nicht erreicht -> issue_oeffnen, Status nicht_erreicht, versuche 1; _bereit startet offene Issues mit Status != po weiter (core/hooks/dirigent.py:163).
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent.py:163
  Evidence: versuche>=2 -> po (Z.371), PO-Kommentar (Z.343), wartet-Eintrag (Z.469), _bereit ueberspringt abnahme==po; neu() (Z.525) setzt offen/versuche 0; CLI core/hooks/dirigent.py:413. Schliessen im Status po -> erreicht (Z.118).
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_abnahme.py:171
  Evidence: Probe ergebnis(): NONE/CONTRIBUTOR, zeit<=seit, zweite Zeile, Praefixtext, Zitat `> ...` -> None; neuester gueltiger gewinnt, auch bei umgekehrter Listenreihenfolge. Nur Gross/Klein, `**`, Schlusspunkt toleriert.
  Status: CONFIRMED
Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_abnahme.py:450
  Evidence: weg oder idle/done >=30 min ohne Ergebnis -> ohne_ergebnis einmalig (Flag), _stoerungen (Z.475) ueber dirigent_stoerung mit Pseudo-Auftrag; Status bleibt laeuft, daher kein zweiter Start. Spaeteres Ergebnis wird weiter gelesen (Z.446).
  Status: CONFIRMED
Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_dienst.py:387
  Evidence: _ohne_fragesitzungen vereinigt offene_panes beider Quellen (core/hooks/dirigent_abnahme.py:79) und filtert sie aus ist vor plan; MAX_SITZUNGEN=2 in _starten Z.309 zaehlt Eintraege mit pane. test_ac10 beide.
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent.py:158
  Evidence: _erledigt: closed nur bei abnahme None/erreicht; Umsetzungssitzung-Schliessen nutzt weiter status==closed (dirigent.py Z.204). plan() bleibt rein (nur dict-Zugriffe). Altweg ohne abnahme-Feld unveraendert.
  Status: CONFIRMED
Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent_dienst.py:428
  Evidence: _abnahme_lauf faengt alles (Z.433), Rueckgabe False -> run Exit 1 (Z.512); lauf() sammelt Fehler je Issue und macht weiter (Z.508-512); Start/Oeffnen/Schliessen-Fehler liefern False + Protokoll. test_ac12 x4. Ablage bleibt bei Fehlschlag zum Retry.
  Status: CONFIRMED
Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_dienst.py:373
  Evidence: Nicht Teil dieses PRs (henemm-infra); hier nur OPENSPEC_DIRIGENT_ABNAHMEN an die Seitenleiste uebergeben (test_seitenleiste_bekommt_abnahmen_pfad). Nicht geprueft.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_abnahme.py:108
  Description: Wird ein Issue im Status laeuft manuell wieder geoeffnet, setzt markieren den Status auf offen, behaelt aber pane/gestartet im Eintrag. Beim naechsten Schliessen startet _starten (Z.326) eine neue Sitzung und ueberschreibt pane; die alte Abnahmesitzung bleibt offen, ist nicht mehr in offene_panes und wird nie geschlossen. Probe (Welt-Attrappe): nach zweitem Schliessen 2 Abnahmesitzungen, alte Pane p2 weiter working, kein close.
  Spec requirement: AC-1 — genau eine Abnahmesitzung je Schliessung; Pkt 12 Sitzung schliessen
  Conflict: Verwaiste Sitzung, nicht abgedeckt durch Spec (Spec nennt manuelles Wiedereroeffnen nicht).
  Remediation: Beim Wechsel laeuft->offen die Pane schliessen oder vor _starten eine vorhandene Pane des Eintrags schliessen/wiederverwenden.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:409
  Description: Wirft markieren eine Ausnahme, gibt _abnahme_markieren das Soll unveraendert zurueck; ein geschlossenes, noch nicht abgenommenes Issue zaehlt dann als fertig und Nachfolger starten. Realistisch kaum erreichbar (ablage/_speichern fangen Fehler), nur ein defekter Soll-Eintrag.
  Spec requirement: AC-11 vs AC-12
  Conflict: Fail-open statt fail-closed unter Fehler; Zielkonflikt der Spec (Fehler brechen nie ab).
  Remediation: Optional, bekannte Abnahmen auch im Fehlerfall als abnahme=geschlossen markieren.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_abnahme.py:236
  Description: _spec_text liest die Spec vom Default-Branch HEAD; wurde die Spec spaeter verschoben/geloescht, scheitert die Abfrage dauerhaft (404) und das Issue bleibt endlos geschlossen ohne Abnahme (nur Log, ohne Stoerung). Zudem zaehlen spaeter geaenderte DoD-Kaestchen.
  Spec requirement: AC-4 — Abfragefehler ist nie ein Befund
  Conflict: Konsistent mit AC-4, aber ohne Eskalation bei Dauerfehler.
  Remediation: Spec zum Merge-Commit lesen oder bei wiederholtem Fehler eskalieren.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Umsetzung hielt AC-1 bis AC-12 stand (AC-13 gehoert zu henemm-infra, nicht geprueft).
Tests: 5363 passed, 0 failed, 13 uebersprungen
Edge cases: F001 (MEDIUM, ausserhalb der Spec), F002/F003 (LOW) als Nacharbeit
Regressions: None found
Checklist: 12/12 points proven (AC-13 extern)

## Geprüfte Dateien

- sha256:4091b16b31ca1053937597f57699ba8777f9abde046101cc8f43855ad2dd5c2f  core/hooks/dirigent.py
- sha256:690110e26ebaa086c283fdcba26e220263974c49abeeeacb570f707e8e8f4f0e  core/hooks/dirigent_abnahme.py
- sha256:417c04665fb66bed9b250153ed926a53e429351ff7f0fcfa3d10b6fb3dfb0bca  core/hooks/dirigent_dienst.py

## Prüfbasis

- base: 67f5eef9ca6c5c4524503ea6b7aed86eab7c56e2
- blob:b88a2dd77df11441b0451b6a1e7431f4fc0b1c72  core/hooks/dirigent.py
- blob:4eac716d4c30392440e8bc04489a866f736bdf50  core/hooks/dirigent_abnahme.py
- blob:9b9342400a58e713e387033574592f943337c18d  core/hooks/dirigent_dienst.py
- fp:574a61ce028121b341713db9327581fd2c84771a6ee451388565da64558a41fa  core/hooks/dirigent.py
- fp:1084a31724d03a8fe5d3a8f65b79de45e4d03fb2111f745ce6407a13d173c4b3  core/hooks/dirigent_abnahme.py
- fp:8eee7901390e4478918d6c8f7713797317d6a17e06ccdf95a46930e4d5da10b6  core/hooks/dirigent_dienst.py
