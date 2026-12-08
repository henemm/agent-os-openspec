"""#836: Cloud-Kopien in .claude/agents/ tragen eine gekuerzte description.

Lokal sieht die Sitzung jeden Framework-Agenten doppelt (Plugin-Agent und
Projekt-Agent). Die Kopie bekommt deshalb nur `Cloud-Kopie von
agent-os-openspec:<name>` als description; Body, model, tools und Marker
bleiben unveraendert.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
AGENTS_SRC = REPO_ROOT / "core" / "agents"
AGENTS_DST = REPO_ROOT / ".claude" / "agents"


def _load():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    sys.modules.pop("sync_cloud_agents", None)
    return importlib.import_module("sync_cloud_agents")


def _split(text: str):
    assert text.startswith("---\n")
    fm, body = text[4:].split("\n---\n", 1)
    return yaml.safe_load(fm), body


def test_single_line_description_shortened():
    mod = _load()
    src = "---\nname: foo\ndescription: Lange Beschreibung: mit Doppelpunkt\nmodel: opus\ntools: Read, Bash\n---\n\nBody\n"
    out = mod.render_agent(src)
    fm, body = _split(out)
    assert fm == {"name": "foo", "description": "Cloud-Kopie von agent-os-openspec:foo",
                  "model": "opus", "tools": "Read, Bash"}
    assert body == f"{mod.AGENT_MARKER}\n\nBody\n"
    assert out.count(mod.AGENT_MARKER) == 1


def test_multiline_block_description_shortened():
    mod = _load()
    for style in ("|", ">", ">-", "|+"):
        src = (f"---\nname: bar\ndescription: {style}\n  Zeile eins\n\n  Zeile zwei\n"
               "model: sonnet\n---\nBody\n")
        fm, body = _split(mod.render_agent(src))
        assert fm == {"name": "bar", "description": "Cloud-Kopie von agent-os-openspec:bar",
                      "model": "sonnet"}, style
        assert body == f"{mod.AGENT_MARKER}\nBody\n"


def test_multiline_plain_continuation_shortened():
    mod = _load()
    src = "---\ndescription: Erste Zeile\n  Folgezeile\n    noch eine\nname: baz\nmodel: haiku\n---\nB\n"
    fm, _ = _split(mod.render_agent(src))
    assert fm == {"name": "baz", "description": "Cloud-Kopie von agent-os-openspec:baz",
                  "model": "haiku"}


def test_name_falls_back_to_file_stem(tmp_path):
    mod = _load()
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "qux.md").write_text("---\ndescription: lang\nmodel: opus\n---\nB\n", encoding="utf-8")
    writes, _, _ = mod.plan(src_dir, tmp_path / "dst")
    fm, _ = _split(writes[0][1].decode("utf-8"))
    assert fm["description"] == "Cloud-Kopie von agent-os-openspec:qux"


def test_without_frontmatter_unchanged():
    mod = _load()
    plain = "Kein Frontmatter\ndescription: bleibt\n"
    assert mod.render_agent(plain) == f"{mod.AGENT_MARKER}\n{plain}"


def test_repo_copies_shortened_rest_identical():
    for src in sorted(AGENTS_SRC.glob("*.md")):
        dst = AGENTS_DST / src.name
        s_fm, s_body = _split(src.read_text(encoding="utf-8"))
        d_fm, d_body = _split(dst.read_text(encoding="utf-8"))
        name = s_fm.get("name") or src.stem
        assert d_fm["description"] == f"Cloud-Kopie von agent-os-openspec:{name}", src.name
        s_fm.pop("description", None)
        d_fm.pop("description")
        assert d_fm == s_fm, src.name
        assert d_body.split("\n", 1)[1] == s_body, src.name
