# Mini-Spec: Ticket, Phase und wer am Zug ist als Labels in der neuen Herdr-App (#1114)

Schritt 2 aus Epic #1112, Vertrag dort.

## Problem und Ziel

In der neuen Herdr-App (Befehl `hc`) fehlen die Umgebungsvariablen des alten herdr, deshalb meldet
das Plugin dort keinen Arbeitsstand. Danach trägt jede Claude-Sitzung in der App Ticket, Phase und
„wer ist am Zug" als Labels an ihrem eigenen Terminal, und andere Schritte des Epics fragen die
Umgebung an einer gemeinsamen Stelle ab.

## Scope

Neu: `core/hooks/herdr_env.py`, `tests/test_herdr_app_labels_1114.py`. Geändert: `core/hooks/herdr_bridge.py`,
`core/hooks/issue_claim.py`, `tests/conftest.py`, Doku und Versionsangaben. Etwa 110 Zeilen App-Code.

## Lösung

- **Neu `core/hooks/herdr_env.py`** (Utility, kein Hook): `umgebung()` → `"herdr"` (altes herdr,
  `HERDR_ENV=1`, gewinnt auch bei beiden), `"hc"` (gültige `HC_TERMINAL_ID`), sonst `None`.
  Dazu `hc_terminal()` (ID oder `None`) und `hc_binary()` (`hc` aus dem PATH oder `None`).
- **`herdr_bridge.py`:** `report_workflow`, `report_active` und `clear` melden in der neuen App per
  `hc label <ID> openspec.…=…` statt `herdr pane report-metadata`. Inhalt aus demselben `build_report`.

| Label | Inhalt | Beispiel |
|---|---|---|
| `openspec.ticket` | Issue-Nummer ohne `#`, leer = Label entfernt | `1114` |
| `openspec.phase` | Phase von 8 | `6/8` |
| `openspec.step` | Kurzname des Schritts wie im alten herdr | `IMPLEMENT` |
| `openspec.next` | nächster Schritt wie im alten herdr | `/50-implement #1114` |
| `openspec.turn` | `wartet` bei gültigem Wartevermerk, `claude` wenn Claude weiterarbeitet, sonst `du` | `claude` |

- Der Aufruf wartet höchstens 1 s (gemessen: rund 10 ms), damit zwei Meldungen kurz nacheinander
  nicht in falscher Reihenfolge ankommen; `hc label` kennt keine Sequenznummer wie das alte herdr.
- Fehlt der Socket aus `HC_TERMINAL_SOCKET`, wird `hc` nicht gerufen (kein ungewollter Start).
- **`issue_claim.py`:** Erreichbarkeit `Herdr-App <ID>` in der neuen App, `herdr` im alten.
- Abschalter `herdr.enabled: false` gilt für beide Umgebungen.

**Alternative:** Labels detached wie beim alten herdr melden. Verworfen: ohne Sequenznummer könnte nach
dem Abschluss eine ältere Meldung die Labels wieder setzen. Keine ADR betroffen.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung mit `HC_TERMINAL_ID` und ohne `HERDR_ENV` / When ein Workflow startet oder die Phase wechselt / Then setzt genau ein Aufruf `hc label <eigene ID>` alle fünf Labels `openspec.ticket|phase|step|next|turn` mit den Werten der Tabelle.
- **AC-2:** Given gesetzte Labels / When der Workflow abgeschlossen oder abgebrochen wird oder kein Workflow aktiv ist / Then entfernt ein Aufruf alle fünf Labels (`openspec.x=`), andere Labels am Terminal bleiben unberührt.
- **AC-3:** Given ein gültiger Wartevermerk, ein Stand ⏳ ohne Vermerk und ein Stand ❗ / When gemeldet wird / Then lautet `openspec.turn` der Reihe nach `wartet`, `claude` und `du`.
- **AC-4:** Given `HERDR_ENV=1` und `HC_TERMINAL_ID` zugleich / When gemeldet wird / Then geht die Meldung nur ans alte herdr und `umgebung()` liefert `"herdr"`.
- **AC-5:** Given altes herdr allein oder gar keine der beiden Umgebungen / When gemeldet wird / Then ist das Verhalten unverändert (bestehende Tests grün) bzw. es wird kein Programm gestartet.
- **AC-6:** Given `hc` fehlt, hängt oder endet mit Fehler, der Socket fehlt oder `herdr.enabled: false` / When ein Workflow-Befehl läuft / Then bleiben Ausgabe und Exit-Code des Befehls gleich, und die Meldung kostet höchstens rund 1 s.
- **AC-7:** Given eine Sitzung in der neuen App / When sie sich am Issue registriert / Then steht dort als Erreichbarkeit `Herdr-App <ID>`; im alten herdr weiterhin `herdr`, sonst `Terminal` bzw. Cloud-Text.
- **AC-8:** Given eine echte Sitzung in der App / When die Phase wechselt und der Workflow danach endet / Then zeigt `hc events` je ein `labels`-Ereignis mit dem neuen Stand, und danach sind die Labels weg.

## Was darf sich nicht ändern

- Aufrufe, Reihenfolge und Detached-Start beim alten herdr; `_pane()` bleibt dort die einzige Bedingung
  (Übergabe, Plan-Fenster und Dirigent springen in der neuen App nicht an, das ist Schritt 4).
- Der Dirigent wertet nur Registrierungen mit `Erreichbar: herdr`; Sitzungen der neuen App fasst er nicht an.

## Nicht enthalten

Anzeige in der Seitenleiste (#1117), Start-Banner (#1115), Übergabe (#1116), Fortsetzen (#1113).

## Test Plan

Automatisch in `tests/test_herdr_app_labels_1114.py` gegen ein Stub-`hc`; AC-8 als Beleg in der echten App.
`tests/conftest.py` entfernt `HC_TERMINAL_ID` und `HC_TERMINAL_SOCKET`, damit Testläufe in der App nicht
die echten Labels der laufenden Sitzung überschreiben.

## Definition of Done

- Alle Tests grün, darunter die unveränderten Tests für das alte herdr.
- AC-8 in der echten App belegt, Beleg als Kommentar am Issue.
- Version veröffentlicht, `docs/bedienung.md` und `docs/architektur.md` nachgezogen.
