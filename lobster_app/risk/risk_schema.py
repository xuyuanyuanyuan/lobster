"""
risk 模块统一数据结构定义

定义风控模块的输入输出数据结构
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import date, datetime


# ==================== 风控输入 ====================

class AccountSnapshot(BaseModel):
    """账户快照"""
    cash_balance: float = Field(description="现金余额")
    total_assets: float = Field(description="总资产")
    available_cash: float = Field(description="可用资金")
    frozen_cash: float = Field(default=0.0, description="冻结资金")


class Position(BaseModel):
    """持仓"""
    symbol: str = Field(description="股票代码")
    quantity: int = Field(description="持仓数量")
    avg_cost: float = Field(description="平均成本")
    current_price: float = Field(description="当前价格")
    market_value: float = Field(description="市值")
    pnl: float = Field(description="盈亏金额")
    pnl_pct: float = Field(description="盈亏比例")


class MarketState(BaseModel):
    """市场状态"""
    overall: Literal["BULL", "BEAR", "NEUTRAL", "VOLATILE"] = Field(
        default="NEUTRAL"
    )
    is_trading_hours: bool = Field(default=True)
    data_quality: Literal["NORMAL", "DELAYED", "MISSING"] = Field(
        default="NORMAL"
    )


class RiskInput(BaseModel):
    """风控输入"""
    trade_date: date = Field(description="交易日期")
    account: AccountSnapshot = Field(description="账户状态")
    positions: list[Position] = Field(default_factory=list, description="当前持仓")
    market: MarketState = Field(default_factory=MarketState, description="市场状态")
    
    # 决策建议
    symbol: str = Field(description="目标股票")
    action: Literal["BUY", "SELL", "HOLD"] = Field(description="操作建议")
    quantity: Optional[int] = Field(default=None, description="建议数量")
    price: Optional[float] = Field(default=None, description="建议价格")
    confidence: float = Field(default=0.5, description="置信度")


# ==================== 风控输出 ====================

class RiskAction(BaseModel):
    """风控动作"""
    action: Literal["ALLOW", "REJECT", "ADJUST", "WAIT"] = Field(
        description="风控动作"
    )
    adjusted_quantity: Optional[int] = Field(
        default=None,
        description="调整后的数量"
    )
    adjusted_price: Optional[float] = Field(
        default=None,
        description="调整后的价格"
    )
    reasons: list[str] = Field(
        default_factory=list,
        description="风控理由"
    )


class RiskLevel(BaseModel):
    """风险等级"""
    level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        default="LOW"
    )
    score: float = Field(ge=0, le=100, description="风险评分 0-100")
    factors: list[str] = Field(default_factory=list, description="风险因素")


class RiskOutput(BaseModel):
    """风控输出"""
    # 基本信息
    decision_id: str = Field(description="关联决策ID")
    trade_date: date = Field(description="交易日期")
    checked_at: str = Field(description="检查时间")
    
    # 风控结果
    action: Literal["ALLOW", "REJECT", "ADJUST", "WAIT"] = Field(
        description="最终动作"
    )
    adjusted_quantity: Optional[int] = Field(default=None)
    adjusted_price: Optional[float] = Field(default=None)
    reasons: list[str] = Field(default_factory=list)
    
    # 风险评估
    risk_level: RiskLevel = Field(default_factory=RiskLevel)
    
    # 触发规则（用于调试）
    triggered_rules: list[str] = Field(
        default_factory=list,
        description="触发的风控规则"
    )
    
    # 持仓检查结果
    position_checks: dict[str, bool] = Field(
        default_factory=dict,
        description="各项持仓检查结果"
    )


# ==================== 风控配置 ====================

class RiskConfig(BaseModel):
    """风控配置"""
    # 仓位限制
    max_total_position_pct: float = Field(
        default=0.8,
        ge=0, le=1,
        description="总仓位上限 80%"
    )
    max_single_position_pct: float = Field(
        default=0.3,
        ge=0, le=1,
        description="单票仓位上限 30%"
    )
    
    # 止损止盈
    stop_loss_pct: float = Field(
        default=-0.07,
        le=0,
        description="止损线 -7%"
    )
    take_profit_pct: float = Field(
        default=0.15,
        ge=0,
        description="止盈线 15%"
    )
    
    # 事件限制
    earnings_blackout_days: int = Field(
        default=3,
        ge=0,
        description="财报前禁交易天数"
    )
    
    # 熔断
    daily_loss_circuit_breaker_pct: float = Field(
        default=-0.05,
        le=0,
        description="日亏损熔断线 -5%"
    )
    
    # 数据质量
    allow_delayed_data: bool = Field(
        default=False,
        description="是否允许延迟数据交易"
    )
    allow_missing_data: bool = Field(
        default=False,
        description="是否允许数据缺失时交易"
    )
