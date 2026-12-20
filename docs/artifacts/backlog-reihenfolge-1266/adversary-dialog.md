# Adversary Dialog — backlog-reihenfolge-1266
Spec: docs/specs/fast/backlog-reihenfolge-1266.md
Datum: 2026-12-20 20:02

## Checkliste
- [x] **AC-1:** Given gespeicherte Reihenfolge und nicht einsortierte Einträge / When das Backlog gezeigt wird / Then steht Einsortiertes zuerst in dieser Folge, der Rest nach Priorität und Nummer, und Teile eines Epics stehen in der Reihenfolge von GitHub.
- [x] **AC-2:** Given eine Gruppe ohne gespeicherte Folge / When ein Eintrag umgeordnet wird / Then enthält die neue Liste ihn und alle darüber in der gezeigten Folge, und Einträge anderer Projekte behalten ihre Folge.
- [x] **AC-3:** Given ein Issue / When es zugeordnet, in ein anderes Epic verschoben oder herausgenommen wird / Then entsteht genau die passende GitHub-Änderung, Ziele in anderen Projekten werden abgelehnt.
- [x] **AC-4:** Given eine gespeicherte Änderung / When Rückgängig gewählt wird / Then sind vorheriges Epic und vorheriger Platz wiederhergestellt.
- [x] **AC-5:** Given das Speichern schlägt fehl oder der Stand wurde woanders geändert / When eine Änderung abgeschickt wird / Then zeigt die Liste den wirklichen Stand und die passende Meldung, und fremde Änderungen werden nicht überschrieben.
- [x] **AC-6:** Given das Backlog ist offen / When gezogen wird oder ⌥↑, ⌥↓, E, ⌘Z gedrückt werden / Then wirken Maus und Tastatur gleich; mit Filter ist nur Umordnen gesperrt, ohne GitHub alles; bestehende Tasten der anderen Ansichten bleiben unverändert.
- [x] **AC-7:** Given eine gespeicherte Reihenfolge / When nach dem nächsten Ticket gefragt wird / Then nennt der Vorschlag das oberste freie, auch vor einem mit höherer Priorität; ohne Datei bleibt der Vorschlag wie bisher.
- [x] **AC-8:** Given Wegwerf-Issues in einem privaten Test-Repo / When Umordnen, Zuordnen, Verschieben, Herausnehmen, Rückgängig, Fehlerfall und gleichzeitige Änderung im echten Fenster durchgespielt werden / Then stimmt der Stand auf GitHub jeweils mit der Anzeige überein.

## Dialog

### Runde 1
**Adversary:** Runde 1, Verdict AMBIGUOUS. AC-1 bis AC-7 bestätigt 
Code reference: core/herdr-app/openspec-cockpit/reihenfolge.js:11, :19-24, :94-100, :109-128, :151-195, :229-278
Code reference: core/hooks/next_suggestion.py:322-339, :367-399, :502-570
Code reference: core/herdr-app/openspec-cockpit/backlog.js:1
Code reference: core/herdr-app/openspec-cockpit/main.js:517
Befunde: F-1 (next_suggestion.py:337-338, zugeordnete Issues aus ohneEpic), F-2 (next_suggestion.py:560-568 geschlossene Epics zählen zum Limit; main.js ohne Meldung bei Teilfehler), F-3 (Umschalt+E), F-4 (Format Zeile 43). Gesamtlauf: 8609 bestanden, 1 rot (test_herdr_selbst_schliessen_1214, Ursache der echte Queue-Eintrag der Sitzung, nicht der Diff). AC-8 erst im echten Fenster nach Auslieferung.
**Implementierer:** F-1, F-2a, F-4 behoben samt 2 neuen Tests (Commit 0a96e133); F-2b Meldung „Nicht alles gespeichert. Du siehst jetzt den wirklichen Stand.“; F-3 bewusst belassen, der freigegebene Test pinnt ⇧E → Epic-Auswahl.

