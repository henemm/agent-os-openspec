# Mini-Spec: Wartende Sitzung ist kein Fehlstart (#1146)

## Ursachen

1. `_VORGAENGER_RE` (`core/hooks/dirigent.py`) kennt nur „wartet auf #N“ und „blocked by #N“.
   „Voraussetzung: #N“ wird übersehen, das Issue gilt als startbar.
2. `dirigent_fehlstart._faellig` wertet das vorhandene Merkmal `hintergrund` (#967) nicht aus.
   Eine Sitzung, die per Hintergrundbefehl wartet, wird geschlossen.

## Lösung

1. Zusätzliche Form „Voraussetzung: #N“ / „Voraussetzungen: #N“. Der Doppelpunkt ist Pflicht,
   die Nummer folgt direkt darauf. Eine Stelle liest die Verweise für Epic und Kette.
2. Läuft in der gestarteten Sitzung ein Hintergrundbefehl, beginnt die Frist neu (wie beim
   Nutzungslimit). Dienst und Probelauf urteilen gleich.

Dateien: `core/hooks/dirigent.py`, `core/hooks/dirigent_dienst.py`,
`core/hooks/dirigent_fehlstart.py`, `docs/dirigent.md`, CHANGELOG und Version.

## Scope
Im Umfang: Erkennen der Form „Voraussetzung: #N“ und Schonen wartender Sitzungen vor dem Fehlstart.
Nicht im Umfang: Überschriften-Form ohne „wartet auf“, Anmeldung der Sitzung am Issue, neue Zeitgrenzen.

## Acceptance Criteria
- **AC-1:** Given ein Teil eines Epics mit „Voraussetzung: #N“ und offenem #N / When der Dirigent das Soll liest / Then wartet das Teil auf #N und wird nicht gestartet; ist #N geschlossen, ist es startbar.
- **AC-2:** Given ein Kettenauftrag, dessen Glied „**Voraussetzung:** #N“ (auch fett oder mit Repo vor der Nummer) nennt und #N ist offen / When das Soll gebildet wird / Then steht #N als offener Vorgänger am Glied.
- **AC-3:** Given „Voraussetzungen: #69 (Text) + #70 (Text)“ oder eine Liste mit Komma oder „und“ / When die Verweise gelesen werden / Then zählen alle aufgeführten Nummern, spätere Erwähnungen im Fließtext nicht.
- **AC-4:** Given „Keine Voraussetzung. Teil von #1060“, „Keine offene Voraussetzung (#1066 ist fertig)“ oder „Die frühere Voraussetzung #1085 entfällt“ / When die Verweise gelesen werden / Then entsteht kein Vorgänger.
- **AC-5:** Given eine gestartete Sitzung ohne Anmeldung, die nach der Frist ruht, während ein Hintergrundbefehl läuft / When der Dienst prüft / Then bleibt sie offen, es zählt kein Fehlstart und die Frist beginnt neu.
- **AC-6:** Given der Hintergrundbefehl war beim vorigen Lauf noch aktiv und ist jetzt beendet / When die Sitzung danach ruht / Then wird sie erst nach einer vollen neuen Frist als Fehlstart gewertet, auch wenn der erste Start länger her ist.
- **AC-7:** Given dieselbe Lage wie in AC-5 / When der Probelauf läuft / Then nennt er die Sitzung nicht als zu schließenden Fehlstart und zeigt das Issue nicht als gesperrt.

## Was darf sich nicht ändern
- Eine ruhende Sitzung ohne Hintergrundbefehl und ohne Annahme bleibt ein Fehlstart wie bisher (erster: neuer Versuch, zweiter: Sperre).
- „wartet auf #N“ und „blocked by #N“ wirken unverändert.
- Meldungen zu hängenden Sitzungen (#967) bleiben, wie sie sind.

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_dirigent_wartet_1146.py` deckt AC-1 bis AC-7 ab; bestehende Fehlstart- und Probelauf-Tests bleiben grün.

## Vorab geprüft
Die Bildschirm-Erkennung (`hintergrund_aus_text`) meldet bei laufendem Hintergrundbefehl an einer
echten Sitzung „läuft“ (Fußzeile „· 1 shell ·“, geprüft während die Sitzung arbeitete).

## Test Plan
Automatische Tests in `tests/test_dirigent_wartet_1146.py`, zuerst rot, dann grün; danach der ganze
Testlauf mit `pytest -n 4`.

## Definition of Done
Alle Kriterien durch Tests belegt, `docs/dirigent.md` und CHANGELOG angepasst, Version erhöht und
veröffentlicht, Issue #1146 geschlossen.
