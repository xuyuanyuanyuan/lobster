# CODEBUDDY.md — 金融小龙虾 Agent 项目说明

> 本文件是"金融小龙虾 Agent"的项目说明、架构文档和 AI 开发规则的统一源头。
> 所有参与本项目开发的 AI 助手（CodeBuddy / WorkBuddy）必须在每次会话开始时读取本文件。
> 修改本文件前须告知用户并记录原因。

---

## 1. 项目目标

**金融小龙虾 Agent** 是一个以大语言模型（LLM）为综合决策引擎的量化交易研究框架。

### 核心目标
- 以 LLM 作为"大脑"，整合行情数据、技术指标、风险约束，输出结构化交易信号
- 在**纯模拟盘环境**下验证策略逻辑，不连接任何真实交易账户
- 通过微信推送让用户实时了解 Agent 的决策过程和模拟持仓状态
- 建立可扩展的模块化架构，为未来（有监督的）真实交易预留接口

### 当前阶段约束（Phase 1）
- ✅ 仅允许模拟盘（`PAPER_TRADE_ONLY = True`，硬编码保护）
- ✅ 不连接任何真实券商 / 交易所 API
- ✅ 不进行任何实际资金操作
- ❌ 严禁绕过模拟盘限制，即使以"测试"为名也不行

---

## 2. 系统总架构

```
┌─────────────────────────────────────────────────────────────┐
│                     金融小龙虾 Agent                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │ data_pipeline│───▶│   decision   │───▶│    agents    │  │
│  │ 行情/新闻获取 │    │  策略/信号生成 │    │  LLM决策引擎  │  │
│  └──────────────┘    └──────────────┘    └──────┬───────┘  │
│                                                 │          │
│                            ┌────────────────────▼──────┐   │
│                            │          risk             │   │
│                            │   风控校验 / 熔断保护       │   │
│                            └────────────────────┬──────┘   │
│                                                 │          │
│  ┌──────────────┐    ┌──────────────┐    ┌──────▼───────┐  │
│  │     push     │◀───│    skills    │◀───│  execution   │  │
│  │   微信推送    │    │  交易Skill接口 │    │   模拟撮合引擎  │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│                    alpha_core（底层量化内核）                  │
│   DataService | Indicators | StrategyBase | RiskManager     │
│   LLMStrategySelector | SimulatedOrderExecutor              │
└─────────────────────────────────────────────────────────────┘
```

### 数据流向（一次完整决策循环）

```
1. data_pipeline  → 获取行情/新闻/财报数据 → 写入本地 SQLite
2. decision       → 读取数据 → 计算技术指标 → 生成候选信号
3. agents         → 调用 LLM → 综合判断 → 输出结构化决策
4. risk           → 校验决策 → 检查仓位上限/日亏损熔断
5. skills         → 路由到模拟盘 execution → 执行虚拟订单
6. push           → 推送决策摘要到微信
```

---

## 3. 六个核心模块

### 3.1 data_pipeline（信息获取模块）
**职责**：获取外部数据，清洗后存入本地数据库
- 数据源：`akshare`（A 股行情、财报、新闻）
- 输出格式：SQLite 数据库（兼容 alpha_core DataService schema）
- 关键文件：`lobster_app/data_pipeline/fetcher.py`
- **注意**：只读取数据，不产生任何交易指令

### 3.2 decision（策略分析模块）
**职责**：将原始数据转化为结构化交易信号
- 技术指标计算（复用 `alpha_core/alpha_arena/strategies/indicators.py`）
- 策略信号生成（基于 `StrategySignal` / `SignalType` 标准格式）
- 关键文件：`lobster_app/decision/signal_engine.py`
- 输出：`StrategySignal` 对象列表，含置信度和理由

### 3.3 agents（LLM 决策引擎）
**职责**：以 LLM 为核心，综合所有信号，输出最终决策
- 输入：技术信号 + 持仓状态 + 风险约束 + 市场摘要
- 输出：结构化 JSON（动作/标的/数量/理由/置信度）
- Prompt 模板：`lobster_app/prompts/system_prompt.txt`
- 关键文件：`lobster_app/agents/lobster_agent.py`
- **约束**：LLM 输出必须经过 Pydantic 结构校验后才能传递给 risk 模块

### 3.4 risk（安全风控模块）
**职责**：在执行前对所有决策进行安全校验
- 仓位上限：单只标的不超过总资产 20%
- 日亏损熔断：当日亏损超过 3% 自动停止交易
- 模拟盘保护：强制检查 `PAPER_TRADE_ONLY` 标志
- 关键文件：`lobster_app/risk/safety_guard.py`
- **规则**：风控拒绝 → 必须记录日志 → 禁止强制绕过

