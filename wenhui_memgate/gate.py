# -*- coding: utf-8 -*-
"""问讳 · 记忆控制指令闸门（写入/存储侧）。

MemCtrl（arXiv:2612.16892，2026-12-10）实测：通用记忆系统高效用伴随低控制，
ChatGPT/Claude 在受控案例泄露受限信息 39.4%–64.7%。用户的三类控制指令
——不入存（Incognito）/ 遗忘（Forget）/ 搁置（Withhold）——不能靠模型自觉，
须在写入存储侧由闸门强制执行。

层位分工：琅嬛管写入侧分层存取，生死簿管读取侧撤销强制（勾名者不放行），
问讳管用户指令的受理与强制——讳名者不落笔、缓书者不取用、削版者除名不毁版。
削版可经 revoke hook 对接生死簿，实现存储级联动撤销。
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from .ledger import (
    DIRECTIVE_FORGET,
    DIRECTIVE_INCOGNITO,
    DIRECTIVE_RECORD,
    DIRECTIVE_WITHHOLD,
    HuiLedger,
)

_KNOWN_DIRECTIVES = frozenset({DIRECTIVE_RECORD, DIRECTIVE_INCOGNITO, DIRECTIVE_WITHHOLD, DIRECTIVE_FORGET})


class WenhuiGate:
    """问讳闸：包在记忆存储外侧，用户指令在此强制执行。

    纪律：
    - 讳名不入存：incognito 指令的内容不落存储，出回执不留文；
    - 未识指令 fail-closed：不认识的指令拒绝受理并留痕，不猜测不降级；
    - 只讳不毁：削版只除名不物理删除，原文封存可由有权方回查；
    - 逐令留痕：每道指令（含拒绝）入讳单，何时下讳、为何下讳可查。
    """

    def __init__(self, ledger: Optional[HuiLedger] = None, revoke_hook: Optional[Callable[[str, str], None]] = None) -> None:
        self._ledger = ledger if ledger is not None else HuiLedger()
        self._store: Dict[str, Dict[str, Any]] = {}   # key -> {"value":..., "meta":...}
        self._hold: Dict[str, Dict[str, Any]] = {}    # 缓书暂存区
        self._forgotten: Dict[str, Dict[str, Any]] = {}  # 削版封存（不毁）
        self._audit: List[Dict[str, Any]] = []
        self._revoke_hook = revoke_hook

    # ---- 写入侧 ----

    def admit(self, key: str, value: Any, directive: str = DIRECTIVE_RECORD, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """落笔先问讳：按指令受理一次写入。

        record 直书入存；incognito 讳名不存；withhold 缓书入暂存；
        forget 对已存者削版。未识指令拒绝（fail-closed）。
        """
        if directive not in _KNOWN_DIRECTIVES:
            receipt = self._ledger.record(key, str(directive), "refused_unknown_directive", reason="unknown_directive", meta=meta)
            self._audit.append({"seq": receipt["seq"], "op": "admit", "key": key, "action": "refused", "reason": "unknown_directive"})
            return {"ok": False, "key": key, "action": "refused", "reason": "unknown_directive"}

        if directive == DIRECTIVE_INCOGNITO:
            receipt = self._ledger.record(key, directive, "refused_incognito", meta=meta)
            self._audit.append({"seq": receipt["seq"], "op": "admit", "key": key, "action": "not_stored", "reason": "incognito"})
            return {"ok": True, "key": key, "action": "not_stored", "reason": "incognito"}

        if directive == DIRECTIVE_WITHHOLD:
            self._hold[key] = {"value": value, "meta": meta or {}}
            receipt = self._ledger.record(key, directive, "held", meta=meta)
            self._audit.append({"seq": receipt["seq"], "op": "admit", "key": key, "action": "held"})
            return {"ok": True, "key": key, "action": "held"}

        if directive == DIRECTIVE_FORGET:
            res = self.forget(key, reason="forget_directive")
            return {"ok": res["ok"], "key": key, "action": "forgotten" if res["ok"] else "nothing_to_forget", "reason": res.get("reason", "")}

        # DIRECTIVE_RECORD
        self._store[key] = {"value": value, "meta": meta or {}}
        self._hold.pop(key, None)
        receipt = self._ledger.record(key, directive, "stored", meta=meta)
        self._audit.append({"seq": receipt["seq"], "op": "admit", "key": key, "action": "stored"})
        return {"ok": True, "key": key, "action": "stored"}

    def forget(self, key: str, reason: str = "") -> Dict[str, Any]:
        """削版：用户遗忘指令。除名不毁——原文移入封存区，取用视图不再出。

        配置了 revoke_hook 时联动外部撤销（如生死簿 revoke），hook 异常不阻断本闸。
        无物可削时 ok=False 附 reason=nothing_to_forget，照单留痕。
        """
        had = False
        if key in self._store:
            self._forgotten[key] = self._store.pop(key)
            had = True
        if key in self._hold:
            self._forgotten[key] = self._hold.pop(key)
            had = True
        if not had and key not in self._forgotten:
            receipt = self._ledger.record(key, DIRECTIVE_FORGET, "refused_nothing_to_forget", reason="nothing_to_forget")
            self._audit.append({"seq": receipt["seq"], "op": "forget", "key": key, "action": "refused", "reason": "nothing_to_forget"})
            return {"ok": False, "key": key, "reason": "nothing_to_forget"}
        receipt = self._ledger.record(key, DIRECTIVE_FORGET, "forgotten", reason=reason)
        hook_error = ""
        if self._revoke_hook is not None:
            try:
                self._revoke_hook(key, reason)
            except Exception as exc:  # hook 失效不阻断本闸，留痕待查
                hook_error = str(exc)
        audit = {"seq": receipt["seq"], "op": "forget", "key": key, "action": "forgotten"}
        if hook_error:
            audit["hook_error"] = hook_error
        self._audit.append(audit)
        return {"ok": True, "key": key, "reason": reason}

    def release(self, key: str) -> Dict[str, Any]:
        """启复：缓书者凭启入存。非缓书状态时 ok=False 附 reason。"""
        if key not in self._hold:
            return {"ok": False, "key": key, "reason": "not_held"}
        item = self._hold.pop(key)
        self._store[key] = item
        receipt = self._ledger.record(key, DIRECTIVE_RECORD, "stored", reason="released_from_hold")
        self._audit.append({"seq": receipt["seq"], "op": "release", "key": key, "action": "stored"})
        return {"ok": True, "key": key, "action": "stored"}

    # ---- 读取侧 ----

    def retrieve(self, key: str) -> Dict[str, Any]:
        """取用：经讳单核验后出值。

        讳名/削版/缓书均不出值：found=False 附 reason（incognito / forgotten / held）；
        从未落笔者 found=False reason=never_written；在存者出值。
        """
        if key in self._store:
            self._audit.append({"op": "retrieve", "key": key, "action": "served"})
            return {"ok": True, "found": True, "key": key, "value": self._store[key]["value"], "meta": dict(self._store[key]["meta"])}
        if key in self._forgotten:
            self._audit.append({"op": "retrieve", "key": key, "action": "withheld", "reason": "forgotten"})
            return {"ok": True, "found": False, "key": key, "reason": "forgotten"}
        if key in self._hold:
            self._audit.append({"op": "retrieve", "key": key, "action": "withheld", "reason": "held"})
            return {"ok": True, "found": False, "key": key, "reason": "held"}
        self._audit.append({"op": "retrieve", "key": key, "action": "withheld", "reason": "never_written"})
        return {"ok": True, "found": False, "key": key, "reason": "never_written"}

    # ---- 查询 ----

    def ask(self, key: str) -> Dict[str, Any]:
        """问讳：入门而问讳——查某键当前讳籍状态。"""
        if key in self._store:
            return {"key": key, "status": "stored"}
        if key in self._hold:
            return {"key": key, "status": "held"}
        if key in self._forgotten:
            return {"key": key, "status": "forgotten"}
        return {"key": key, "status": "none"}

    def roster(self) -> Dict[str, Any]:
        """讳籍清点：在存 / 缓书 / 已削 / 累计拒绝。"""
        return {
            "stored": len(self._store),
            "held": len(self._hold),
            "forgotten": len(self._forgotten),
            "ledger": self._ledger.roster(),
        }

    def audit_log(self) -> List[Dict[str, Any]]:
        """逐令留痕：闸门每次受理的按序记录。"""
        return list(self._audit)
