"""Auto-Modus: Default-Branch-Fallback (Issue #530).

Der Wortlaut der Auto-Modus-Liste in 60-validate (Fallback `ls-remote --symref`,
Verweise `Punkt N`, 4000-Zeichen-Fenster) entfiel mit dem Rückbau der Phasenbefehle
(#1711); das Verhalten prüft tests/test_ship_verhalten_824.py. Übrig bleiben
Skill-Sync und CHANGELOG-Eintrag.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNC = REPO_ROOT / "scripts" / "sync_skills.py"


def test_skills_in_sync():
    """AC-8: skills/ sind aus core/commands/ generiert."""
    res = subprocess.run([sys.executable, str(SYNC), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr


def test_changelog_mentions_530():
    """AC-9: CHANGELOG.md nennt #530 (release-fest, ohne Anker; #817)."""
    assert_changelog_mentions(530)
