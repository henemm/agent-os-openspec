"""#1488: leitstand_auftrag.py meldet laufenden Leitständen den geänderten Rollentext."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "core" / "hooks" / "leitstand_auftrag.py"
ROLLE = ROOT / "core" / "agents" / "leitstand.md"
ALT = "Alter Auftrag. Nie Freigabewörter tippen."
LEITSTAND = {"openspec.rolle": "leitstand", "openspec.projekt": "demo"}


def koerper(datei=ROLLE):
    return datei.read_text(encoding="utf-8").split("---", 2)[2].strip()


def abschnitt_freigabe(datei=ROLLE):
    """„Ohne Phasen und Freigabewörter“ (#1712) im Wortlaut, bis zur nächsten `## `."""
    kopf = "## Ohne Phasen und Freigabewörter"
    rest = koerper(datei).split("\n" + kopf, 1)[1]
    return (kopf + rest.split("\n## ", 1)[0]).strip()


def agenten(prompt):
    return json.dumps({"leitstand": {"description": "d", "prompt": prompt, "tools": ["Bash"]}})


def argv_direkt(wert):
    return ["claude", "--agents", wert, "--agent", "leitstand"]


def argv_zsh(wert):
    return ["/bin/zsh", "-lic", 'exec "$0" "$@"', "claude", "--agents", wert,
            "--agent", "leitstand"]


class Umgebung:
    """Wegwerf-`hc` und Wegwerf-HOME (nie das echte hc oder Zuhause)."""

    def __init__(self, tmp_path):
        self.home = tmp_path / "home"
        self.home.mkdir()
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        self.antwort = tmp_path / "antwort.json"
        self.log = tmp_path / "hc.log"
        hc = bin_dir / "hc"
        hc.write_text(f'#!/bin/sh\necho "$@" >> "{self.log}"\ncat "{self.antwort}"\n'
                      'exit "${HC_FAKE_EXIT:-0}"\n')
        hc.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("HERDR_", "HC_", "OPENSPEC_", "CLAUDE_"))}
        self.env.update(PATH=f"{bin_dir}:/usr/bin:/bin", HC_TERMINAL_ID="t42",
                        HOME=str(self.home))
        self.hook = HOOK
        self.setze(argv_direkt(agenten(ALT)))

    def setze(self, argv, labels=LEITSTAND):
        self.antwort.write_text(json.dumps({"id": "t42", "argv": argv, "labels": labels}))

    def lauf(self, ereignis="UserPromptSubmit", sitzung="s1", source=None, roh=None):
        payload = {"hook_event_name": ereignis, "session_id": sitzung}
        if source:
            payload["source"] = source
        res = subprocess.run([sys.executable, str(self.hook)],
                             input=json.dumps(payload) if roh is None else roh,
                             env=self.env, cwd=self.home, capture_output=True, text=True,
                             timeout=20)
        assert res.returncode == 0, res.stderr
        assert res.stderr == ""
        return res.stdout

    def laut(self, ereignis="UserPromptSubmit", **kw):
        aus = self.lauf(ereignis, **kw)
        assert aus.strip(), "Hinweis fehlt"
        spez = json.loads(aus)["hookSpecificOutput"]
        assert spez["hookEventName"] == ereignis
        return spez["additionalContext"]

    def still(self, *args, **kw):
        assert self.lauf(*args, **kw) == ""


@pytest.fixture
def u(tmp_path):
    return Umgebung(tmp_path)


@pytest.fixture
def plugin(u, tmp_path):
    """Kopie von core/hooks und core/agents, deren Rolle der Test ändern darf."""
    ziel = tmp_path / "plugin" / "core"
    for teil in ("hooks", "agents"):
        shutil.copytree(ROOT / "core" / teil, ziel / teil,
                        ignore=shutil.ignore_patterns("__pycache__"))
    u.hook = ziel / "hooks" / HOOK.name
    return ziel / "agents" / "leitstand.md"


# AC-1

@pytest.mark.parametrize("form", [argv_direkt, argv_zsh])
def test_ac1_hinweis_bei_abweichendem_startauftrag(u, form):
    u.setze(form(agenten(ALT)))
    text = u.laut()
    assert str(ROLLE) in text
    assert "ersetzt" in text and "Startauftrag" in text
    assert abschnitt_freigabe() in text
    assert "kein `go`" in text
    assert "## Entscheidungen des PO" not in text
    assert u.log.read_text().splitlines() == ["get t42 --json"]


