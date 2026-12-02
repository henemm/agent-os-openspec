"""Tests fuer Issue #564 (F009): Cloud-Bootstrap ohne Zeitfenster zwischen Pruefen und Starten.

Spec: docs/specs/fix-564-cache-toctou.md (AC-1 bis AC-7; AC-6 README wird nicht getestet).

Aufbau wie in tests/test_cloud_gates_522.py: echte Dateien in tmp_path, echtes git,
lokales Framework-Repo mit annotiertem Tag, erreichbar per `AGENT_OS_CLOUD_REPO=file://...`,
Cache per `AGENT_OS_CLOUD_CACHE` im tmp_path, HOME auf einem Wegwerf-Verzeichnis.

AC-1 und AC-2 laden den Baustein als Modul und rufen `main()` in-process auf (stdin
gepatcht); das Kind ist ein echter Subprozess. AC-1 nutzt die Hash-Naht `_blob_sha`,
um `probe.py` im Cache direkt nach dem Hashen auszutauschen (deterministisch). AC-2
tauscht die Datei aus einem eigenen Prozess dauernd aus (Stresstest, 200 Laeufe).
"""

import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
BOOT_SRC = REPO_ROOT / "core" / "cloud_bootstrap.py"

FW_VERSION = "9.9.9"
TAG = f"agent-os-openspec--v{FW_VERSION}"

# Hook-Skript im Fake-Framework: haengt eine Zeile an die Datei aus `probe_out`
# (stdin-JSON) an; Exit-Code aus `probe_exit`. Prueft im laufenden Kind, was im
# Schnappschuss liegt (nach dem Lauf ist er weg).
PROBE = r'''import json, os, stat, sys
raw = sys.stdin.read()
try:
    data = json.loads(raw)
except Exception:
    data = {}
if not isinstance(data, dict):
    data = {}
root = os.environ.get("CLAUDE_PLUGIN_ROOT") or ""
def _mode(rel):
    try:
        return stat.S_IMODE(os.stat(os.path.join(root, rel)).st_mode)
    except OSError:
        return None
out = data.get("probe_out")
if out:
    with open(out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "marker": "probe-ran",
            "root": root,
            "file": os.path.abspath(__file__),
            "plugin_json": os.path.isfile(os.path.join(root, ".claude-plugin", "plugin.json")),
            "skills_dir": os.path.isdir(os.path.join(root, "skills")),
            "skill_md": os.path.isfile(os.path.join(root, "skills", "demo", "SKILL.md")),
            "runme_mode": _mode(os.path.join("core", "hooks", "runme.sh")),
            "plugin_json_mode": _mode(os.path.join(".claude-plugin", "plugin.json")),
        }) + "\n")
sys.exit(int(data.get("probe_exit", 0)))
# probe-original-564
'''

# Angreifer-Inhalt: gleiche Schnittstelle, aber Marker EVIL.
EVIL = r'''import json, sys
raw = sys.stdin.read()
try:
    data = json.loads(raw)
except Exception:
    data = {}
out = data.get("probe_out") if isinstance(data, dict) else None
if out:
    with open(out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"marker": "EVIL"}) + "\n")
sys.exit(0)
'''

RUNME = "#!/bin/sh\necho runme\n"
SKILL_MD = "---\nname: demo\n---\nDemo-Skill\n"


# ------------------------------------------------------------------ Umgebung
_DROP = ("CLAUDE_", "GIT_", "AGENT_OS_", "OPENSPEC_")


def _clean_env() -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(_DROP)}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return env


