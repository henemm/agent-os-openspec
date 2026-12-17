# Context: dirigent-probelauf-startstufe (#1062, Epic #1060)

## Request Summary
Der Dirigent bekommt eine Stufe zwischen „ganz automatisch“ und „aus“:
1. `dirigent.py probe <Repo> #<Epic>`: Soll, erkannte Sitzungen, freie Plätze, geplante Aktionen ausgeben; nichts ausführen, nichts schreiben.
2. Start-Stufe je Auftrag: `auto` (wie heute) · `vorschlagen` (Start erst nach Bestätigung, eine Meldung je Issue) · `beobachten` (nur melden).
3. Grenzen je Auftrag: höchstens N neue Starts je Stunde/Tag; nur Issues mit Label (z. B. `dirigent:auto`).

Akzeptanz laut Issue: `probe` ändert keine Datei im Dirigent-Ordner und startet nichts; `vorschlagen`: kein Fernstart ohne Bestätigung, eine Meldung je Issue.
Voraussetzung #1061 ist ausgeliefert (4.56.0).

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/dirigent.py` | `main` (829-866, kein `probe`), `_runde` (675-695, Plan-Weg), `plan` (341-381, rein), `_ist` (570-597), `_seit` (524-567, schreibt) |
| `core/hooks/dirigent_dienst.py` | Dienst-Weg: `_soll_von`, `ist_sammeln`, `_vorbereiten` (313-334), `_starten` (337-361), `_ausfuehren` (406-443), `_auftrag_lauf` (679-734), Auftragsablage (57-102) |
| `core/hooks/herdr_bridge.py` | `start_session_remote` (1022), der einzige Fernstart |
| `core/hooks/dirigent_stoerung.py` | Fragen an den PO, Entprellung `stoerungen.json` (`auftrag\|art\|issue`) |
| `core/hooks/hook_utils.py` | `_normalize_dirigent` (~3498) verwirft unbekannte Auftragsfelder |
| `docs/dirigent.md`, `core/commands/dirigent.md` | Anleitung (Tabelle „Benutzen“), im selben PR nachziehen (#1053) |

## Existing Patterns
- Label als Steuerung: `ort:<rechner>` (dirigent.py 80-84, 429-434), `status:deferred` schließt aus (`_bereit`, 236-248).
- Entprellte Meldungen: `melden_ohne_kennung` (#1061, `zustand.json`), Störungsfragen (`stoerungen.json`), Issue-Kommentar mit Merker `kommentiert`.
- Startsperren vor der Ausführung: `_fehlstart_gesperrt`, `_start_gesperrt` in `_ausfuehren`.
- Tests: `tests/test_dirigent*.py`, je Issue eine Datei, erfundene Daten; Vorlage Spec: `docs/specs/modules/dirigent_sitzung_ohne_kennung.md`.

## Dependencies
- Upstream: GitHub (Soll, Claims), herdr (Sitzungen), `rechner.json`.
- Downstream: Dienstlauf `run`, Sitzungsweg `plan`/`warten` (`/dirigent`).

## Existing Specs
- `docs/specs/feat-881-dirigent-kern.md`, `docs/specs/feat-882-dirigent-abstimmung.md`
- `docs/specs/modules/dirigent_sitzung_ohne_kennung.md` (#1061)

## Risks & Considerations
- **Zwei Wege, zwei Auftragsablagen:** Sitzungsweg (`.claude/auftrag`) und Dienst (`auftraege.json` im Dirigent-Ordner). `probe` und Startstufe müssen den Dienst-Weg treffen, sonst zeigt der Probelauf nicht, was der Dienst täte.
- **`probe` ohne Auftrag:** Muss aus `<Repo> #<Epic>` allein rechnen.
- **Schreibfrei:** `_seit` und alle Ablagen des Dienstlaufs umgehen; `ist_sammeln` in der Analyse auf Schreibzugriffe prüfen.
- **Stundengrenze:** `zustand.starts` hält 7 Tage, `gestartet` nur 5 Minuten; Zählbasis in der Analyse festlegen.
- **Bestätigung bei `vorschlagen`:** Im Code gibt es noch keinen Bestätigungs-Rückweg und keinen „Leitstand“; das ist die offene Entwurfsfrage.
- **Umfang:** Drei Teile; ggf. über der Grenze von ±250 Zeilen App-Code, dann Aufteilung vorschlagen.

## Analysis

### Type
Feature.

### Befunde (ergänzend)
- `probe`, Schreibstellen im Dienst-Weg: `_seit` (über `ist_sammeln`), `dirigent_abnahme.markieren`, `dirigent_fehlstart.pruefen` (kann auch Fenster schließen), `_anstoss_verfall`, `_limit_ist`, alles ab `_ausfuehren`; in `run()` zusätzlich Sperrdatei.
- Die Startstufe gehört in `auftraege.json` (der Dienst liest `.claude/auftrag` nicht) und wirkt **vor** der Planung (`_kandidaten`), sonst belegen zurückgehaltene Starts Plätze.
- Fallen: `dirigent_po._steht` meldete sonst Stillstand und startete eine Fragesitzung; `_zustand_lesen` verwirft unbekannte Schlüssel; `auftrag_add` ignoriert Wiederholungen (Einstellungen ändern).
- Stunden-/Tagesgrenze braucht eine eigene Liste `zustand["startzeiten"]` je Auftrag (24 h).

### Affected Files (with changes)
| Schritt | Dateien | App-Zeilen (Schätzung) |
|---|---|---|
| A `probe` | neu `dirigent_probe.py`; `dirigent.py`, `dirigent_dienst.py`, `dirigent_abnahme.py` | ~105 |
| B+C Startstufe, Grenzen | neu `dirigent_startstufe.py`; `dirigent_dienst.py`, `dirigent.py`, `dirigent_po.py` | ~170 |

### Technical Approach
Zusammen ~275 Zeilen in 6 Dateien, über der Grenze: Aufteilung in zwei Schritte. Zuerst der Probelauf (#1062), danach Startstufe und Grenzen als eigenes Issue im Epic #1060. Voreinstellung bleibt `auto` ohne Grenzen (heutiges Verhalten).
`probe` wiederholt die Planung des Dienstes nur lesend; die Ausgabe nennt, was sie nicht zeigt (Abnahmen, Wirkung anderer Aufträge).

### Risk
Mittel: Der Dienstweg wird angefasst; `probe` darf nie in einen Schreib- oder Startzweig geraten.

### Entscheidungen (PO, 2026-12-17)
- [x] Zwei Schritte: dieses Issue (#1062) nur `probe`; Startstufe und Grenzen in #1109.
- [x] Bestätigung: ein eigenes Fragenfenster, Ja/Nein per Taste, ohne Modell (#1109).
- [x] Bestätigung nur für neue Aufgaben-Sitzungen.
