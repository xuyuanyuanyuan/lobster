"""
paper_executor.py — 模拟盘执行器

整合投资组合管理和订单路由，提供完整的模拟交易功能

⚠️ 重要：
- 此模块仅用于模拟盘
- 绝对不连接任何真实券商 API
- 所有交易都是虚拟的

使用示例：
```python
from datetime import date
from lobster_app.execution import PaperExecutor

# 初始化
executor = PaperExecutor(initial_cash=100000)

# 买入
result = executor.execute(
    trade_date=date.today(),
    symbol='600519.SH',
    action='BUY',
    quantity=10,
    price=1800.0,
)

print(result.status.status)  # FILLED / REJECTED
print(result.account_snapshot)  # 账户快照
```
"""
import logging
from datetime import date, datetime
from typing import Optional

from .execution_schema import (
    OrderRequest,
    ExecutionOutput,
    PortfolioSnapshot,
)
from .portfolio_manager import PortfolioManager
from .order_router import OrderRouter

logger = logging.getLogger(__name__)


class PaperExecutor:
    """
    模拟盘执行器
    
    整合功能：
    - 投资组合管理
    - 订单路由
    - 交易执行
    - 结果记录
    
    工作流程：
    1. 接收风控通过后的交易建议
    2. 验证并创建订单
    3. 执行订单
    4. 返回执行结果
    """
    
    def __init__(
        self,
        initial_cash: float = 100000.0,
        data_dir: Optional[str] = None,
    ):
        """
        初始化模拟执行器
        
        Args:
            initial_cash: 初始资金
            data_dir: 数据存储目录
        """
        # 初始化组合管理器
        self.portfolio = PortfolioManager(
            initial_cash=initial_cash,
            data_dir=data_dir,
        )
        
        # 初始化订单路由器
        self.router = OrderRouter(self.portfolio)
        
        # 交易统计
        self.total_trades = 0
        self.total_pnl = 0.0
        
        logger.info(f"PaperExecutor 初始化: 初始资金={initial_cash:.2f}")
    
    def execute(
        self,
        trade_date: date,
        symbol: str,
        action: str,
        quantity: int,
        price: Optional[float] = None,
        order_type: str = "MARKET",
        current_price: Optional[float] = None,
    ) -> ExecutionOutput:
        """
        执行交易
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            action: BUY / SELL
            quantity: 数量
            price: 限价（可选）
            order_type: MARKET / LIMIT
            current_price: 当前价格（用于市价单）
            
        Returns:
            ExecutionOutput: 执行结果
        """
        logger.info(f"执行交易: {action} {symbol} x{quantity} @ {price or current_price}")
        
        # 创建订单
        order = OrderRequest(
            trade_date=trade_date,
            symbol=symbol,
            action=action,
            quantity=quantity,
            price=price,
            order_type=order_type,
        )
        
        # 路由执行
        result = self.router.route(order, current_price)
        
        # 更新统计
        if result.status.status == "FILLED":
            self.total_trades += 1
            
            # 计算盈亏
            for filled in result.filled_orders:
                if filled.action == "SELL":
                    # 简化：假设之前是以 avg_cost 买入
                    pos = self.portfolio.positions.get(symbol, {})
                    cost = filled.quantity * pos.get("avg_cost", filled.filled_price)
                    pnl = filled.quantity * filled.filled_price - cost
                    self.total_pnl += pnl
        
        # 自动保存
        self.portfolio.save()
        
        return result
    
    def buy(
        self,
        trade_date: date,
        symbol: str,
        quantity: int,
        price: Optional[float] = None,
        current_price: Optional[float] = None,
    ) -> ExecutionOutput:
        """
        便捷买入
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            quantity: 数量
            price: 限价
            current_price: 市价
        """
        return self.execute(
            trade_date=trade_date,
            symbol=symbol,
            action="BUY",
            quantity=quantity,
            price=price,
            current_price=current_price,
        )
    
    def sell(
        self,
        trade_date: date,
        symbol: str,
        quantity: int,
        price: Optional[float] = None,
        current_price: Optional[float] = None,
    ) -> ExecutionOutput:
        """
        便捷卖出
        """
        return self.execute(
            trade_date=trade_date,
            symbol=symbol,
            action="SELL",
            quantity=quantity,
            price=price,
            current_price=current_price,
        )
    
    # ==================== 状态查询 ====================
    
    def get_snapshot(
        self,
        trade_date: date,
        prices: Optional[dict[str, float]] = None,
    ) -> PortfolioSnapshot:
        """获取组合快照"""
        return self.portfolio.snapshot(trade_date, prices)
    
    def get_account_summary(self) -> dict:
        """获取账户摘要"""
        return self.portfolio.get_account_summary()
    
    def get_positions(self) -> dict:
        """获取当前持仓"""
        return dict(self.portfolio.positions)
    
    def get_cash(self) -> float:
        """获取可用现金"""
        return self.portfolio.cash
    
    # ==================== 管理功能 ====================
    
    def reset(self):
        """重置模拟账户"""
        self.portfolio.reset()
        self.total_trades = 0
        self.total_pnl = 0.0
        logger.info("模拟账户已重置")
    
    def get_statistics(self) -> dict:
        """获取交易统计"""
        summary = self.get_account_summary()
        return {
            **summary,
            "total_trades": self.total_trades,
            "total_pnl": self.total_pnl,
        }


# ==================== 便捷函数 ====================

def create_executor(
    initial_cash: float = 100000.0,
) -> PaperExecutor:
    """
    创建模拟执行器
    
    示例：
    ```python
    from lobster_app.execution import create_executor
    
    executor = create_executor(100000)
    result = executor.buy(date.today(), '600519.SH', 10, 1800)
    ```
    """
    return PaperExecutor(initial_cash=initial_cash)
