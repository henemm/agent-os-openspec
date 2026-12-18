# Kontext: fix-1141-reste-nachziehen (Issue #1141, Schritt 2 aus #1121, Epic #1060)

## Anfrage

Reste eines abgebrochenen Nachziehens im Haupt-Ordner erkennen und heilen. Belegter Fall (Server, 2026-12-17): HEAD 88e456a7, 7 versionierte Dateien geändert (= die ersten 7 Einträge des Diffs zu origin/main), `CHANGELOG.md` auf genau 524288 Bytes abgeschnitten, kein `index.lock`, neue Dateien fehlen. Das 4-s-Limit scheidet aus; Herkunft unbekannt (nachstellbar nur mit RLIMIT_FSIZE=512 KiB). Heute blockiert `_blocker` mit „ungespeicherte Änderungen“ jedes weitere Nachziehen.

Voraussetzung #1121 ist geschlossen (Modul `main_folder_heal.py`, Merge-Protokoll, Meldung mit Pfaden sind auf main).

## Akzeptanz (aus dem Issue)

- sync-main und Automatik erkennen Reste: jede geänderte Datei ist byteweise gleich mit einer Fassung aus `HEAD..origin/main` oder deren abgeschnittener Anfang → wiederherstellen und nachziehen (Test mit echtem Git).
- Weicht eine Datei ab: alles unverändert, Meldung nennt die Dateien.
- Nichts wird gelöscht: Betroffenes nach `.git/agentos-reste/<Zeit>/`.
- Absicherung (strenger als #1121, Freigabe-Vorschlag): ein Anfang zählt allein nur bei Länge > 0 und Vielfachem von 4096; leer oder fehlend nur neben mindestens einem vollen Treffer.
- Gestagte Änderungen blockieren immer. Verwaiste `index.lock` (älter als 10 min) nur durch sync-main in die Sicherung.
- Betriebsnachweis: Haupt-Ordner auf Server und iMac (#1034) auf origin/main, unversionierte Dateien noch da. Vorher `ulimit -f` und versionierte `.pyc` (#980) prüfen.

## Betroffene Stellen

| Datei | Stelle | Rolle |
|---|---|---|
| `core/hooks/main_folder_heal.py` (221 Z.) | `_classify`, `_move_aside`, `_stash_dir`, `restore`, `heal_untracked` | Bausteine aus #1121: Verschieben nach `.git/agentos-reste/`, Zurücklegen, Hash-Vergleich gegen `upstream`-Baum, nie werfen |
| `core/hooks/session_banner.py` | `_blocker` (:473), `_pull_forward` (:~555), `_heal`/`_restore` (:~545), `_retry_after_failed_merge` | gemeinsamer Kern für Banner, Automatik (`post_bash.py`) und `sync-main`; `status --untracked-files=no` liefert heute den Blocker bei Resten |
| `core/hooks/session_singleton_guard.py` | `_do_sync_main` (:970), `_sync_main_message` (:954) | `sync-main`; hier gehört die index.lock-Sicherung hin |
| `core/hooks/post_bash.py` | :340-370 | Automatik nach Push/Merge (nutzt denselben Kern) |
| `tests/test_hauptordner_reste_1121.py`, `tests/test_main_folder_sync_1069.py`, `tests/test_sync_main_169.py` | | Vorlagen für Tests mit echtem Git |

## Entscheidungen und Specs, die gelten

- `docs/specs/fix-1121-hauptordner-reste.md`: nie löschen, im Zweifel unverändert lassen, jeder Fehler im Heil-Modul → heutiges Verhalten (blockieren); bisherige Zusage „kein reset/checkout“ wurde dort schon für nachweisliche Reste gelockert.
- `fix-399`: SIGTERM statt SIGKILL wegen `index.lock`; Flow vor Abwehr (#734): keine Härtung gegen Umgehung.

## Analyse-Ansatz (Vorschlag für Phase 2)

1. Neue Funktion in `main_folder_heal.py`, die bei „geänderte versionierte Dateien“ je Datei prüft: Inhalt (Roh-Bytes) == Fassung in `upstream` oder echter Anfang davon (Länge > 0, Vielfaches von 4096). Gestagte Änderungen (`git diff --cached`) → sofort Blocker.
2. Alle Dateien Treffer → Arbeitskopie der Dateien nach `.git/agentos-reste/<Zeit>/` sichern, dann `git checkout HEAD -- <Dateien>` (stellt den Stand her; Nachziehen folgt über den bestehenden Merge). Eine Abweichung → nichts ändern, Pfade nennen (max. 5).
3. Verwaiste `index.lock` > 10 min nur in `sync-main` in die Sicherung verschieben.
4. Einhängen in `_blocker`/`_pull_forward` vor dem Blocker-Ergebnis „ungespeicherte Änderungen“.

Alternative: Reste immer per `git stash` sichern. Verworfen-Kandidat: Stash ist geteilt/global und schwerer zu belegen; die Sicherung in `.git/agentos-reste/` ist eigener Zustand und nachvollziehbar.

## Offene Fragen

- Abgeschnittene Dateien: Wie verhält sich `git status` bei neu angelegten (fehlenden) Dateien aus dem Diff? Sie sind „fehlend“, nicht „geändert“ — zählen nur neben einem vollen Treffer.
- Test der Betriebsnachweise (Server, iMac) braucht Fernzugriff; iMac-Pfad bei #1034. Hennings Geräte sind nicht betroffen (iMac ist Arbeitsrechner, kein Zielgerät).
- `ulimit -f` auf Server prüfen; `.pyc` versioniert (#980) kann ebenfalls Reste erzeugen.
- Größe: Schätzung ca. +140 Zeilen App-Code, innerhalb der Grenzen.

## Analysis

**Typ:** Bugfix (Heilfähigkeit nachrüsten), voller Prozess wegen Datenverlust-Risiko. Recherche und Teilagenten entfallen bewusst: Codeflächen und Entscheidungen stammen aus #1121 (gleiche Sitzungskette), der Befund ist am echten Server belegt.

### Belegte Ursache (Codestelle)

- `session_banner._blocker` (:473-485): `git status --porcelain --untracked-files=no` nicht leer → „ungespeicherte Änderungen“ → `_pull_forward` gibt `nicht_nachgezogen` zurück. Jedes spätere Nachziehen (Banner, Automatik, `sync-main`) läuft in dieselbe Sperre; ein einmal entstandener Rest heilt sich nie selbst.
- Server heute (read-only geprüft 2026-12-18): HEAD weiterhin 88e456a7, `git status` zeigt geänderte Dateien (u. a. `.claude-plugin/plugin.json`, `.claude/commands/*`) → der Fall besteht live.
- Entstehung des Rests: **unbekannt** (kein `index.lock`, `ulimit -f` im SSH-Shell `unlimited`; ein Limit könnte nur im Dienst-/Hook-Prozess gelten). Heilung ist deshalb Pflicht, Ursachenjagd bleibt außerhalb (offene Notiz, nicht blockierend). `.pyc` (#980): auf dem Server 0 versionierte `.pyc` im alten HEAD; im Zielstand zu prüfen, kein Teil dieses Fixes.

### Entscheidung / Zuschnitt

Neue Funktion `heal_remnants(folder, upstream, timeout)` in `core/hooks/main_folder_heal.py`, aufgerufen aus `_pull_forward` **vor** `_blocker`-Ergebnis „ungespeicherte Änderungen“ (nur wenn genau dieser Grund vorliegt). Rückgabe wie `heal_untracked`: `(Grund|None, gesicherte Dateien)`. Wirft nie; Fehler → heutiges Verhalten (blockieren).

Regeln (Reihenfolge):
1. Gestagte Änderung (`git diff --cached --name-only` nicht leer) → blockieren, Grund wie heute.
2. Kandidatenmenge: `git diff --name-only -z HEAD <upstream>` (Dateien, die eingehen). Jede geänderte/fehlende versionierte Datei muss darin liegen, sonst blockieren mit Pfaden (max. 5).
3. Je Datei Roh-Bytes gegen Blob aus `upstream`: **voll** = identisch; **Anfang** = Länge > 0, Vielfaches von 4096, echter Anfang des Blobs; **leer/fehlend** = Länge 0 oder gelöscht, zählt nur, wenn mindestens eine Datei **voll** passt. Alles andere (auch Typ-/Modusänderung, Symlink) → abweichend → nichts anfassen, Pfade nennen.
4. Alle passen → Arbeitskopien nach `.git/agentos-reste/<Zeit>/` verschieben (nie löschen), Datei per `git checkout HEAD -- <Pfade>` wiederherstellen (Index bleibt unberührt; nur diese Pfade), danach normaler `--ff-only`-Merge. Scheitert der Merge endgültig → Sicherung per `restore` zurücklegen (bestehender Mechanismus).
5. Verwaiste `index.lock` (> 10 min, kein laufender Git-Prozess nötig, da Alter) nur in `sync-main`: nach `.git/agentos-reste/<Zeit>/index.lock` verschieben, Hinweis in der Meldung. Banner/Automatik fassen sie nie an.

Erwartete Größe: ca. +120 Zeilen App-Code (heal_remnants, Lock-Sicherung, zwei Einhängungen), 3–4 Dateien (`main_folder_heal.py`, `session_banner.py`, `session_singleton_guard.py`, Doku `docs/bedienung.md`), Tests nicht gezählt.

### Varianten

| Variante | Wirkung | Risiko | Zeilen |
|---|---|---|---|
| A (gewählt): prüfen, sichern in `agentos-reste`, `checkout` einzelner Pfade, dann Merge | Heilt nachweisliche Reste, nichts geht verloren | gering: Vergleich ist byteweise, Sicherung vorher | ca. +120 |
| B: `git stash` als Sicherung | wie A | Stash ist mit allen Worktrees geteilt, schwerer zu belegen, Konflikt mit Sitzungs-Stash-Regel | ca. +90 |
| C: `reset --hard` bei nachweislichem Rest | einfachste Heilung | löscht die Arbeitskopie ohne eigene Sicherung; bricht „nichts wird gelöscht“ | ca. +60 |
| D: nichts bauen, Server/iMac von Hand bereinigen | Fall weg | Rest kommt wieder, keine Automatik | 0 |

ADR-Bezug: Würde „Flow vor Abwehr“ (#734) stärker gewichtet, ginge C; die PO-Vorgabe „nichts löschen“ und die Akzeptanz des Issues kippen das.

### Risiken

- Fehlheilung einer echten Änderung, die zufällig mit upstream übereinstimmt: unschädlich (Inhalt = upstream, Sicherung existiert).
- Anfangs-Regel: Vielfaches von 4096 verhindert zufällige Kurz-Treffer (Test: 4095/4097 Bytes, leere Datei allein, leere Datei neben vollem Treffer).
- Zeitbudget (Banner 8 s): Heilung nutzt `left(3)` wie `_heal`; bei Überschreitung → blockieren.

### Test-Plan (echtes Git, tmp-Repos, nie echte Rechner)

Rot zuerst: Rest aus vollem + abgeschnittenem (4096-Vielfaches) Treffer wird geheilt und nachgezogen; abweichende Datei → alles unverändert, Pfad in Meldung; gestagt → blockiert; leer allein → blockiert; leer neben vollem → geheilt; Länge nicht 4096-Vielfaches → blockiert; Sicherung liegt in `.git/agentos-reste/<Zeit>/`; verwaiste Lock > 10 min nur bei `sync-main`; Merge scheitert → Sicherung zurück. Betriebsnachweis (Server, iMac #1034) erst nach Release, in Phase 7/Deploy.

### Offen für PO

Keine Produktfrage; die Zusatzregel (Länge > 0 und Vielfaches von 4096) ist im Issue als Freigabe-Vorschlag benannt und wird in der Spec festgeschrieben.
