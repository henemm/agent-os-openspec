bump: patch
### Fixed — ship.py: `--branch` gilt auch auf einem abweichenden Feature-Branch (#1605)
- Steht der Worktree auf `worktree-<name>` und `--branch <name>` nennt einen anderen Namen, wird dorthin gepusht und ein vorhandener PR gefunden, statt einen zweiten PR anzulegen.
