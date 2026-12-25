# Adversary Dialog — cockpit-installpfad-1599
Spec: docs/specs/cockpit-installpfad-1599.md
Datum: 2026-12-25 08:41

## Checkliste
- [x] **AC-1:** Temp-Sperre für Cockpit, Ticket-Spalte, Projekte.
Code reference: scripts/herdr_app_leiste.py:95
- [x] **AC-2:** Mit `HERDR_APP_HOME` und aus Repo/Plugin-Ordner richtet `einrichten` wie bisher ein.
Code reference: scripts/herdr_app_leiste.py:96
- [x] **AC-3:** Rechnerart aus der Messung bis zum Symbol.
Code reference: core/hooks/dirigent_messung.py:111
- [x] **AC-4:** Gerätebeleg (`herdr-app shot`), kein Prüfgegenstand dieses Dialogs.
- [x] **AC-5:** Gerätebeleg nach Auslieferung, kein Prüfgegenstand dieses Dialogs.
- [x] **AC-6:** `sync_cockpit` nach Plugin-Update.
Code reference: core/hooks/plugin_refresh.py:567

## Dialog

### Runde 1
**Adversary:** AC-1: `quelle_pruefen()` mit /tmp/x, /private/tmp/a, /var/folders/a, /private/var/folders/a, mit HERDR_APP_HOME nicht gesetzt und leer → jeweils Exit; /tmpfoo/x und /Users/hem/x → ok (kein Präfix-Fehlgriff). Symlink und TMPDIR über realpath und `tempfile.gettempdir()` abgedeckt. Sperre steht als erste Anweisung in allen drei Installern.
Code reference: scripts/herdr_app_leiste.py:95
Code reference: scripts/herdr_app_cockpit.py:74
Code reference: scripts/herdr_app_projekte.py:88
 AC-2: mit HERDR_APP_HOME sofort ok, aus Repo und Plugin-Cache ok. AC-3: fremde oder fehlende Rechnerart ergibt None bzw. Monitor-Symbol.
Code reference: core/hooks/dirigent_auslastung.py:50
Code reference: core/herdr-app/openspec-cockpit/main.js:629

**Implementierer:** Keine Befunde; Tests 26 grün, angrenzende Suiten 160 grün.

### Runde 2
**Adversary:** AC-6: `sync_cockpit` in try/except (wirft nie), prüft installation.json unter HERDR_APP_HOME bzw. ~/.config/herdr-app, ohne Skript False, Timeout 120 s; `do_update` ruft sie nach `sync_leitstand`. Das Refactoring `_newest_script` ist verhaltensgleich (Leitstand-Tests grün).
Code reference: core/hooks/plugin_refresh.py:541
 Funktionen alle unter 50 Zeilen, nichts außerhalb des Scopes geändert.
**Implementierer:** Keine Befunde. Restrisiko ohne Finding: Cache ohne `system` zeigt kurz Monitor-Symbol bis zur nächsten Messung (mit AC-3 vereinbar).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: VERIFIED
Basis: base_commit c91367268dcacbf32f9cdd5d926be53ed8f2eb01

## Geprüfte Dateien

- sha256:67209208ebbec1c912c0bac64de2e7263502c0d39c945a5747e8a52f9dd41a5e  core/herdr-app/openspec-cockpit/main.js
- sha256:bd7ab6cfc1095a76095b40bcbf357d7d7a250332d1b0b71d634cd44fcdada25d  core/hooks/dirigent_auslastung.py
- sha256:a2cfc2f7e533dffc12a167be8f3e76ae36b9a4f1a1d1e45f41f5821956b5649c  core/hooks/dirigent_messung.py
- sha256:88bf17cd1bde8bde04d81363c311063bef5393f3ba296777f800f8cfa21cfe49  core/hooks/plugin_refresh.py
- sha256:9af2499c476ba332c9c439188a201e8553c0d6389e963181a481e321c6d9a120  scripts/herdr_app_cockpit.py
- sha256:df99c78c7e3fa7bea2ded3e73c6dc206c69c742fda297ff026c5127b4a76b2ee  scripts/herdr_app_leiste.py
- sha256:d3421024744f9aa9d8a8a0f63e56bc146641ce9e087ddce1be92d10cf3108047  scripts/herdr_app_projekte.py

## Prüfbasis

- base: c91367268dcacbf32f9cdd5d926be53ed8f2eb01
- blob:070ca46ff1f9da8c123ad5d315db1b66e5ffe26f  core/herdr-app/openspec-cockpit/main.js
- blob:992efd41ee50caf33fccc5bdfe3a4ea8f0dec451  core/hooks/dirigent_auslastung.py
- blob:d6e92911ad3ae4d79b223dd8af8cd297fa7728fd  core/hooks/dirigent_messung.py
- blob:71b74efa9ee4ccd09cd73478f8ecbfa8149ed868  core/hooks/plugin_refresh.py
- blob:5c6f0da6c8eca467117ad7f3ecf1946d2d614498  scripts/herdr_app_cockpit.py
- blob:8383d5dc43735dfe4086aaf2d33e8801f4610906  scripts/herdr_app_leiste.py
- blob:f6b9549eddf940290b91fb33329316fa3c8fdadb  scripts/herdr_app_projekte.py
- fp:aa7fd9b0c51f1dfff0407292f28b053d3ef9be3b74ca453e2b3343eb968a258d  core/herdr-app/openspec-cockpit/main.js
- fp:f7717cd8ae9fcbbd8767829304b84b83b00fd10adbb41cf83d99526c99613bf3  core/hooks/dirigent_auslastung.py
- fp:c5529c0645bfcdd684f88000d325f26c52b303a9c4d97407223f17257fd19958  core/hooks/dirigent_messung.py
- fp:1f932a38406a7da795874623a43d9658159abf7e7e3fa1962a156bf89e07ef1c  core/hooks/plugin_refresh.py
- fp:182147f352bda28a65ed0730e7d7ae8df9a883fc0478108a645fd0c80de680d5  scripts/herdr_app_cockpit.py
- fp:98c8910a5283f8dc5070aeda17e0c5f4e1d7ccd7d27f5eee11fb7ee955936471  scripts/herdr_app_leiste.py
- fp:4d018ff36107c17cfd5ef7d174be4a003bdd0f97a66e8b45e066fd5807192cce  scripts/herdr_app_projekte.py