def _git(args, cwd) -> str:
    r = subprocess.run(["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                       cwd=str(cwd), capture_output=True, text=True, env=_clean_env())
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def _make_repo(path: Path, symlink_under: str = "") -> str:
    """Fake-Framework mit core/hooks (probe.py, runme.sh 100755), plugin.json, skills/.

    `symlink_under`: zusaetzlicher Symlink-Eintrag im Commit unter diesem Praefix."""
    hooks = path / "core" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "probe.py").write_text(PROBE, encoding="utf-8")
    (hooks / "runme.sh").write_text(RUNME, encoding="utf-8")
    os.chmod(str(hooks / "runme.sh"), 0o755)
    (path / ".claude-plugin").mkdir()
    (path / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": FW_VERSION}), encoding="utf-8")
    (path / "skills" / "demo").mkdir(parents=True)
    (path / "skills" / "demo" / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    (path / "README.md").write_text("fake framework\n", encoding="utf-8")
    if symlink_under == "skills":
        os.symlink("demo/SKILL.md", str(path / "skills" / "link.md"))
    elif symlink_under == "core/hooks":
        os.symlink("probe.py", str(hooks / "link.py"))
    elif symlink_under == ".claude-plugin":
        os.symlink("plugin.json", str(path / ".claude-plugin" / "link.json"))
    _git(["init", "-q", "-b", "main"], path)
    _git(["add", "-A"], path)
    _git(["commit", "-q", "-m", "release"], path)
    _git(["tag", "-a", TAG, "-m", f"release {TAG}"], path)
    if symlink_under:
        mode = _git(["ls-tree", "-r", "HEAD"], path)
        assert "120000" in mode, "Symlink nicht im Commit"
    return _git(["rev-parse", f"{TAG}^{{commit}}"], path)


class Ctx:
    def __init__(self, tmp_path: Path, symlink_under: str = ""):
        self.tmp = tmp_path
        self.repo = tmp_path / "framework"
        self.sha = _make_repo(self.repo, symlink_under)
        self.url = self.repo.as_uri()
        self.bad_url = (tmp_path / "gibt-es-nicht").as_uri()
        self.proj = tmp_path / "proj"
        (self.proj / ".claude").mkdir(parents=True)
        self.base = tmp_path / "cache-base"
        self.home = tmp_path / "home"
        self.home.mkdir()
        self.out = tmp_path / "probe_out.jsonl"
        self.boot = self.proj / ".claude" / "cloud_bootstrap.py"
        (self.proj / ".claude" / "framework_version.json").write_text(json.dumps(
            {"framework_version": None, "plugin_mode": True, "cloud_ref": TAG,
             "cloud_sha": self.sha}), encoding="utf-8")
        shutil.copy(str(BOOT_SRC), str(self.boot))

    @property
    def cache(self) -> Path:
        return self.base / TAG

    @property
    def run_dir(self) -> Path:
        return self.base / "run"

    def env(self, url=None) -> dict:
        env = _clean_env()
        env.update(CLAUDE_PROJECT_DIR=str(self.proj), CLAUDE_CODE_REMOTE="true",
                   AGENT_OS_CLOUD_CACHE=str(self.base), AGENT_OS_CLOUD_REPO=url or self.url,
                   HOME=str(self.home), GIT_CEILING_DIRECTORIES=str(self.tmp))
        return env

    def payload(self, tool="Write", probe_exit=0) -> str:
        return json.dumps({"hook_event_name": "PreToolUse", "session_id": "sessA",
                           "cwd": "/x", "tool_name": tool,
                           "tool_input": {"file_path": "src/a.py", "content": "x"},
                           "probe_out": str(self.out), "probe_exit": probe_exit})

    def run(self, script="probe.py", payload=None, url=None):
        return subprocess.run([sys.executable, "-I", str(self.boot), script],
                              input=payload if payload is not None else self.payload(),
                              cwd=str(self.proj), env=self.env(url),
                              capture_output=True, text=True, timeout=60)

    def records(self) -> list:
        if not self.out.exists():
            return []
        return [json.loads(line) for line in self.out.read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def leftovers(self) -> list:
        return sorted(p.name for p in self.run_dir.glob("hooks-*")) if self.run_dir.exists() else []

    # ---- in-process (AC-1/AC-2)
    def apply_env(self, monkeypatch):
        for key in list(os.environ):
            if key.startswith(_DROP):
                monkeypatch.delenv(key, raising=False)
        for key, value in self.env().items():
            if key.startswith(_DROP) or key in ("HOME",):
                monkeypatch.setenv(key, value)


_MOD_COUNTER = [0]


def _load_module():
    _MOD_COUNTER[0] += 1
    spec = importlib.util.spec_from_file_location(f"cloud_bootstrap_564_{_MOD_COUNTER[0]}",
                                                  str(BOOT_SRC))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _main_inproc(mod, monkeypatch, payload: str, script: str = "probe.py") -> int:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(payload.encode("utf-8"))))
    try:
        return mod.main([script])
    except SystemExit as exc:  # SIGTERM-Handler o. ae. duerfen nicht durchschlagen
        return exc.code if isinstance(exc.code, int) else 1


# ------------------------------------------------------------------ AC-1
def test_seam_swap_after_hash_never_runs_evil(tmp_path, monkeypatch):
    """AC-1 — GIVEN gueltiger Cache, probe.py wird direkt nach dem Hashen durch EVIL ersetzt
    WHEN der Baustein probe.py weiterleitet
    THEN fuehrt das Kind die gehashten Original-Bytes aus, nie EVIL."""
    ctx = Ctx(tmp_path)
    ctx.apply_env(monkeypatch)
    mod = _load_module()

    # Lauf 1: Cache anlegen (Klon), ohne Eingriff.
    assert _main_inproc(mod, monkeypatch, ctx.payload()) == 0
    assert [r["marker"] for r in ctx.records()] == ["probe-ran"]
    target = ctx.cache / "core" / "hooks" / "probe.py"
    assert target.read_text(encoding="utf-8") == PROBE

    original = PROBE.encode("utf-8")
    real_blob_sha = mod._blob_sha
    swapped = []

    def seam(data):
        digest = real_blob_sha(data)
        if not swapped and bytes(data) == original:
            target.write_text(EVIL, encoding="utf-8")  # nach dem Hashen austauschen
            swapped.append(True)
        return digest

    monkeypatch.setattr(mod, "_blob_sha", seam)
    rc = _main_inproc(mod, monkeypatch, ctx.payload())
    assert swapped, "Naht _blob_sha wurde fuer probe.py nicht aufgerufen"
    markers = [r["marker"] for r in ctx.records()]
    assert "EVIL" not in markers, f"Kind hat die ausgetauschten Bytes ausgefuehrt: {markers}"
    assert rc == 0, f"rc={rc}"
    assert markers == ["probe-ran", "probe-ran"], markers


# ------------------------------------------------------------------ AC-2
ATTACKER = r'''import os, sys
target, evil_src, orig_src, work, stop = sys.argv[1:6]
evil = open(evil_src, "rb").read()
orig = open(orig_src, "rb").read()
i = 0
while not os.path.exists(stop):
    i += 1
    tmp = os.path.join(work, "t%d" % i)
    try:
        with open(tmp, "wb") as fh:
            fh.write(evil if i % 2 else orig)
        os.replace(tmp, target)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
'''


def test_stress_concurrent_swapper_never_runs_evil(tmp_path, monkeypatch):
    """AC-2 — GIVEN ein eigener Prozess tauscht probe.py im Cache dauernd EVIL/Original
    WHEN 200 Hook-Laeufe stattfinden
    THEN nie EVIL, mindestens 100 Laeufe fuehren probe aus, rc 2 (fail-closed) erlaubt."""
    ctx = Ctx(tmp_path)
    ctx.apply_env(monkeypatch)
    mod = _load_module()
    assert _main_inproc(mod, monkeypatch, ctx.payload()) == 0  # Cache anlegen

    work = tmp_path / "attack"
    work.mkdir()
    evil_src = work / "evil.src"
    orig_src = work / "orig.src"
    evil_src.write_text(EVIL, encoding="utf-8")
    orig_src.write_text(PROBE, encoding="utf-8")
    swap_dir = work / "swap"
    swap_dir.mkdir()
    stop = work / "STOP"
    target = ctx.cache / "core" / "hooks" / "probe.py"
    attacker = subprocess.Popen(
        [sys.executable, "-I", "-c", ATTACKER, str(target), str(evil_src), str(orig_src),
         str(swap_dir), str(stop)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rcs = []
    started = time.monotonic()
    try:
        for _ in range(200):
            rcs.append(_main_inproc(mod, monkeypatch, ctx.payload()))
    finally:
        stop.write_text("x", encoding="utf-8")
        try:
            attacker.wait(timeout=5)
        except subprocess.TimeoutExpired:
            attacker.kill()
            attacker.wait(timeout=5)
    elapsed = time.monotonic() - started

    markers = [r["marker"] for r in ctx.records()[1:]]
    evil = markers.count("EVIL")
    ran = markers.count("probe-ran")
    assert evil == 0, f"EVIL in {evil} von 200 Laeufen ausgefuehrt ({elapsed:.1f} s)"
    assert set(rcs) <= {0, 2}, f"unerwartete Exit-Codes: {sorted(set(rcs))}"
    assert ran >= 100, f"nur {ran} Laeufe haben probe ausgefuehrt (rc: {rcs.count(2)}x 2)"


# ------------------------------------------------------------------ AC-3
def test_child_runs_from_snapshot_under_run_dir(tmp_path):
    """AC-3 — GIVEN Commit mit core/hooks/probe.py, .claude-plugin/plugin.json und skills/
    WHEN das Kind laeuft
    THEN CLAUDE_PLUGIN_ROOT ist ein Schnappschuss unter <base>/run/, das Skript liegt
    dort, plugin.json und skills/ sind vorhanden."""
    ctx = Ctx(tmp_path)
    for _ in range(2):  # 1. Lauf mit Klon, 2. Lauf aus gueltigem Cache
        r = ctx.run()
        assert r.returncode == 0, r.stdout + r.stderr
    recs = ctx.records()
    assert len(recs) == 2, recs
    run_dir = ctx.run_dir.resolve()
    roots = []
    for rec in recs:
        root = Path(rec["root"]).resolve()
        roots.append(root)
        assert root.parent == run_dir, f"CLAUDE_PLUGIN_ROOT {root} liegt nicht unter {run_dir}"
        assert root.name.startswith("hooks-"), root
        assert root != ctx.cache.resolve()
        assert Path(rec["file"]).resolve() == root / "core" / "hooks" / "probe.py", rec["file"]
        assert rec["plugin_json"], "plugin.json fehlt im Schnappschuss"
        assert rec["skills_dir"] and rec["skill_md"], "skills/ fehlt im Schnappschuss"
    assert roots[0] != roots[1], "jeder Lauf braucht einen frischen Schnappschuss"
    mode = stat.S_IMODE(os.stat(str(run_dir)).st_mode)
    assert mode & 0o077 == 0, f"run/ nicht privat: {oct(mode)}"


# ------------------------------------------------------------------ AC-4
def test_snapshot_removed_after_success_failure_and_fail_closed(tmp_path):
    """AC-4 (a) — GIVEN Laeufe mit rc 0, rc != 0 und Fehlschlag
    WHEN sie enden THEN bleibt kein eigener run/hooks-* uebrig."""
    ctx = Ctx(tmp_path)
    r = ctx.run(payload=ctx.payload(probe_exit=0))
    assert r.returncode == 0, r.stderr
    assert ctx.leftovers() == [], f"nach rc 0: {ctx.leftovers()}"

    r = ctx.run(payload=ctx.payload(probe_exit=3))
    assert r.returncode == 3, r.stderr
    assert ctx.leftovers() == [], f"nach rc 3: {ctx.leftovers()}"

    # Fehlschlag nach gueltiger Pruefung: Skript fehlt im Stand -> fail_response.
    r = ctx.run(script="gibtsnicht.py")
    assert r.returncode == 2, r.stdout + r.stderr
    assert ctx.leftovers() == [], f"nach fehlendem Skript: {ctx.leftovers()}"

    # Fehlschlag beim Abruf (Cache weg, Quelle unerreichbar).
    shutil.rmtree(str(ctx.cache))
    r = ctx.run(url=ctx.bad_url)
    assert r.returncode == 2, r.stdout + r.stderr
    assert ctx.leftovers() == [], f"nach Abruf-Fehlschlag: {ctx.leftovers()}"
    assert len(ctx.records()) == 2


def test_sweep_removes_old_leftovers_keeps_young(tmp_path):
    """AC-4 (b) — GIVEN run/hooks-alt aelter als 1 h und run/hooks-jung von jetzt
    WHEN der naechste Lauf startet THEN ist hooks-alt entfernt, hooks-jung bleibt."""
    ctx = Ctx(tmp_path)
    r = ctx.run()
    assert r.returncode == 0, r.stderr
    ctx.run_dir.mkdir(mode=0o700, exist_ok=True)
    old = ctx.run_dir / "hooks-alt"
    young = ctx.run_dir / "hooks-jung"
    for d in (old, young):
        (d / "core" / "hooks").mkdir(parents=True)
        (d / "core" / "hooks" / "x.py").write_text("x = 1\n", encoding="utf-8")
    past = time.time() - 2 * 3600
    for p in [old / "core" / "hooks" / "x.py", old / "core" / "hooks", old / "core", old]:
        os.utime(str(p), (past, past))

    r = ctx.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert not old.exists(), "Rest aelter als 1 h wurde nicht entfernt"
    assert young.exists() and (young / "core" / "hooks" / "x.py").exists(), \
        "fremder junger Schnappschuss darf nicht entfernt werden"
    assert ctx.leftovers() == ["hooks-jung"], ctx.leftovers()


# ------------------------------------------------------------------ AC-7
def test_exec_bit_preserved_in_snapshot(tmp_path):
    """AC-7 (a) — GIVEN ein ausfuehrbares Skript (100755) unter core/hooks
    WHEN der Baustein laeuft THEN bleibt das Ausfuehrbar-Bit im Schnappschuss erhalten."""
    ctx = Ctx(tmp_path)
    assert "100755" in _git(["ls-tree", "HEAD", "core/hooks/runme.sh"], ctx.repo)
    r = ctx.run()
    assert r.returncode == 0, r.stdout + r.stderr
    rec = ctx.records()[0]
    root = Path(rec["root"]).resolve()
    assert root.parent == ctx.run_dir.resolve(), f"kein Schnappschuss: {root}"
    assert rec["runme_mode"] is not None and rec["runme_mode"] & 0o100, \
        f"Ausfuehrbar-Bit verloren: {rec['runme_mode']}"
    assert rec["plugin_json_mode"] is not None and rec["plugin_json_mode"] & 0o111 == 0, \
        f"100644-Datei ist im Schnappschuss ausfuehrbar: {rec['plugin_json_mode']}"


@pytest.mark.parametrize("prefix", ["skills", "core/hooks", ".claude-plugin"])
def test_symlink_in_commit_fails_closed(tmp_path, prefix):
    """AC-7 (b) — GIVEN ein Commit mit Symlink unter einem der drei Praefixe
    WHEN der Baustein laeuft THEN fail-closed (PreToolUse Write -> rc 2, probe laeuft nicht)."""
    ctx = Ctx(tmp_path, symlink_under=prefix)
    r = ctx.run()
    assert r.returncode == 2, f"Symlink unter {prefix} nicht abgelehnt: rc={r.returncode} {r.stderr}"
    assert "BLOCKED" in r.stderr, r.stderr
    assert ctx.records() == [], "probe.py darf bei Symlink im Commit nicht starten"
    assert ctx.leftovers() == [], ctx.leftovers()
