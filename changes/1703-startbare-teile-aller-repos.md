bump: patch

### Fixed — Leitstand mit mehreren Repos sieht die startbaren Teile aller Repos (#1703)

- Die Auslastungsprüfung fragt jedes Repo aus `openspec.projekt` ab, nicht nur das des Arbeitsordners.
- Die Meldung nennt bei mehreren Repos das Repo dazu („startbar: repo-b#7“).
- Ein nicht lesbares Repo wird als „nicht lesbar“ genannt und verdeckt die anderen nicht.
- Eine Sitzung mit `#N` im Namen belegt die Nummer nur in ihrem Repo.
