"""Kurztitel des naechsten Vorschlags haerten (Issue #593).

Spec: docs/specs/fix-593-kurztitel.md (AC-1 bis AC-9; AC-8 ist der unveraenderte
Testsatz tests/test_naechster_vorschlag_589.py).

Code unter Test: `core/hooks/next_suggestion.py` (`short_title`, `_git_free`,
`_open_pr_numbers`, `choose`) und `core/hooks/klartext_gate.py` (`MUSTER`,
`treffer`). Module werden erst im Testkoerper importiert, damit fehlende
Funktionen als Test-FAIL erscheinen, nicht als Collection-Error.
"""

import re
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_naechster_vorschlag_589 import (  # noqa: E402
    DONE, HOOKS_DIR, REPO_ROOT, _base_raw, _data, _iss, _ns, _wf,
)
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

MARKERS = ("❗", "✅", "⏳", "‼️", "ℹ️", "⚙")
GIT_WOERTER = ("Branch", "Commit", "gemergt", "mergen", "Pull Request", "PR",
               "Worktree", "Push", "gepusht", "Rebase", "Checkout", "Stash", "CI")


def _kg():
    sys.path.insert(0, str(HOOKS_DIR))
    import klartext_gate  # noqa: PLC0415
    return klartext_gate


def _pr(title="Doku", body="", ref="docs-update", state="open") -> dict:
    return {"state": state, "title": title, "body": body, "head": {"ref": ref}}


# --- AC-1 ------------------------------------------------------------------------------


# --- AC-2 ------------------------------------------------------------------------------


# --- AC-3 ------------------------------------------------------------------------------


# --- AC-4 ------------------------------------------------------------------------------


# --- AC-5 ------------------------------------------------------------------------------


# --- AC-6 ------------------------------------------------------------------------------


# --- AC-7 ------------------------------------------------------------------------------


# --- AC-9 ------------------------------------------------------------------------------

def test_version_und_changelog():
    # #817: CHANGELOG nennt #593; Versionen prueft zentral tests/test_readme_version_195.py.
    assert_changelog_mentions(593)
