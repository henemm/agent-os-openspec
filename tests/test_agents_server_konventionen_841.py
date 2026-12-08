"""Tests fuer Issue #841: Server-Konventionen in developer-agent und implementation-validator.

Spec: docs/specs/fast/agenten-server-konventionen-841.md (AC-1, AC-2),
      docs/specs/fast/agenten-omit-848.md (AC-2: Planer-Agenten).

AC-1: Quelle (core/agents) und Generat (.claude/agents) enthalten den Abschnitt
      "Server-Konventionen" mit BetterStack-Heartbeat nur bei fachlichem Erfolg
      (Readiness), Versand nur ueber Resend (smtp.resend.com:587), Secrets aus
      /etc/henemm/secrets.env, keine Secrets in Ausgaben/Nachrichten.
AC-2: Der Abschnitt ist in beiden Agenten wortgleich.
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCATIONS = {
    "quelle": REPO_ROOT / "core" / "agents",
    "generat": REPO_ROOT / ".claude" / "agents",
}
AGENTS = [
    "developer-agent", "implementation-validator",
    # #848: planende Agenten, die mit omitClaudeMd starten
    "bug-investigator", "feature-planner", "spec-writer",
]
IOS_DIR = REPO_ROOT / "modules" / "ios-swiftui" / "agents"
IOS_AGENTS = ["bug-investigator", "feature-planner", "implementation-validator"]  # #849
# #849: ios-Agenten, die nur App-Code schreiben, tragen den Abschnitt nicht.
IOS_OHNE = ["localizer", "mock-data-generator", "ui-test-debugger"]


SOLL_ABSCHNITT = """\
Gilt nur, wenn der Auftrag Server-Scripts, Cronjobs, Dienste, Mailversand oder Secrets beruehrt. Ein Verstoss gilt als Befund.

- BetterStack-Heartbeat nur bei fachlichem Erfolg pingen (Readiness, nicht bloss "Script lief"). Faellt die eigentliche Aufgabe aus, kein Erfolgs-Ping, auch wenn eine Warn-Mail rausging.
- Mailversand nur ueber Resend (SMTP `smtp.resend.com:587`, User `resend`, API-Key aus den Secrets); keine anderen SMTP-Hosts.
- Secrets nur aus `/etc/henemm/secrets.env` laden; keine eigenen Secret-Dateien anlegen.
- Keine Secrets in Code, Logs, Ausgaben oder Nachrichten."""


def _section(path: Path) -> str:
    body = path.read_text(encoding="utf-8").split("---", 2)[2]
    m = re.search(r"^(#{1,6})\s+[^\n]*Server-Konventionen[^\n]*$", body, re.MULTILINE)
    assert m, f"{path}: Abschnitt 'Server-Konventionen' (Ueberschrift) fehlt"
    level = len(m.group(1))
    rest = body[m.end():]
    nxt = re.search(rf"^#{{1,{level}}}\s", rest, re.MULTILINE)
    return (rest[: nxt.start()] if nxt else rest).strip()


def _cases():
    return [
        pytest.param(LOCATIONS[loc] / f"{name}.md", id=f"{loc}-{name}")
        for loc in LOCATIONS
        for name in AGENTS
    ] + [pytest.param(IOS_DIR / f"{n}.md", id=f"ios-{n}") for n in IOS_AGENTS]


@pytest.mark.parametrize("path", _cases())
def test_ac1_server_konventionen_inhalt(path):
    """AC-1: Heartbeat/Readiness, Resend, secrets.env, keine Secrets in Ausgaben."""
    section = _section(path)
    low = section.lower()
    assert "betterstack" in low, f"{path}: BetterStack fehlt"
    assert "heartbeat" in low, f"{path}: Heartbeat fehlt"
    assert "readiness" in low, f"{path}: Readiness fehlt"
    assert "fachlich" in low and "erfolg" in low, f"{path}: fachlicher Erfolg fehlt"
    assert "resend" in low, f"{path}: Resend fehlt"
    assert "smtp.resend.com:587" in section, f"{path}: smtp.resend.com:587 fehlt"
    assert "/etc/henemm/secrets.env" in section, f"{path}: secrets.env fehlt"
    assert re.search(r"keine secrets[^\n]*ausgaben[^\n]*nachrichten", low), (
        f"{path}: Verbot Secrets in Ausgaben/Nachrichten fehlt"
    )


@pytest.mark.parametrize("loc", list(LOCATIONS))
def test_ac2_abschnitt_wortgleich(loc):
    """AC-2: Abschnitt in allen Agenten wortgleich (#848 inkl. Planer)."""
    sections = [_section(LOCATIONS[loc] / f"{name}.md") for name in AGENTS]
    assert len(set(sections)) == 1, f"{loc}: Abschnitt nicht wortgleich"


@pytest.mark.parametrize("path", _cases())
def test_ac1_abschnitt_entspricht_soll_wortlaut(path):
    """AC-1/AC-2 (F002): voller Soll-Wortlaut an jedem Fundort, damit eine
    inhaltliche Umkehr (z. B. Erfolgs-Ping trotz Ausfall) auffaellt."""
    assert _section(path) == SOLL_ABSCHNITT, f"{path}: Abschnitt weicht vom Soll-Wortlaut ab"


@pytest.mark.parametrize("name", IOS_OHNE)
def test_849_ios_app_agenten_ohne_server_konventionen(name):
    """#849: localizer/mock-data-generator/ui-test-debugger ohne Abschnitt."""
    body = (IOS_DIR / f"{name}.md").read_text(encoding="utf-8")
    assert "Server-Konventionen" not in body, f"{name}: Abschnitt unerwartet vorhanden"


def test_849_localizer_commit_format_nur_vorschlag():
    """#849: Commit-Format widerspricht nicht der Regel 'Kein Commit'."""
    body = (IOS_DIR / "localizer.md").read_text(encoding="utf-8")
    assert "Kein Commit, kein Push" in body
    zeile = next(l for l in body.splitlines() if "fix: Localize" in l)
    assert "Vorschlag" in zeile and "kein Commit" in zeile, zeile