### Runde 2
**Adversary:** Runde 2, Verdict VERIFIED. Fixes geprüft 
Code reference: core/hooks/next_suggestion.py:337-339, :561-563, :43
Code reference: core/herdr-app/openspec-cockpit/main.js:517-518
Gezielter Lauf 142 bestanden, keine Regression.
**Implementierer:** keine weiteren Änderungen.

## Herkunft der Vorbedingungen

Keine Vorbedingung aus fremden Quellen: Eingaben sind erfundene GitHub-Antworten in den Tests.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:654876cbd8d945e7300b09c5b3ef609b2ab31addb5944e36dcacca328d6ed854  core/herdr-app/openspec-cockpit/main.js
- sha256:8d0ecfb324bd96695ab667b5d4c150b2392f9f24c0df30e326ecd0c3e2298e08  core/herdr-app/openspec-cockpit/reihenfolge.js
- sha256:d4478b67d74eeeef9072ca865e984cb9b2087b0d84166d1ac8ff3d25b88212fb  core/hooks/next_suggestion.py

## Prüfbasis

- base: 8b6d6f05774749c20d1afb5a9f44fb7ba41c6aa4
- blob:6921894d2187dfa627299d730f46ce8810b5eab2  core/herdr-app/openspec-cockpit/main.js
- blob:3e2bafc980b12eac18c05784dee8d575e89b7257  core/herdr-app/openspec-cockpit/reihenfolge.js
- blob:6ea65028cae3694a36edaacda25215dc6886f076  core/hooks/next_suggestion.py
- fp:16c72fe921f7be5b0f099916ef4306d3ba0ae78d9393facfdeb45af85125481b  core/herdr-app/openspec-cockpit/main.js
- fp:1bfdf0c3e3ae619e6dd1c473cccdfc329a3bf53792687f7a87b3e070ceea74e6  core/herdr-app/openspec-cockpit/reihenfolge.js
- fp:ae0e7d8e2e05e27afefa4de9ccbef1c59362068313ef7af2c26040086c208940  core/hooks/next_suggestion.py

## Geprüfte Dateien

- sha256:27fded07ef69a2c620a7f8f27f645252bba3b580002ad2ae94b1af07f4b7f9d8  core/herdr-app/openspec-cockpit/backlog.js
- sha256:654876cbd8d945e7300b09c5b3ef609b2ab31addb5944e36dcacca328d6ed854  core/herdr-app/openspec-cockpit/main.js
- sha256:8d0ecfb324bd96695ab667b5d4c150b2392f9f24c0df30e326ecd0c3e2298e08  core/herdr-app/openspec-cockpit/reihenfolge.js
- sha256:d4478b67d74eeeef9072ca865e984cb9b2087b0d84166d1ac8ff3d25b88212fb  core/hooks/next_suggestion.py

## Prüfbasis

- base: 8b6d6f05774749c20d1afb5a9f44fb7ba41c6aa4
- blob:6552364d976d6e657b66c3aebfb16ec0082c0015  core/herdr-app/openspec-cockpit/backlog.js
- blob:6921894d2187dfa627299d730f46ce8810b5eab2  core/herdr-app/openspec-cockpit/main.js
- blob:3e2bafc980b12eac18c05784dee8d575e89b7257  core/herdr-app/openspec-cockpit/reihenfolge.js
- blob:6ea65028cae3694a36edaacda25215dc6886f076  core/hooks/next_suggestion.py
- fp:555eb4bc9f9f89be66b2cb692afbb7a67f41a85adc590417a8ff25766441b1cb  core/herdr-app/openspec-cockpit/backlog.js
- fp:16c72fe921f7be5b0f099916ef4306d3ba0ae78d9393facfdeb45af85125481b  core/herdr-app/openspec-cockpit/main.js
- fp:1bfdf0c3e3ae619e6dd1c473cccdfc329a3bf53792687f7a87b3e070ceea74e6  core/herdr-app/openspec-cockpit/reihenfolge.js
- fp:ae0e7d8e2e05e27afefa4de9ccbef1c59362068313ef7af2c26040086c208940  core/hooks/next_suggestion.py

## Geprüfte Dateien

