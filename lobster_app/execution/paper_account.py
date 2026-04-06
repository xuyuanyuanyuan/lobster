"""
execution/paper_account.py — 模拟账户（骨架）

虚拟账户管理：现金、持仓、盈亏计算。
⚠️ 此模块仅用于模拟盘，不连接任何真实经纪商。
"""

from dataclasses import dataclass, field
from typing import Dict
from loguru import logger


@dataclass
class Position:
    """单标的持仓"""
    symbol: str
    quantity: int = 0
    avg_cost: float = 0.0

    @property
    def market_value(self) -> float:
        """TODO: 接入行情后计算市值"""
        return self.quantity * self.avg_cost  # 暂用成本价代替


@dataclass
class PaperAccount:
    """
    模拟账户
    
    Attributes:
        cash: 可用现金（元）
        positions: 持仓字典 {symbol: Position}
        initial_cash: 初始资金，用于计算收益率
    """
    initial_cash: float = 100_000.0
    cash: float = field(init=False)
    positions: Dict[str, Position] = field(default_factory=dict)
    trade_history: list = field(default_factory=list)

    def __post_init__(self):
        self.cash = self.initial_cash
        logger.info(f"📦 模拟账户初始化：初始资金 {self.initial_cash:,.0f} 元")

    @property
    def total_assets(self) -> float:
        """总资产 = 现金 + 所有持仓市值"""
        position_value = sum(p.market_value for p in self.positions.values())
        return self.cash + position_value

    @property
    def return_pct(self) -> float:
        """总收益率"""
        return (self.total_assets - self.initial_cash) / self.initial_cash

    def buy(self, symbol: str, quantity: int, price: float) -> bool:
        """
        模拟买入。
        
        TODO: 接入 SafetyGuard 校验
        """
        cost = quantity * price
        if cost > self.cash:
            logger.warning(f"❌ 买入失败：现金不足（需要 {cost:.0f}，可用 {self.cash:.0f}）")
            return False

        self.cash -= cost
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol=symbol)
        pos = self.positions[symbol]
        # 更新均价
        total_qty = pos.quantity + quantity
        pos.avg_cost = (pos.avg_cost * pos.quantity + price * quantity) / total_qty
        pos.quantity = total_qty

        logger.info(f"✅ 模拟买入：{symbol} x{quantity} @ {price:.2f}，花费 {cost:.0f} 元")
        return True

    def sell(self, symbol: str, quantity: int, price: float) -> bool:
        """模拟卖出。"""
        if symbol not in self.positions or self.positions[symbol].quantity < quantity:
            logger.warning(f"❌ 卖出失败：{symbol} 持仓不足")
            return False

        proceeds = quantity * price
        self.cash += proceeds
        self.positions[symbol].quantity -= quantity
        if self.positions[symbol].quantity == 0:
            del self.positions[symbol]

        logger.info(f"✅ 模拟卖出：{symbol} x{quantity} @ {price:.2f}，回款 {proceeds:.0f} 元")
        return True

    def snapshot(self) -> dict:
        """返回账户快照（用于推送和日志）。"""
        return {
            "cash": round(self.cash, 2),
            "total_assets": round(self.total_assets, 2),
            "return_pct": round(self.return_pct * 100, 2),
            "positions": {
                s: {"qty": p.quantity, "avg_cost": round(p.avg_cost, 2)}
                for s, p in self.positions.items()
            },
        }
