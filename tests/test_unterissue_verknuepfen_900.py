"""#900: `gh issue create` mit „Teil von #N“ hängt das neue Issue als Unter-Issue unter #N."""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
_spec = importlib.util.spec_from_file_location("post_bash_900", HOOKS / "post_bash.py")
pb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pb)

URL = "https://github.com/henemm/agent-os-openspec/issues/896\n"


class FakeGh:
    def __init__(self, fail_post=False, id_out="123456\n"):
        self.calls = []
        self.fail_post = fail_post
        self.id_out = id_out

    def __call__(self, args, **kw):
        self.calls.append(list(args))
        if "POST" in args:
            return SimpleNamespace(returncode=1 if self.fail_post else 0, stdout="", stderr="HTTP 422 boom")
        return SimpleNamespace(returncode=0 if self.id_out else 1, stdout=self.id_out, stderr="")


def test_teil_von_im_body_verknuepft():
    gh = FakeGh()
    cmd = 'gh issue create --title "Schritt" --body "Teil von #894\\n\\nText"'
    msg = pb.link_sub_issue(cmd, URL, run=gh)
    post = [c for c in gh.calls if "POST" in c]
    assert len(post) == 1
    assert "repos/henemm/agent-os-openspec/issues/894/sub_issues" in " ".join(post[0])
    assert "sub_issue_id=123456" in " ".join(post[0])
    assert "#896" in msg and "#894" in msg


def test_part_of_klein_und_in_titel():
    gh = FakeGh()
    msg = pb.link_sub_issue('gh issue create -t "x (part of #12)" -b y', URL, run=gh)
    assert any("POST" in c for c in gh.calls) and "#12" in msg


def test_body_file(tmp_path):
    f = tmp_path / "b.md"
    f.write_text("Beschreibung\nTeil von #7\n")
    gh = FakeGh()
    msg = pb.link_sub_issue(f"gh issue create --title t --body-file {f}", URL, run=gh)
    assert any("POST" in c for c in gh.calls) and "#7" in msg


def test_kein_treffer_kein_aufruf():
    gh = FakeGh()
    assert pb.link_sub_issue('gh issue create --title t --body "nichts"', URL, run=gh) is None
    assert pb.link_sub_issue('gh issue list --search "Teil von #3"', URL, run=gh) is None
    assert pb.link_sub_issue('gh issue create --body "Teil von #3"', "keine url", run=gh) is None
    assert gh.calls == []


def test_api_fehler_wird_gemeldet():
    gh = FakeGh(fail_post=True)
    msg = pb.link_sub_issue('gh issue create --body "Teil von #894"', URL, run=gh)
    assert msg and "FEHLGESCHLAGEN" in msg and "#896" in msg and "#894" in msg


def test_id_nicht_ermittelbar_wird_gemeldet():
    gh = FakeGh(id_out="")
    msg = pb.link_sub_issue('gh issue create --body "Teil von #894"', URL, run=gh)
    assert msg and "FEHLGESCHLAGEN" in msg
    assert not any("POST" in c for c in gh.calls)
