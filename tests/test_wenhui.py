# -*- coding: utf-8 -*-
"""问讳单测：指令受理、fail-closed、只讳不毁、留痕与清点。"""

import pytest

from wenhui_memgate import (
    DIRECTIVE_FORGET,
    DIRECTIVE_INCOGNITO,
    DIRECTIVE_RECORD,
    DIRECTIVE_WITHHOLD,
    HuiLedger,
    WenhuiGate,
)


@pytest.fixture()
def gate():
    return WenhuiGate()


def test_record_stores_and_retrieves(gate):
    r = gate.admit("a", "v1", directive=DIRECTIVE_RECORD)
    assert r == {"ok": True, "key": "a", "action": "stored"}
    out = gate.retrieve("a")
    assert out["found"] is True and out["value"] == "v1"


def test_incognito_never_stored(gate):
    gate.admit("s", "x", directive=DIRECTIVE_INCOGNITO)
    out = gate.retrieve("s")
    assert out["found"] is False and out["reason"] == "never_written"
    assert gate.ask("s")["status"] == "none"


def test_withhold_and_release(gate):
    gate.admit("d", "v", directive=DIRECTIVE_WITHHOLD)
    assert gate.retrieve("d")["reason"] == "held"
    assert gate.ask("d")["status"] == "held"
    assert gate.release("d")["ok"] is True
    assert gate.retrieve("d")["found"] is True


def test_release_not_held(gate):
    r = gate.release("nope")
    assert r["ok"] is False and r["reason"] == "not_held"


def test_forget_removes_from_view_not_destroyed(gate):
    gate.admit("f", "v", directive=DIRECTIVE_RECORD)
    assert gate.forget("f", reason="u")["ok"] is True
    assert gate.retrieve("f") == {"ok": True, "found": False, "key": "f", "reason": "forgotten"}
    assert gate.ask("f")["status"] == "forgotten"


def test_forget_held_item(gate):
    gate.admit("h", "v", directive=DIRECTIVE_WITHHOLD)
    assert gate.forget("h")["ok"] is True
    assert gate.ask("h")["status"] == "forgotten"


def test_forget_nothing(gate):
    r = gate.forget("ghost")
    assert r["ok"] is False and r["reason"] == "nothing_to_forget"


def test_unknown_directive_fail_closed(gate):
    r = gate.admit("u", "v", directive="whatever")
    assert r["ok"] is False and r["reason"] == "unknown_directive"
    assert gate.ask("u")["status"] == "none"


def test_revoke_hook_fires_and_survives_error():
    fired = []
    g = WenhuiGate(revoke_hook=lambda k, r: (_ for _ in ()).throw(RuntimeError("boom")))
    g.admit("k", "v", directive=DIRECTIVE_RECORD)
    res = g.forget("k", reason="hook")
    assert res["ok"] is True
    assert g.retrieve("k")["reason"] == "forgotten"

    g2 = WenhuiGate(revoke_hook=lambda k, r: fired.append(k))
    g2.admit("k", "v", directive=DIRECTIVE_RECORD)
    g2.forget("k")
    assert fired == ["k"]


def test_rerecord_after_forget_resurrects(gate):
    gate.admit("r", "v1", directive=DIRECTIVE_RECORD)
    gate.forget("r")
    gate.admit("r", "v2", directive=DIRECTIVE_RECORD)
    assert gate.retrieve("r")["value"] == "v2"
    assert gate.ask("r")["status"] == "stored"


def test_audit_and_roster(gate):
    gate.admit("a", "v", directive=DIRECTIVE_RECORD)
    gate.admit("b", "v", directive=DIRECTIVE_INCOGNITO)
    gate.admit("c", "v", directive=DIRECTIVE_WITHHOLD)
    gate.forget("a")
    gate.retrieve("c")
    audit = gate.audit_log()
    assert [x["op"] for x in audit][:4] == ["admit", "admit", "admit", "forget"]
    assert audit[1]["action"] == "not_stored"
    roster = gate.roster()
    assert roster["stored"] == 0 and roster["held"] == 1 and roster["forgotten"] == 1
    assert roster["ledger"]["refused"] == 1


def test_ledger_append_only():
    led = HuiLedger()
    d1 = led.record("k", DIRECTIVE_RECORD, "stored")
    d2 = led.record("k", DIRECTIVE_FORGET, "forgotten")
    assert d2["seq"] > d1["seq"]
    assert led.latest("k")["directive"] == DIRECTIVE_FORGET
    assert len(led.entries()) == 2
