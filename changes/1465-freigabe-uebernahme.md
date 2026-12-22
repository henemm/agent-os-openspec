bump: patch

### Fixed — Freigabe nach Rücksprung übernehmen (#1465)

- Nach einem Rücksprung auf `phase3_spec` übernimmt `auto-approve` die alte PO-Freigabe, wenn die Spec überarbeitet wurde, ihr eingefrorener Teil (Ziele, Scope, Akzeptanzkriterien, sichtbarer Wortlaut) aber unverändert ist, auch im Modus manual. Das alte PO-Briefing wird wieder registriert, das Freigabe-Protokoll vermerkt „übernommen“ mit dem Hash des eingefrorenen Teils.
- Geänderter eingefrorener Teil oder unveränderte Spec: neue PO-Freigabe wie bisher.