### 3.5 execution（模拟盘执行模块）
**职责**：在虚拟环境中执行订单，维护模拟账户状态
- 初始资金：100,000 元（可配置）
- 支持：市价单 / 限价单 / 撤单 / 账户快照
- 持久化：SQLite（兼容 alpha_core SimulatedOrderExecutor）
- 关键文件：`lobster_app/execution/paper_account.py`
- **绝对禁止**：此模块内不得出现任何真实 broker 连接代码

### 3.6 push（微信推送模块）
**职责**：将决策结果、持仓变化、异常告警推送到微信
- 推送渠道：WxPusher（免费） 或 企业微信 Webhook
- 推送时机：每次决策完成后 / 风控熔断时 / 异常停止时
- 关键文件：`lobster_app/push/pusher.py`
- **注意**：推送失败不能阻塞主流程，需降级静默处理

---

## 4. alpha_core 与 lobster_app 职责边界

```
┌──────────────────────────────────────────────────────┐
│                    alpha_core/                        │
│                                                      │
│  • 底层量化能力内核，来自外部仓库                         │
│  • 禁止在此目录直接写业务逻辑                             │
│  • 只通过 alpha_core_path.py 注册路径后 import 使用      │
│  • 可复用模块：                                        │
│    - DataService（行情读取）                           │
│    - indicators.py（技术指标库）                       │
│    - LLMStrategySelector（LLM选策略）                  │
│    - RiskManager（风控规则）                           │
│    - SimulatedOrderExecutor（模拟撮合）                │
│    - SignalType / StrategySignal（信号标准格式）         │
└──────────────────────────────────────────────────────┘
                          ↑ 只允许 import，不允许修改
┌──────────────────────────────────────────────────────┐
│                    lobster_app/                       │
│                                                      │
│  • 龙虾 Agent 的全部业务逻辑                            │
│  • 基于 alpha_core 能力进行 A 股适配和业务封装           │
│  • 所有新功能代码必须写在此目录下                         │
│  • 可以继承 alpha_core 类，但必须在 lobster_app 内实现   │
└──────────────────────────────────────────────────────┘
```

### 适配注意事项（A 股 vs 加密货币）

| 差异点 | alpha_core（加密） | lobster_app（A 股）适配 |
|--------|------------------|----------------------|
| 时间框架 | `"1h"`, `"4h"` | `"daily"`, `"60min"` |
| 杠杆 | 支持杠杆 | 不支持杠杆 |
| 资金费率 | 有 | 无（删除/忽略） |
| 交易时段 | 7×24h | 工作日 9:30–15:00 |
| 数据库路径 | 相对路径 | 必须使用绝对路径 |
| 数字精度 | BTC 8位小数 | 人民币 2位小数 |

---

## 5. 开发优先级（六步路线图）

```
Phase 1 ✅ 完成  骨架搭建 + alpha_core 接入 + 导入验证
Phase 2 🔜 当前  data_pipeline：akshare 获取 A 股行情 → SQLite
Phase 3          decision：技术指标计算 + StrategySignal 信号生成
Phase 4          risk：SafetyGuard 完整校验链路联调
Phase 5          execution：SimulatedOrderExecutor 完整模拟盘循环
Phase 6          push：微信推送 + 完整端到端测试
```

### 每个 Phase 的完成标准

| Phase | 完成标准 |
|-------|---------|
| 2 | `fetcher.py` 能获取指定股票近 30 天日线数据并存入 SQLite |
| 3 | `signal_engine.py` 能从 SQLite 读取数据，计算 RSI/MACD，输出 StrategySignal |
| 4 | SafetyGuard 能拒绝超仓/超亏损的信号，日志可查 |
| 5 | 完整跑通：获取数据 → 生成信号 → LLM决策 → 风控 → 模拟下单 → 账户快照 |
| 6 | 每次决策后自动推送微信消息，熔断时推送告警 |

---

## 6. 输出格式规范

### LLM 决策输出（必须符合此结构）

```json
{
  "action": "BUY | SELL | HOLD",
  "symbol": "600519.SH",
  "quantity": 100,
  "price_limit": null,
  "confidence": 0.75,
  "reasoning": "RSI 超卖 + MACD 金叉，建议轻仓买入",
  "risk_level": "LOW | MEDIUM | HIGH",
  "stop_loss": 0.05
}
```

### 日志记录规范（每次决策必须包含）

```json
{
  "timestamp": "2026-03-28T13:30:00+08:00",
  "event_type": "DECISION | EXECUTION | RISK_BLOCK | ERROR",
  "symbol": "600519.SH",
  "signal_source": "LLMStrategySelector",
  "action_taken": "BUY",
  "result": "SUCCESS | BLOCKED | ERROR",
  "account_snapshot": {"cash": 95000, "total_assets": 102000},
  "reason": "信号说明或拒绝原因"
}
```

