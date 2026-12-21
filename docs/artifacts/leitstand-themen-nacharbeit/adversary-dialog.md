# Adversary Dialog — leitstand-themen-nacharbeit
Spec: docs/specs/fast/leitstand-themen-nacharbeit.md
Datum: 2026-12-21
Stand: b6d3a019 (Runde 1 gegen e00ac50f)

## Checkliste
- [x] **AC-1:** Automatische Eingaben erzeugen keinen Eintrag "PO" (F107).
- [x] **AC-2:** Bildsuche unter 1 Sekunde; gültige Bilder werden weiter erkannt (F106).
- [x] **AC-3:** Merkdatei nur beim Leitstand-Terminal (F105).
- [x] **AC-4:** Alte Merkdateien weg, junge und Themenordner bleiben (F105).
- [x] **AC-5:** `beispiel#812` und `henemm/beispiel#812` ergeben eine Ablage (F108).
- [x] **AC-6:** `file://` und `%20` werden kopiert, wörtliches `%20` wird gefunden (F108).

## Dialog

### Runde 1
**Adversary:** Beweise jedes AC mit eigenen Proben. Vergleiche die neue Bild-Regex mit der alten, prüfe Fail-open, Zeitbudget und Aufrufer.
**Implementierer:** Proben mit erfundenen Daten in Wegwerf-Ordnern im Scratchpad, mit `hc`- und `gh`-Attrappen (Stand e00ac50f).

- AC-1: alle genannten Anfänge getroffen, durchgängig (Hook, dann `zuordnen`) kein PO-Eintrag.
- AC-2: Zeit belegt (200 000 Leerzeichen 0,006 s). Erkennung widerlegt: Pfade mit U+202F, U+00A0, U+3000 oder U+2009 wurden nicht mehr erkannt (F001).
- AC-3 bis AC-6: belegt.
- Befunde:
  - F001, HIGH, regression: `_TEIL` schloss mit `\s` jeden Unicode-Leerraum aus; macOS-Bildschirmfotos fehlten still im Thema.
  - F002, LOW, edge_case: `\w+ hook feedback:` traf `PreToolUse:Bash hook feedback:` nicht.
  - F003, LOW, edge_case: `Henemm/beispiel#812` ergab eine zweite Ablage.
- Ergebnis Runde 1: nicht bestanden.

### Runde 2
**Adversary:** Greife den Fix an: die geänderten Trenner in `BILD`, die Laufzeit, die breitere `FREMD`-Regel und die Schreibweise des Eigentümers. Prüfe alle AC erneut gegen HEAD.
**Implementierer:** Nachprüfung gegen b6d3a019.

- F001 behoben: U+202F, U+00A0, U+3000 und U+2009 liefern dasselbe wie die alte Regex; `bilder_kopieren` kopiert die U+202F-Datei.
- Laufzeit: Kombinationen aus allen Leerraum-Arten, Klammern, Titeln und wiederholten Bildanfängen mit je rund 20 000 Zeichen: höchstens 0,002 s.
- Vergleich alt gegen neu mit 500 000 Zufallseingaben: Abweichungen nur bei Leerraum am Rand des Ziels (F004) und bei ungültigen Zielen.
- F002 behoben: `PreToolUse:Bash hook feedback:` gilt als automatisch, "Bitte das hook feedback:" bleibt Eingabe des PO.
- F003 behoben: `henemm/`, `Henemm/`, `HENEMM/` ergeben denselben Schlüssel, andere Eigentümer bleiben getrennt.
- AC-1, AC-3 bis AC-6 und Fail-open erneut durchgespielt wie in Runde 1.
- Tests: `test_leitstand_themen_1401.py` und `test_leitstand_themen_1379.py` selbst gefahren, 116 bestanden. `green-targeted.txt` zeigt 471 bestanden.

## Offener Befund (nicht blockierend)

**F004** (LOW, edge_case)
Code reference: scripts/entscheidung.py:53
Ein `\r` oder geschütztes Leerzeichen direkt vor `)` wird Teil des Pfads; vor dem Titel oder als `\r\n` direkt nach `(` wird das Bild nicht erkannt. Diese Formen kommen in Antworten praktisch nicht vor.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: scripts/entscheidung.py:46
  Evidence: alle genannten Anfänge samt Namen mit Doppelpunkt getroffen, durchgängig kein PO-Eintrag
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/entscheidung.py:53
  Evidence: höchstens 0,002 s; Leerzeichen, Klammerpaar, Titel, `<…>` und Unicode-Leerzeichen erkannt
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_needs_you.py:275
  Evidence: Merkdatei nur bei Label `leitstand`, Eingaben mit Marke auch ohne Label eingetragen
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_needs_you.py:246
  Evidence: fehlendes `hc`, kaputte Ausgabe und fremde Rolle ergeben "nein", hängendes `hc` wird nach 1,5 s abgebrochen
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/entscheidung.py:374
  Evidence: 31 Tage alte Merkdateien gelöscht, 29 Tage alte und alte Themenordner bleiben
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/entscheidung.py:142
  Evidence: eine Ablage, `schliessen` mit beiden Schreibweisen, anderer Eigentümer getrennt
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/entscheidung.py:227
  Evidence: `file://` und `%20` kopiert, wörtlicher Name geht vor
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern (Hooks fail-open)
  Code reference: core/hooks/herdr_needs_you.py:422
  Evidence: `thema_zug` fängt alle Fehler ab, höchstens 1,5 s plus 1,5 s bei 5 s Hook-Timeout
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 bis F003 sind behoben. F004 (LOW) ist offen und blockiert nicht.
Tests: 116 passed, 0 failed (vom Prüfer gefahren); 471 passed laut `green-targeted.txt`.
Checklist: 6/6 AC belegt.

## Geprüfte Dateien

- sha256:eefbb09a254531f7ba7553b3b487fd6d37857bf0ab38eb7d1629812088f84c74  core/hooks/herdr_needs_you.py
- sha256:1c79a5457c4fd1a222b90cab7164f0ce8449d622a284b8b333a063d9d7edb466  scripts/entscheidung.py

## Prüfbasis

- base: 04e3322fb2ee8a67d012d24bb52cbfd0f2c75fcd
- blob:3c1686f9bccc024b3ed09e873dfe78a51347dff3  core/hooks/herdr_needs_you.py
- blob:51d44969edc5486dbb2ad0fdbdcecdd9fad407eb  scripts/entscheidung.py
- fp:b6550e3736acc87be65a9fe993127719ce789e14295313f4f39efe4eb4e6b76c  core/hooks/herdr_needs_you.py
- fp:42ffd1b3b22dbf0fd11f0957763fa37fe08746d3d26dd3d38ad2099e6078db34  scripts/entscheidung.py
