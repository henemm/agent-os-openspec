# Adversary Dialog — fix-1121-hauptordner-reste
Spec: docs/specs/fix-1121-hauptordner-reste.md
Datum: 2026-12-18 07:33

## Checkliste
- [x] **Input:** Hauptordner im Rückstand, im Weg liegen unversionierte (auch ignorierte) Dateien am Zielpfad eingehender Dateien.
- [x] **Output:** Alle gleich: Hauptordner auf Upstream, Kopien in `agentos-reste`. Eine oder mehr abweichend: Hauptordner unverändert, Meldung mit den Pfaden. Langsamer Merge: Status `laeuft_noch`.
- [x] **Side effects:** Verschobene Dateien in `<git-dir>/agentos-reste/<Zeit>/`; Protokoll `<git-dir>/agentos-nachziehen.log`.
- [x] **AC-1:** Given ein Hauptordner im Rückstand mit unversionierten Dateien, die byteweise gleich den eingehenden sind / When `sync_folder` bzw. `sync-main` läuft / Then ist er auf dem Upstream (`nachgezogen`) und je eine Kopie liegt unter `agentos-reste`
- [x] **AC-2:** Given die gleichen Dateien sind zusätzlich ignoriert / When nachgezogen wird / Then gelingt das Nachziehen ebenso und die Kopie liegt in `agentos-reste`
- [x] **AC-3:** Given eine abweichende unversionierte Datei neben gleichen / When nachgezogen werden soll / Then bleibt HEAD stehen, alle Dateien sind unverändert und die Meldung nennt nur die abweichende
- [x] **AC-4:** Given mehr als 5 abweichende Dateien / When nachgezogen werden soll / Then nennt die Meldung genau 5 Pfade plus „und N weitere“
- [x] **AC-5:** Given eine ignorierte Datei mit anderem Inhalt am Zielpfad / When nachgezogen wird, und getrennt davon, wenn `_ff_merge` allein aufgerufen wird / Then wird sie nie überschrieben und im ersten Fall genannt
- [x] **AC-6:** Given am Zielpfad liegt ein abweichendes Ausführbit, ein Symlink, ein Verzeichnis im Weg oder eine Datei auf einem Elternpfad / When nachgezogen werden soll / Then gilt der Fall als abweichend, nichts wird angefasst und der Pfad genannt
- [x] **AC-7:** Given der Merge scheitert, nachdem gleiche Dateien verschoben wurden / When das Nachziehen endet / Then liegen alle Dateien wieder an ihrem Platz, ohne ein vorhandenes Ziel zu überschreiben
- [x] **AC-8:** Given ein Merge, der länger als die (per monkeypatch verkürzte) Wartezeit dauert / When nachgezogen wird / Then wird er nicht beendet, der Status ist `laeuft_noch`, der Merge kommt danach fertig an und die `sync-main`-Meldung enthält kein „nichts geaendert“
- [x] **AC-9:** Given ein gescheiterter Merge / When das Protokoll gelesen wird / Then enthält `agentos-nachziehen.log` die Git-Meldung und `exit=`, und der Grund nennt den Pfad des Protokolls
- [x] **AC-10:** Given ein Fehler im Heilmodul / When nachgezogen wird / Then entsteht keine Ausnahme und keine Datei geht verloren
- [x] **AC-11:** Given unbeteiligte unversionierte Dateien im Hauptordner / When nachgezogen wird / Then bleiben sie unberührt
- [x] **AC-12:** Given eine reine Umbenennung in Groß-/Kleinschreibung bzw. Pfade mit Leerzeichen, Umlaut und Glob-Zeichen / When nachgezogen wird / Then ist der Status `nachgezogen`, die umbenannte versionierte Datei liegt nicht in `agentos-reste`, und jede gleiche Datei mit Sonderpfad liegt dort unter ihrem unveränderten Pfad
- [x] **AC-13:** Given eine abweichende unversionierte Datei / When der Hinweis nach Push (`post_bash`) bzw. beim Start (Banner) entsteht / Then nennt er die abweichenden Pfade

## Dialog