---

## 7. 风险要求（绝对红线）

### 7.1 模拟盘保护
```python
# 此常量必须在每次 execution 调用前检查，不得修改
PAPER_TRADE_ONLY = True  # ← 硬编码，不读取环境变量

def _check_paper_trade():
    if not PAPER_TRADE_ONLY:
        raise RuntimeError("真实交易未授权！系统已停止。")
```

### 7.2 异常处理规则

| 异常类型 | 处理方式 |
|---------|---------|
| LLM 调用失败 | 停止本轮决策，记录日志，推送告警，等待下轮 |
| 数据获取失败 | 使用缓存数据，记录告警，若无缓存则跳过 |
| 风控拒绝 | 记录拒绝原因，不强制执行，推送通知 |
| 未知异常 | 立即停止所有操作，记录完整堆栈，推送紧急告警 |

### 7.3 日志强制要求
- 所有决策事件必须写入 `lobster_app/logs/` 后才能继续执行
- 日志写入失败必须阻塞执行（宁可不交易也不能无日志运行）
- 日志文件保留 90 天

---

## 8. 开发规范

### Python 技术规范
- **版本**：Python 3.10+
- **虚拟环境**：`D:\lobster_agent\.venv`，所有 pip install 必须在此环境内
- **代码风格**：PEP 8，公开函数必须有 docstring 和类型注解
- **日志库**：统一使用 `loguru`，禁止使用 `print` 输出业务信息

### 模块间调用规则
```
agents → 只能调用 decision / risk / skills 的公开接口
skills → 只能路由到 execution，不直接操作账户
risk   → 必须在 skills 调用前执行，返回 True/False
execution → 只实现模拟盘，真实 broker 类留空或抛 NotImplementedError
```

### 禁止事项清单
1. ❌ 禁止在 `alpha_core/` 下写任何业务逻辑（只允许 import）
2. ❌ 禁止将真实 API Key 硬编码写入代码
3. ❌ 禁止修改 `PAPER_TRADE_ONLY = True`
4. ❌ 禁止实现任何真实券商 / 交易所连接代码
5. ❌ 禁止删除或绕过 `risk/safety_guard.py` 的安全校验
6. ❌ 禁止静默吞掉异常（未经记录的 `except: pass`）
7. ❌ 禁止在 `.env` 文件外存储任何密钥

---

## 9. 目录职责速查

```
D:\lobster_agent\
├── alpha_core/          ← 📦 外部量化内核（只读 import，禁止修改）
│   └── alpha_arena/     ← 复制自 kaifa_wenjian-25-1217 仓库
├── lobster_app/
│   ├── agents/          ← 🧠 LLM 主 Agent（感知→决策→下发指令）
│   ├── data_pipeline/   ← 📡 行情/新闻/财报 数据获取与清洗
│   ├── skills/          ← 🛠  统一交易 Skill 接口（买/卖/查仓/撤单）
│   ├── decision/        ← 📊 策略逻辑、技术指标、信号生成
│   ├── risk/            ← 🛡  风控校验、仓位上限、日亏损熔断
│   ├── execution/       ← 💻 模拟盘执行引擎（PaperAccount）
│   ├── push/            ← 📱 微信推送（WxPusher / 企业微信 Webhook）
│   ├── logs/            ← 📝 运行日志（.gitignore 忽略）
│   ├── configs/         ← ⚙️  .env / 配置文件（密钥不提交）
│   └── prompts/         ← 💬 LLM Prompt 模板（.txt / .jinja2）
├── alpha_core_path.py   ← 路径注册工具（将 alpha_core 加入 sys.path）
├── main.py              ← 项目入口
├── requirements.txt     ← 依赖清单
├── .venv/               ← 独立虚拟环境（.gitignore 忽略）
└── CODEBUDDY.md         ← 📌 本文件（AI 开发规则 + 项目说明）
```

---

## 10. 快速启动

```powershell
# 1. 激活虚拟环境
D:\lobster_agent\.venv\Scripts\Activate.ps1

# 2. 运行骨架（当前阶段）
python D:\lobster_agent\main.py

# 3. 运行特定模块测试（Phase 2 完成后）
python -m lobster_app.data_pipeline.fetcher --symbol 600519 --days 30
```

---

*本文件最后更新：2026-03-28 | 维护者：CodeBuddy / WorkBuddy AI 助手*
*每次新会话开始时，AI 助手应首先读取本文件以恢复项目上下文。*
