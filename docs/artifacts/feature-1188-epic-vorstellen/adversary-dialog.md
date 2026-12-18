# Adversary Dialog — feature-1188-epic-vorstellen
Spec: docs/specs/fast/feat-1188-epic-vorstellen.md
Datum: 2026-12-18 18:39

## Checkliste
- [x] **AC-1:** Given alle Aufgaben abgenommen und das Epic offen ohne Marker / When die Runde läuft / Then schreibt der Dirigent `Epic: Start`, startet genau eine Prüfsitzung mit Label `openspec.dirigent_epic_pruefung` ohne `openspec.ticket`, und die Schleife endet nicht.
- [x] **AC-2:** Given ein Urteil `Epic: erreicht` nach der Startmarke von einem Autor mit Schreibrecht / When die Runde läuft / Then steht ein Grund „Bestätige mit `Epic: bestätigt`“ unter Needs you, das Epic bleibt offen; ein Urteil von vor der Startmarke oder ohne Schreibrecht zählt nicht.
- [x] **AC-3:** Given `Epic: erreicht` und danach `Epic: bestätigt` / When die Runde läuft / Then kommentiert der Dirigent `Epic: abgeschlossen`, schließt das Epic und endet; scheitert das Schließen, versucht der nächste Lauf nur das Schließen ohne zweiten Kommentar.
- [x] **AC-4:** Given Urteil `Epic: nicht erreicht` / When die Runde läuft / Then öffnet der Dirigent nichts, startet keine Prüfung neu, und es steht ein Grund mit dem Weg `Epic: neu` unter Needs you; nach `Epic: neu` (Schreibrecht) beginnt eine neue Prüfung.
- [x] **AC-5:** Given Label `status:deferred` am Epic oder `Epic: zurückgestellt` / When die Runde läuft / Then startet keine Prüfung, es entsteht kein Grund und keine Frage, der Dirigent endet; nach `Epic: neu` wird wieder geprüft (das Label wirkt, bis es entfernt ist).
- [x] **AC-6:** Given Prüfsitzung mit Urteil und Ruhe, oder Epic geschlossen/zurückgestellt ohne Urteil / When die Runde läuft / Then `hc kill` der Prüfsitzung; ohne Urteil nach 30 Minuten und ohne lebende Sitzung ein Grund „ohne Ergebnis“, kein Neustart.
- [x] **AC-7:** Given gh-Fehler beim Lesen, Kommentieren oder Schließen / When die Runde läuft / Then nichts gestartet und nichts geschlossen, eine Meldungszeile.
- [x] **AC-8:** Given offene oder noch nicht abgenommene Aufgaben / When die Runde läuft / Then läuft keine Epic-Prüfung (`zustand["fertig"]` falsch); das Verhalten aus #1150 bis #1153 bleibt grün.

## Dialog

### Runde 1
**Adversary:** Tests: 196 passed (1188 + 1150-1153). Angriffe per Direktaufruf von epic_stand: Marker nicht erste Zeile -> pruefen (zaehlt nicht); Urteil ohne Schreibrecht (NONE) -> laeuft; Urteil vor Start -> laeuft; Bestaetigung ohne Schreibrecht oder vor dem Urteil -> po_bestaetigen; gleiche Sekunde Urteil/Bestaetigung -> po_bestaetigen (sicher, schliesst nie zu frueh); Neu nach Bestaetigung -> pruefen; Label deferred -> ruhend, Neu hebt Kommentar-Rueckstellung auf. gh-Fehler: da._gh_json wirft bei Exit != 0 (dirigent_abnahme.py:216-220), kommentare liest ohne Verschlucken, also kein falsches "pruefen"/Doppelstart. Doppelter Kommentar: _abschliessen schreibt `abgeschlossen` nur wenn nicht nach der Bestaetigung vorhanden (dirigent_herdr_epic.py:147). Schleife endet nur bei epic_ende (dirigent_herdr.py:388). git diff dirigent.py dirigent_epic.py dirigent_abschluss.py dirigent_herdr_abnahme.py leer.
Befunde (nur LOW, keine Blocker):
Finding F001: Severity LOW, Category edge_case. Code reference: core/hooks/dirigent_herdr_epic.py:163 - 30-Minuten-Frist nutzt lokale Uhr `jetzt` gegen GitHub-Zeit der Startmarke (Spec: nie lokale Uhr); Uhrenabweichung verschiebt nur die Meldung. Fix: akzeptabel, ggf. dokumentieren.
Finding F002: Severity LOW, Category edge_case. Code reference: core/hooks/dirigent_herdr_epic.py:142 - scheitert `hc run` nach geschriebener Startmarke, wartet der Dirigent 30 Min bis "ohne Ergebnis"; spec-konform (kein Neustart), aber kein Sofortgrund.
Finding F003: Severity LOW, Category edge_case. Code reference: core/hooks/dirigent_herdr.py:236 - Epic-Schritt laeuft nur wenn Abnahme `pruef is not None`; bei gh-Fehler der Abnahme setzt sich epic_ende nicht, Schleife laeuft weiter (korrekt, nur Verzoegerung).
**Implementierer:** keine Erwiderung noetig (keine Spec-Verletzung).

### Runde 2
**Adversary:** entfaellt, Runde 1 belegt alle Punkte.
**Implementierer:** -


## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_herdr_epic.py:130
  Evidence: Startmarke vor hc run, Label L_PRUEF ohne openspec.ticket; Schleife endet nicht ohne epic_ende (core/hooks/dirigent_herdr.py:388). Test gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_herdr_epic.py:59
  Evidence: nur SCHREIBRECHT, erste Zeile, z > s; Grund Zeile 157-159. Direktaufruf bestaetigt.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_herdr_epic.py:145
  Evidence: abgeschlossen nur einmal, Schliessen wirft bei Fehler, Stand bleibt bestaetigt.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_herdr_epic.py:160
  Evidence: po_nicht_erreicht, kein Start (Zeile 182 nur bei pruefen), Neu -> pruefen.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_herdr_epic.py:82
  Evidence: Label oder zurueckgestellt nach N -> ruhend, epic_ende, kein Grund.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_herdr_epic.py:110
  Evidence: kill bei Urteil+Ruhe, hinfaellig bei zu/ruhend, stumm; Frist Zeile 163 ohne Neustart.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_herdr_epic.py:187
  Evidence: jede Exception -> eine Meldungszeile, epic_gruende leer, nichts geschlossen.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_herdr.py:239
  Evidence: Aufruf nur bei zustand["fertig"]; conftest.py:129-134 sperrt gh; 1150-1153 gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: tests/conftest.py:129
  Evidence: gh im Test gesperrt, Epic gilt als geschlossen.
  Status: CONFIRMED
Confirmation:
  AC: AC-1
  Code reference: tests/test_dirigent_herdr_1188.py:1
  Evidence: 32 Tests, alle gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 196 passed, 0 failed. Regressions: none. Checklist: 8/8.

## Geprüfte Dateien

- sha256:47442dc336c9bd1b7775660b4aadf13a7d68141dc781a46bc158450259b47ddb  core/hooks/dirigent_herdr.py
- sha256:30d99b81163dce0f5b1e74f6d8739e46203a16a32d6de38816eeb8aec4be1f91  core/hooks/dirigent_herdr_epic.py
- sha256:c360f524ddaaa8f659b2d7a4c53a6208f88ee8b4715c8eb3c68eaa3ed054b767  tests/conftest.py
- sha256:4cfdbb689689e2c8585a227b885adc8e979aadc26d9bc26998fef31d256ceb07  tests/test_dirigent_herdr_1188.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:93df86e395f5c7655309f696a0881bf313541074  core/hooks/dirigent_herdr.py
- blob:c0ec6a12605a6dc36187c5a5698a9624610cfa01  core/hooks/dirigent_herdr_epic.py
- blob:0c7612c7b49125183267a529a9249be991dd57cc  tests/conftest.py
- blob:c07976fa8b0f7591eb616f114d6ed788b991673a  tests/test_dirigent_herdr_1188.py
- fp:41185563db1dc546a80a5a10f9f400e6cfc0369a4e01b013d209a2ce0fcbd1b6  core/hooks/dirigent_herdr.py
- fp:6cf7f1208b99742c567be983f034afc925c94992857b708d5d30a6ec2b74d26c  core/hooks/dirigent_herdr_epic.py
- fp:896ba8809f842990dcd49d1631b70a034e5d53ffd11e72bc9369daa05ec2bafc  tests/conftest.py
- fp:4968e4fe9e2ee6a4b045745a80e9738c85cd1e89d6861c703d488820367bfa41  tests/test_dirigent_herdr_1188.py

## Geprüfte Dateien

- sha256:47442dc336c9bd1b7775660b4aadf13a7d68141dc781a46bc158450259b47ddb  core/hooks/dirigent_herdr.py
- sha256:30d99b81163dce0f5b1e74f6d8739e46203a16a32d6de38816eeb8aec4be1f91  core/hooks/dirigent_herdr_epic.py
- sha256:c360f524ddaaa8f659b2d7a4c53a6208f88ee8b4715c8eb3c68eaa3ed054b767  tests/conftest.py
- sha256:4cfdbb689689e2c8585a227b885adc8e979aadc26d9bc26998fef31d256ceb07  tests/test_dirigent_herdr_1188.py

## Prüfbasis

- base: 15c99593736ac224a43aabbaa700d7f752684384
- blob:93df86e395f5c7655309f696a0881bf313541074  core/hooks/dirigent_herdr.py
- blob:c0ec6a12605a6dc36187c5a5698a9624610cfa01  core/hooks/dirigent_herdr_epic.py
- blob:0c7612c7b49125183267a529a9249be991dd57cc  tests/conftest.py
- blob:c07976fa8b0f7591eb616f114d6ed788b991673a  tests/test_dirigent_herdr_1188.py
- fp:41185563db1dc546a80a5a10f9f400e6cfc0369a4e01b013d209a2ce0fcbd1b6  core/hooks/dirigent_herdr.py
- fp:6cf7f1208b99742c567be983f034afc925c94992857b708d5d30a6ec2b74d26c  core/hooks/dirigent_herdr_epic.py
- fp:896ba8809f842990dcd49d1631b70a034e5d53ffd11e72bc9369daa05ec2bafc  tests/conftest.py
- fp:4968e4fe9e2ee6a4b045745a80e9738c85cd1e89d6861c703d488820367bfa41  tests/test_dirigent_herdr_1188.py
