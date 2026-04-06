"""
lobster_app.execution - 模拟盘交易执行模块

提供完整的模拟交易功能：
- 投资组合管理
- 订单路由
- 交易执行
- 结果记录

⚠️ 重要：此模块仅用于模拟盘，不连接真实券商

主要组件：
- PaperExecutor: 模拟盘执行器
- PortfolioManager: 投资组合管理
- OrderRouter: 订单路由

使用示例：
```python
from datetime import date
from lobster_app.execution import PaperExecutor

# 初始化
executor = PaperExecutor(initial_cash=100000)

# 买入
result = executor.buy(
    trade_date=date.today(),
    symbol='600519.SH',
    quantity=10,
    price=1800.0
)

# 卖出
result = executor.sell(
    trade_date=date.today(),
    symbol='600519.SH',
    quantity=5,
    price=1850.0
)

# 获取账户状态
summary = executor.get_account_summary()
print(summary)
```
"""
from .execution_schema import (
    OrderRequest,
    ExecutionOutput,
    ExecutionStatus,
    FilledOrder,
    Portfolio,
    PortfolioPosition,
    PortfolioSnapshot,
)
from .portfolio_manager import PortfolioManager
from .order_router import OrderRouter
from .paper_executor import PaperExecutor, create_executor

__all__ = [
    # 核心执行器
    "PaperExecutor",
    "create_executor",
    # 组件
    "PortfolioManager",
    "OrderRouter",
    # 数据结构
    "OrderRequest",
    "ExecutionOutput",
    "ExecutionStatus",
    "FilledOrder",
    "Portfolio",
    "PortfolioPosition",
    "PortfolioSnapshot",
]
