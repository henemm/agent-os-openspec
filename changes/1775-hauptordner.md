bump: patch

### Fixed — Neue Plugin-Fassung erreicht alle Hauptordner und Rechner (#1775)
- Die Plugin-Aktualisierung erneuert je Projekt zuerst den Hauptordner; bisher traf sie nur den ersten Eintrag desselben Repos, oft eine Arbeitskopie, und der Hauptordner blieb alt.
- Scheitert der Abruf, folgt ein zweiter Versuch über den anderen Weg zu GitHub (SSH bzw. HTTPS). Danach wird am eingetragenen Stand nachgeprüft; zurückgebliebene Ordner stehen mit Grund als „nicht aktualisiert“ im Protokoll.
- Verteilt wird auch von Rechnern, auf denen `hc machine ls` leer ist (iMac, Server): an die bekannten SSH-Ziele.
