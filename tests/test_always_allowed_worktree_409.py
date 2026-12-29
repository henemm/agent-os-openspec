"""Issue #409: Always-Allowed-Freigabe in `tdd_enforcement.py` und
`post_implementation_gate.py` war ein Teilstring-Test auf den ABSOLUTEN Pfad.

Spec: docs/specs/fix-409-worktree-always-allowed.md.

Der gemeinsame Helfer `is_hook_always_allowed` ist mit dem Rueckbau des alten
Phasen-Workflows (#1712) entfallen; uebrig bleibt der CHANGELOG-Nachweis.
"""

from _changelog import assert_changelog_mentions  # noqa: E402  (#817)


def test_changelog_nennt_scharfschaltung():
    """AC-10.
    GIVEN die Aenderung ist umgesetzt
    WHEN CHANGELOG.md gelesen wird
    THEN steht im CHANGELOG (release-stabil, nicht nur unter [Unreleased]) ein
         Eintrag zu #409 mit dem Hinweis, dass beide
         Gates in Worktree-Sitzungen jetzt erstmals greifen (24-h-Artefaktgrenze,
         `tests/` in diesen Gates nicht frei).
    """
    # #817: ohne Zeilenanfang `- **#409`; tragend bleibt die Scharfschaltung im Worktree.
    assert_changelog_mentions(409, "worktree", "erstmals")
