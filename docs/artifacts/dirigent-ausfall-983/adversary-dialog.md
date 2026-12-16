# Adversary Dialog — dirigent-ausfall-983
Spec: docs/specs/fast/dirigent-ausfall-983.md
Datum: 2026-12-16 15:04

## Checkliste
- [x] **AC-1:** eine Nachricht genau beim zweiten Lauf, danach keine
- [x] **AC-2:** Wiederkehr sendet nichts, erneuter Ausfall wieder einmal
- [x] **AC-3:** mobil ausgeschaltet oder nur ausgelastet: nichts
- [x] **AC-4:** eine Nachricht mit beiden Namen, ein sehender Auftrag genügt
- [x] **AC-5:** kaputte Abfrage: nichts senden, Zustand unverändert
- [x] **AC-6:** gescheiterter Versand: Exit 1, Protokoll, neuer Versuch
- [x] **AC-7:** keine Fragesitzung durch Wiederholung

## Dialog

### Runde 1
**Adversary:** Ist die Suite grün, ist jedes AC belegt, und entsteht unter Cron-Umgebung genau eine Nachricht?
**Implementierer:** AC-1 bis AC-7 belegt, der Probelauf mit `PATH=/usr/bin:/bin` sendete genau eine Nachricht. Ergebnis BROKEN: F001 (HIGH) drei Budgettests rot; F002 (MEDIUM) Ausgabe ohne gültiges UTF-8 führte zum Wiederholversand; F003 (LOW) kaputter Zustandseintrag führte zu dauerhaftem Exit 1; F004 (LOW) ein ungesehener Rechner verlor seinen Zustand.

### Runde 2
**Adversary:** Halten die Fixes den alten Proben stand, haben sie Nebenwirkungen, ging beim Kürzen von `dirigent.md` Nötiges verloren?
**Implementierer:** F001 behoben (4899 Bytes, Budgettests grün). F002 behoben (5 Läufe, 1 Versand). F003 behoben (Exit 0, genau eine Nachricht). F004 behoben (1 Versand statt 2). Offen und nicht blockierend: F005, F006.

## Findings (offen)
**F005** | LOW | edge_case — `core/hooks/dirigent_ausfall.py:74`: ein nicht gemeldeter Eintrag bleibt stehen, solange der Rechner ungesehen ist; ein späterer Fehllauf zählt als zweiter.
**F006** | LOW | anti_pattern — `core/commands/dirigent.md:45`: `<Plätze>` statt Beispiel-Dict.

## Confirmations
- AC-1 CONFIRMED (Einschränkung F005)
Code reference: core/hooks/dirigent_ausfall.py:68
- AC-2 CONFIRMED
Code reference: core/hooks/dirigent_ausfall.py:72
- AC-3 CONFIRMED
Code reference: core/hooks/dirigent_dienst.py:656
- AC-4 CONFIRMED
Code reference: core/hooks/dirigent_ausfall.py:31
- AC-5 CONFIRMED
Code reference: core/hooks/dirigent_ausfall.py:92
- AC-6 CONFIRMED
Code reference: core/hooks/dirigent_dienst.py:747
- AC-7 CONFIRMED
Code reference: core/hooks/dirigent_wiederholung.py:34

## Bekannte Grenze
Scheitern die Abfragen entfernter Rechner aus einem Grund auf Server-Seite, während der lokale herdr antwortet, wird der entfernte Rechner als ausgefallen gemeldet. Der echte Versand über `send.sh` ist nicht geprüft (nur Attrappen).

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED

Adversary-Gesamtlauf: 6128 bestanden, 43 fehlgeschlagen (nur `test_evidence_gate_447.py`, `git` in der Prüfumgebung nicht gefunden, ohne die Änderung ebenso), 9 übersprungen.

## Geprüfte Dateien

- sha256:c244a01e7f45f65e4bce9f9bb0f326bde8a23541d00896778c37b4156f3f5ec9  core/hooks/dirigent_ausfall.py
- sha256:aa8b062c154bd267cad8c41d1739d234e5ad3e3598cd7c03ae69cf0314117ee0  core/hooks/dirigent_dienst.py
- sha256:af014d7f442cb5c496a253ffe2ee25fa904773bba3c0dec6a16fced10b4de85b  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: bd02c6a03e0dd390b4017698769169bd74409571
- blob:2018fd1f68f12370a5c4300c97b1b4cb74336072  core/hooks/dirigent_ausfall.py
- blob:e88f645631b63115a06b7988e99975b584b605a0  core/hooks/dirigent_dienst.py
- blob:61d8ea58bb0341c7c505a03ee6658848f3553b8f  core/hooks/dirigent_wiederholung.py
- fp:828172dfb2c8186d9b961f09731cef60cec802fa0697c1ce4e595e83fdc11342  core/hooks/dirigent_ausfall.py
- fp:3af2c758be61abd9a55b0bcb3fe9a2c547f2d5af904bb4e94fa4ec183659ca19  core/hooks/dirigent_dienst.py
- fp:9c98906d9ed4351e9a9d6427f7a6187deee7681b19dab8a480ce20ad2c926bfe  core/hooks/dirigent_wiederholung.py
