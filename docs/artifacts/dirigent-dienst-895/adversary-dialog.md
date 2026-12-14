# Adversary Dialog — dirigent-dienst-895
Spec: docs/specs/fast/dirigent-dienst-895.md
Datum: 2026-12-14 09:31

## Checkliste
- [x] **AC-1:** `auftrag add agent-os-openspec #894` und `auftrag add henemm-infra #888 #891` legen je einen Eintrag an; ein zweites Hinzufügen desselben Auftrags erzeugt keinen zweiten; `auftrag list` zeigt beide, `auftrag remove` löscht gezielt.
- [x] **AC-2:** Bei einer Kette `#888 → #891` startet `run` nur #888, solange #888 offen ist, und erst #891, wenn #888 geschlossen ist; die Reihenfolge gilt auch, wenn die Glieder in verschiedenen Repos liegen.
- [x] **AC-3:** `run` führt `starten` mit `/00-intake #<N>`, dem Repo-Ordner und dem Etikett `#<N>` über den Fernstart-Weg aus, auf dem eigenen Rechner ohne `--machine` und ohne Pfadübersetzung, auf einem Mac mit `--machine <Rechner>`; ohne `HERDR_BIN_PATH` oder eigene Pane funktioniert der Start (geprüft mit einem Test-herdr).
- [x] **AC-4:** `run` führt `schliessen` für Panes geschlossener Issues aus (Arbeitsbereich der Pane geschlossen); ist die Pane schon weg, gilt das als Erfolg und nicht als Fehler.
- [x] **AC-5:** Zwei `run` nacheinander starten dasselbe Issue nicht zweimal (Zustand hält den Start 5 Minuten als belegt); zwei gleichzeitige `run` führen nur einen Lauf aus, der zweite meldet „läuft schon“ mit Exit 0.
- [x] **AC-6:** Ein Start, der in Auftrag A Plätze belegt, verringert die freien Plätze für Auftrag B im selben Lauf; kein Rechner wird über seine Plätze hinaus belegt.
- [x] **AC-7:** Scheitert ein Start oder Schließen, wird es protokolliert, die übrigen Aktionen laufen weiter und `run` endet mit Exit 1; bei lauter Erfolgen oder ohne Aktionen endet es mit Exit 0; `melden_*` allein ergibt Exit 0.
- [x] **AC-8:** Jede Aktion steht als JSON-Zeile in `dirigent.log`, die Datei bleibt bei 1000 Zeilen; die Seitenleiste wird nach Start/Schließen einmal aktualisiert, ein fehlendes oder scheiterndes Skript bricht den Lauf nicht ab.
- [x] **AC-9:** `core/commands/dirigent.md` beschreibt `run` und `auftrag` samt Hinweis, dass Takt und Heartbeat in #896 folgen; Befehlstext und Generat `skills/` sind gleich; die bisherigen Tests der Dirigent-Befehle bleiben grün.

## Dialog

### Runde 1
**Adversary:** Suite 70 passed. CLI-Probe: Duplikat = 1 Eintrag, Ketten-Nummern doppelt über Repos abgelehnt (rc 1), Injektion `x;rm#3` abgelehnt, remove unbekannt rc 1, kein Auftrag rc 0. Sperre gehalten, zweiter `run` meldet "läuft schon" rc 0.
**Implementierer:** n/a (Prüfer-Lauf)

### Runde 2
**Adversary:** Rechnername mit Leerzeichen: nur argv-Liste (`base + [...]`), nie Shell; MACHINE_NAME_RE schließt `;`,`$`,Quotes aus. Zustand: Start nur bei ok gespeichert, 5 min via FRISCH_S. Platzabzug `_fremd/_abzug` über `gesehen` im selben Lauf. Log atomar per os.replace, auf 1000 gekürzt. Alte Befehle in main unverändert (Tests grün).
**Implementierer:** n/a

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Confirmation:
  AC: AC-1..AC-9
  Code reference: core/hooks/dirigent_dienst.py:79
  Evidence: auftrag_add dedupliziert per Schlüssel; run (Zeile 345) Sperre, Exit-Codes, _vorbereiten Platzabzug, _log Kürzung (164)
  Status: CONFIRMED

