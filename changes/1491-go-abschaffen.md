bump: minor

### Changed — „go“ ist keine PO-Freigabe mehr (#1491)

- `workflow.py auto-green` gibt GREEN in jedem Modus frei, auch im Modus manual; die Prüfkette (RED, Artefakt, Alter, FAILED/ERROR, Stop-Lock) bleibt gleich. Bei `AUTO_GREEN=human` behebt die Sitzung die Ursache selbst.
- `awaiting_human_approval` meldet in phase6 nie mehr „wartet auf PO“.
- `post_implementation_gate` sperrt nicht mehr wegen fehlendem „go“, in keinem Modus.
- `50-implement` Step 6, `bauen`, Leitstand-Auftrag, Cockpit-Freigabekarte und `docs/bedienung.md` fordern kein „go“ mehr an. Ein getipptes „go“ bleibt harmlos.
