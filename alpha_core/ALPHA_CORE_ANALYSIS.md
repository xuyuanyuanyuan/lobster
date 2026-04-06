# alpha_core 接入分析报告

> 生成时间：2026-03-28  
> 来源仓库：https://github.com/luoxce/kaifa_wenjian-25-1217  
> 本地路径：`D:\lobster_agent\alpha_core\alpha_arena\`

---

## 一、目录结构总览

```
alpha_core/
└── alpha_arena/               ← 核心量化内核（只读，不修改）
    ├── config.py              ← 全局配置加载（Settings dataclass）
    ├── data/
    │   ├── data_service.py    ← ⭐ 统一行情读取层（SQLite）
    │   └── models.py          ← 数据模型：MarketSnapshot / FundingSnapshot
    ├── strategies/
    │   ├── base.py            ← ⭐ 策略基类 BaseStrategy
    │   ├── signals.py         ← ⭐ 信号模型 StrategySignal / SignalType
    │   ├── indicators.py      ← ⭐ 技术指标库（RSI/MACD/ADX/BB等）
    │   ├── registry.py        ← 策略注册表 StrategyLibrary
    │   ├── bollinger_range.py ← 布林带区间策略
    │   ├── breakout.py        ← 突破策略
    │   ├── ema_trend.py       ← EMA 趋势策略
    │   ├── funding_rate_arbitrage.py ← 资金费率套利
    │   ├── grid_trading.py    ← 网格交易
    │   ├── mean_reversion.py  ← 均值回归
    │   └── momentum.py        ← 动量策略
    ├── decision/
    │   ├── engine.py          ← ⭐ 决策引擎（数据→LLM选策略→持久化）
    │   ├── selector.py        ← ⭐ LLMStrategySelector（核心调度器）
    │   ├── llm_client.py      ← LLM 调用客户端（多 provider）
    │   ├── prompt_builder.py  ← ⭐ Prompt 构建器（含指标+策略）
    │   ├── portfolio_engine.py← 投资组合决策引擎
    │   ├── feedback.py        ← 历史决策反馈分析
    │   └── models.py          ← DecisionResult / LLMDecision 等数据模型
    ├── execution/
    │   ├── simulated_executor.py ← ⭐ 模拟撮合执行器（即时成交）
    │   ├── okx_executor.py    ← OKX 真实交易执行器（当前禁用）
    │   ├── base_executor.py   ← 执行器基类
    │   ├── allocator.py       ← 仓位分配器
    │   ├── lifecycle.py       ← 订单生命周期管理
    │   └── order_tracker.py   ← 订单追踪
    ├── risk/
    │   └── manager.py         ← ⭐ 风控规则引擎（MaxNotional/MaxLeverage/CircuitBreaker）
    ├── models/
    │   ├── order.py           ← Order 数据模型
    │   └── enums.py           ← OrderSide / OrderStatus / OrderType
    ├── db/                    ← SQLite 数据库连接和 schema
    ├── ingest/                ← OKX 行情数据采集（写入 SQLite）
    └── utils/                 ← 时间工具等
```

---

## 二、各模块能力评估

### 🟢 强烈推荐复用（核心价值）

| 模块 | 类/函数 | 价值说明 |
|------|---------|---------|
| `data/data_service.py` | `DataService` | 完整的 SQLite 行情读取层，支持 OHLCV/资金费率/最新价，龙虾可直接调用 |
| `strategies/signals.py` | `StrategySignal`, `SignalType` | 标准化信号数据结构，BUY/SELL/HOLD/CLOSE_LONG/CLOSE_SHORT |
| `strategies/indicators.py` | `rsi()`, `macd()`, `adx()`, `bollinger_bands()` 等 | 完整技术指标库，直接输入 DataFrame 返回指标值 |
| `strategies/base.py` | `BaseStrategy` | 策略基类，龙虾可继承扩展 A 股/期货策略 |
| `decision/selector.py` | `LLMStrategySelector` | LLM 调用 + 策略选择 + 安全校验完整实现，是整个决策链路的核心 |
| `decision/prompt_builder.py` | `PromptBuilder` | 结构化 Prompt 构建，含市场数据+技术指标+策略列表，可直接复用 |
| `risk/manager.py` | `RiskManager`, `MaxNotionalRule`, `CircuitBreakerRule` | 可插拔风控规则系统，龙虾 risk 模块可直接继承 |
| `execution/simulated_executor.py` | `SimulatedOrderExecutor` | 成熟的模拟撮合引擎，支持 SQLite 持久化订单/持仓/交易记录 |

### 🟡 按需使用

| 模块 | 说明 |
|------|------|
| `strategies/` 下各策略文件 | 针对 OKX 加密货币设计，A 股需修改信号生成逻辑，但框架可复用 |
| `decision/portfolio_engine.py` | 多标的组合决策，当前阶段暂不需要 |
| `decision/feedback.py` | 决策反馈分析（需要历史数据积累后使用） |
| `ingest/` | OKX 数据采集（A 股用 akshare 替代） |

### 🔴 不建议直接使用

| 模块 | 原因 |
|------|------|
| `execution/okx_executor.py` | 真实 OKX 交易，当前安全约束禁止 |
| `config.py` 中的 OKX 配置 | 直接依赖 OKX API，龙虾需要独立配置层 |

---

## 三、龙虾 Agent 如何调用 alpha_core

### 3.1 路径注册（已完成）

```python
# 在任何需要使用 alpha_arena 的文件顶部加入：
import alpha_core_path  # noqa  ← 自动注册 alpha_core 到 sys.path

