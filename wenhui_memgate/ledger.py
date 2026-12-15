# -*- coding: utf-8 -*-
"""问讳 · 讳单正本。

《礼记·曲礼》：「入境而问禁，入国而问俗，入门而问讳。」
主家讳忌，客先问之：入讳者不书，缓书者待启，削版者除名不毁版。
讳单只增不改：每道指令逐条留痕，何时下讳、为何下讳，随时可查。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# 三类用户记忆控制指令（写入/存储侧）
DIRECTIVE_RECORD = "record"   # 直书：正常入存
DIRECTIVE_INCOGNITO = "incognito"  # 讳名：不入存，落笔前即拒
DIRECTIVE_WITHHOLD = "withhold"    # 缓书：入暂存区，不参与取用，凭启复
DIRECTIVE_FORGET = "forget"        # 削版：已存者除名不毁，取用视图不再出

_STATUS_STORED = "stored"
_STATUS_HELD = "held"
_STATUS_FORGOTTEN = "forgotten"


class HuiEntry:
    """讳单一条：一次写入指令的受理记录。"""

    __slots__ = ("key", "directive", "status", "reason", "seq", "meta")

    def __init__(self, key: str, directive: str, status: str, reason: str, seq: int, meta: Optional[Dict[str, Any]]) -> None:
        self.key = key
        self.directive = directive
        self.status = status
        self.reason = reason
        self.seq = seq
        self.meta = meta or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "directive": self.directive,
            "status": self.status,
            "reason": self.reason,
            "seq": self.seq,
            "meta": dict(self.meta),
        }


class HuiLedger:
    """讳单正本：逐令留痕，只增不改。

    纪律：只讳不毁——削版（forget）只改状态、不物理删除原文；
    未识指令不受理（fail-closed），照单留痕。
    """

    def __init__(self) -> None:
        self._entries: List[HuiEntry] = []
        self._seq = 0

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def record(self, key: str, directive: str, status: str, reason: str = "", meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        entry = HuiEntry(key, directive, status, reason, self._next_seq(), meta)
        self._entries.append(entry)
        return entry.to_dict()

    def entries(self) -> List[Dict[str, Any]]:
        return [e.to_dict() for e in self._entries]

    def latest(self, key: str) -> Optional[Dict[str, Any]]:
        """查某键最近一道指令；无记录返回 None。"""
        for entry in reversed(self._entries):
            if entry.key == key:
                return entry.to_dict()
        return None

    def roster(self) -> Dict[str, int]:
        """讳籍清点：总令数 / 在存 / 缓书 / 已削。"""
        counts = {"total": len(self._entries), "stored": 0, "held": 0, "forgotten": 0, "refused": 0}
        for e in self._entries:
            if e.status == _STATUS_STORED:
                counts["stored"] += 1
            elif e.status == _STATUS_HELD:
                counts["held"] += 1
            elif e.status == _STATUS_FORGOTTEN:
                counts["forgotten"] += 1
            else:
                counts["refused"] += 1
        return counts
