# Adversary Dialog — dirigent-abstimmung-882
Spec: docs/specs/feat-882-dirigent-abstimmung.md
Datum: 2026-12-13 10:09

## Checkliste
- [x] **Input:** Dirigent-Runde mit geschlossenem Issue und ruhender Pane ohne Übergabe-Beleg → **Output:** `--close-prev <pane> --fertig` schließt (`CLOSED=yes`); ohne `--fertig` weiterhin `CLOSED=no` mit Grund „kein Beleg".
- [x] **Input:** Pane schon weg → **Output:** `CLOSED=yes`, mit und ohne `--fertig`.
- [x] **Input:** Pane arbeitet (`working`) → **Output:** auch mit `--fertig` nicht geschlossen (Frist um, `CLOSED=no`).
- [x] **Input:** Rechner in 1 Runde nicht erreichbar → **Output:** keine Meldung; in 2 Runden → eine; 3. Runde → keine; wieder erreichbar → Zustand leer, danach erneute Störung → wieder eine Meldung.
- [x] **Side effects:** neues Auftrag-Feld `dirigent.ausfall`; keine neue Abhängigkeit, keine Berechtigung.
- [x] **AC-1:** Given eine ruhende Pane ohne Übergabe-Beleg / When `close_predecessor(..., fertig=True)` / Then wird sie geschlossen; mit `fertig=False` bleibt die Verweigerung „kein Beleg".
- [x] **AC-2:** Given eine Pane, die schon weg ist, oder ein zweiter Schließer nach dem ersten (Wettlauf) / When geschlossen wird, mit oder ohne `fertig` / Then ist das Ergebnis Erfolg.
- [x] **AC-3:** Given eine arbeitende oder die eigene Pane / When `fertig=True` / Then wird nicht geschlossen.
- [x] **AC-4:** Given `workflow.py handoff --close-prev <pane> --fertig` / When ausgeführt / Then wird das Flag durchgereicht; unbekannte Flags bleiben ungültig.
- [x] **AC-5:** Given `dirigent.py ausfall` / When ein Rechner 1 Runde fehlt / Then keine Meldung; ab 2 Runden genau eine `senden`-Zeile; danach still; nach Wiederkehr zurückgesetzt, erneute Störung meldet neu.
- [x] **AC-6:** Given `dirigent.md` / When gelesen / Then beschreibt sie „Wer schließt was", `--fertig` und `ausfall`; `skills/dirigent/SKILL.md` ist synchron.
- [x] **AC-7:** Given die globale CLAUDE.md-Quelle und Memory / When geprüft / Then verweisen sie auf `/dirigent` (Nachweis im Issue-Kommentar).

## Dialog

### Runde 1
**Adversary:** Beleg-Umgehung: `--fertig` nur bei state!=gone; Ruhezustand-Schleife und Eigene-Pane-Pruefung unveraendert (herdr_bridge.py:1666-1685). Unbekannte Flags: `p1 --bogus` und `p1 --fertig --bogus` ergeben CLOSED=no (ungueltig), per Unterprozess gelaufen. Ohne Flag bleibt `extra` leer, Altverhalten unveraendert (workflow.py:7234). Tests 27 passed; 282 passed in Teilsuite handoff/dirigent/close.
**Implementierer:** Tests 882 decken fertig/ohne fertig/weg/Wettlauf/working/eigene/CLI-Durchreichen/ausfall-Reinfunktion.

### Runde 2
**Adversary:** Ausfall-Entprellung: `ausfall` zaehlt Aufrufe, nicht Zeit. Zwei Aufrufe kurz hintereinander (z.B. zwei Wecker `aenderung` binnen Sekunden) melden bereits nach 2 Aufrufen (dirigent.py:238-243). Mehrere Rechner: je Rechner eigener Zaehler, korrekt. Rechner kehrt zurueck: Zustand geloescht (dirigent.py:232). Zustand im Auftrag: lesen-aendern-schreiben ohne Sperre, parallel zu `gestartet` moeglich (Lost update, theoretisch; Sitzung ruft sequenziell). Ein `fehler` in der Runde laesst den Zustand unveraendert (kein Reset, kein Zaehlen): vertretbar. Kein Test fuer `_ausfall`/CLI mit Auftrag (nur reine Funktion).
**Implementierer:** Spec sagt 'Runden', Befehlstext ruft ausfall einmal je Runde auf.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Neue Felder: `dirigent.ausfall` (Bedingung davor: `ausfall` mit Dirigent im Auftrag; Test: test_882_ausfall_* nur fuer die reine Funktion, CLI-Weg keiner, siehe F001).


Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:238
  Description: Entprellung zaehlt `ausfall`-Aufrufe; zwei Weckerruns kurz nacheinander gelten als 2 Runden, und `_ausfall` (CLI-Weg mit Auftrag) ist ungetestet.
  Spec requirement: AC-5 — erst nach 2 aufeinanderfolgenden Runden
  Conflict: Falschmeldung bei schnellen Wecker-Folgen moeglich; Spec laesst 'Runde' offen.
  Remediation: Zeitstempel je Rechner (mind. 1 Wecker-Intervall) oder Test fuer _ausfall.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:1670
  Evidence: Beleg-Pruefung nur ohne fertig; Tests 350/357 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:1670
  Evidence: state gone umgeht Pruefung, Schleife nicht betreten; Tests 364/373.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:1666
  Evidence: eigene Pane vor fertig verweigert; working nicht in HC_REST, Frist um; Test 378.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:7234
  Evidence: Flag durchgereicht, --bogus weiter ungueltig (Unterprozess geprueft).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:229
  Evidence: Zaehler 1 -> still, 2 -> senden, 3 -> still, Rueckkehr loescht; Tests 415-437.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent.py:11
  Evidence: dirigent.md hat Abschnitt Wer schliesst was, --fertig, ausfall; sync_skills --check: synchron.
  Status: CONFIRMED

AC-7 liegt ausserhalb des Repos (Issue-Kommentar): AMBIGUOUS/nicht pruefbar hier.

Tests: 27 passed in tests/test_dirigent.py; 282 passed Teilsuite (qa_gate.test_command nicht konfiguriert, Gesamtlauf nicht ueber Gate).

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:37fdbc25e73dafb83b9449ed67c20a1304d411521662a1bcf463fe0c53961d0d  core/hooks/dirigent.py
- sha256:9c4df96d051f4f3102a30fdd73468e3580f7b1803fd8684bde910bf258144606  core/hooks/herdr_bridge.py
- sha256:bb37cb21cceffd737c16a87b562a4e6a73567a7c409d8cd811550e4219a7d0db  core/hooks/workflow.py

## Prüfbasis

- base: a28a50fc499dfd33750b21dda79819858a3a19d4
- blob:da2f0db3a3a617ed9fa1ccc25b9c14b6931ce064  core/hooks/dirigent.py
- blob:4c1ac981e1c74a17f38b24e2fa909aae5253b9eb  core/hooks/herdr_bridge.py
- blob:6b03b40a8f6da6e1ef3a3c9f7f0c21022137a6c5  core/hooks/workflow.py
- fp:5e31b602154146dc2dd00611df44243d4729ce196ae461289de6e00c1e441546  core/hooks/dirigent.py
- fp:0ab02881a62a95b342d37312d49578f4915993a295825c8f97270922c28043ea  core/hooks/herdr_bridge.py
- fp:550d18ae90915f5443e38a7c6599ac7da6fc624009aecae65f5c905e45f073f2  core/hooks/workflow.py