Confirmation:
  AC: AC-3, AC-9
  Code reference: core/hooks/dirigent.py:340
  Evidence: Befehle auftrag/run vor Projektwurzel-Suche geroutet, alte Befehle unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-3, AC-4
  Code reference: core/hooks/herdr_bridge.py:1036
  Evidence: close_pane_workspace: pane get Exit!=0 = Erfolg; machine=None ohne --machine (Zeile 1003 ff.), argv-Liste
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:79
  Description: auftrag_add/remove lesen-ändern-schreiben ohne dirigent.lock; gleichzeitig laufender Befehl kann einen Eintrag verlieren (nur eigene Atomarität pro Datei).
  Spec requirement: AC-1 — atomar geschrieben
  Conflict: Atomares Schreiben gegeben, aber keine Serialisierung zweier Schreiber; unwahrscheinlich, kein AC verletzt.
  Remediation: Optional flock um add/remove.

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:edb5262cb9c0e230e1c425cd8b006df616e132c17fd9eec7ef0a8e20e288ec85  core/hooks/dirigent.py
- sha256:c635664d97416f179f62b3e9ae7541ff453b6b3e12735c8e8086fe52ff7163d4  core/hooks/dirigent_dienst.py
- sha256:b5afe30873b128ef443b3d5fda6383cddc27661a8923521ff8ed1d993ce5eddb  core/hooks/herdr_bridge.py

## Prüfbasis

- base: b1b119b74a156ad391e14b4bc7da34845935b799
- blob:350e0a7c612323a9a492f3e6cd070383fd36ba81  core/hooks/dirigent.py
- blob:4be1fe642a8b21f971b430de3228a7cda7f5107a  core/hooks/dirigent_dienst.py
- blob:f1087ceaae71b554ddd1c8a432086944908a4233  core/hooks/herdr_bridge.py
- fp:149fd497ebff02e3086dbd54aba174118a2b197bdbc6af5dfb6741f3babf32b0  core/hooks/dirigent.py
- fp:851af39b1d0e10f2178b93471fcfc6739d38b7dd96b7ec87b76843f6ea7e607c  core/hooks/dirigent_dienst.py
- fp:f28432c9b13a66649725b9dc4d007dd4cd185c9017348ede78fefb922cd4f38b  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:edb5262cb9c0e230e1c425cd8b006df616e132c17fd9eec7ef0a8e20e288ec85  core/hooks/dirigent.py
- sha256:c635664d97416f179f62b3e9ae7541ff453b6b3e12735c8e8086fe52ff7163d4  core/hooks/dirigent_dienst.py
- sha256:b5afe30873b128ef443b3d5fda6383cddc27661a8923521ff8ed1d993ce5eddb  core/hooks/herdr_bridge.py

## Prüfbasis

- base: b1b119b74a156ad391e14b4bc7da34845935b799
- blob:350e0a7c612323a9a492f3e6cd070383fd36ba81  core/hooks/dirigent.py
- blob:4be1fe642a8b21f971b430de3228a7cda7f5107a  core/hooks/dirigent_dienst.py
- blob:f1087ceaae71b554ddd1c8a432086944908a4233  core/hooks/herdr_bridge.py
- fp:149fd497ebff02e3086dbd54aba174118a2b197bdbc6af5dfb6741f3babf32b0  core/hooks/dirigent.py
- fp:851af39b1d0e10f2178b93471fcfc6739d38b7dd96b7ec87b76843f6ea7e607c  core/hooks/dirigent_dienst.py
- fp:f28432c9b13a66649725b9dc4d007dd4cd185c9017348ede78fefb922cd4f38b  core/hooks/herdr_bridge.py
