# Adversary Dialog — fix-1126-lagebild-randfaelle
Spec: docs/specs/fast/fix-1126-lagebild-randfaelle.md
Datum: 2026-12-17 18:23

## Checkliste
- [x] **AC-1:** Given ein Vorhaben ohne Aufgaben (erfolgreich ermitteltes leeres Epic, oder dauerhaft scheiterndes Epic in einem anderen Repo als der Vorgänger) / When eine Aufgabe eines anderen Vorhabens auf einen Vorgänger außerhalb aller Vorhaben wartet / Then steht sie auf „hängt fest“.
- [x] **AC-2:** Given ein Epic, dessen Aufgaben noch nie ermittelt werden konnten / When eine Aufgabe auf einen Vorgänger aus dem Repo dieses Epics wartet / Then steht sie nicht auf „hängt fest“, sondern weiter auf „wartet“. Ketten zählen nie als solche Lücke, weil ihre Glieder bekannt sind.
- [x] **AC-3:** Given ein Lagebild mit Ereignissen und ein ausgefallenes Vorhaben mit Zeilen / When das Schreiben von `lagebild.json` oder `kennungen.json` einmal scheitert und der zweite Versuch gelingt / Then sind alle bisherigen Ereignisse, Zeilen und Kennungen erhalten. Nur wenn der Aufbau an der alten Datei scheitert, wird ohne sie gebaut.
- [x] **AC-4:** Given eine Aufgabe ist offen und auf einem nicht erreichbaren Rechner gehalten, sonst läuft nichts / When die Stillstand-Frist mehrfach verstreicht / Then startet keine Fragesitzung. Eine inzwischen geschlossene gehaltene Aufgabe verhindert die Stillstand-Meldung nicht.
- [x] **AC-5:** Given ein Lagebild, in dem die freien Plätze eines Rechners unbekannt sind / When `dirigent.py lage` die Rechnerzeile ausgibt / Then steht dort „unbekannt“ statt „None von 5 frei“ (F017).
- [x] **AC-6:** Given die Kopie auf einen anderen Rechner bricht mitten in der Übertragung ab / When der Zielbefehl mit unvollständiger Eingabe endet / Then bleibt die vorherige `lagebild.json` dort unverändert und die halbe Datei wird nicht eingesetzt (F019).
- [x] **AC-7:** Given eine festhängende Aufgabe mit zwei Vorgängern, von denen nur einer zu keinem Vorhaben gehört / When die Zeile angezeigt wird / Then nennt „gehört zu keinem Vorhaben“ nur diesen einen (F021). Die Zeile im Lagebild führt dafür die fremden Vorgänger getrennt; `wartet_auf` bleibt vollständig.

## Dialog

### Runde 1
**Adversary:** Diff gelesen, 952 bestanden / 20 übersprungen (neue Datei plus tests/test_dirigent*.py, adversary-test-output.txt). Gegen den Basisstand in Wegwerf-Kopie: 11 der neuen Tests rot, 6 (Schutztests) grün. Behauptet wird "nie ermittelt"; im Code steht "in diesem Lauf nicht ermittelt und ohne Zeilen". Was passiert mit einem leeren Epic, das früher ermittelt wurde und dann einmal ausfällt? Was passiert bei einem Baufehler, der nicht aus der alten Datei kommt?
**Implementierer:** (nicht befragt; Antwort aus Proben, siehe Runde 2)

### Runde 2
**Adversary:** Proben in Wegwerf-Kopie:
- Leeres Epic (repo-gamma), Wartende auf repo-gamma#99, Läufe mit Epic ok/ok/aus/ok/aus/ok: Zustand haengt_fest, haengt_fest, wartet, haengt_fest, wartet, haengt_fest; Störungs-Ereignisse 1, 1, 1, 2, 2, 3. Befund F001.
- Einmaliger OSError in `_po_und_fest` (nicht aus der alten Datei), Vorhaben ausgefallen: Ereignisse 1 -> 0, Zeilen 2 -> 0. Befund F002.
- Zielbefehl unter sh, bash, zsh, dash: vollständig eingesetzt; halb, ohne Zeilenende und leer lassen die alte Datei stehen, keine Restdatei.
- Gehaltene Aufgabe, 199 Läufe im 2-Minuten-Takt: keine Sitzung gestartet.
- kennungen.json dauerhaft nicht schreibbar: Kennungen stabil; alle Schreibversuche scheitern: `schreiben` wirft nicht.
**Implementierer:** (keine Stellungnahme)

