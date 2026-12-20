# Adversary Dialog — dirigent-herdr-epic
Spec: docs/specs/fast/dirigent-herdr-epic.md
Datum: 2026-12-17

Vorlauf: erste Prüfung BROKEN (F001–F007: Neustart ohne Grenze, Belegung über den aktuellen Ordner, Übernahme fremder Nachfolgerinnen, 5-Sekunden-Takt, hängendes Führungs-Label, Lagebild-Typ). Dies ist die Nachprüfung.

## Checkliste
- [x] **AC-1:** bewiesen
- [x] **AC-2:** bewiesen
- [x] **AC-3:** bewiesen
- [x] **AC-4:** bewiesen
- [x] **AC-5:** bewiesen
- [x] **AC-6:** bewiesen, Randfall N1
- [x] **AC-7:** bewiesen
- [x] **AC-8:** separat belegt durch den echten Lauf (Kommentar in #1150)

## Dialog

### Runde 1
**Adversary:** Geänderten Code neu gelesen, Zieldatei mit Ersatz-ssh ausgeführt: 63 passed. F001 bis F005 und F007 nachgeprüft und behoben, F006 in docs/dirigent.md unter „Grenzen" dokumentiert.

**Implementierer:** Befunde bearbeitet, F006 nur als Einschränkung dokumentiert.

### Runde 2
**Adversary:** Neue Stellen gezielt angegriffen: echtes `hc events` (30 s, nur gelesen) passt zum Filter; `foreground.argv = None` ohne Absturz; Nachfolgerin ohne Ticket-Label (N1); Sitzung im Repo gestartet, arbeitet in einem anderen (N2).

**Implementierer:** keine Antwort (isolierter Prüfer).

## Befunde (nicht blockierend)

- **N1** (MEDIUM, edge_case AC-6): Eine frische Übergabe-Nachfolgerin ohne `openspec.ticket`, die eine andere Aufgabe übernimmt, wird mit der alten Nummer übernommen und später beendet. Setzt voraus, dass die eigene Sitzung entgegen dem Auftrag übergibt.
  Code reference: core/hooks/dirigent_herdr.py:160
 — als Folge-Aufgabe.
- **N2** (LOW, edge_case AC-2): Start- oder aktueller Ordner genügt; wirkt nur vorsichtig (kein Start).
  Code reference: core/hooks/dirigent_herdr.py:147

## Bestätigungen

- **AC-1** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:208

  Code reference: tests/test_dirigent_herdr_1150.py:236

- **AC-2** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:141

  Code reference: tests/test_dirigent_herdr_1150.py:770

- **AC-3** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:83

  Code reference: tests/test_dirigent_herdr_1150.py:367

- **AC-4** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:108

  Code reference: tests/test_dirigent_herdr_1150.py:402

- **AC-5** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:212

  Code reference: tests/test_dirigent_herdr_1150.py:487

- **AC-6** CONFIRMED (N1)
  Code reference: core/hooks/dirigent_herdr.py:92

  Code reference: tests/test_dirigent_herdr_1150.py:584

- **AC-7** CONFIRMED
  Code reference: core/hooks/dirigent_herdr.py:199

  Code reference: tests/test_dirigent_herdr_1150.py:649

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

**VERIFIED**

## Geprüfte Dateien

- sha256:1d26cdd5c256db8e445e47958bf988ead705c04c943b8eb1b694adaf246e68ea  core/hooks/dirigent_herdr.py
- sha256:bec6947c723b8396b4bf5c4d3481ef85b715684bbf582c494ba64af3dd0e7778  tests/test_dirigent_herdr_1150.py

## Prüfbasis

- base: 4b43f86bd2e399a4aa3f497233ab865d331f7b74
- blob:8fb3964284c6534ec06a02fd92cf63fa175c748e  core/hooks/dirigent_herdr.py
- blob:02552cf399b9737ff64885f84882a6f6be6dbb3d  tests/test_dirigent_herdr_1150.py
- fp:955c60beae7fbecfcdd94eba9081befbfc38519199802264.96.446126833fa1  core/hooks/dirigent_herdr.py
- fp:d59277d53fd4a4441941085bb4cb890600af64125a280e06c88183375f6cd1f9  tests/test_dirigent_herdr_1150.py
