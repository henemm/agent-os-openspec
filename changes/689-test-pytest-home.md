bump: patch

### Fixed — Test findet pytest auch bei umgebogenem HOME (#689)

- `test_fail_open_und_rueckfall` scheiterte auf Rechnern, auf denen pytest nur im
  Benutzerordner installiert ist. Der Unterprozess bekommt jetzt den Fundort von
  pytest mit. Nur Testcode.