from alpha_arena.data.data_service import DataService
from alpha_arena.strategies.signals import StrategySignal, SignalType
from alpha_arena.strategies.indicators import rsi, macd, bollinger_bands
from alpha_arena.risk.manager import RiskManager
from alpha_arena.execution.simulated_executor import SimulatedOrderExecutor
```

### 3.2 数据层适配

```
alpha_arena 使用 SQLite 存储行情数据。
龙虾 Agent 的 data_pipeline 负责将 akshare A 股数据写入相同 schema 的 SQLite，
然后通过 DataService 统一读取，两者解耦。
```

**对应关系：**
```
lobster_app/data_pipeline/fetcher.py   →  采集 A 股数据
    ↓ 写入 SQLite（market_data 表）
alpha_arena/data/data_service.py       →  统一读取接口
    ↓
lobster_app/decision/                  →  调用 DataService.get_candles()
```

### 3.3 策略层适配

```python
# lobster_app/decision/a_share_strategy.py（示例）
import alpha_core_path  # noqa
from alpha_arena.strategies.base import BaseStrategy
from alpha_arena.strategies.signals import StrategySignal, SignalType

class AShareMomentumStrategy(BaseStrategy):
    """A 股动量策略，继承 alpha_arena BaseStrategy。"""
    
    def generate_signal(self) -> StrategySignal:
        candles = self.get_candles()
        # 使用 alpha_arena 的技术指标
        from alpha_arena.strategies.indicators import rsi, macd
        ...
```

### 3.4 风控层适配

```python
# lobster_app/risk/safety_guard.py 可以直接复用
from alpha_arena.risk.manager import RiskManager, MaxNotionalRule, CircuitBreakerRule

class LobsterRiskManager:
    """龙虾风控：包裹 alpha_arena RiskManager，增加 A 股特有规则。"""
    
    def __init__(self):
        self._inner = RiskManager(rules=[
            MaxNotionalRule(max_notional=50000),
            CircuitBreakerRule(min_confidence=0.6),
            # TODO: 增加 A 股涨跌停板规则
        ])
```

### 3.5 执行层适配

```python
# lobster_app/execution/ 可以直接使用 SimulatedOrderExecutor
from alpha_arena.execution.simulated_executor import SimulatedOrderExecutor
from alpha_arena.models.enums import OrderSide, OrderType

executor = SimulatedOrderExecutor(risk_manager=risk_manager)
order = executor.create_order(
    symbol="600036",
    side=OrderSide.BUY,
    type=OrderType.MARKET,
    quantity=100.0,
    price=45.0,
    confidence=0.8,
)
```

### 3.6 LLM 决策层适配

```python
# 直接复用 LLMStrategySelector 的核心逻辑
from alpha_arena.decision.selector import LLMStrategySelector
from alpha_arena.decision.engine import DecisionEngine

# 方案A：直接实例化（需要兼容 SQLite + config）
engine = DecisionEngine()
result = engine.decide("600036", "1d", limit=100)

# 方案B：只借用 PromptBuilder 和指标，自己写调用链（推荐，更灵活）
from alpha_arena.decision.prompt_builder import PromptBuilder
from alpha_arena.strategies.indicators import rsi, macd, adx
```

---

## 四、推荐接入优先级

```
Phase 1（当前）：只读数据，跑技术指标
  ✅ 安装 alpha_core_path 路径注册
  ✅ 使用 indicators.py 计算 RSI/MACD/ADX
  ✅ 使用 StrategySignal 作为信号数据结构

Phase 2（下一步）：接入决策链
  → 开发 data_pipeline：akshare → SQLite（兼容 DataService schema）
  → 使用 LLMStrategySelector 或自定义调用链
  → 使用 RiskManager 做风控校验

Phase 3（完善）：接入模拟执行
  → 使用 SimulatedOrderExecutor 替换当前 PaperAccount
  → 接入 lifecycle + order_tracker 完整订单管理

Phase 4（可选）：策略扩展
  → 继承 BaseStrategy 开发 A 股专属策略
  → 注册到 StrategyLibrary 供 LLM 选择
```

---

## 五、注意事项与兼容性说明

| 问题 | 说明 | 处理方案 |
|------|------|---------|
| **资产类型差异** | alpha_arena 针对 OKX 加密货币（含杠杆/资金费率），A 股无这些概念 | data_pipeline 写入时忽略 funding_rates，`leverage=1` |
| **时间框架** | alpha_arena 用 `"15m"/"1h"/"1d"` 等格式 | A 股用 `"daily"/"60min"` 需在 fetcher 中统一映射 |
| **config.py 依赖** | alpha_arena config 会尝试读 .env，需要相关变量存在 | 龙虾 .env 中添加必要的 alpha_arena 变量占位即可 |
| **数据库路径** | alpha_arena DataService 默认读 `data/alpha_arena.db` | 在 DataService 初始化时传入绝对路径覆盖 |
| **不修改原码** | 所有 alpha_arena 源码只读 | 通过继承/包装在 lobster_app/ 中扩展 |

---

*此文档由 CodeBuddy Agent 生成，接入过程中如有新发现请更新本文档。*
