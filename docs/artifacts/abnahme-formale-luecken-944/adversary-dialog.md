# Adversary Dialog — abnahme-formale-luecken-944
Spec: docs/specs/fast/abnahme-formale-luecken-944.md
Datum: 2026-12-15 22:58

## Checkliste
- [x] **AC-1:** Given ein geschlossenes Issue mit gemergtem PR, dessen Spec offene Kaestchen unter "Definition of Done" hat / When die Vorpruefung laeuft / Then liefert sie die Art `hinweis` (nicht `befund`) mit dem Text der offenen Kaestchen; echte Befunde (PR nicht gemergt, Release fehlt) bleiben `befund`, `warten` und `kein_pr` bleiben unveraendert.
- [x] **AC-2:** Given Art `hinweis` / When der Dirigent das Issue verarbeitet / Then startet er die Abnahme-Sitzung, oeffnet das Issue nicht, schreibt keinen "nicht erreicht"-Kommentar und erhoeht `versuche` nicht; der Status wird `laeuft`.
- [x] **AC-3:** Given der Auftrag der Abnahme-Sitzung bei `hinweis` / When er erzeugt wird / Then nennt er die offenen Kaestchen als Hinweis: Ziel am laufenden Stand pruefen, Kaestchen mit Beleg im Ergebniskommentar nachtragen, formale Luecken allein sind kein Grund fuer "nicht erreicht".
- [x] **AC-4:** Given ein Issue mit `hinweis` und bereits einem gezaehlten Versuch / When die Abnahme "erreicht" meldet / Then bleibt der Zaehler unveraendert und es gibt kein Wieder-Oeffnen durch die Vorpruefung (kein Weg in Status `po` allein durch Kaestchen).

## Dialog

### Runde 1
**Adversary:** Vorpruefung direkt mit Randeingaben aufgerufen: DoD-Ueberschrift klein (erkannt), Kaestchen in anderem Abschnitt (ignoriert), mehrere Specs (Hinweise getrennt), offener PR neben gemergtem (hinweis wie bisher), nicht gemergt und Release fehlt (befund, vor Hinweis), Release jung (warten), keine PRs (kein_pr).
Code reference: core/hooks/dirigent_abnahme.py:139
Code reference: core/hooks/dirigent_abnahme.py:158
Code reference: core/hooks/dirigent_abnahme.py:172
Code reference: core/hooks/dirigent_abnahme.py:175
**Implementierer:** Alle Faelle verhalten sich laut Spec; keine Aenderung noetig. AC-1 CONFIRMED: core/hooks/dirigent_abnahme.py:161

### Runde 2
**Adversary:** Dirigent-Pfad: _nicht_erreicht nur bei befund, hinweis geht in _starten (Status laeuft, versuche unveraendert); Auftrag enthaelt Hinweis, "formale Luecken", "kein Grund"; erreicht aendert versuche nicht; Weg in po nur ueber _nicht_erreicht.
Code reference: core/hooks/dirigent_abnahme.py:445
Code reference: core/hooks/dirigent_abnahme.py:300
Code reference: core/hooks/dirigent_abnahme.py:475
Code reference: core/hooks/dirigent_abnahme.py:384
**Implementierer:** AC-2, AC-3, AC-4 CONFIRMED. Beobachtung LOW: Log abnahme_vorpruefung bei hinweis je Lauf, harmlos (Sitzung startet sofort). 28 Tests gruen.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (precondition_origins.default_lang).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:c85337476b158bdaa64b16b3be30bd223bb069c6b4d6372527bf3865fd937160  core/hooks/dirigent_abnahme.py

## Prüfbasis

- base: ab4c905ba5d0943f47f1e8ff0aa342a9029e8fa3
- blob:f1d29aaaad04dcb0e8dc8c2f74a5df2d0cc35507  core/hooks/dirigent_abnahme.py
- fp:48750341799337db55d036d308bc893e278b9416b3c7a0143e5f73dea29f84c9  core/hooks/dirigent_abnahme.py
