# Adversary Dialog — stand-live-wartepunkte-1466
Spec: docs/specs/fast/stand-live-wartepunkte-1466.md
Datum: 2026-12-22 18:01

## Checkliste
- [x] **AC-1:** Given eine Sitzung wird geleert, When der Auftrag nach dem Leeren gebaut wird, Then enthält er den Satz, dass Wartepunkte und offene Fragen an den PO anderer Sitzungen in der Stand-Datei veraltet sind und nicht übernommen werden, und die Anweisung zur Stand-Sicherung verbietet, solche Punkte in den Stand zu schreiben.
- [x] **AC-2:** Given andere Terminals des Projekts zeigen laut `hc ls --json` in diesem Moment den Status `blocked` (App `openspec`), When der Auftrag gebaut wird, Then hängt er einen Abschnitt „Wartepunkte laut hc (jetzt)“ an, der genau diese Terminals mit Adresse und ihren `openspec.frage.*`-Labels nennt; das eigene Terminal und nicht wartende Terminals fehlen.
- [x] **AC-3:** Given kein Terminal wartet oder `hc ls` ist nicht lesbar, When der Auftrag gebaut wird, Then nennt der Abschnitt „keine Wartepunkte laut hc“ bzw. „nicht ermittelbar“ und der Helfer läuft normal weiter (fail-open); ein in der Stand-Datei vermerkter, erledigter Punkt erscheint nirgends als Wartepunkt.

## Dialog

### Runde 1
**Adversary:** Beweise je AC gefordert. AC-1: Code reference: core/hooks/herdr_kontext.py:287 (Satz im Auftrag), :233 und :345 (Verbot in beiden Stand-Anweisungen). AC-2: Code reference: core/hooks/herdr_kontext.py:367 (`_live_wartepunkte`: blocked, nicht eigenes Terminal, gleiches Haupt-Repo, Labels `openspec.frage.*`), Aufrufer :577 (stop) und :591 (leeren_starten). AC-3: Code reference: core/hooks/herdr_kontext.py:392 (`except Exception` -> „nicht ermittelbar“, ohne Treffer „keine Wartepunkte laut hc“). Tests: 107 bestanden, 0 fehlgeschlagen.
**Implementierer:** Belege bestätigt; Tests docs/artifacts/stand-live-wartepunkte-1466/green-targeted.txt.

### Runde 2
**Adversary:** F001 (LOW): Satz fehlt, wenn kein Stand vorhanden (Code reference: core/hooks/herdr_kontext.py:284). F002 (LOW): je wartendem Terminal ein `hc get` mit 3 s (Code reference: core/hooks/herdr_kontext.py:387).
**Implementierer:** Klarstellung Tech Lead: F001 ohne Stand-Datei gibt es nichts Veraltetes zu übernehmen, kein Fehler. F002 nur Latenz, fail-open bleibt; beim Leeren nicht zeitkritisch. Keine Änderung nötig.

## Belege
Code reference: core/hooks/herdr_kontext.py:287
Code reference: core/hooks/herdr_kontext.py:233
Code reference: core/hooks/herdr_kontext.py:345
Code reference: core/hooks/herdr_kontext.py:367
Code reference: core/hooks/herdr_kontext.py:577
Code reference: core/hooks/herdr_kontext.py:591
Code reference: core/hooks/herdr_kontext.py:392

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:d2e6d4fdaf5f1e5e7d57aa1cfb5bcf4fcb5eb91d1fa5758d297a747b9cf874ae  core/hooks/herdr_kontext.py

## Prüfbasis

- base: d370e7c58156bd3f0b9827b3ab82082aa2934949
- blob:5a13e96866a3fc16168f808bfa7dfd19d357d391  core/hooks/herdr_kontext.py
- fp:ea3cb8d2451ef2f8b848187703101e65914effc28c6d629184594c8a8c378964  core/hooks/herdr_kontext.py