### Runde 3 (Nachprüfung des Fixes zu F001, letzte Runde)
**Adversary:** Behebt die Bedingung `zeitpunkt is None` das Flattern, ohne AC-2 oder den Umgang mit verlorener alter Datei zu brechen?
**Implementierer:** Lücke nur noch ohne Zeitpunkt; neuer Test zu F001.
**Adversary:** 953 bestanden, 20 übersprungen. Proben in Wegwerf-Kopie:
- Läufe ok/ok/aus/ok/aus/ok: durchgehend haengt_fest, 1 Störungs-Ereignis.
- Nie ermittelt, dann aus: wartet, bleibt über Läufe wartet (Zeitpunkt bleibt leer); nach Erfolg und erneutem Ausfall haengt_fest.
- Alte Datei unlesbar oder gelöscht, während das Epic ausfällt: wieder wartet, bis das Epic ermittelt wird. Das Wissen ist dann verloren, die vorsichtige Anzeige ist richtig.
- Ohne die neue Bedingung wird der neue Test rot.

## Behobene Befunde

F001 (MEDIUM, AC-1/AC-2): behoben. Ein früher ermitteltes leeres Epic zählt beim Ausfall nicht mehr als Lücke.

## Findings

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_lagebild.py:359
  Description: Jeder Fehler im ersten Aufbau führt zum Aufbau ohne die alte Datei, auch ohne Bezug zu ihr. Bewusst belassen: nur mit eingespritztem Fehler nachgestellt, kein realer Auslöser bekannt, Verhalten bestand schon vorher.
  Spec requirement: AC-3, letzter Satz
  Conflict: Wortlaut enger als der Code.
  Remediation: keine in diesem Schritt (belassen).

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_lagebild.py:231
  Evidence: Leeres und dauerhaft scheiterndes fremdes Epic ergeben haengt_fest, auch nach späterem Ausfall (Test und Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_lagebild.py:232
  Evidence: Nie ermitteltes Epic sperrt nur sein Repo; Ketten tragen nichts zur Lücke bei; beide Tests grün, Ketten-Test vorher rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_lagebild.py:369
  Evidence: Schreiben wird mit denselben Daten wiederholt; beide Schreibfehler-Tests vorher rot, jetzt grün. Einschränkung F002.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_po.py:69
  Evidence: Offene gehaltene Aufgabe unterbindet Stillstand (6,6 h Probe ohne Start), geschlossene nicht; Test vorher rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_lagebild.py:462
  Evidence: frei None ergibt "unbekannt", nicht erreichbar bleibt vorrangig; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_lagebild.py:381
  Evidence: Vier Shells, vier Eingabefälle wie oben.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_lagebild.py:259
  Evidence: fremde_vorgaenger getrennt, wartet_auf vollständig; Anzeige nennt nur die fremden; Test vorher rot.
  Status: CONFIRMED

"Was darf sich nicht ändern": unlesbare alte Datei ergibt neues Lagebild (Test grün); Planung und Ausfall-Meldung im Diff unberührt, außer der Stillstand-Bedingung; Filter der Kopie (F018) unverändert; bestehende Dirigent-Tests grün. Beobachtung ohne Befund: Teile eines nie ermittelten Epics in fremden Repos sind keine Lücke (von AC-1 so verlangt).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

7 von 7 Punkten belegt. F001 behoben, F002 (LOW) bewusst belassen. Tests: 953 bestanden, 0 fehlgeschlagen, 20 übersprungen.

## Geprüfte Dateien

- sha256:8dfff90a11ad180335b345617c565fe502a40ced8a7cabb1ecfe5ca25666dc00  core/hooks/dirigent_lagebild.py
- sha256:b85b459ef4839493c1b1b2840c864a067ff3a613079a9af6fae8369100cab870  core/hooks/dirigent_po.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:8b3ad0b6837e6329ecb3806aed58835595735cff  core/hooks/dirigent_lagebild.py
- blob:221280905f6dd138a0a3eb0b3936ee05dab7f732  core/hooks/dirigent_po.py
- fp:d38118c345c448012f95f8953699cfdbad8d93d6c3ce7fc057800e8f6a28fd45  core/hooks/dirigent_lagebild.py
- fp:de2193eccd4b9153f4e17075ffd245631eac94be436dbf8d9815373c06a1618c  core/hooks/dirigent_po.py

## Geprüfte Dateien

- sha256:8dfff90a11ad180335b345617c565fe502a40ced8a7cabb1ecfe5ca25666dc00  core/hooks/dirigent_lagebild.py
- sha256:b85b459ef4839493c1b1b2840c864a067ff3a613079a9af6fae8369100cab870  core/hooks/dirigent_po.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:8b3ad0b6837e6329ecb3806aed58835595735cff  core/hooks/dirigent_lagebild.py
- blob:221280905f6dd138a0a3eb0b3936ee05dab7f732  core/hooks/dirigent_po.py
- fp:d38118c345c448012f95f8953699cfdbad8d93d6c3ce7fc057800e8f6a28fd45  core/hooks/dirigent_lagebild.py
- fp:de2193eccd4b9153f4e17075ffd245631eac94be436dbf8d9815373c06a1618c  core/hooks/dirigent_po.py
