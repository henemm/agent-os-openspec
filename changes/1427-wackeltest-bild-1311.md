bump: patch
### Fixed — Wackeltest test_ac2_private_user_images_ohne_token (#1427)

- Der Test suchte „gh “ im ganzen Protokoll; der zufällige Zwischenordnername (mktemp) endete sporadisch auf „gh“ und löste Fehlalarm aus (release-Lauf rot, Pflicht-Checks). Aufrufe werden jetzt nur am Zeilenanfang gezählt.
