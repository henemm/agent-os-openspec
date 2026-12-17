# Context: feat-1070-lagebild (#1070)

## Anfrage

Ein Lagebild für Dienst, Seitenleiste und Leitstand-Sitzung: eine Quelle, Sitzung nimmt wahr
(Hook), wird bei wichtigen Ereignissen einmal geweckt, steuert über den Dienst, Zeilen haben
Kennungen. Dienst läuft weiter ohne Sitzung und Modell.

**PO-Entscheidung 2026-12-17:** Entwurf (Analyse, Vorschau) jetzt, Bau erst nach dem Umzug der
Leiste ins Plugin (bis #1085).

## Ist-Stand

**Drei getrennte Bilder**
- Dienst: `stand.json` (`core/hooks/dirigent_dienst.py:507-553`; je Vorhaben: fertig, von, laeuft,
  als_naechstes, wartet_auf_po, abschluss, zeitpunkt) und `wartet.json`
  (`core/hooks/dirigent_stoerung.py:504`). Ablage `$OPENSPEC_DIRIGENT_DIR` bzw.
  `~/.openspec/dirigent`. Takt `run()` `dirigent_dienst.py:810-861`, alle 2 Minuten.
- Seitenleiste: noch im privaten Infrastruktur-Repo. Fragt GitHub und herdr selbst ab, liest die
  Dienst-Dateien nicht; das Vorhaben wird beim Öffnen gesetzt.
- Daneben zwei weitere Leser: die „Lage"-Übersicht im Infrastruktur-Repo (liest `stand.json` und
  `wartet.json`) und `core/hooks/lage_uebersicht.py` (#765, Plan-Fenster, eigene Erhebung).

**Sitzungsseite**
- `/dirigent` (`core/commands/dirigent.md`) legt den Auftrag an und öffnet die Leiste.
- Steuerbefehle: `auftrag add/list/remove`, `abnahme neu`, `abschluss`, `fehlstart frei`
  (`core/hooks/dirigent.py:798-835`). Kein Anhalten, kein Umsortieren, keine explizite Anmeldung
  einer Leitstand-Sitzung.
- Kontext-Einspeisung möglich über `UserPromptSubmit` (`phase_listener.py`, `additionalContext`)
  und SessionStart (`session_banner.py`). Heute fließt kein Lagebild ein.
- Wecken: `dirigent.py warten` (`dirigent.py:418`, blockiert bis 20 Minuten, als
  Hintergrundbefehl). Der Dienst schreibt selbst in Arbeitssitzungen (`/next` `:366-379`,
  Wecksatz `:387-398`, `herdr_bridge.prompt_pane`) und zeigt `herdr notification show`.

## Spannungen für die Analyse

- „herdr tippt nie" (`docs/architektur.md`, #662/#663, Ausnahme nur `plugin_refresh`) gegen das
  Anstoßen und Wecken durch den Dienst, das dort nicht als Ausnahme steht.
- Abhängigkeit: Umzug #1082, #1083, #1084, Infrastruktur-Schritt, #1085 ist noch offen; der
  Entwurf muss auf der umgezogenen Leiste aufsetzen.
- Verwandt: #1061 (Sitzungen ohne Kennung erkennen), #1062 (Probelauf).

## Offen für die Analyse

- Leiste als herdr-Fenster oder als Bereich in Claude Code (Mod/Panel): Stabilität, alle Rechner.
- Weckweg für eine ruhende Sitzung: Hintergrundbefehl, Mod-Funktion oder Tippen mit Leitplanken.
- Zielgröße des Lagebilds je Nachricht; ohne Änderung eine Zeile.
- Vorschau „Heute" neben „Entwurf" mit Alternative; Schnitt in Schritte (1, 2, 4, 3, 5).

## Muster, Specs, Tests

- Specs/Kontext: `docs/specs/feat-881-dirigent-kern.md`, `docs/context/dirigent-modus.md`,
  `docs/dirigent.md`.
- Tests: `tests/test_dirigent_stand_936.py`, `test_dirigent_stand_wartet_958.py`,
  `test_dirigent_stoerung_897.py`, `test_plan_uebersicht_765.py`, `test_herdr_sidebar_466.py`;
  `conftest.py` ersetzt herdr und den Meldungsversand durch Attrappen.

## Risiken

- Öffentliches Repo: keine Adressen, Pfade oder persönlichen Angaben aus der Infrastruktur.
- Ein zusätzlicher Leser statt einer Quelle: Die vorhandenen Leser müssen mit umgestellt oder
  abgebaut werden.
- Lagebild bei jeder Nachricht kostet Kontext.

## Analysis

**Art:** Feature, in Schritte zu teilen.

**Belegte Abweichung heute (2026-12-17, 12:35 MEZ):** Der Dienst verfolgt fünf Vorhaben, die Leiste
zeigt eines; eine Aufgabe steht in der Leiste als „steht", der Dienst führt sie als „als Nächstes".

### Datenquelle
| Variante | Dateien je Leser | Ereignisse/Kennungen geteilt | LoC Quelle |
|---|---|---|---|
| A: Leser setzen `stand`/`wartet`/`stoerungen` zusammen | 3 | nein | ~80 |
| **B: ein `lagebild.json` inkl. Ereignisse (empfohlen)** | 1 | ja | ~200 |
| C: Bild plus Ereignisprotokoll | 2 | ja | ~240 |
| D: Befehl erhebt live | 0 | nein | ~120 |

Kennungen: fortlaufender Zähler je `repo#n`, nie neu vergeben. Ereignisse regelbasiert aus
alt/neu, die letzten 50; „wartet"/„Störung" erst neu nach zwei Läufen Abwesenheit. Lesestand je
Sitzung getrennt (`leitstand.json`), damit „genau einmal". Achtung: `_abmelden` entfernt fertige
Vorhaben, das Ereignis muss dort entstehen. Titel, Phase, Modell und Plätze erhebt der Dienst
noch nicht vollständig.

### Anzeigen und Wecken (Doku Claude Code, Stand 2026-12-17)
- Mods (ab 2.1.287, Rechner haben 2.1.345/2.1.351): Plugin zeichnet ein Feld `Pane` neben dem Chat
  (breit ab 144 bzw. 110 Spalten, sonst über der Eingabe), liest die Datei per Zeitgeber und
  startet per `$.prompt.submit` in einer ruhenden Sitzung eine Antwort. Kein Tippen, die Regel
  „herdr tippt nie" bleibt unberührt. Über SSH/tmux nicht dokumentiert: vor der Spec erproben.
  Anthropic kann Mods abschalten.
- Ohne Mod: `UserPromptSubmit`-Hook (Grenze 10 000 Zeichen) und `asyncRewake`-Hook mit
  Neu-Scharfschalten.
- Zielgröße je Nachricht: unverändert 1 Zeile (≤120 Zeichen), geändert ≤600, erste ≤1500.
- Frische: bis 5 Min frisch, ab 6 Min „VERALTET", ab 15 Min „Dienst steht".

### Empfehlung
Variante B als Quelle; Anzeige und Wecken als Mod in der Sitzung (Entwurf A). Die heutige Leiste
bleibt Rückfall, bis das Feld im Betrieb belegt ist. Das stellt #1083/#1084 (Umzug der Leiste) in
Frage: dort nur das Nötige, keine Weiterentwicklung.

### Schritte (je eigenes Issue, Reihenfolge 1,2,4,3,5)
1 Quelle (~200 LoC) · Anzeige zeichnet nur (~250) · 2 Wahrnehmen (~190) · 4 Steuern (~180) ·
3 Wecken (~150) · 5 Verweisen (~80).

### Voraussetzung und Risiken
- Dienst-Dateien liegen auf dem Dienst-Rechner; die Leitstand-Sitzung läuft dort. Andere Rechner
  sind nicht Teil dieses Vorhabens.
- Weitere Leser (`lage_uebersicht.py`, „Lage" im Infrastruktur-Repo) bleiben vorerst eigene Quellen.
- Auch ohne Mod nachzutragen: Der Dienst schreibt schon heute in Arbeitssitzungen, das fehlt als
  Ausnahme in `docs/architektur.md`.
- Ein Leitstand-Platz; die zuletzt angemeldete Sitzung übernimmt.

Vorschau: `docs/artifacts/feat-1070-lagebild/`.