### Runde 1
**Adversary:** Echte Git-Repos (Bare-Origin, Hauptordner-Klon, Pusher-Klon), Aufruf über `sync_folder`. Geprüft: Sonderpfade (Leerzeichen, Umlaut, `*[x]`, führendes `-`, Anführungszeichen, Backslash, Zeilenumbruch) → `nachgezogen`, alle unter `agentos-reste/<Zeit>/` mit unverändertem Pfad (AC-1, AC-12). Abweichende Arten (Symlink, Verzeichnis im Weg, Datei auf Elternpfad, Ausführbit, CRLF bei autocrlf) → `nicht_nachgezogen`, Pfad genannt, nichts angefasst (AC-6). Ignoriertes Verzeichnis im Weg bleibt erhalten, `--no-overwrite-ignore` in `_ff_merge` (AC-5). Merge-Fehler nach Verschieben → alles zurück, ohne vorhandenes Ziel zu überschreiben (AC-7). Race zwischen Prüfung und Verschieben: Datei wird verschoben statt gelöscht, kein Verlust. 4 parallele Läufe à 50 Dateien: ein `nachgezogen`, Rest `aktuell`, `git status` sauber. `laeuft_noch` ohne SIGTERM, ohne zweiten Versuch (AC-8); Protokoll mit `exit=` (AC-9); Heilung wirft nie (AC-10). 93 gezielte Tests grün.
**Implementierer:** Keine Befunde; Wortlaut für „Verschieben scheitert mittendrin“ (Spec gibt keinen vor) als unkritisch bewertet.

### Runde 2
**Adversary:** Eigene Beweise zu AC-3 (Meldung nennt nur `diff`, `same`/`diff`/`unrelated` unverändert, HEAD steht), AC-4 (bei 7 abweichenden: 5 Pfade + „und 2 weitere“), AC-11 (unbeteiligte Datei bleibt), AC-13 (Banner-Hinweis nennt Pfade; `post_bash` nutzt dieselbe `stale_note`). Budget: 3000 Dateien in 1,09 s `nachgezogen`; verkürztes Budget → nichts verschoben, nichts verloren; `os.rename`-Fehler bei Datei 1500 → alle zurück. Uncommittete Änderungen: `_blocker` greift vor der Heilung, nichts verschoben; Race nach der Heilung → Datei zurückgeschoben, Änderung erhalten.
**Implementierer:** Keine Befunde.

## Herkunft der Vorbedingungen

Vorbedingungen (Hauptordner im Rückstand, unversionierte Dateien am Zielpfad) wurden in Testrepos selbst hergestellt; in der Praxis stammen sie aus einem abgebrochenen oder verhinderten Nachziehen auf dem Server (siehe Spec, Known Limitations).

## Belege

Code reference: core/hooks/main_folder_heal.py:204
Code reference: core/hooks/main_folder_heal.py:151
Code reference: core/hooks/main_folder_heal.py:168
Code reference: core/hooks/session_banner.py:373
Code reference: core/hooks/session_banner.py:571
Code reference: core/hooks/session_singleton_guard.py:964

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:32e619da7583e8e163e006acdc16426ffe213fa795a12699444ae2d278f847c5  core/hooks/main_folder_heal.py
- sha256:b865c415b0973a48e32a4654a71e87e95cb745109986a68f6b0f6ad5eabb1699  core/hooks/session_banner.py
- sha256:c429c3919fb958eb204aa19119d99152068451b9d2d6842569a442302873ae47  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:528f17761622ccadf235cf2336373279142c28b2  core/hooks/main_folder_heal.py
- blob:51f54ceca14896ea8dd7ff671375cd69494f32ea  core/hooks/session_banner.py
- blob:49aa01640ef606602069e2f41f7052bcee462edf  core/hooks/session_singleton_guard.py
- fp:42794e7bb6e150f637991ff0be10e84f86f9cb1f06306f95fb6960e37a3841b1  core/hooks/main_folder_heal.py
- fp:a328d66dcda005196c619512656853d038f016bb55a55db41a743d1cfd425860  core/hooks/session_banner.py
- fp:8bef81bf59fd20f7e09ba9c424e57b13a8def3d6da5aaaed2015af2152890658  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:32e619da7583e8e163e006acdc16426ffe213fa795a12699444ae2d278f847c5  core/hooks/main_folder_heal.py
- sha256:b865c415b0973a48e32a4654a71e87e95cb745109986a68f6b0f6ad5eabb1699  core/hooks/session_banner.py
- sha256:c429c3919fb958eb204aa19119d99152068451b9d2d6842569a442302873ae47  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:528f17761622ccadf235cf2336373279142c28b2  core/hooks/main_folder_heal.py
- blob:51f54ceca14896ea8dd7ff671375cd69494f32ea  core/hooks/session_banner.py
- blob:49aa01640ef606602069e2f41f7052bcee462edf  core/hooks/session_singleton_guard.py
- fp:42794e7bb6e150f637991ff0be10e84f86f9cb1f06306f95fb6960e37a3841b1  core/hooks/main_folder_heal.py
- fp:a328d66dcda005196c619512656853d038f016bb55a55db41a743d1cfd425860  core/hooks/session_banner.py
- fp:8bef81bf59fd20f7e09ba9c424e57b13a8def3d6da5aaaed2015af2152890658  core/hooks/session_singleton_guard.py
