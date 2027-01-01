"""Hängende Selbst-Fortsetzung (#1723): ein Hintergrundbefehl, der nie endet, hielt das Leeren
für immer auf. Jetzt wartet ein losgelöster Warter eine Frist und leert dann; das Neuladen der
Plugins tippt nicht, während ein Helfer arbeitet."""

import fcntl
import time

import pytest
import test_herdr_kontext_1178 as k
import test_plugin_refresh_746 as pr
from test_herdr_kontext_1178 import (CLEAR_KEYS, ENTER_KEYS, HINTERGRUND, MELDUNG, SID, TERM,
                                     _block, hook, sichere_stand, stop_payload, welt)  # noqa: F401
from test_plugin_refresh_746 import world  # noqa: F401

FRIST = "OPENSPEC_KONTEXT_HINTERGRUND_FRIST"


def _stop(welt, frist, sync="1", **extra):
    extra.setdefault("background_tasks", HINTERGRUND)
    return hook(welt, "stop", stop_payload(welt, **extra),
                env=welt.env(**{FRIST: frist, "OPENSPEC_KONTEXT_SYNC": sync}))


def _bereit(welt):
    welt.usage(SID)
    sichere_stand(welt)


def test_endless_background_command_clears_after_deadline(welt):
    _bereit(welt)
    assert _block(_stop(welt, "0.3")) is None
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, (args, welt.log_text())
    text = " ".join(welt.sends()[0][2:])
    assert "beobachte t5" in text and str(welt.stand_pfad()) in text, text


def test_detached_waiter_does_not_block_the_stop_hook(welt):
    _bereit(welt)
    beginn = time.time()
    _stop(welt, "3", sync="0")
    assert time.time() - beginn < 2.5 and welt.tasten() == []
    k._warte_auf(lambda: len(welt.sends()) == 1)
    assert len(welt.sends()) == 1, welt.log_text()


def test_missing_stand_is_requested_although_background_runs(welt):
    welt.usage(SID)
    assert _block(_stop(welt, "0.3")) is not None
    assert _block(_stop(welt, "0.3")) is None
    assert welt.tasten() == [], welt.hc_args()


def test_zero_switches_waiter_off(welt):
    welt.usage(SID)
    assert _stop(welt, "0").stdout.strip() == ""
    sichere_stand(welt)
    _stop(welt, "0")
    assert welt.tasten() == [], welt.hc_args()


def test_input_of_po_during_wait_cancels(welt):
    _bereit(welt)
    _stop(welt, "1.5", sync="0")
    hook(welt, "prompt", {"prompt": "mach lieber B", "session_id": SID})
    time.sleep(2.5)
    assert welt.tasten() == [], welt.hc_args()


def test_turn_that_ends_with_question_cancels_earlier_waiter(welt):
    _bereit(welt)
    _stop(welt, "1.5", sync="0")
    hook(welt, "prompt", {"prompt": MELDUNG, "session_id": SID})
    _stop(welt, "1.5", sync="0", message="Soll ich A oder B nehmen?")
    time.sleep(2.5)
    assert welt.tasten() == [], welt.hc_args()


def test_next_stop_replaces_waiter_and_clears_exactly_once(welt):
    _bereit(welt)
    _stop(welt, "1", sync="0")
    _stop(welt, "1", sync="0")
    sichere_stand(welt)
    _stop(welt, "1", sync="0")
    k._warte_auf(lambda: len(welt.sends()) >= 1)
    time.sleep(1.5)
    assert len(welt.sends()) == 1 and welt.hc_args().count(CLEAR_KEYS) == 1, welt.log_text()


def test_progress_messages_of_endless_command_do_not_extend_the_deadline(welt):
    _bereit(welt)
    beginn = time.time()
    for _ in range(4):
        _stop(welt, "3", sync="0")  # fordert ab der zweiten Runde den Stand neu an
        sichere_stand(welt)
        _stop(welt, "3", sync="0")
        hook(welt, "prompt", {"prompt": MELDUNG, "session_id": SID})
        time.sleep(0.4)
    k._warte_auf(lambda: welt.sends())
    assert len(welt.sends()) == 1 and time.time() - beginn < 5.5, welt.log_text()


def test_background_ends_first_fresh_stand_then_clears_once(welt):
    """Der Stand von vor dem Warten kennt das Ergebnis nicht: neu anfordern, dann leeren."""
    _bereit(welt)
    _stop(welt, "1.5", sync="0")
    hook(welt, "prompt", {"prompt": MELDUNG, "session_id": SID})
    assert _block(_stop(welt, "1.5", background_tasks=[])) is not None
    assert welt.tasten() == [], welt.hc_args()
    sichere_stand(welt)
    _stop(welt, "1.5", background_tasks=[])
    time.sleep(2.5)
    assert len(welt.sends()) == 1 and welt.hc_args().count(CLEAR_KEYS) == 1, welt.log_text()


