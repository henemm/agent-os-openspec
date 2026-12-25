"""#967: Dirigent meldet arbeitende Sitzungen nicht mehr als Haenger.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/dirigent-fehlalarm-haenger-967.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent.OBERGRENZE_S` = 180 min.
- Sitzung im Ist: `hintergrund` (bool), gesetzt in `dirigent._ist` nur fuer ruhende Sitzungen
  ueber `lage_uebersicht.hintergrund_laeuft(pane, machine)`.
- `lage_uebersicht.hintergrund_aus_text(text) -> bool` erkennt die Fussleiste (rein);
  `hintergrund_laeuft` liest per `herdr pane read`, Fehler -> False.
"""

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))


# --- AC-1 / AC-2: arbeitende Sitzung --------------------------------------------


# --- AC-3 / AC-4 / AC-5: ruhende Sitzung ----------------------------------------


# --- AC-6: Uhren ----------------------------------------------------------------


# --- AC-7: Fussleiste erkennen --------------------------------------------------

KOPF = "  Organisation | projekt | main\n  ██░░ 25% | Modell\n"
TRENNER = "─" * 40 + "\n❯\n" + "─" * 40 + "\n"


@pytest.mark.parametrize("text, erwartet", [
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 shell · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 2 local agents · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 monitor · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 background task · ↓ to manage\n", True),
    ("⏺ Ran 2 shell commands\n" + TRENNER + KOPF + "  ⏵⏵ auto mode on (shift+tab)\n", False),
    ("· 1 shell ·\n" + "Verlauf\n" * 20 + TRENNER + KOPF + "  ⏵⏵ auto mode on\n", False),
    ("", False),
    (None, False),
])
def test_ac7_fussleiste(text, erwartet):
    import lage_uebersicht as lu
    assert lu.hintergrund_aus_text(text) is erwartet


# Echte Bildschirmaufbauten (anonymisiert), gelesen mit `herdr pane read --source visible`.
LEISTE = "  ⏵⏵ auto mode on (shift+tab to cycle)\n"
SCHIRM_SHELL = (
    "⏺ Zwischenstand fuer den PO.\n"
    "  ⏳ Läuft noch: der Lauf im Simulator.\n"
    "✻ Cooked for 2m 42s · done 9:38 · 1 shell still running\n"
    + TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 shell · ↓ to manage\n")
SCHIRM_SHELL_OBEN = (  # Zaehlzeile nur ueber der Eingabebox, Hinweiszeile dazwischen
    "⏺ Zwischenstand.\n"
    "✻ Crunched for 1m 14s · done 9:36 · 1 message hidden (/focus to show)"
    " · 1 shell still running\n"
    "                                          ✔ Update installed · /restart to\n"
    + TRENNER + KOPF + LEISTE)
AGENT = "  ◯ projekt:developer…  #5 Aufgabe beheben            {}s · ↓ 83.0k tokens\n"
SCHIRM_TEILAGENT = (
    "⏺ Die Nachbesserung laeuft.\n" + TRENNER + KOPF
    + "  ⏵⏵ auto mode on (shift+tab to cycle) · /tasks to see subagents · ↓ to manage\n"
    + "  ⏺ main\n" + AGENT.format(2))
SCHIRM_FUENF_AGENTEN = (
    "⏺ Fuenf Pruefungen laufen.\n" + TRENNER + KOPF + "  ⏵⏵ auto mode on · ↓ to manage\n"
    + "  ⏺ main\n" + "".join(AGENT.format(i) for i in range(5, 10)))
SCHIRM_FERTIG = (
    "  Ran 3 shell commands\n"
    "⏺ Agent \"Pruefung #5\" finished · 2m 5s\n"
    "✻ Baked for 1m 39s · done 9:40\n" + TRENNER + KOPF + LEISTE)
SCHIRM_FLIESSTEXT = (
    "  Im Log stand: 1 shell still running, das war gestern.\n"
    "  ◯ als Aufzaehlungszeichen im Verlauf\n" + TRENNER + KOPF + LEISTE)


@pytest.mark.parametrize("text, erwartet", [
    (SCHIRM_SHELL, True),
    (SCHIRM_SHELL_OBEN, True),
    (SCHIRM_TEILAGENT, True),
    (SCHIRM_FUENF_AGENTEN, True),
    (SCHIRM_FERTIG, False),
    (SCHIRM_FLIESSTEXT, False),
])
def test_ac7_echte_bildschirme(text, erwartet):
    import lage_uebersicht as lu
    assert lu.hintergrund_aus_text(text) is erwartet


# --- F004 / F005: Vermerke ueberleben keinen Hintergrundlauf ------------------------


def test_ac7_lesefehler_kein_hintergrund(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")

    def kaputt(*a, **k):
        raise subprocess.TimeoutExpired("herdr", 5)
    monkeypatch.setattr(lu.subprocess, "run", kaputt)
    assert lu.hintergrund_laeuft("p1", "iMac") is False


def test_ac7_exit_ungleich_null_kein_hintergrund(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")
    monkeypatch.setattr(lu.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a[0], 1, stdout="· 1 shell ·", stderr="kaputt"))
    assert lu.hintergrund_laeuft("p1", "iMac") is False


def test_ac7_liest_sichtbaren_bildschirm_mit_machine(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")
    aufrufe = []

    def run(argv, **k):
        aufrufe.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="  auto mode on · 1 shell ·\n",
                                           stderr="")
    monkeypatch.setattr(lu.subprocess, "run", run)
    assert lu.hintergrund_laeuft("p1", "iMac") is True
    assert aufrufe[0][:3] == ["/bin/herdr", "--machine", "iMac"]
    assert "read" in aufrufe[0] and "p1" in aufrufe[0] and "visible" in aufrufe[0]
    assert lu.hintergrund_laeuft("p1", lu.LOCAL_MACHINE) is True
    assert "--machine" not in aufrufe[1]
    monkeypatch.setattr(lu, "_binary", lambda: None)
    assert lu.hintergrund_laeuft("p1", "iMac") is False
