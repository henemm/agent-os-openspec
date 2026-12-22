bump: patch

### Fixed — Probelauf-Test hängt nicht mehr am Rechnernamen (#1481)
- `test_probelauf_cron_umgebung_genau_eine_nachricht` setzt `OPENSPEC_DIRIGENT_RECHNER=Server`; auf dem iMac galt sonst der Hostname als „iMac“ und der simulierte iMac-Ausfall griff nicht (nur Testcode).