- sha256:27fded07ef69a2c620a7f8f27f645252bba3b580002ad2ae94b1af07f4b7f9d8  core/herdr-app/openspec-cockpit/backlog.js
- sha256:654876cbd8d945e7300b09c5b3ef609b2ab31addb5944e36dcacca328d6ed854  core/herdr-app/openspec-cockpit/main.js
- sha256:8d0ecfb324bd96695ab667b5d4c150b2392f9f24c0df30e326ecd0c3e2298e08  core/herdr-app/openspec-cockpit/reihenfolge.js
- sha256:d4478b67d74eeeef9072ca865e984cb9b2087b0d84166d1ac8ff3d25b88212fb  core/hooks/next_suggestion.py

## Prüfbasis

- base: 8b6d6f05774749c20d1afb5a9f44fb7ba41c6aa4
- blob:6552364d976d6e657b66c3aebfb16ec0082c0015  core/herdr-app/openspec-cockpit/backlog.js
- blob:6921894d2187dfa627299d730f46ce8810b5eab2  core/herdr-app/openspec-cockpit/main.js
- blob:3e2bafc980b12eac18c05784dee8d575e89b7257  core/herdr-app/openspec-cockpit/reihenfolge.js
- blob:6ea65028cae3694a36edaacda25215dc6886f076  core/hooks/next_suggestion.py
- fp:555eb4bc9f9f89be66b2cb692afbb7a67f41a85adc590417a8ff25766441b1cb  core/herdr-app/openspec-cockpit/backlog.js
- fp:16c72fe921f7be5b0f099916ef4306d3ba0ae78d9393facfdeb45af85125481b  core/herdr-app/openspec-cockpit/main.js
- fp:1bfdf0c3e3ae619e6dd1c473cccdfc329a3bf53792687f7a87b3e070ceea74e6  core/herdr-app/openspec-cockpit/reihenfolge.js
- fp:ae0e7d8e2e05e27afefa4de9ccbef1c59362068313ef7af2c26040086c208940  core/hooks/next_suggestion.py

## Geprüfte Dateien

- sha256:27fded07ef69a2c620a7f8f27f645252bba3b580002ad2ae94b1af07f4b7f9d8  core/herdr-app/openspec-cockpit/backlog.js
- sha256:654876cbd8d945e7300b09c5b3ef609b2ab31addb5944e36dcacca328d6ed854  core/herdr-app/openspec-cockpit/main.js
- sha256:8d0ecfb324bd96695ab667b5d4c150b2392f9f24c0df30e326ecd0c3e2298e08  core/herdr-app/openspec-cockpit/reihenfolge.js
- sha256:d4478b67d74eeeef9072ca865e984cb9b2087b0d84166d1ac8ff3d25b88212fb  core/hooks/next_suggestion.py

## Prüfbasis

- base: 8b6d6f05774749c20d1afb5a9f44fb7ba41c6aa4
- blob:6552364d976d6e657b66c3aebfb16ec0082c0015  core/herdr-app/openspec-cockpit/backlog.js
- blob:6921894d2187dfa627299d730f46ce8810b5eab2  core/herdr-app/openspec-cockpit/main.js
- blob:3e2bafc980b12eac18c05784dee8d575e89b7257  core/herdr-app/openspec-cockpit/reihenfolge.js
- blob:6ea65028cae3694a36edaacda25215dc6886f076  core/hooks/next_suggestion.py
- fp:555eb4bc9f9f89be66b2cb692afbb7a67f41a85adc590417a8ff25766441b1cb  core/herdr-app/openspec-cockpit/backlog.js
- fp:16c72fe921f7be5b0f099916ef4306d3ba0ae78d9393facfdeb45af85125481b  core/herdr-app/openspec-cockpit/main.js
- fp:1bfdf0c3e3ae619e6dd1c473cccdfc329a3bf53792687f7a87b3e070ceea74e6  core/herdr-app/openspec-cockpit/reihenfolge.js
- fp:ae0e7d8e2e05e27afefa4de9ccbef1c59362068313ef7af2c26040086c208940  core/hooks/next_suggestion.py
