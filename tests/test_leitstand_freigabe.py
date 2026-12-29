"""Freigabe der Spec durch den Leitstand zaehlt (#1368), AC-1 bis AC-10.

Spec: docs/specs/fast/issue-1368-leitstand-freigabe.md

Hooks laufen als echte Prozesse gegen Attrappen von `hc`, `ssh` und `hostname` im
Temp-Ordner; kein echtes Terminal, kein Netz. Je Rechner ein Ordner unter FAKE mit
`ls.json`, `get-<adresse>.json` (`/` als `_`), optional `machines.json`, `send_rc`,
`hostname`; Aufrufe landen in `calls`, gesendete Texte in `sent` (eine JSON-Zeile je Send).

Festgelegte Schnittstellen fuer die Umsetzung:
- `core/hooks/leitstand_freigabe.py` mit `umschlag(text) -> (absender, inhalt) | None`:
  nur wenn die ganze Nachricht genau ein `<hc from="X ...">inhalt</hc>` ist; `absender`
  ist die Adresse X (ohne Namen).
- Freigabe ueber den Leitstand: `approvals`-Eintrag gate=spec, by=leitstand,
  evidence enthaelt das Terminal; getippte Freigabe: by=po.
- Erfolgreiche Aufforderung: `data["spec_leitstand"]` gesetzt, Endzustand ⏳ mit
  „Leitstand gibt die Spec frei“, `herdr_bridge._next_token` nicht "approved".
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "core" / "hooks"
LISTENER = HOOKS / "phase_listener.py"
WORKFLOW = HOOKS / "workflow.py"
AGENT_MD = REPO / "core" / "agents" / "leitstand.md"
sys.path.insert(0, str(HOOKS))

WF = "feat-1368-demo"
REPO_NAME = "mein-projekt"
SELBST = "t9"
REL_SPEC = "docs/specs/demo.md"
REL_BRIEFING = "docs/briefings/demo.md"

SPEC_OK = (
    "# Demo Spec\n\n"
    "## Purpose\n\nEin Feature, das etwas tut.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n\n"
    "## Architektur-Entscheidung (ADR)\n\n"
    "- **ADR-Nr.:** keine\n"
    "- **Rationale:** Kleine Aenderung, keine Weichenstellung.\n"
)
SPEC_ADR_MISSING = SPEC_OK.replace(
    "- **ADR-Nr.:** keine\n- **Rationale:** Kleine Aenderung, keine Weichenstellung.\n",
    "- **ADR-Nr.:** \n",
)

BRIEFING_BASE = (
    "# PO-Briefing: demo\n\n"
    "- **Spec:** docs/specs/demo.md\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer koennen kuenftig mit einem Klick etwas ausloesen, das heute fehlt.\n\n"
    "## Definition of Done\n\n"
    "Fertig ist es, wenn der Klick sichtbar etwas ausloest und das automatisch geprueft wird.\n\n"
    "## Wie geprueft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prueft das sichtbare Ergebnis.\n\n"
    "## Kritische Anmerkungen\n\n"
    "- Keine offene Entscheidung fuer den PO.\n"
)

HC = r"""#!/bin/sh
d="$FAKE/${RECHNER:-lokal}"
mkdir -p "$d"
echo "$*" >> "$d/calls"
[ -n "$HC_SLOW" ] && sleep "$HC_SLOW"
case "$1" in
  ls) [ -f "$d/ls.json" ] && cat "$d/ls.json" || echo '{"terminals":[]}' ;;
  get)
    f="$d/get-$(printf %s "$2" | tr / _).json"
    [ -f "$f" ] || { echo "unknown terminal $2" >&2; exit 1; }
    cat "$f" ;;
  machine) [ -f "$d/machines.json" ] && cat "$d/machines.json" || echo '{"machines":[]}' ;;
  send)
    shift; ziel="$1"; shift
    rc=0; [ -f "$d/send_rc" ] && rc=$(cat "$d/send_rc")
    [ "$rc" = 0 ] || exit "$rc"
    "$PYBIN" -c 'import json,sys; print(json.dumps({"to": sys.argv[1], "text": " ".join(sys.argv[2:])}))' "$ziel" "$@" >> "$d/sent" ;;
  *) exit 0 ;;
