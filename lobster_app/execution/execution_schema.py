"""
execution 模块统一数据结构定义

定义模拟盘执行的输入输出数据结构
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import date, datetime
import uuid


# ==================== 执行输入 ====================

class OrderRequest(BaseModel):
    """订单请求"""
    trade_date: date = Field(description="交易日期")
    symbol: str = Field(description="股票代码")
    action: Literal["BUY", "SELL"] = Field(description="买入/卖出")
    quantity: int = Field(gt=0, description="数量")
    price: Optional[float] = Field(default=None, description="价格（限价单）")
    order_type: Literal["MARKET", "LIMIT"] = Field(
        default="MARKET",
        description="订单类型"
    )


# ==================== 执行输出 ====================

class FilledOrder(BaseModel):
    """成交记录"""
    order_id: str = Field(description="订单ID")
    symbol: str = Field(description="股票代码")
    action: Literal["BUY", "SELL"] = Field(description="买入/卖出")
    quantity: int = Field(description="成交数量")
    filled_price: float = Field(description="成交价格")
    filled_at: str = Field(description="成交时间")
    commission: float = Field(default=0.0, description="手续费（模拟）")


class ExecutionStatus(BaseModel):
    """执行状态"""
    status: Literal["PENDING", "FILLED", "PARTIAL_FILLED", "REJECTED", "CANCELLED"] = Field(
        description="订单状态"
    )
    pending_quantity: int = Field(default=0, description="待成交数量")
    filled_quantity: int = Field(default=0, description="已成交数量")
    reject_reason: Optional[str] = Field(default=None, description="拒绝原因")


class ExecutionOutput(BaseModel):
    """执行输出"""
    execution_id: str = Field(description="执行唯一ID")
    trade_date: date = Field(description="交易日期")
    symbol: str = Field(description="股票代码")
    action: Literal["BUY", "SELL"] = Field(description="操作")
    
    # 执行结果
    status: ExecutionStatus = Field(description="执行状态")
    filled_orders: list[FilledOrder] = Field(
        default_factory=list,
        description="成交记录"
    )
    
    # 更新后的持仓
    updated_positions: list[dict] = Field(
        default_factory=list,
        description="更新后的持仓"
    )
    
    # 账户快照
    account_snapshot: dict = Field(description="账户快照")
    
    # 元数据
    is_mock: bool = Field(default=True, description="是否为模拟执行")
    executed_at: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="执行时间"
    )


# ==================== 组合管理 ====================

class PortfolioPosition(BaseModel):
    """组合持仓"""
    symbol: str = Field(description="股票代码")
    quantity: int = Field(description="持仓数量")
    avg_cost: float = Field(description="平均成本")
    current_price: float = Field(description="当前价格")
    market_value: float = Field(description="市值")
    pnl: float = Field(description="盈亏金额")
    pnl_pct: float = Field(description="盈亏比例")


class Portfolio(BaseModel):
    """投资组合"""
    cash: float = Field(description="现金")
    total_assets: float = Field(description="总资产")
    initial_cash: float = Field(description="初始资金")
    positions: list[PortfolioPosition] = Field(
        default_factory=list,
        description="持仓列表"
    )
    
    @property
    def return_pct(self) -> float:
        """收益率"""
        return (self.total_assets - self.initial_cash) / self.initial_cash if self.initial_cash else 0


class PortfolioSnapshot(BaseModel):
    """组合快照"""
    trade_date: date = Field(description="交易日期")
    portfolio: Portfolio = Field(description="组合状态")
    daily_pnl: float = Field(default=0.0, description="当日盈亏")
    daily_pnl_pct: float = Field(default=0.0, description="当日盈亏比例")
    updated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )
