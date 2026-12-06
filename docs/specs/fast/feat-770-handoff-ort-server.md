# Mini-Spec: feat-770-handoff-ort-server (#770, Folge aus #585)

## Was ändert sich
1. **Einstellung eingeschaltet:** In der `config.yaml` dieses Repos steht unter `autonomy` der Block
   `handoff_ort: {starter: /home/hem/henemm-infra/scripts/sitzung-starten.sh, projekt: agent-os-openspec, maschine: iMac}`.
   Gelesen wird ausschließlich diese Datei (`trusted_config()`, keine lokale Überlagerung möglich), deshalb ist das der einzige Ort.
   Wirkung je Umgebung: Server → Ortsabfrage beim Starter; iMac/macOS → Einstellung wird übersprungen (Sitzung läuft dort schon);
   Cloud → Starter-Pfad fehlt, jeder Fehler führt zum lokalen Start (kein Abbruch).
2. **Plugin auf dem Server:** Nutzer-Installation steht auf 4.42.0 (geprüft); gregor_zwanzig als Projekt-Installation bleibt bewusst auf eigener Version, nicht Umfang.
3. **Test:** Ein Test belegt, dass die eingecheckte `config.yaml` einen vollständigen, von `_handoff_ort_cfg()` lesbaren Block enthält.
4. **Beleg am echten System** (Kommentar am Issue, kein Code): (a) Rückfall auf lokal bei belegtem iMac (Starter-Log + `handoff --start`-Ausgabe), (b) echter Fernstart bei freiem iMac (`herdr --machine iMac agent list`, Auftrag neu angelegt, Registrierung am Issue).
5. **Messwert** `free -m` als Kommentar an #585, Vergleich mit 27.10. (Swap 1,6 GB) und 06.12. (Swap 1,1 GB bei 7 Sitzungen).

## Acceptance Criteria
- AC-1: `config.yaml` enthält `autonomy.handoff_ort` mit `starter`, `projekt: agent-os-openspec`, `maschine: iMac`; `_handoff_ort_cfg()` liefert es auf dem Server.
- AC-2: Auf macOS bleibt `_handoff_try_remote` ohne Wirkung (bestehender Test grün); fehlender Starter-Pfad → (False, "") statt Abbruch.
- AC-3 bis AC-5 (Belege am echten System: Rückfall, Fernstart, Messwert) sind per PO-Entscheid vom 2026-12-06 nach #772 abgetrennt; sie lassen sich erst nach Merge und Nachzug des Haupt-Ordners erheben.

## Was darf sich nicht ändern
- Alle übrigen `config.yaml`-Einstellungen, Gates, Secrets; `handoff --same` unverändert.

## Manuelle Test-Schritte
Keine für den PO; Belege werden von Claude am echten System erhoben.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Eingecheckte `config.yaml` → `_handoff_ort_cfg()` vollständig (Tests mit Stub-Wurzel).
- [ ] Fehlender Starter-Pfad → `_handoff_try_remote` gibt (False, "").
