"""#1466: Wartepunkte nach dem Leeren kommen aus hc (live), nicht aus der Stand-Datei."""
import json
import stat
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
import herdr_kontext as hk  # noqa: E402

PROJ = "/Users/x/Developer/proj"
EIGEN = "t1a"


def _fake_hc(tmp_path, ls_out: str, ls_exit: int = 0, labels=None) -> str:
    labels = labels or {}
    skript = tmp_path / "hc"
    skript.write_text(f"""#!{sys.executable}
import json, sys
a = sys.argv[1:]
if a[:1] == ["ls"]:
    sys.stdout.write({ls_out!r}); sys.exit({ls_exit})
if a[:1] == ["get"]:
    print(json.dumps({{"labels": {labels!r}.get(a[1], {{}})}})); sys.exit(0)
sys.exit(1)
""")
    skript.chmod(skript.stat().st_mode | stat.S_IEXEC)
    return str(skript)


def _ls(*terms) -> str:
    return json.dumps({"terminals": list(terms)})


def _t(adr, status, cwd=PROJ, agent="claude"):
    return {"address": adr, "agent": agent, "cwd": cwd, "status": status, "where": f"Sitzung {adr}"}


def test_ac2_nur_live_wartende_anderer_terminals(tmp_path):
    hc = _fake_hc(tmp_path, _ls(_t(EIGEN, "blocked"), _t("t2b", "blocked"), _t("t3c", "blocked"),
                                _t("t4d", "working"), _t("t5e", "blocked", cwd="/Users/x/anders")),
                  labels={"t2b": {"openspec.frage.1": "approved?"}, "t3c": {}})
    text = hk._live_wartepunkte(hc, EIGEN, PROJ)
    assert "Wartepunkte laut hc (jetzt)" in text
    assert "t2b" in text and "t3c" in text and "openspec.frage.1" in text
    for fremd in ("t1a", "t4d", "t5e"):
        assert fremd not in text


def test_ac3_keine_wartenden(tmp_path):
    hc = _fake_hc(tmp_path, _ls(_t(EIGEN, "blocked"), _t("t4d", "working")))
    assert "keine Wartepunkte laut hc" in hk._live_wartepunkte(hc, EIGEN, PROJ)


def test_ac3_hc_unlesbar_fail_open(tmp_path):
    for out, code in (("Müll", 0), ("", 1)):
        hc = _fake_hc(tmp_path, out, code)
        assert "nicht ermittelbar" in hk._live_wartepunkte(hc, EIGEN, PROJ)
    assert "nicht ermittelbar" in hk._live_wartepunkte(str(tmp_path / "gibtsnicht"), EIGEN, PROJ)


def test_ac1_auftrag_sagt_stand_wartepunkte_sind_veraltet(tmp_path):
    stand = tmp_path / "stand.md"
    stand.write_text("Offen: wartet auf dein approved")
    auftrag = hk._auftrag(stand, None, live="Wartepunkte laut hc (jetzt): keine Wartepunkte laut hc")
    assert "veraltet" in auftrag and "nicht übernommen" in auftrag
    assert "keine Wartepunkte laut hc" in auftrag
    assert "approved" not in auftrag  # Stand-Inhalt wird nie als Wartepunkt eingebettet


def test_ac1_stand_anweisungen_verbieten_wartepunkte(monkeypatch, capsys):
    monkeypatch.setattr(hk, "ziel", lambda: ("hc", EIGEN))
    assert "keine Wartepunkte" in hk._hinweis(150_000, 100_000, None)
    monkeypatch.setattr(hk, "_sperre", lambda t: __import__("contextlib").nullcontext())
    monkeypatch.setattr(hk, "_zustand", lambda t, s: {})
    monkeypatch.setattr(hk, "_zustand_setze", lambda *a, **k: None)
    hk._stand_anfordern(EIGEN, "sid", 1, 150_000, 100_000, None)
    assert "keine Wartepunkte" in capsys.readouterr().out
