# Mini-Spec: Ticket-Zusammenfassung in Alltagssprache (Issue #1283, Teil 1 von #1278)

Der PO soll ein Ticket verstehen und bewerten können, ohne den technischen Text zu lesen.
Dafür trägt jedes Issue einen festen, maschinenlesbaren Block mit vier Teilen. Die ohnehin
laufende Claude-Sitzung schreibt ihn (kein zusätzlicher Modellaufruf); die Leiste in #1278
und der Altbestands-Nachtrag #1284 lesen bzw. schreiben ihn ohne Modell. Berührt keine
Cockpit-Dateien (`core/herdr-app/openspec-cockpit`).

## Form (Vertrag für #1278 und #1284)

Ein Block im Issue-Text, durch zwei HTML-Kommentare begrenzt (unsichtbar auf GitHub außer
dem Inhalt dazwischen):

```
<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** <ein bis zwei Sätze>

**Warum:** <ein bis zwei Sätze>

**Was sich ändert:**
- <Punkt 1>
- <Punkt 2, höchstens drei Punkte>

**Nicht dabei:** <ein Satz; "Nichts Besonderes." ist erlaubt>
<!-- /openspec-zusammenfassung -->
```

Lesen ohne Modell: Block zwischen den beiden Markern, dann `**Ziel:**`, `**Warum:**`,
`**Was sich ändert:**` (Folgezeilen `- `), `**Nicht dabei:**`. Beschreibung und
Beispiele: `docs/ticket-zusammenfassung.md`.

## Scope

- In: neues Hilfsmodul `core/hooks/ticket_zusammenfassung.py` (Form bauen, lesen, im
  Issue-Text ersetzen, CLI `read`/`write` gegen GitHub), Schritt in `/00-intake`
  (schreiben, wenn der Block fehlt), Schritt in `/30-write-spec` (nach Freigabe aus Spec
  und PO-Briefing schärfen), Doku `docs/ticket-zusammenfassung.md`, Tests, CHANGELOG, Version.
- Out: die Leiste (#1278), der Altbestands-Nachtrag (#1284), jede Cockpit-Datei,
  automatische Texterzeugung ohne Claude-Sitzung.

## Acceptance Criteria

- **AC-1:** Given vier gültige Teile (Ziel, Warum, 1 bis 3 Punkte, Nicht dabei) / When die Form gebaut und danach gelesen wird / Then liefert das Lesen exakt dieselben vier Teile zurück (Rundlauf), auch bei Umlauten und Zeilenumbrüchen im Eingabetext (diese werden zu Leerzeichen).
- **AC-2:** Given ein Issue-Text ohne Block / When die Zusammenfassung geschrieben wird / Then steht der Block am Anfang und der bisherige Text folgt Zeichen für Zeichen unverändert dahinter.
- **AC-3:** Given ein Issue-Text mit einem (oder fälschlich zwei) Block(s) / When neu geschrieben wird / Then gibt es danach genau einen Block mit den neuen Teilen, der übrige Text bleibt unverändert; erneutes Schreiben desselben Inhalts ändert den Text nicht (idempotent).
- **AC-4:** Given ungültige Teile (leeres Ziel, Warum oder Nicht dabei, null oder mehr als drei Punkte, Teil über 400 Zeichen) / When geschrieben wird / Then wird nichts am Issue geändert und die CLI endet mit Exit 1 und einer deutschen Meldung, die den Mangel nennt.
- **AC-5:** Given GitHub ist nicht erreichbar oder `gh` fehlt / When `read` oder `write` läuft / Then endet die CLI mit Exit 0 und der Zeile `ZUSAMMENFASSUNG=offline`, ohne den Ablauf anzuhalten.
- **AC-6:** Given `/00-intake` und `/30-write-spec` / When die Befehlstexte gelesen werden / Then nennen beide die CLI mit `read` bzw. `write`, `/00-intake` schreibt nur bei `ZUSAMMENFASSUNG=fehlt`, `/30-write-spec` schärft nach Freigabe und ersetzt (nie doppelt), und die generierten `skills/*/SKILL.md` stimmen mit der Quelle überein.
- **AC-7:** Given ein echtes Issue / When `/00-intake` darauf angewendet wurde / Then trägt es den Block und `read` liefert seine vier Teile (Nachweis am Issue #1283 selbst).

## Was darf sich nicht ändern

- Der übrige Issue-Text (Titel, Beschreibung, Checklisten) bleibt unverändert; es wird nie ein zweiter Block angelegt.
- Kein Gate, keine Phasenlogik, keine Cockpit-Datei wird angefasst; fehlendes GitHub hält keinen Workflow an.

## Manuelle Test-Schritte

1. `python3 core/hooks/ticket_zusammenfassung.py read 1283` vor und nach `write` ausführen.
2. Issue #1283 im Browser ansehen: Block steht oben, Rest unverändert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Rundlauf, Einfügen, Ersetzen, Doppelblock, Idempotenz, Validierung, Offline-Pfad (`tests/test_ticket_zusammenfassung_1283.py`)
- [ ] Befehlstexte und generierte Skills (`tests/test_ticket_zusammenfassung_1283.py`)

## Test Plan

- Unit-Tests in `tests/test_ticket_zusammenfassung_1283.py`: Bauen/Lesen, Einfügen, Ersetzen, Doppelblock, Idempotenz, Validierung, Offline (gefälschtes `gh`), Befehlstexte und Skill-Sync.
- Echtlauf: `/00-intake`-Schritt am Issue #1283, danach `read`.

## Definition of Done

- Alle Tests grün, Vollsuite grün, `sync_skills.py` ohne Differenz.
- Issue #1283 trägt den Block; die Form ist in #1278 verlinkt.
- CHANGELOG, Version, `docs/bedienung.md` aktualisiert; veröffentlicht.
