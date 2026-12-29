"""Issue #437: Restbefunde der Immer-erlaubt-Liste (aus #411).

Spec: docs/specs/fix-437-allowlist-haertung.md.

Der Freigabe-Helfer `is_hook_always_allowed` ist mit dem Rueckbau des alten
Phasen-Workflows (#1712) entfallen; uebrig bleibt der CHANGELOG-Nachweis.
"""

from _changelog import assert_changelog_mentions  # noqa: E402  (#817)


def test_changelog_und_version_437():
    """AC-7.
    GIVEN die Auslieferung
    WHEN CHANGELOG und Plugin-Version geprueft werden
    THEN nennt der CHANGELOG #437 (#817: ohne Versionsabschnitt; die Version
    prueft zentral tests/test_readme_version_195.py).
    """
    assert_changelog_mentions(437)
