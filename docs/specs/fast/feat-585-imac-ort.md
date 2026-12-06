# Mini-Spec: feat-585-imac-ort (#585, Umfang „agent-os-openspec auf dem iMac“)

## Was ändert sich
1. **Starter (Repo henemm-infra, eigenes Issue):** `sitzung-starten.sh` bekommt den Eintrag
   `agent-os-openspec` (iMac `/Users/hem/Developer/agent-os-openspec`, Server
   `/home/hem/agent-os-openspec`) und den Modus `--ort <projekt>`: wendet dieselbe Regel an
   (`imac_frei`, Log), startet aber nichts und gibt `ZIEL=iMac|Server|keins` und
   `ORDNER=<Ordner auf dem Ziel>` aus. Die Regel steht nur dort.
2. **Übergabe wählt den Ort:** `workflow.py handoff --start` (nächstes Issue, Weg herdr) fragt bei
   gesetzter Einstellung `autonomy.handoff_ort: {starter: <Pfad>, projekt: <Schlüssel>, maschine: iMac}`
   den Starter (`--ort`). Bei `ZIEL=iMac` startet `herdr_bridge.start_session_remote` die Sitzung per
   `herdr --machine iMac` (eigener Arbeitsbereich, `taskpolicy -b claude <Startauftrag>`, Nachprüfung
   `pane get`); jeder Fehler oder anderes Ziel → bisheriger lokaler Start. Ohne Einstellung, auf
   macOS (Sitzung läuft schon auf dem iMac) und bei `handoff --same` (Phasen-Übergabe) bleibt alles wie bisher.
3. **Auftrag über den Rechnerwechsel:** Der Startauftrag enthält `queue add …` mit repo-relativem
   Hook-Pfad und keinen absoluten Pfad des Quell-Rechners; ein Test belegt es. Die neue Sitzung
   legt den Auftrag damit selbst neu an.
4. **macOS-Tests:** `test_run_herdr_generic_detached_no_shell` prüft Session-ID und Dateihandles über
   `/proc`; ohne `/proc` (macOS) wird nur dieser Teil übersprungen (`skipif`), der Rest läuft.
5. **Nachmessung** Server-Swap laut Issue-Definition of Done: als Kommentar am Issue (Messung
   `free -m` vor/nach), `#585` bleibt offen, bis Gregor/Frieda auch laufen (nicht Umfang dieser Sitzung).

## Acceptance Criteria

- AC-1: Der Ortswahl-Parser liefert für `ZIEL=iMac` mit absolutem `ORDNER=` das Paar (iMac, Ordner); für Server, keins, unlesbare Ausgabe, Exit ≠ 0 und Zeitüberschreitung liefert er None.
- AC-2: `start_session_remote` ruft `herdr --machine iMac workspace create … --no-focus`, dann `pane run … taskpolicy -b claude …`, dann `pane get`; scheitert ein Schritt, wird der neue Arbeitsbereich dort geschlossen und das Ergebnis ist False.
- AC-3: `handoff --start` mit Einstellung `handoff_ort` und Starter-Antwort iMac startet die Sitzung auf dem iMac und vermerkt den Start; Starter-Antwort Server oder ein Fehler führt zum bisherigen lokalen Start.
- AC-4: Ohne Einstellung, auf macOS und bei `handoff --same` wird der Starter nie aufgerufen.
- AC-5: Der Startauftrag für den anderen Rechner enthält `queue add …` mit repo-relativem Hook-Pfad (sonst `~/…`) und keinen absoluten Pfad des Quell-Rechners; er enthält keinen Schließ-Befehl für eine Pane des Quell-Rechners (Pane-Kennungen gelten nur im herdr des eigenen Rechners). Das Schließen der Vorgängerin über Rechner hinweg ist ein Folge-Issue.
- AC-6: Auf macOS läuft `test_run_herdr_generic_detached_no_shell` grün; nur die `/proc`-Prüfung wird ohne `/proc` übersprungen.

## Was darf sich nicht ändern
- Ohne Einstellung `handoff_ort` identisches Verhalten (alle bisherigen Tests grün).
- `handoff --same` startet nie auf einem anderen Rechner.
- Fehler beim Ortswahl-Aufruf brechen die Übergabe nie ab (Rückfall lokal).
- Kein Gate, keine Config-Härtung, keine Secrets.

## Manuelle Test-Schritte
Keine; alles per Test (Stub-`herdr`, Stub-Starter).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Ortswahl-Parser: `ZIEL=iMac`/`ORDNER=…` → (iMac, Ordner); Server/keins/Müll/Zeitüberschreitung → None.
- [ ] `start_session_remote` ruft `herdr --machine iMac workspace create … --no-focus`, dann `pane run … taskpolicy -b claude …`, dann `pane get`; Fehler → False.
- [ ] `cmd_handoff --start` mit Einstellung + Stub-Starter `ZIEL=iMac` startet remote, vermerkt `handoff`; Stub `Server` oder Fehler → lokaler Start.
- [ ] ohne Einstellung / unter `darwin`: kein Starter-Aufruf.
- [ ] Startauftrag enthält `queue add` und keinen absoluten Quell-Pfad.