def test_session_working_at_deadline_is_left_alone(welt):
    welt.plan(state=["working"])
    _bereit(welt)
    _stop(welt, "0.3")
    assert welt.tasten() == [], welt.hc_args()
    assert "Warter" in welt.log_text(), welt.log_text()


# Echter Betrieb (Probe 01.01.2027): mit laufendem Hintergrundbefehl meldet die ruhende
# Sitzung nie done/idle, sondern working mit dieser Meldung.
STILL = "1 shell still running"


def _nur_hintergrund(welt, **kw):
    welt.plan(**{"state": ["working"], "app": "claude-code", "msg": STILL, **kw})


@pytest.mark.parametrize("msg", [STILL, "2 shells still running",
                                 "1 shell, 1 local agent still running"])
def test_turn_over_with_background_counts_as_resting(welt, msg):
    _nur_hintergrund(welt, msg=msg)
    _bereit(welt)
    _stop(welt, "0.3")
    assert len(welt.sends()) == 1 and welt.hc_args().count(ENTER_KEYS) == 1, welt.log_text()


def test_leitstand_clears_while_background_runs(welt):
    _nur_hintergrund(welt, labels=k.LEITSTAND)
    _bereit(welt)
    _stop(welt, "1800")
    assert len(welt.sends()) == 1, welt.log_text()


@pytest.mark.parametrize("msg", [None, "Reading core/hooks/herdr_kontext.py"])
def test_leitstand_running_turn_is_never_interrupted(welt, msg):
    """#1705: Hintergrund läuft und der Zug arbeitet (Meldungen aus der Probe 01.01.2027)."""
    _nur_hintergrund(welt, labels=k.LEITSTAND, msg=msg)
    _bereit(welt)
    _stop(welt, "1800")
    assert welt.tasten() == [] and "Frist bis done/idle abgelaufen" in welt.log_text(), welt.hc_args()


@pytest.mark.parametrize("plan", [{"msg": "prüft, ob der Dienst still running ist"},
                                  {"msg": None}, {"app": "openspec"}, {"state": ["blocked"]}])
def test_other_working_states_are_left_alone(welt, plan):
    _nur_hintergrund(welt, **plan)
    _bereit(welt)
    _stop(welt, "0.3")
    assert welt.tasten() == [], welt.hc_args()


def test_work_during_wait_needs_fresh_stand(welt):
    """Gegenprüfung F002: eine Zwischenmeldung löste echte Arbeit aus, der alte Stand kennt sie nicht."""
    _bereit(welt)
    _stop(welt, "1", sync="0")
    hook(welt, "prompt", {"prompt": MELDUNG, "session_id": SID})
    assert _block(_stop(welt, "1", sync="0")) is not None
    time.sleep(2)
    assert welt.tasten() == [], welt.hc_args()


def test_manual_clear_cancels_waiter(welt):
    """Gegenprüfung F001: nach /clear von Hand gehört das Terminal einer neuen Sitzung."""
    _bereit(welt)
    _stop(welt, "1", sync="0")
    hook(welt, "start", {"source": "clear", "session_id": k.SID2})
    time.sleep(2)
    assert welt.tasten() == [], welt.hc_args()


def test_short_status_failure_at_deadline_is_retried(welt):
    """Gegenprüfung F003: ein einzelner Fehlschlag darf nicht wieder für immer hängen lassen."""
    welt.plan(state=["unbekannt", "unbekannt", "unbekannt", "done"])
    _bereit(welt)
    _stop(welt, "0.3")
    assert len(welt.sends()) == 1, welt.log_text()


# --- Neuladen und Helfer schliessen sich aus -------------------------------------------

def _tipp_sperre(home, term):
    p = home / ".claude" / "openspec-kontext" / f"{term}.tippen.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    return open(p, "a")


def test_reload_skips_terminal_with_running_helper_and_catches_up(world):
    pr._reload_world(world)
    world.sessions({"w1:p1": 101})
    with _tipp_sperre(world.home, "w1_p1") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        pr.ok(world.run("reload"))
        assert world.run_panes() == []
        assert world.read_state()["pending"] is True
    pr.ok(world.run("reload"))
    assert world.run_panes() == ["w1:p1"]


def test_helper_waits_until_reload_has_finished_typing(welt):
    _bereit(welt)
    with _tipp_sperre(welt.home, TERM) as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        hook(welt, "stop", stop_payload(welt), env=welt.env(OPENSPEC_KONTEXT_SYNC="0"))
        time.sleep(1)
        assert welt.tasten() == [], welt.hc_args()
    k._warte_auf(lambda: len(welt.sends()) == 1)
    assert len(welt.sends()) == 1, welt.log_text()
