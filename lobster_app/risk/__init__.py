"""
lobster_app.risk - 安全风控模块

提供多层风控检查：
- 事件拦截（财报前、数据异常、非交易时段）
- 止损止盈检查
- 仓位限制检查

主要组件：
- RiskGuard: 风控入口
- RiskConfig: 风控配置
- RiskOutput: 风控输出

使用示例：
```python
from datetime import date
from lobster_app.risk import RiskGuard, RiskConfig, AccountSnapshot, Position, MarketState

# 初始化
guard = RiskGuard()

# 执行风控
result = guard.check(
    trade_date=date.today(),
    account=AccountSnapshot(cash_balance=50000, total_assets=100000, available_cash=50000),
    positions=[Position(symbol='600519.SH', quantity=50, avg_cost=1700, current_price=1800, market_value=90000, pnl=5000, pnl_pct=5.88)],
    market=MarketState(overall="NEUTRAL"),
    symbol='600519.SH',
    action='BUY',
    quantity=10,
    price=1800
)
print(result.action, result.reasons)
```
"""
from .risk_schema import (
    RiskInput,
    RiskOutput,
    RiskConfig,
    AccountSnapshot,
    Position,
    MarketState,
    RiskAction,
    RiskLevel,
)
from .risk_guard import RiskGuard, check_trade

__all__ = [
    # 核心入口
    "RiskGuard",
    "check_trade",
    # 数据结构
    "RiskInput",
    "RiskOutput",
    "RiskConfig",
    "AccountSnapshot",
    "Position",
    "MarketState",
    "RiskAction",
    "RiskLevel",
]