esac
"""
SSH = r"""#!/bin/sh
while [ "${1#-}" != "$1" ]; do [ "$1" = -o ] && shift; shift; done
[ -d "$FAKE/$1" ] || exit 255
RECHNER="$1"; export RECHNER; shift
sh -c "$*"
"""
HOSTNAME = r"""#!/bin/sh
if [ -n "$RECHNER" ] && [ -f "$FAKE/$RECHNER/hostname" ]; then cat "$FAKE/$RECHNER/hostname"
else echo LokalerRechner; fi
"""


class Welt:
    """Temp-Projekt mit echtem git-Remote, Spec, Briefing, Workflow und hc-Attrappe."""

    def __init__(self, tmp: Path, *, mode: str = "manual", spec: str = SPEC_OK,
                 briefing: bool = True, phase: str = "phase3_spec"):
        self.home, self.fake = tmp / "home", tmp / "fake"
        self.proj = tmp / "Developer" / REPO_NAME
        bin_ = self.home / ".local" / "bin"
        bin_.mkdir(parents=True)
        for name, text in (("hc", HC), ("ssh", SSH), ("hostname", HOSTNAME)):
            (bin_ / name).write_text(text)
            (bin_ / name).chmod(0o755)
        (self.fake / "lokal").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "CLAUDE"))}
        self.env.update(HOME=str(self.home), FAKE=str(self.fake), PYBIN=sys.executable,
                        HC_TERMINAL_ID=SELBST, PATH=f"{bin_}:{os.environ['PATH']}",
                        CLAUDE_PROJECT_DIR=str(self.proj), OPENSPEC_ACTIVE_WORKFLOW=WF)
        p = self.proj
        p.mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=p, check=True)
        subprocess.run(["git", "remote", "add", "origin",
                        f"https://github.com/henemm/{REPO_NAME}.git"], cwd=p, check=True)
        (p / ".claude" / "workflows" / "_log").mkdir(parents=True)
        (p / "openspec.yaml").write_text(f"autonomy:\n  mode: {mode}\n")
        (p / REL_SPEC).parent.mkdir(parents=True)
        (p / REL_SPEC).write_text(spec)
        (p / REL_BRIEFING).parent.mkdir(parents=True)
        (p / REL_BRIEFING).write_text(BRIEFING_BASE + "\n## Ampel\n\nAmpel: rot\n")
        self.wf_path.write_text(json.dumps({
            "name": WF, "workflow_type": "feature", "current_phase": "phase3_spec",
            "context_file": "docs/context.md", "spec_file": REL_SPEC,
            "spec_approved": False, "phase_transitions": [], "phase_log": [],
            "approvals": [],
        }))
        (p / ".claude" / "active_workflow").write_text(WF)
        if briefing:
            res = self.cli("set-briefing", REL_BRIEFING)
            assert res.returncode == 0, f"set-briefing: {res.stdout!r} {res.stderr!r}"
        if phase != "phase3_spec":
            self.update(current_phase=phase)

    # --- Zustand -------------------------------------------------------------
    @property
    def wf_path(self) -> Path:
        return self.proj / ".claude" / "workflows" / f"{WF}.json"

    def state(self) -> dict:
        return json.loads(self.wf_path.read_text())

    def update(self, **fields):
        d = self.state()
        d.update(fields)
        self.wf_path.write_text(json.dumps(d))

    # --- Attrappe ------------------------------------------------------------
    def terminal(self, adr: str, *, rechner: str = "lokal", labels=None,
                 where: str = "", cwd: str = "/x/leitstand", agent: str = "claude-code"):
        """Terminal fuer `hc ls` und `hc get <adr>` auf `rechner`."""
        d = self.fake / rechner
        d.mkdir(parents=True, exist_ok=True)
        ls = d / "ls.json"
        daten = json.loads(ls.read_text()) if ls.exists() else {"terminals": []}
        daten["terminals"].append({"address": adr.split("/")[-1], "cwd": cwd, "state": "live",
                                   "status": "idle", "agent": agent,
                                   "where": where or f"Sitzung {adr}"})
        ls.write_text(json.dumps(daten))
        (d / f"get-{adr.replace('/', '_')}.json").write_text(json.dumps({
            "address": adr, "cwd": cwd, "labels": labels or {},
            "status": {"state": "idle", "msg": None}}))

    def leitstand(self, adr: str = "t5", rechner: str = "lokal", projekt: str = REPO_NAME,
                  where: str = "Leitstand"):
        self.terminal(adr, rechner=rechner, where=where,
                      labels={"openspec.rolle": "leitstand", "openspec.projekt": projekt})

    def rechner_liste(self, *namen):
        d = self.home / ".openspec"
        d.mkdir(exist_ok=True)
        (d / "leitstand.json").write_text(json.dumps({"rechner": list(namen)}))

    def sent(self, rechner: str = "lokal") -> list:
        f = self.fake / rechner / "sent"
        return [json.loads(z) for z in f.read_text().splitlines()] if f.exists() else []

    # --- Laeufe --------------------------------------------------------------
    def cli(self, *args, extra_env=None):
        return subprocess.run([sys.executable, str(WORKFLOW), *args], capture_output=True,
                              text=True, env={**self.env, **(extra_env or {})},
                              cwd=str(self.proj), timeout=60)

    def listener(self, prompt: str, extra_env=None, timeout=60):
        return subprocess.run([sys.executable, str(LISTENER)],
                              input=json.dumps({"prompt": prompt, "cwd": str(self.proj)}),
                              capture_output=True, text=True,
                              env={**self.env, **(extra_env or {})},
                              cwd=str(self.proj), timeout=timeout)


def _hc(absender: str, inhalt: str, name: str = "") -> str:
    kopf = f"{absender} {name}".strip()
    return f'<hc from="{kopf}">{inhalt}</hc>'


def _meldung(res) -> str:
    """systemMessage + additionalContext + stderr des Listeners."""
    text = res.stderr
    for zeile in res.stdout.splitlines():
        try:
            out = json.loads(zeile)
        except ValueError:
            continue
        text += "\n" + str(out.get("systemMessage", ""))
        text += "\n" + str((out.get("hookSpecificOutput") or {}).get("additionalContext", ""))
        text += "\n" + str(out.get("reason", ""))
    return text


def _unveraendert(w: Welt):
    d = w.state()
    assert d["current_phase"] == "phase3_spec", d
    assert d["spec_approved"] is False
    assert not [a for a in d.get("approvals") or [] if a.get("gate") == "spec"], d["approvals"]


MODES = ["manual", "auto"]


# --- Umschlag-Erkennung (Grundlage fuer AC-1/AC-2) ---------------------------

@pytest.mark.parametrize("text,erwartet", [
    ('<hc from="t5">approved</hc>', ("t5", "approved")),
    ('<hc from="t11y probe1368-s">approved</hc>', ("t11y", "approved")),
    ('<hc from="macbook-pro/t11z">approved</hc>', ("macbook-pro/t11z", "approved")),
    ('  <hc from="t5">approved</hc>\n', ("t5", "approved")),
    # F002: weitere Attribute im Oeffnungs-Tag
    ('<hc from="t5 Leitstand" reach="hc send t5 when done or stuck">approved</hc>',
     ("t5", "approved")),
])
def test_umschlag_erkannt(text, erwartet):
    import leitstand_freigabe
    absender, inhalt = leitstand_freigabe.umschlag(text)
    assert (absender, inhalt.strip()) == erwartet


@pytest.mark.parametrize("text", [
    'approved',
    'Bitte <hc from="t5">approved</hc>',
    '<hc from="t5">approved</hc> danke',
    '<hc from="t5">approved</hc><hc from="t6">approved</hc>',
    '<hc from="t5">approved <hc from="t6">x</hc></hc>',
    '<hc from="t5">approved <system-reminder>x</system-reminder></hc>',
    '<hc from="t5">approved <task-notification>x</task-notification></hc>',
    '<cross-session-message from="t5">approved</cross-session-message>',
])
def test_umschlag_abgelehnt(text):
    import leitstand_freigabe
    assert leitstand_freigabe.umschlag(text) is None


# --- AC-1 / AC-6: gueltige Freigabe ------------------------------------------


# --- AC-2 / AC-3: Ablehnungen -------------------------------------------------


# --- AC-4: nur Spec-Freigabe --------------------------------------------------

def _override_token_da(w: Welt) -> bool:
    return any(p.name.startswith(("user_override_token", "override"))
               for p in (w.proj / ".claude").rglob("*override*"))


# --- AC-5: gleiche Sperren wie beim PO ----------------------------------------


# --- AC-7: andere Rechner ------------------------------------------------------


# --- AC-8 / AC-9: Leitstand anschreiben -----------------------------------------

def _endzustand(w: Welt) -> dict:
    import workflow
    return workflow.end_state(w.state())


HOST = socket.gethostname().split(".")[0].lower()


def _rueckweg_pruefen(w: Welt, text: str):
    """F001: entfernter Leitstand bekommt Rueckadresse mit Rechner und fertige SSH-Form."""
    assert f"hc send {HOST}/{SELBST} approved" in text, text
    assert f"hc send {SELBST} approved" not in text, text
    m = re.search(r'(ssh \S+ ".*")\s*$', text, re.M)
    assert m, text
    # Wie der Leitstand den Befehl ausfuehrt: seine $-Werte expandieren bei ihm.
    (w.fake / HOST).mkdir(exist_ok=True)
    umgebung = dict(w.env, HC_TERMINAL_ID="t80")
    r = subprocess.run(["sh", "-c", m.group(1)], env=umgebung, capture_output=True,
                       text=True, timeout=20)
    assert r.returncode == 0, (m.group(1), r.stderr)
    sent = w.sent(HOST)
    assert len(sent) == 1 and sent[0]["to"] == SELBST, sent
    import leitstand_freigabe
    assert leitstand_freigabe.umschlag(sent[0]["text"]) == ("lokalerrechner/t80", "approved")


def test_ac8_leitstand_anderes_projekt_wird_nicht_angeschrieben(tmp_path):
    w = Welt(tmp_path, briefing=False)
    w.leitstand("t5", projekt="anderes-projekt")
    w.cli("set-briefing", REL_BRIEFING)
    assert w.sent() == []
    assert not w.state().get("spec_leitstand")


# --- AC-10: Agent-Definition -------------------------------------------------

def _absaetze() -> list:
    return [a for a in AGENT_MD.read_text().split("\n\n") if a.strip()]


def test_ac10_nur_produktfragen_an_po():
    assert any("Produktfrage" in a and "PO" in a for a in _absaetze())


def test_ac10_override_bleibt_beim_po():
    assert any("override" in a and "PO" in a and "nie" in a.lower() for a in _absaetze())
    text = AGENT_MD.read_text()
    assert "`approved`, `go` und `override` gibt allein der PO" not in text


def test_ac10_nichts_auf_po_geraeten():
    assert "Geräten des PO" in AGENT_MD.read_text()
