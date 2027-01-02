"""#1141 (Schritt 2 aus #1121) — Reste eines abgebrochenen Nachziehens im Hauptordner
erkennen und heilen.

Spec: docs/specs/fix-1141-reste-nachziehen.md (AC-1 bis AC-13).

Wegwerf-Repos mit echtem Git (Bare-origin, Hauptordner als Klon, pusher-Klon) unter tmp,
nach dem Muster von `tests/test_hauptordner_reste_1121.py`. Das Abschneiden wird durch
Schreiben eines Praefixes nachgestellt, nie per ulimit; nichts laeuft gegen echte Rechner.
"""
from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401  (Fixtures und Helfer)
    _g, _head, _origin_tip, _sync_main, env, repo,
)

import session_banner  # noqa: E402

BIG_V1 = ("zeile alt\n" * 1000).encode()          # 10000 Bytes
BIG_V2 = ("zeile neu %04d\n" % 0).encode() * 700   # 11200 Bytes, kein Vielfaches von 4096
CUT = BIG_V2[:8192]                                # Vielfaches von 4096, echter Anfang


# --- Hilfen -------------------------------------------------------------------

def _gitdir(r) -> Path:
    return Path(_g(r.main, "rev-parse", "--absolute-git-dir"))


def _reste(r) -> dict:
    """Pfad (relativ zum Zeitstempel-Ordner) -> Bytes aller gesicherten Dateien."""
    base = _gitdir(r) / "agentos-reste"
    out = {}
    if base.is_dir():
        for stamp in base.iterdir():
            for f in stamp.rglob("*"):
                if f.is_file():
                    out[str(f.relative_to(stamp))] = f.read_bytes()
    return out


def _push(r, files: dict, msg="update") -> None:
    for rel, data in files.items():
        p = r.pusher / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())
        _g(r.pusher, "add", "--", rel)
    _g(r.pusher, "commit", "-q", "-m", msg)
    _g(r.pusher, "push", "-q", "origin", "main")


