"""#960: Die Startsperre aus #938 laeuft ab und gilt je Repo.

Spec: docs/specs/fast/dirigent-startsperre-960.md (AC-1 bis AC-3; AC-4 = bestehende Tests).

Vertraege, die diese Tests festlegen:
- Ein gesperrter Versuch (Protokoll `gesperrt`) aendert `anzahl`, `beginn` und `zuletzt` in
  `wiederholungen.json` nicht; die Stoerung `wiederholung` bleibt trotzdem bestehen.
- 60 Minuten nach dem zweiten Start verfaellt die Zaehlung, der Start wird wieder ausgefuehrt.
- Schluessel fuer Starts: `starten|<repo>#<n>`; die Protokollzeile nennt das Repo.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_epic_916 import JETZT, MIN, REPO, Welt, _protokoll  # noqa: E402

ANDERES = "anderes-repo"


def _ablage(w):
    pfad = w.ordner / "wiederholungen.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def _starts(w, n, ergebnis, repo=None):
    return [z for z in _protokoll(w.ordner)
            if (z.get("aktion") or {}).get("art") == "starten"
            and (z.get("aktion") or {}).get("issue") == n
            and z.get("ergebnis") == ergebnis
            and (repo is None or (z.get("aktion") or {}).get("repo") == repo)]


def _wiederholung(w):
    return [k for k in w.stoerungen() if "wiederholung" in k]


def test_ac1_ac2_sperre_laeuft_ab_und_aendert_zaehlung_nicht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())
    w.kette(985, 986)
    assert w.lauf(JETZT) == 0
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2
    key = f"starten|{REPO}#985"
    vorher = dict(_ablage(w)[key])
    assert vorher["anzahl"] == 2 and vorher["zuletzt"] == JETZT + 10 * MIN

    for m in (20, 30, 40, 50, 60, 69):  # bis 59 min nach dem zweiten Start gesperrt
        assert w.lauf(JETZT + m * MIN) == 0
        assert len(w.umsetzungen(985)) == 2, m
        e = _ablage(w)[key]
        assert e["anzahl"] == vorher["anzahl"], m       # AC-2
        assert e["zuletzt"] == vorher["zuletzt"], m     # AC-2
        assert e["beginn"] == vorher["beginn"], m
        assert _wiederholung(w), m                       # AC-2: Stoerung bleibt
    assert len(_starts(w, 985, "gesperrt")) == 6

    assert w.lauf(JETZT + 71 * MIN) == 0                 # AC-1: 61 min nach dem 2. Start
    assert len(w.umsetzungen(985)) == 3
    assert _ablage(w)[key]["anzahl"] == 1


def test_ac3_sperre_gilt_je_repo(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())
    w.kette(985, 986)
    assert w.lauf(JETZT) == 0
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert len(_starts(w, 985, "ok", REPO)) == 2
    w.dd.auftrag_add(ANDERES, ["#985", "#986"])
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert len(_starts(w, 985, "gesperrt", REPO)) == 1
    assert len(_starts(w, 985, "ok", ANDERES)) == 1      # nicht uebergreifend gesperrt
    ablage = _ablage(w)
    assert f"starten|{REPO}#985" in ablage
    assert ablage[f"starten|{ANDERES}#985"]["anzahl"] == 1
    assert not any(k == "starten|985" for k in ablage)
