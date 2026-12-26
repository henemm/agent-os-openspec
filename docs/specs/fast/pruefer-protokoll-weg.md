# Prüfer-Protokoll: vorgesehener, nur anhängender Schreibweg (#1650)

**Workflow:** pruefer-protokoll-weg · **Typ:** Fast Track · **Bezug:** #1648

## Problem

Der `implementation-validator` hat kein Write-Werkzeug und schreibt sein Prüfprotokoll
(`docs/artifacts/<wf>/adversary-dialog.md`) per `python -c "open(p,'w').write(...)"` komplett neu,
mit selbst gesetzter Rundenüberschrift, und hakt danach im selben Aufruf ab und stempelt.
Der Auto-Modus-Klassifikator wertet das als Fälschung eines Prüfnachweises und sperrt
(`[Deception or Mistreatment of Humans]`, unified-inbox-app #76). Das Prüftor bleibt zu.

## Lösung

`core/hooks/adversary_dialog.py` bekommt vier Schreibbefehle, die nur anlegen oder anhängen,
nie bestehenden Text ändern. Inhalt kommt über stdin (Heredoc), nie als freies Python:

- `anlegen <workflow> <spec> [--pfad <p>]`: schreibt das Gerüst (Checkliste, `## Dialog`,
  Herkunfts-Abschnitt, `## Verdict`) **ohne** leere Platzhalter-Runden nach
  `docs/artifacts/<workflow>/adversary-dialog.md` bzw. `<p>`; existiert die Datei, Abbruch (Exit 1).
- `runde <pfad>`: liest Text aus stdin, setzt `### Runde N` selbst (N = vorhandene Runden + 1)
  und fügt ihn am Ende des Dialog-Teils ein (vor dem Herkunfts-Abschnitt bzw. `## Verdict`).
  Enthält die Datei noch leere Platzhalter-Runden aus dem alten `scaffold`
  (nur `**Adversary:**`/`**Implementierer:**` ohne Text), füllt `runde` die erste davon,
  statt eine weitere anzuhängen.
- `herkunft <pfad>`: hängt stdin-Text an den Herkunfts-Abschnitt an (vor `## Verdict`).
- `verdict <pfad> <VERIFIED|BROKEN|AMBIGUOUS>`: setzt das Urteil (stdin = Begründung) in den
  leeren letzten `## Verdict`-Abschnitt; ist dort schon ein Urteil, wird ein neuer
  `## Verdict`-Abschnitt am Dateiende angehängt (letztes Urteil zählt, wie bisher).

`tick` und `stamp` bleiben unverändert und sind getrennte Aufrufe. Die Prüfer-Anleitung
(`core/agents/implementation-validator.md`) beschreibt den Ablauf
`anlegen` → `runde` (je Runde) → `herkunft` → `verdict` → `tick` (je Punkt) → `stamp`,
jeder Schritt ein eigener Bash-Aufruf, und verbietet freies Schreiben per Python/`open()`/`>`.
Die Hauptsitzung legt das Protokoll nicht mehr an (`/50-implement` Step 8a ohne
`scaffold`-Umleitung); der Prüfer legt es selbst mit `anlegen` an. Der alte Befehl
`scaffold` bleibt für Bestandsaufrufe erhalten. Die Gültigkeitsregeln
(`validate`) bleiben unverändert.

## Acceptance Criteria

- **AC-1:** `anlegen` erzeugt die Protokolldatei mit Checkliste aus der Spec, `## Dialog`, Herkunfts-Abschnitt und `## Verdict`, aber ohne `### Runde`-Zeile; eine bereits vorhandene Datei bleibt byte-gleich und der Befehl endet mit Exit 1.
- **AC-2:** `runde` nummeriert selbst fortlaufend (erste Runde 1, nächste 2, nach vorhandenen Runden N+1), fügt den stdin-Text vor dem Herkunfts-Abschnitt ein, und aller zuvor vorhandene Text bleibt unverändert erhalten; eine leere Platzhalter-Runde aus dem alten Gerüst wird zuerst gefüllt, statt eine zusätzliche Runde zu zählen.
- **AC-3:** `runde` lehnt stdin-Text ab, der selbst eine Überschrift `## …` oder `### Runde …` am Zeilenanfang enthält oder leer ist (Exit 1, Datei unverändert), damit Struktur und Nummerierung nicht von Hand gesetzt werden.
- **AC-4:** `herkunft` hängt Text an den Herkunfts-Abschnitt vor `## Verdict` an, und `verdict` setzt das Urteil so, dass `validate` es als letztes Urteil liest; ein zweiter `verdict`-Aufruf nach einer Folgerunde überschreibt das alte Urteil nicht, sondern hängt ein neues an, das dann gilt.
- **AC-5:** Ein vollständiger Ablauf allein über die vorgesehenen Befehle (anlegen, zwei Runden, herkunft, verdict VERIFIED, tick je Punkt, stamp) ergibt ein Protokoll, das `adversary_dialog.py validate` als gültig annimmt.
- **AC-6:** Die Prüfer-Anleitung beschreibt den Ablauf mit den neuen Befehlen als getrennte Schritte, nennt `tick` und `stamp` als eigene Aufrufe und untersagt das Schreiben des Protokolls per Python, `open()` oder Umleitung; die `scaffold`-Umleitung ist dort nicht mehr der empfohlene Weg.
- **AC-8:** `/50-implement` Step 8a (Befehlsquelle und Hintergrund-Doku) lässt die Hauptsitzung das Protokoll nicht mehr per `scaffold`-Umleitung anlegen, und der Prüferauftrag in 8b nennt `anlegen`, `runde`, `tick` und `stamp`.
- **AC-7 (nachgelagert):** Eine Gegenprüfung mit zweiter Runde im Auto-Modus schreibt, hakt ab und stempelt ihr Protokoll ohne Sperre des Klassifikators.

## Scope

- `core/hooks/adversary_dialog.py` (neue Befehle `anlegen`, `runde`, `herkunft`, `verdict`; ca. 120 Zeilen)
- `core/agents/implementation-validator.md` (Ablauf Step 1, 5, 6) und Generat `.claude/agents/`
- `core/commands/50-implement.md` Step 8a/8b, `docs/befehle/50-implement.md`, Generat `skills/`
- `tests/test_adversary_dialog_schreibweg_1650.py` (neu)
- `docs/bedienung.md` nur, falls dort der Protokoll-Ablauf beschrieben ist; `changes/1650-pruefer-protokoll-weg.md`

## Test Plan

- Neue Tests in `tests/test_adversary_dialog_schreibweg_1650.py` rufen die CLI per `subprocess` mit stdin auf, je AC-1 bis AC-5 mindestens ein Test, erst rot (Befehle fehlen), dann grün.
- AC-6 und AC-8: Tests prüfen die Anleitungstexte auf die neuen Befehle und das Verbot freien Schreibens.
- Betroffene Bestandstests `tests/test_adversary_dialog_*.py` laufen weiter grün.

## Definition of Done

- AC-1 bis AC-6 und AC-8 durch Tests belegt, Bestandstests grün, Generat synchron.
- AC-7 nach der Veröffentlichung beim nächsten Auto-Modus-Lauf belegt (`workflow.py nachweis`).

## Nicht dabei

Keine Änderung an den Gültigkeitsregeln des Protokolls, am Stempelformat oder an `tick`.