def _prepare(r, v1: dict, v2: dict) -> None:
    """Dateien liegen im Hauptordner versioniert (v1); danach kommt v2 auf origin."""
    _push(r, v1, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _push(r, v2, "v2")


def _local(r, rel: str, data) -> Path:
    p = r.main / rel
    p.write_bytes(data if isinstance(data, bytes) else data.encode())
    return p


def _sync(r, **kw):
    return session_banner.sync_folder(r.main, **kw)


def _snapshot(r) -> dict:
    """Alle Dateien (ohne .git) -> Bytes, um 'nichts veraendert' zu pruefen."""
    out = {}
    for f in r.main.rglob("*"):
        if f.is_file() and ".git" not in f.relative_to(r.main).parts \
                and ".claude" not in f.relative_to(r.main).parts:
            out[str(f.relative_to(r.main))] = f.read_bytes()
    return out


# --- AC-1 ---------------------------------------------------------------------

def test_voller_und_abgeschnittener_treffer_wird_nachgezogen(repo):
    r = repo
    _prepare(r, {"big.md": BIG_V1, "kurz.txt": "alt\n"},
             {"big.md": BIG_V2, "kurz.txt": "neu\n"})
    _local(r, "big.md", CUT)          # abgeschnittener Anfang
    _local(r, "kurz.txt", "neu\n")    # voller Treffer
    before = _head(r.main)
    res = _sync_main(r.main)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(r.main) == _origin_tip(r) != before
    reste = _reste(r)
    assert reste.get("big.md") == CUT
    assert reste.get("kurz.txt") == b"neu\n"
    assert (r.main / "big.md").read_bytes() == BIG_V2


# --- AC-2 ---------------------------------------------------------------------

def test_eine_abweichende_datei_haelt_alles_an(repo):
    r = repo
    _prepare(r, {"x.txt": "x1\n", "y.txt": "y1\n"}, {"x.txt": "x2\n", "y.txt": "y2\n"})
    _local(r, "x.txt", "x2\n")
    _local(r, "y.txt", "lokal anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before
    assert _snapshot(r) == snap
    assert "y.txt" in res.reason and "x.txt" not in res.reason
    assert _reste(r) == {}


def test_mehr_als_fuenf_abweichende_werden_gekuerzt(repo):
    r = repo
    names = [f"f{i}.txt" for i in range(7)]
    _prepare(r, {n: "alt\n" for n in names}, {n: "neu\n" for n in names})
    for n in names:
        _local(r, n, "lokal anders\n")
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert len(re.findall(r"f\d\.txt", res.reason)) == 5
    assert "und 2 weitere" in res.reason


# --- AC-3 ---------------------------------------------------------------------

def test_datei_ausserhalb_des_diffs_blockiert(repo):
    r = repo
    _prepare(r, {"x.txt": "x1\n", "fern.txt": "f1\n"}, {"x.txt": "x2\n"})
    _local(r, "x.txt", "x2\n")             # passender Treffer
    _local(r, "fern.txt", "lokal\n")       # upstream unveraendert
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "fern.txt" in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


# --- AC-4 ---------------------------------------------------------------------

def test_gestagte_aenderung_blockiert(repo):
    r = repo
    _prepare(r, {"x.txt": "x1\n", "s.txt": "s1\n"}, {"x.txt": "x2\n", "s.txt": "s2\n"})
    _local(r, "x.txt", "x2\n")
    _local(r, "s.txt", "s2\n")
    _g(r.main, "add", "--", "s.txt")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "ungespeicherte" in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


# --- AC-5 ---------------------------------------------------------------------

def test_leer_oder_fehlend_nur_neben_vollem_treffer(repo):
    r = repo
    _prepare(r, {"a1.txt": "a1\n", "b1.txt": "b1\n", "c1.txt": "c1\n"},
             {"a1.txt": "a2\n", "b1.txt": "b2\n", "c1.txt": "c2\n"})
    _local(r, "a1.txt", b"")               # leer
    (r.main / "b1.txt").unlink()           # fehlend
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"           # kein voller Treffer daneben
    assert _head(r.main) == before
    assert (r.main / "a1.txt").read_bytes() == b""
    # mit vollem Treffer daneben wird geheilt
    _local(r, "c1.txt", "c2\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert _head(r.main) == _origin_tip(r)
    assert (r.main / "a1.txt").read_text() == "a2\n"
    assert (r.main / "b1.txt").read_text() == "b2\n"


# --- AC-6 ---------------------------------------------------------------------

@pytest.mark.parametrize("laenge", [4095, 4097])
def test_laenge_kein_vielfaches_von_4096_blockiert(repo, laenge):
    r = repo
    _prepare(r, {"big.md": BIG_V1, "kurz.txt": "alt\n"},
             {"big.md": BIG_V2, "kurz.txt": "neu\n"})
    _local(r, "big.md", BIG_V2[:laenge])
    _local(r, "kurz.txt", "neu\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "big.md" in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


# --- AC-7 ---------------------------------------------------------------------

@pytest.mark.parametrize("fall", ["modus", "symlink", "typ"])
def test_typ_modus_symlink_blockiert(repo, fall):
    r = repo
    _prepare(r, {"p.txt": "p1\n", "ok.txt": "o1\n"}, {"p.txt": "p2\n", "ok.txt": "o2\n"})
    _local(r, "ok.txt", "o2\n")
    ziel = r.main / "p.txt"
    if fall == "modus":
        _local(r, "p.txt", "p2\n").chmod(0o755)
    elif fall == "symlink":
        ziel.unlink()
        (r.main / "echt.txt").write_text("p2\n")
        ziel.symlink_to("echt.txt")
    else:
        ziel.unlink()
        ziel.mkdir()
        (ziel / "inner.txt").write_text("i\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "p.txt" in res.reason
    assert _head(r.main) == before
    assert _reste(r) == {}
    assert (r.main / "ok.txt").read_text() == "o2\n"


# --- AC-8 ---------------------------------------------------------------------

def test_sicherung_unter_agentos_reste_nichts_geloescht(repo):
    r = repo
    _prepare(r, {"big.md": BIG_V1, "kurz.txt": "alt\n"},
             {"big.md": BIG_V2, "kurz.txt": "neu\n"})
    _local(r, "big.md", CUT)
    _local(r, "kurz.txt", "neu\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    base = _gitdir(r) / "agentos-reste"
    stamps = list(base.iterdir())
    assert len(stamps) == 1
    assert (stamps[0] / "big.md").read_bytes() == CUT
    assert (stamps[0] / "kurz.txt").read_bytes() == b"neu\n"


# --- AC-9 ---------------------------------------------------------------------

def test_merge_scheitert_sicherung_zurueck(repo, monkeypatch):
    r = repo
    _prepare(r, {"big.md": BIG_V1, "kurz.txt": "alt\n"},
             {"big.md": BIG_V2, "kurz.txt": "neu\n"})
    _local(r, "big.md", CUT)
    _local(r, "kurz.txt", "neu\n")
    monkeypatch.setattr(session_banner, "_ff_merge", lambda *a, **k: "fehler")
    monkeypatch.setattr(session_banner, "_retry_after_failed_merge",
                        lambda folder, branch, upstream, deadline, left, *_a:
                        session_banner.SyncResult("nicht_nachgezogen", folder,
                                                  reason="Merge gescheitert", upstream=upstream))
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before
    assert (r.main / "big.md").read_bytes() == CUT
    assert (r.main / "kurz.txt").read_bytes() == b"neu\n"
    assert _reste(r) == {}


# --- AC-10 --------------------------------------------------------------------

def _alte_lock(r, alter_s: float) -> Path:
    lock = _gitdir(r) / "index.lock"
    lock.write_text("")
    t = time.time() - alter_s
    os.utime(lock, (t, t))
    return lock


def test_alte_index_lock_nur_bei_sync_main(repo):
    r = repo
    _push(r, {"n.txt": "n\n"})
    # Banner/Automatik: nie anfassen
    lock = _alte_lock(r, 3600)
    _sync(r)
    assert lock.exists()
    assert not any(k.endswith("index.lock") for k in _reste(r))
    # junge Lock bei sync-main: bleibt
    lock.unlink()
    jung = _alte_lock(r, 5)
    _sync_main(r.main)
    assert jung.exists()
    assert not any(k.endswith("index.lock") for k in _reste(r))
    # alte Lock bei sync-main: gesichert, genannt, nachgezogen
    jung.unlink()
    _alte_lock(r, 3600)
    res = _sync_main(r.main)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "index.lock" in res.stdout
    assert "index.lock" in _reste(r)
    assert _head(r.main) == _origin_tip(r)


# --- AC-11 --------------------------------------------------------------------

def test_ausnahme_im_heilmodul_blockiert_wie_heute(repo, monkeypatch):
    import main_folder_heal

    def boom(*a, **k):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(main_folder_heal, "heal_remnants", boom)
    r = repo
    _prepare(r, {"kurz.txt": "alt\n"}, {"kurz.txt": "neu\n"})
    _local(r, "kurz.txt", "neu\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "ungespeicherte Änderungen" in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap


# --- AC-12 --------------------------------------------------------------------

def test_zeitbudget_ueberschritten_blockiert(repo):
    import main_folder_heal
    r = repo
    _prepare(r, {"kurz.txt": "alt\n"}, {"kurz.txt": "neu\n"})
    _local(r, "kurz.txt", "neu\n")
    _g(r.main, "fetch", "-q")
    before, snap = _head(r.main), _snapshot(r)
    reason, moved = main_folder_heal.heal_remnants(r.main, "origin/main", 0.0)
    assert reason
    assert not moved
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


# --- AC-13 --------------------------------------------------------------------

def test_unversionierte_dateien_bleiben_unberuehrt(repo):
    r = repo
    _prepare(r, {"kurz.txt": "alt\n"}, {"kurz.txt": "neu\n"})
    _local(r, "kurz.txt", "neu\n")
    (r.main / "notiz.txt").write_text("meine notiz\n")
    (r.main / "ordner").mkdir()
    (r.main / "ordner" / "x.bin").write_bytes(b"\x00\x01")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert (r.main / "notiz.txt").read_text() == "meine notiz\n"
    assert (r.main / "ordner" / "x.bin").read_bytes() == b"\x00\x01"
    assert "notiz.txt" not in _reste(r)


# --- Zwischenstand (fix-1141-zwischenstaende, AC-1 bis AC-6) -------------------

BIG_V3 = ("zeile drei %04d\n" % 0).encode() * 700   # Spitze, weder V1 noch V2


def _prepare3(r, v1: dict, v2: dict, v3: dict) -> None:
    """HEAD=v1 im Hauptordner, origin hat danach v2 (Zwischenstand) und v3 (Spitze)."""
    _push(r, v1, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _push(r, v2, "v2")
    _push(r, v3, "v3")


def test_zz_rest_vom_zwischenstand_wird_nachgezogen(repo):   # AC-1
    r = repo
    _prepare3(r, {"a.txt": "a1\n", "b.txt": "b1\n"},
              {"a.txt": "a2\n", "b.txt": "b2\n"},
              {"a.txt": "a3\n", "b.txt": "b3\n"})
    _local(r, "a.txt", "a2\n")
    _local(r, "b.txt", "b2\n")
    res = _sync_main(r.main)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(r.main) == _origin_tip(r)
    reste = _reste(r)
    assert reste.get("a.txt") == b"a2\n" and reste.get("b.txt") == b"b2\n"
    assert (r.main / "a.txt").read_text() == "a3\n"


def test_zz_anfang_der_zwischenfassung_wird_erkannt(repo):   # AC-2 (Anfang einer Mittelfassung)
    r = repo
    _prepare3(r, {"big.md": BIG_V1, "k.txt": "k1\n"},
              {"big.md": BIG_V2, "k.txt": "k2\n"},
              {"big.md": BIG_V3, "k.txt": "k3\n"})
    _local(r, "big.md", CUT)
    _local(r, "k.txt", "k2\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert _reste(r).get("big.md") == CUT


def test_zz_unpassende_datei_blockiert_und_wird_genannt(repo):   # AC-3
    r = repo
    _prepare3(r, {"a.txt": "a1\n", "b.txt": "b1\n"},
              {"a.txt": "a2\n", "b.txt": "b2\n"},
              {"a.txt": "a3\n", "b.txt": "b3\n"})
    _local(r, "a.txt", "a2\n")
    _local(r, "b.txt", "ganz anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "b.txt" in res.reason and "a.txt" not in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


def test_zz_nur_anfang_ohne_vollen_treffer_blockiert(repo):   # AC-4
    r = repo
    _prepare3(r, {"big.md": BIG_V1}, {"big.md": BIG_V2}, {"big.md": BIG_V3})
    _local(r, "big.md", CUT)
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before


@pytest.mark.parametrize("laenge", [4095, 4097])
def test_zz_laenge_4095_4097_ist_abweichend(repo, laenge):   # AC-5
    r = repo
    _prepare3(r, {"big.md": BIG_V1, "k.txt": "k1\n"},
              {"big.md": BIG_V2, "k.txt": "k2\n"},
              {"big.md": BIG_V3, "k.txt": "k3\n"})
    _local(r, "big.md", BIG_V2[:laenge])
    _local(r, "k.txt", "k2\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "big.md" in res.reason
    assert _head(r.main) == before


def test_zz_spitzenfall_unveraendert(repo):   # AC-6
    r = repo
    _prepare3(r, {"a.txt": "a1\n"}, {"a.txt": "a2\n"}, {"a.txt": "a3\n"})
    _local(r, "a.txt", "a3\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert _head(r.main) == _origin_tip(r)
    assert _reste(r).get("a.txt") == b"a3\n"