def test_ac1_ausgabe_unter_10000_zeichen(u):
    aus = u.lauf()
    assert 0 < len(aus) < 10_000


# AC-2

def test_ac2_zweite_nachricht_still_andere_sitzung_laut(u):
    u.laut(sitzung="s1")
    u.still(sitzung="s1")
    u.still(sitzung="s1")
    u.laut(sitzung="s2")
    u.still(sitzung="s1")
    assert any((u.home / ".claude" / "openspec-leitstand").iterdir())


@pytest.mark.parametrize("source", ["startup", "clear", "compact"])
def test_ac2_sessionstart_meldet_erneut(u, source):
    u.laut()
    u.still()
    assert abschnitt_freigabe() in u.laut("SessionStart", source=source)
    u.still()


def test_ac2_geaenderter_rollentext_meldet_erneut(u, plugin):
    assert str(plugin) in u.laut()
    u.still()
    plugin.write_text(plugin.read_text(encoding="utf-8") + "\nNeue Regel.\n", encoding="utf-8")
    u.laut()
    u.still()


# AC-3

@pytest.mark.parametrize("form", [argv_direkt, argv_zsh])
def test_ac3_gleicher_text_still(u, form):
    u.setze(form(agenten(koerper())))
    u.still()
    u.still("SessionStart", source="startup")


def test_ac3_gleicher_start_wird_nach_aenderung_laut(u, plugin):
    u.setze(argv_direkt(agenten(koerper(plugin))))
    u.still()
    plugin.write_text(plugin.read_text(encoding="utf-8") + "\nNeue Regel.\n", encoding="utf-8")
    u.laut()


# AC-4

@pytest.mark.parametrize("ereignis", ["UserPromptSubmit", "SessionStart"])
@pytest.mark.parametrize("fall", [
    "ohne_rolle", "geleerte_rolle", "ohne_agents", "agents_ohne_wert", "kaputtes_agent_json",
    "agent_json_ohne_leitstand", "ohne_hc", "ohne_terminal", "hc_exit_3",
    "kaputte_hc_antwort", "kaputte_payload"])
def test_ac4_fehlende_voraussetzungen_enden_still(u, fall, ereignis):
    roh = None
    alt = argv_direkt(agenten(ALT))
    if fall == "ohne_rolle":
        u.setze(alt, {})
    elif fall == "geleerte_rolle":
        u.setze(alt, {"openspec.rolle": ""})
    elif fall == "ohne_agents":
        u.setze(["claude", "--agent", "leitstand"])
    elif fall == "agents_ohne_wert":
        u.setze(["claude", "--agents"])
    elif fall == "kaputtes_agent_json":
        u.setze(argv_direkt("{kein json"))
    elif fall == "agent_json_ohne_leitstand":
        u.setze(argv_direkt(json.dumps({"andere": {"prompt": ALT}})))
    elif fall == "ohne_hc":
        u.env["PATH"] = "/usr/bin:/bin"
    elif fall == "ohne_terminal":
        del u.env["HC_TERMINAL_ID"]
    elif fall == "hc_exit_3":
        u.env["HC_FAKE_EXIT"] = "3"
    elif fall == "kaputte_hc_antwort":
        u.antwort.write_text("{kein json")
    else:
        roh = "{kein json"
    u.still(ereignis, roh=roh)


# AC-5

def befehle(datei, ereignis):
    data = json.loads((ROOT / datei).read_text(encoding="utf-8"))
    return [h["command"] for blk in data["hooks"][ereignis] for h in blk["hooks"]
            if HOOK.name in h["command"]]


@pytest.mark.parametrize("ereignis", ["SessionStart", "UserPromptSubmit"])
def test_ac5_in_hooks_json_registriert(ereignis):
    assert befehle("hooks/hooks.json", ereignis) == [
        "${CLAUDE_PLUGIN_ROOT}/core/hooks/leitstand_auftrag.py"]
    assert os.access(HOOK, os.X_OK), "Hook ist nicht ausführbar"


@pytest.mark.parametrize("ereignis", ["SessionStart", "UserPromptSubmit"])
def test_ac5_cloud_spiegel_in_settings(ereignis):
    treffer = befehle(".claude/settings.json", ereignis)
    assert len(treffer) == 1
    assert "CLAUDE_CODE_REMOTE" in treffer[0]
