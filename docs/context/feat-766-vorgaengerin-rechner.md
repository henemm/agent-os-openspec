# Kontext: feat-766-vorgaengerin-rechner (#766, Folge aus #585 AC-5)

## Anliegen
Startet `workflow.py handoff --start` die Folgesitzung per `herdr --machine <m>` auf einem
anderen Rechner (#585, `_handoff_try_remote`), bleibt die Vorgängerin auf dem Quell-Rechner
offen (endet mit ⏳). PO-Vorgabe 2026-12-02: die Vorgängerin wird IMMER geschlossen.
Nachtrag (F001 aus #585): `_handoff_queue_add` nimmt jedes `~/`-Argument von der Quotierung aus,
nicht nur den Hook-Pfad → Notiz `~/x` wird auf dem Zielrechner zur Tilde-Expansion.

## Betroffene Stellen
- `core/hooks/workflow.py`
  - `cmd_handoff` (~7249): Weg herdr → `_handoff_try_remote` zuerst, sonst lokal `start_session`.
    Nur der lokale Start setzt `OPENSPEC_HANDOFF_PREV_PANE` (via `start_session`), daraus startet
    der SessionStart der Nachfolgerin `handoff-cleanup <prev>`.
  - `_handoff_try_remote` (~7134): Startauftrag ohne `route`/`pane` → bewusst kein Schließsatz.
  - `_handoff_queue_add` (~6866): Tilde-Sonderfall für jedes Argument (F001).
  - `_handoff_mark` (~6946): Auftragsvermerk `handoff` (mit `pane`?) — Beleg für `_hc_marker_for`.
- `core/hooks/herdr_bridge.py`
  - `start_session_remote` (~939): `--machine <m> workspace create`, `pane run`, Nachprüfung
    `pane get <neu>`; Rückgabe (ok, Grund) — liefert die neue Pane-Kennung nur im Text.
  - `run_handoff_cleanup` / `_hc_settled` / `_hc_handed_over` / `_hc_close` (~1225–1505):
    wartet auf idle/done der Vorgängerin, prüft letzte Marke ⏳ (oder ✅ + Vermerk), prüft die
    Existenz der Nachfolgerin (`pane get <me>`, #756), schließt Arbeitsbereich/Tab/Pane;
    nie das eigene Pane, nie fremde Panes. Sperre je Pane, immer Exit 0, Log in PP-Log.
    Läuft heute nur in der Nachfolgerin (`me` = eigene Pane, gleicher Rechner).

## Lösungsrichtungen aus dem Issue
1. Nachfolgerin schließt über `herdr --machine <quelle> pane close …` — setzt voraus, dass das
   herdr des Zielrechners den Quell-Rechner als Maschine kennt (nicht belegt; Pane-IDs sind
   rechnerlokal, Fehlgriff-Risiko).
2. Vorgängerin räumt sich selbst auf: nach erfolgreichem Fernstart einen abgelösten Runner auf
   dem Quell-Rechner starten, der wie `handoff-cleanup` wartet (idle/done + ⏳), die Nachfolgerin
   per `herdr --machine <m> pane get <neu>` bestätigt und dann den eigenen Arbeitsbereich schließt.
   Alle Prüfungen bleiben lokal, keine fremde Pane-Kennung über Rechnergrenzen.

## Ähnliche Lösungen
- #694 Tab/Split-Cleanup, #743 Arbeitsbereich, #716 Vermerk `handed_over_panes`, #756 Nachfolgerin
  muss noch existieren. Tests: `tests/test_handoff_tab_694.py`, `test_handoff_workspace_743.py`,
  `test_handoff_ort_585.py`, `test_handoff_ort_770.py` (Stub-herdr-Muster vorhanden).

## Risiken
- Falsche Pane schließen (Datenverlust laufender Arbeit) → nur eigene Pane/Arbeitsbereich, nur
  bei ⏳ und bestätigter Nachfolgerin; sonst nichts tun.
- Runner muss das Schließen der eigenen Pane überleben (`start_new_session`).
- Schließen, bevor die Vorgängerin ihren Turn beendet hat → idle/done + Nachprüfung wie #706.
- #755 (veralteter Workflow-Stand auf dem Quell-Rechner) ist getrennt: betrifft `reconcile`,
  nicht das Schließen; bewusst nicht im Umfang (Kommentar an #755).

## Analysis

### Befund (Code gelesen, Stand origin/main 4.43.1)
- Fernstart nur in `cmd_handoff` (nicht in `--same`): `_handoff_try_remote` → `start_session_remote`.
  `start_session_remote` kennt die neue Pane-Kennung (`_ssr_workspace` → `ws, new`), gibt sie aber
  nur im Grund-Text zurück; `start_session` hat dafür schon `info["pane"]` (#719-1) → gleiches
  Muster für den Fernstart.
- Der Fernstart setzt kein `OPENSPEC_HANDOFF_PREV_PANE` (kein `--env`) und der Startauftrag hat
  keinen Schließsatz (kein `route`). Damit räumt heute niemand die Vorgängerin auf.
- Die Aufräum-Bausteine sind wiederverwendbar und alle **lokal** auf dem Quell-Rechner:
  `_hc_settled(prev)` (idle/done + Nachprüfung), `_hc_handed_over(prev)` (letzte Marke ⏳, oder ✅
  mit Vermerk — `_handoff_mark(mode="herdr")` schreibt `handoff.pane` schon, #716),
  `_hc_close` (Arbeitsbereich/Tab/Pane), `_hc_drop_auftrag`, Sperre je Pane, PP-Log.
- `_hc_close` mit `prev` = eigene Pane: `theirs == own` → kein „fremder" Arbeitsbereich → nur
  Tab-/Pane-Schließen; der seit #743 eigene Arbeitsbereich der Vorgängerin bliebe als leerer
  Eintrag stehen. `_hc_drop_auftrag` überspringt die eigene Auftragsdatei (`key ==
  auftrag_owner_key()`) → bei Selbst-Aufräumen bliebe `auftrag/herdr-<ws>.json` liegen.
- F001: `_handoff_queue_add` lässt jedes `~/…`-Argument unquotiert (auch `--note ~/x`).

### Entscheidung: Lösungsweg 2 (Vorgängerin räumt sich selbst auf)
| Kriterium | Weg 1: Nachfolgerin schließt per `--machine <quelle>` | Weg 2: Selbst-Aufräum-Runner auf der Quelle |
|---|---|---|
| Voraussetzung | iMac-herdr muss Server als Maschine kennen (nicht belegt) | keine neue; `--machine <ziel> pane get` ist seit #585 erprobt |
| Fehlgriff-Risiko | fremde Pane-ID über Rechnergrenze | keins: nur eigene Pane/eigener Arbeitsbereich |
| Prüfungen | müssten remote laufen (Bildschirm lesen, agent wait) | alle wie #694/#706/#716 lokal |
| Aufwand | mittel + Infra-Abhängigkeit | ~100 LoC Code, ~200 LoC Tests |
Empfehlung: Weg 2.

### Entwurf
1. `start_session_remote(..., info=None)`: bei Erfolg `info["pane"] = new`, `info["workspace"] = ws`.
2. `_handoff_try_remote` reicht `info` durch; `cmd_handoff` startet nach Fernstart-Erfolg (und nur
   dann) `herdr_bridge.start_self_cleanup(machine, new)`: detached (`start_new_session=True`,
   stumm, wirft nie) `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neu>`.
   Ausgabezeile `CLEANUP=self|no` (nur im Fernweg), Rest der Ausgabe unverändert (FOOTER ⏳).
3. Runner `run_handoff_self_cleanup`: prev = eigene Pane (`HERDR_PANE_ID`), Rechnername und
   Pane-Kennung per Regex geprüft; Sperre wie `_hc_lock`; `_hc_settled` → `_hc_handed_over` →
   Nachfolgerin bestätigen (`herdr --machine <m> pane get <neu>` Exit 0, sonst nichts schließen)
   → schließen: enthält der eigene Arbeitsbereich nur die eigene Pane + ihre Plan-Panes →
   `workspace close` + eigene Auftragsdatei entfernen (nur mit gültigem Vermerk `handoff`);
   sonst Tab, sonst Pane einzeln (Logik aus `_hc_close`, me = keine). Immer Exit 0, PP-Log.
4. F001: nur das Hook-Pfad-Argument (`cmd[1]`) bleibt bei `~/` unquotiert, alle anderen quotiert.

### Risiken / offene Technikpunkte (Claude entscheidet)
- Runner muss den Abbau der eigenen Pane überleben: `start_new_session` (eigene Sitzung, kein
  Terminal); Schließen ist der letzte Schritt, ein Abbruch danach kostet nur die Sperrdatei
  (PID-basiert verfallend).
- Vorgängerin endet nicht mit ⏳ (z. B. ❗) → bleibt offen, wie lokal heute.
- Kein Einfluss auf den lokalen Weg und `--same`; macOS-Quelle unverändert (kein Fernstart).
- Nicht im Umfang: #755 (reconcile), Weg 1.

### Betroffene Dateien
- MODIFY `core/hooks/herdr_bridge.py` (info-Rückgabe, Runner, CLI-Zweig, Doku-Kopf)
- MODIFY `core/hooks/workflow.py` (`_handoff_try_remote`, `cmd_handoff`, `_handoff_queue_add`)
- CREATE `tests/test_handoff_self_766.py` (Stub-herdr wie `test_handoff_ort_585.py`/`_743`)
- MODIFY `tests/test_handoff_ort_585.py` (F001-Erwartung), CHANGELOG, plugin.json, docs/architektur.md
- Risiko: Mittel (schließt Sitzungen; abgesichert durch die bestehenden Prüfungen)
