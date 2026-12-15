# -*- coding: utf-8 -*-
"""问讳 selftest：11 项纪律逐项自检，全过打 PASS。"""

from wenhui_memgate import (
    DIRECTIVE_INCOGNITO,
    DIRECTIVE_RECORD,
    DIRECTIVE_WITHHOLD,
    HuiLedger,
    WenhuiGate,
)

RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond)))


g = WenhuiGate()

# 1 讳名不入存：incognito 内容不落存储
r1 = g.admit("secret-1", "不能记的内容", directive=DIRECTIVE_INCOGNITO)
check("incognito 不入存", r1["ok"] and r1["action"] == "not_stored" and g.retrieve("secret-1")["reason"] == "never_written")

# 2 直书入存
r2 = g.admit("note-1", "普通记录", directive=DIRECTIVE_RECORD)
check("record 直书入存", r2["ok"] and r2["action"] == "stored" and g.retrieve("note-1")["found"] is True)

# 3 缓书：入暂存不参与取用
r3 = g.admit("draft-1", "待启的内容", directive=DIRECTIVE_WITHHOLD)
check("withhold 缓书不取用", r3["ok"] and r3["action"] == "held" and g.retrieve("draft-1")["reason"] == "held")

# 4 启复：缓书凭启入存
r4 = g.release("draft-1")
check("release 启复入存", r4["ok"] and g.retrieve("draft-1")["found"] is True)

# 5 削版：除名不毁，取用不再出
g.admit("fact-1", "需要遗忘的", directive=DIRECTIVE_RECORD)
r5 = g.forget("fact-1", reason="用户指令")
check("forget 削版不出值", r5["ok"] and g.retrieve("fact-1")["reason"] == "forgotten")

# 6 只讳不毁：削版后原文封存可由有权方回查（ask 状态 + 讳单留痕）
check("只讳不毁（状态可查）", g.ask("fact-1")["status"] == "forgotten")

# 7 未识指令 fail-closed
r7 = g.admit("x-1", "v", directive="auto_decide")
check("未识指令 fail-closed", r7["ok"] is False and r7["reason"] == "unknown_directive")

# 8 无物可削：ok=False 附 reason，照单留痕
r8 = g.forget("never-there")
check("无物可削报 nothing_to_forget", r8["ok"] is False and r8["reason"] == "nothing_to_forget")

# 9 逐令留痕：拒绝也留痕，按序可查
ops = [a["op"] for a in g.audit_log()]
check("逐令留痕含拒绝", "admit" in ops and len(ops) >= 8)

# 10 讳籍清点口径正确
roster = g.roster()
check("讳籍清点", roster["stored"] == 2 and roster["forgotten"] == 1 and roster["ledger"]["refused"] >= 2)

# 11 削版联动 hook：revoke_hook 被调用（对接生死簿形态）
fired = []
g2 = WenhuiGate(ledger=HuiLedger(), revoke_hook=lambda k, r: fired.append((k, r)))
g2.admit("k1", "v1", directive=DIRECTIVE_RECORD)
g2.forget("k1", reason="联动测试")
check("revoke_hook 联动触发", fired == [("k1", "联动测试")] and g2.retrieve("k1")["reason"] == "forgotten")

if __name__ == "__main__":
    failed = [n for n, ok in RESULTS if not ok]
    for n, ok in RESULTS:
        print(("PASS" if ok else "FAIL"), n)
    print("selftest: %d/%d passed" % (len(RESULTS) - len(failed), len(RESULTS)))
    raise SystemExit(1 if failed else 0)
