# -*- coding: utf-8 -*-
"""问讳 · 记忆控制指令闸门（wenhui-memgate）。

from wenhui_memgate import HuiLedger, WenhuiGate
"""

from .gate import WenhuiGate
from .ledger import (
    DIRECTIVE_FORGET,
    DIRECTIVE_INCOGNITO,
    DIRECTIVE_RECORD,
    DIRECTIVE_WITHHOLD,
    HuiEntry,
    HuiLedger,
)

__version__ = "0.1.0"

__all__ = [
    "WenhuiGate",
    "HuiLedger",
    "HuiEntry",
    "DIRECTIVE_RECORD",
    "DIRECTIVE_INCOGNITO",
    "DIRECTIVE_WITHHOLD",
    "DIRECTIVE_FORGET",
    "__version__",
]
