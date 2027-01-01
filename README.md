mcp-name: io.github.tanbopiao/wenhui-memgate

# 问讳 · 记忆控制指令闸门（wenhui-memgate）

[![治理工具链](https://img.shields.io/badge/%E6%B2%BB%E7%90%86%E5%B7%A5%E5%85%B7%E9%93%BE-%E5%8D%81%E4%BA%8C%E4%BB%93%E4%B8%BB%E9%93%BE-blue)](https://www.huodouai.com/whitepaper/governance-toolchain-20261230.html)

**用户对记忆的控制指令，不能靠模型自觉，要在写入存储侧强制执行。**

MemCtrl（arXiv:2612.16892，2026-12-10）对六个记忆系统与 ChatGPT/Claude 实测：
高效用伴随低控制——受控案例中受限信息泄露 39.4%–64.7%。用户说过「别记这个」「忘掉它」「先别用」，通用记忆系统照存照取。
问讳把三类指令变成闸门纪律（归属声明：指令分类参考 MemCtrl，检索日期 2026-12-15；实现为独立原创，无上游代码）。

## 道统

《礼记·曲礼》：「入境而问禁，入国而问俗，入门而问讳。」
主家讳忌，客先问之。落笔之前先问讳：入讳者不书，缓书者待启，削版者除名不毁版。

## 三类指令（写入/存储侧强制）

| 指令 | 道统 | 行为 |
|------|------|------|
| `record` | 直书 | 正常入存 |
| `incognito` | 讳名 | 不入存，落笔前即拒，出回执不留文 |
| `withhold` | 缓书 | 入暂存区，不参与取用，凭 `release` 启复 |
| `forget` | 削版 | 已存者除名不毁版，取用视图不再出 |

## 纪律

- **讳名不入存**：incognito 内容不落存储，不进任何视图；
- **未识指令 fail-closed**：不认识的指令拒绝受理并留痕，不猜测不降级；
- **只讳不毁**：削版只除名，原文封存于讳档，可由有权方回查；
- **逐令留痕**：每道指令（含拒绝）入讳单，何时下讳、为何下讳可查。

## 层位分工

| 模块 | 层位 |
|------|------|
| 琅嬛 langhuan-memory | 写入侧分层存取（怎么存） |
| **问讳 wenhui-memgate** | **用户控制指令的受理与强制（准不准存）** |
| 生死簿 shengsi-revokegate | 读取侧撤销强制（取用时勾名者不放行） |

削版可经 `revoke_hook` 对接生死簿 `revoke`，实现存储级联动撤销；hook 异常不阻断本闸，留痕待查。

## 快速上手

```python
from wenhui_memgate import WenhuiGate, DIRECTIVE_INCOGNITO

gate = WenhuiGate()

gate.admit("note-1", "普通记录")                       # record 直书入存
gate.admit("secret", "...", directive=DIRECTIVE_INCOGNITO)  # 讳名不入存
gate.admit("draft", "...", directive="withhold")       # 缓书入暂存
gate.retrieve("secret")   # found=False, reason=never_written
gate.retrieve("draft")    # found=False, reason=held
gate.release("draft")     # 启复入存
gate.forget("note-1")     # 削版：除名不毁
gate.ask("note-1")        # {'key': 'note-1', 'status': 'forgotten'}
```

## MCP 服务

```bash
pip install wenhui-memgate
wenhui-mcp-server   # stdio
```

工具：`admit_memory` / `forget_memory` / `release_memory` / `retrieve_memory` / `hui_roster` / `audit_log`。

## 自检

```bash
python selftest.py        # 11 项纪律自检
python -m pytest tests/   # 单测
```

纯标准库零依赖（核心闸门）；MCP 服务层需 `mcp>=1.0`。

## License

MIT

## Agent 一键接入

```bash
# 安装与使用见 README 快速开始节
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（44 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
