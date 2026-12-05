# Mini-Spec: fix-712-credential-muster

Issue #712. Einordnung nach Leitlinie „Flow vor Abwehr“ (#734): Schutz vor einem
echten Versehen (Zugangsschlüssel im Befehl), keine Abwehr-Härtung. Umsetzung
bewusst schlank.

## Ursache (nachgestellt)

1. `HARDCODED_CREDENTIAL_PATTERNS` in `core/hooks/bash_gate.py:147`:
   `sk-[A-Za-z0-9]{20,}` trifft Anthropic-Schlüssel nicht (nach `sk-` folgt
   `ant-api03-…` mit Bindestrichen); AWS-Zugangsschlüssel (`AKIA…`) fehlen ganz.
2. Beim Nachstellen zusätzlich gefunden: `_contains_hardcoded_credentials`
   (`core/hooks/bash_gate.py:1637`) liest `credentials_guard.patterns` mit
   `.get("patterns", DEFAULT)`. Die mitgelieferte `config.yaml` setzt
   `patterns: []` mit dem Kommentar „Empty patterns list = use built-in
   defaults“. Die leere Liste ersetzt aber die eingebauten Muster: Mit dieser
   Konfiguration ist die Prüfung vollständig aus (belegt: GitHub-Token wird mit
   Repo-Config nicht erkannt, ohne Config schon).

## Was ändert sich

- Zwei neue eingebaute Muster in `HARDCODED_CREDENTIAL_PATTERNS`:
  - Anthropic: `sk-ant-[A-Za-z0-9_-]{20,}` („Anthropic API key“)
  - AWS: `(?-i:\bAKIA[0-9A-Z]{16}\b)` („AWS Access Key ID“). Groß-/Kleinschreibung
    und Wortgrenzen streng, weil die Prüfung sonst mit `re.IGNORECASE` läuft und
    beliebige Wörter mit „akia…“ träfe.
- Leere oder fehlende `credentials_guard.patterns` bedeutet eingebaute Muster
  (wie der Kommentar in `config.yaml` es zusagt). Eine nicht leere Liste ersetzt
  die eingebauten Muster weiterhin vollständig.
- `CHANGELOG.md`, Version 4.33.0 → 4.33.1 (PATCH).

## Was darf sich nicht ändern

- Bestehende Muster (sk-, ghp_, xoxb-, Bearer, password, api_key) unverändert.
- Projekte mit eigener, nicht leerer Musterliste verhalten sich wie bisher.
- Keine Fehlalarme bei Platzhaltern und Variablen: `$ANTHROPIC_API_KEY`,
  `${AWS_ACCESS_KEY_ID}`, `sk-ant-...`, `sk-ant-<key>`, `AKIA` allein,
  kleingeschriebenes `akia…`, `AKIA…` als Teil eines längeren Worts.
- Keine weitere Härtung (keine Entropie-Prüfung, keine neuen Schlüsselarten,
  keine Umgehungs-Abwehr).

## Acceptance Criteria

- AC-1: Ein Bash-Befehl mit fest eingetragenem Anthropic-Schlüssel
  (`sk-ant-api03-` + ≥ 20 Zeichen) wird vom Gate mit Exit-Code 2 und der
  Credential-Meldung angehalten.
- AC-2: Ein Bash-Befehl mit AWS-Zugangsschlüssel (`AKIA` + 16 Großbuchstaben/
  Ziffern) wird ebenso angehalten.
- AC-3: Die Gegenproben aus „Was darf sich nicht ändern“ lösen die
  Credential-Prüfung nicht aus.
- AC-4: Mit `credentials_guard: {patterns: []}` greifen die eingebauten Muster;
  mit nicht leerer Liste gilt nur diese Liste.

## Inline-Tests (werden während Implementierung geschrieben)

Neue Datei `tests/test_bash_gate_credential_muster_712.py`; Testschlüssel werden
im Test zusammengesetzt (kein zusammenhängender Schlüssel im Quelltext).

- [ ] AC-1/AC-2: Unit auf `_contains_hardcoded_credentials` plus ein
      Gate-Durchlauf (Subprozess, rc 2) je Schlüsselart.
- [ ] AC-3: Gegenproben liefern `None`.
- [ ] AC-4: leere Liste → eingebaute Muster; eigene Liste → nur diese.
