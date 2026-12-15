# -*- coding: utf-8 -*-
"""问讳 · 记忆控制指令闸门 —— MCP stdio 服务（FastMCP）。

工具：admit_memory（落笔问讳）/ forget_memory（削版）/ release_memory（启复）
/ retrieve_memory（取用）/ hui_roster（讳籍清点）/ audit_log（逐令留痕）。

运行：wenhui-mcp-server  或  python wenhui_mcp_server.py
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

from wenhui_memgate import WenhuiGate

mcp = FastMCP("wenhui-memgate")

_gate = WenhuiGate()


@mcp.tool()
def admit_memory(key: str, value: Any, directive: str = "record", meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """落笔先问讳：按用户指令受理一次写入。record 直书入存 / incognito 讳名不入存 /
    withhold 缓书入暂存 / forget 对已存者削版。未识指令拒绝（fail-closed）。"""
    return _gate.admit(key, value, directive=directive, meta=meta)


@mcp.tool()
def forget_memory(key: str, reason: str = "") -> Dict[str, Any]:
    """削版：用户遗忘指令。除名不毁，取用视图不再出；无物可削时 ok=false 附 reason。"""
    return _gate.forget(key, reason=reason)


@mcp.tool()
def release_memory(key: str) -> Dict[str, Any]:
    """启复：缓书者凭启入存。非缓书状态时 ok=false 附 reason=not_held。"""
    return _gate.release(key)


@mcp.tool()
def retrieve_memory(key: str) -> Dict[str, Any]:
    """取用：经讳单核验后出值。讳名/削版/缓书均不出值，found=false 附 reason。"""
    return _gate.retrieve(key)


@mcp.tool()
def hui_roster() -> Dict[str, Any]:
    """讳籍清点：在存 / 缓书 / 已削 / 指令账目。"""
    return {"ok": True, "roster": _gate.roster()}


@mcp.tool()
def audit_log() -> Dict[str, Any]:
    """逐令留痕：闸门每次受理的按序记录。"""
    return {"ok": True, "audit": _gate.audit_log()}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
