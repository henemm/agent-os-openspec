bump: patch

### Fixed — Prüfbasis je Datei im eigenen Git-Repo (#1598)

- Liegen geprüfte Dateien eines Adversary-Dialogs in einem anderen Git-Repo als dem Bau-Repo, rechnen Stempel, `validate` und die Nachprüfung (#289, #1006) jetzt je Datei mit deren eigenem Repo und Basiszweig (`fbase`-Zeilen in `## Prüfbasis`). Die Sackgasse nach einem Rebase im fremden Repo (kein `override` möglich) entfällt.
