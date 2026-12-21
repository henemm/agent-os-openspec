# Adversary Dialog — issue-650-kurzbefehl-sammelordner
Spec: docs/specs/fast/kurzbefehl-sammelordner-650.md
Datum: 2026-12-21 17:47

## Checkliste
- [x] **AC-1:** Sammelordner mit Framework-Unterordner: der Kurzbefehl gibt dessen Befehlstext samt `export CLAUDE_PLUGIN_ROOT` aus.
- [x] **AC-2:** Sammelordner ohne Framework-Checkout, ein Konsumenten-Repo mit gültigem Pin-Cache: dessen Befehlstext wird ausgegeben.
- [x] **AC-3:** Zwei Framework-Checkouts oder Pin-Caches verschiedener Stände: `BEFEHLSTEXT FEHLT` nennt die Kandidaten, kein Befehlstext.
- [x] **AC-4:** Sammelordner ohne Treffer und ohne Bootstrap: `BEFEHLSTEXT FEHLT` erscheint ohne jeden Hinweis auf `cloud_bootstrap.py`.
- [x] **AC-5:** Liegt ein Bootstrap vor, nennt die Meldung „Cache noch nicht bereit“ und den existierenden Pfad der Datei.
- [x] **AC-6:** Die bestehenden Tests zu #562 und fix-schritte-ueberspringen bleiben grün; die Repo-Kurzbefehle entsprechen dem Erzeuger.

## Dialog

### Runde 1
**Adversary:** Beweis je AC durch Ausführen des erzeugten Kurzbefehls in selbst gebauten Sammelordnern und durch Testläufe.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/alias_sync.py:175
  Evidence: Unterordner mit Leerzeichen liefert Befehlstext und export-Zeile, auch mit symlinktem Projektordner.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/alias_sync.py:175
  Evidence: Drei Konsumenten-Repos gleichen Stands ergeben genau einen Treffer; kaputte Pin-Datei im Nachbarn stört nicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/alias_sync.py:176
  Evidence: Zwei Checkouts bzw. verschiedene Pin-Stände ergeben FEHLT mit beiden Pfaden, kein Befehlstext.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/alias_sync.py:194
  Evidence: Leerer Sammelordner, Bootstrap nur im versteckten Ordner, symlinkter Cache: FEHLT ohne Bootstrap-Hinweis.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/alias_sync.py:192
  Evidence: Bootstrap im Sammel- und Unterordner: Meldung mit „Cache noch nicht bereit“ und existierendem Pfad.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/alias_sync.py:199
  Evidence: Gezielter Lauf 124 passed, voller Lauf 8903 passed, 39 skipped, 0 failed; alle Aliase gleich alias_content(); red.txt vorher 8 failed.
  Status: CONFIRMED

**Implementierer:** keine Rückfrage offen.

### Runde 2
**Adversary:** Randfälle: unlesbare Unterordner, nicht auflistbarer Sammelordner, kaputte plugin.json, Plugin geladen, bisherige Suche mit Treffer, Aufrufer von _FALLBACK_SOURCE. Kein Verstoß gegen ein AC.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/alias_sync.py:192
  Description: Bootstrap-Pfad und export-Zeile sind ungequotet; bei Leerzeichen im Pfad ist der Befehl nicht direkt kopierbar.
  Remediation: shlex.quote()

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/alias_sync.py:159
  Description: Abweichende Groß-/Kleinschreibung auf macOS lässt denselben Checkout doppelt erscheinen (Stopp, sichere Seite).
  Remediation: Nach Inode entdoppeln.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/alias_sync.py:192
  Description: Bei Mehrdeutigkeit folgt zusätzlich der Bootstrap-Hinweis, der die Ursache falsch benennt.
  Remediation: Hinweis nur ohne Kandidaten anhängen.

**Implementierer:** nicht blockierend, nach VERIFIED kein weiterer Fix-Zyklus.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:bb5fc80c8d333de2062142296c2e14bb11463e8c84f995492f7b39a229b4e152  core/hooks/alias_sync.py

## Prüfbasis

- base: 7d4d592d412835bbc2b7578829d090b2eceb707b
- blob:72bcf9d04469ae7f89214548e59ec82e0785ebeb  core/hooks/alias_sync.py
- fp:9e6f5bd29c43076ae7b888a2010f191507a0f7b5c4e02e6f22b8abcff489d261  core/hooks/alias_sync.py
