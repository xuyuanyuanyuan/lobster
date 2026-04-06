"""
portfolio_manager.py — 投资组合管理

功能：
- 维护模拟账户现金和持仓
- 计算持仓盈亏
- 快照和历史记录
- 持久化存储（JSON）
"""
import json
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from .execution_schema import (
    Portfolio,
    PortfolioPosition,
    PortfolioSnapshot,
)

logger = logging.getLogger(__name__)


class PortfolioManager:
    """
    投资组合管理器
    
    负责：
    - 现金管理
    - 持仓管理
    - 盈亏计算
    - 快照保存
    """
    
    def __init__(
        self,
        initial_cash: float = 100000.0,
        data_dir: Optional[str] = None,
    ):
        """
        初始化组合管理器
        
        Args:
            initial_cash: 初始资金
            data_dir: 数据存储目录
        """
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: dict[str, dict] = {}  # symbol -> {quantity, avg_cost}
        
        # 数据目录
        self.data_dir = Path(data_dir) if data_dir else Path(__file__).parent / "data"
        self.data_dir.mkdir(exist_ok=True)
        
        # 交易历史
        self.trade_history: list[dict] = []
        
        # 尝试加载已有数据
        self._load()
        
        logger.info(f"PortfolioManager 初始化: 现金={self.cash:.2f}, 持仓数={len(self.positions)}")
    
    # ==================== 持仓操作 ====================
    
    def buy(
        self,
        symbol: str,
        quantity: int,
        price: float,
    ) -> bool:
        """
        买入
        
        Args:
            symbol: 股票代码
            quantity: 数量
            price: 价格
            
        Returns:
            是否成功
        """
        cost = quantity * price
        
        # 检查资金
        if cost > self.cash:
            logger.warning(f"买入失败: 资金不足 (需要 {cost:.2f}, 可用 {self.cash:.2f})")
            return False
        
        # 更新现金
        self.cash -= cost
        
        # 更新持仓
        if symbol not in self.positions:
            self.positions[symbol] = {"quantity": 0, "avg_cost": 0.0}
        
        pos = self.positions[symbol]
        old_qty = pos["quantity"]
        new_qty = old_qty + quantity
        
        # 计算新均价
        pos["avg_cost"] = (
            (pos["avg_cost"] * old_qty + price * quantity) / new_qty
            if new_qty > 0 else 0.0
        )
        pos["quantity"] = new_qty
        
        # 记录交易
        self._record_trade(symbol, "BUY", quantity, price, cost)
        
        logger.info(f"买入成交: {symbol} x{quantity} @ {price:.2f}")
        return True
    
    def sell(
        self,
        symbol: str,
        quantity: int,
        price: float,
    ) -> bool:
        """
        卖出
        
        Args:
            symbol: 股票代码
            quantity: 数量
            price: 价格
            
        Returns:
            是否成功
        """
        if symbol not in self.positions:
            logger.warning(f"卖出失败: 无持仓 {symbol}")
            return False
        
        pos = self.positions[symbol]
        if pos["quantity"] < quantity:
            logger.warning(f"卖出失败: 持仓不足 ({pos['quantity']} < {quantity})")
            return False
        
        # 更新现金
        proceeds = quantity * price
        self.cash += proceeds
        
        # 更新持仓
        pos["quantity"] -= quantity
        if pos["quantity"] == 0:
            del self.positions[symbol]
        
        # 记录交易
        self._record_trade(symbol, "SELL", quantity, price, proceeds)
        
        logger.info(f"卖出成交: {symbol} x{quantity} @ {price:.2f}")
        return True
    
    def _record_trade(
        self,
        symbol: str,
        action: str,
        quantity: int,
        price: float,
        amount: float,
    ):
        """记录交易"""
        self.trade_history.append({
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "action": action,
            "quantity": quantity,
            "price": price,
            "amount": amount,
        })
    
    # ==================== 快照与查询 ====================
    
    def get_positions_with_market_value(
        self,
        prices: dict[str, float],
    ) -> list[PortfolioPosition]:
        """
        获取带市场价格的持仓
        
        Args:
            prices: {symbol: current_price}
            
        Returns:
            持仓列表
        """
        positions = []
        
        for symbol, pos in self.positions.items():
            qty = pos["quantity"]
            avg_cost = pos["avg_cost"]
            current_price = prices.get(symbol, avg_cost)
            market_value = qty * current_price
            pnl = qty * (current_price - avg_cost)
            pnl_pct = (current_price - avg_cost) / avg_cost if avg_cost > 0 else 0
            
            positions.append(PortfolioPosition(
                symbol=symbol,
                quantity=qty,
                avg_cost=avg_cost,
                current_price=current_price,
                market_value=market_value,
                pnl=pnl,
                pnl_pct=pnl_pct,
            ))
        
        return positions
    
    def snapshot(
        self,
        trade_date: date,
        prices: Optional[dict[str, float]] = None,
    ) -> PortfolioSnapshot:
        """
        获取组合快照
        
        Args:
            trade_date: 交易日期
            prices: 当前价格（可选）
        """
        # 如果没有提供价格，使用成本价
        if prices is None:
            prices = {s: p["avg_cost"] for s, p in self.positions.items()}
        
        positions = self.get_positions_with_market_value(prices)
        total_market_value = sum(p.market_value for p in positions)
        total_assets = self.cash + total_market_value
        
        # 计算日盈亏（简化：使用最近一次交易的盈亏）
        daily_pnl = 0.0
        if self.trade_history:
            last_trade = self.trade_history[-1]
            daily_pnl = last_trade.get("pnl", 0.0)
        
        portfolio = Portfolio(
            cash=self.cash,
            total_assets=total_assets,
            initial_cash=self.initial_cash,
            positions=positions,
        )
        
        return PortfolioSnapshot(
            trade_date=trade_date,
            portfolio=portfolio,
            daily_pnl=daily_pnl,
            daily_pnl_pct=daily_pnl / total_assets if total_assets > 0 else 0,
        )
    
    def get_account_summary(self) -> dict:
        """获取账户摘要"""
        positions_count = len(self.positions)
        total_market_value = sum(
            p["quantity"] * p["avg_cost"]
            for p in self.positions.values()
        )
        
        return {
            "cash": self.cash,
            "total_assets": self.cash + total_market_value,
            "initial_cash": self.initial_cash,
            "return_pct": (self.cash + total_market_value - self.initial_cash) / self.initial_cash * 100,
            "positions_count": positions_count,
            "trade_count": len(self.trade_history),
        }
    
    # ==================== 持久化 ====================
    
    def save(self, filepath: Optional[str] = None):
        """保存组合数据"""
        if filepath is None:
            filepath = self.data_dir / "portfolio.json"
        
        data = {
            "cash": self.cash,
            "initial_cash": self.initial_cash,
            "positions": self.positions,
            "trade_history": self.trade_history,
            "saved_at": datetime.now().isoformat(),
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"组合数据已保存: {filepath}")
    
    def _load(self):
        """加载组合数据"""
        filepath = self.data_dir / "portfolio.json"
        
        if not filepath.exists():
            return
        
        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
            
            self.cash = data.get("cash", self.initial_cash)
            self.initial_cash = data.get("initial_cash", self.initial_cash)
            self.positions = data.get("positions", {})
            self.trade_history = data.get("trade_history", [])
            
            logger.info(f"组合数据已加载: {filepath}")
        except Exception as e:
            logger.warning(f"加载组合数据失败: {e}")
    
    def reset(self):
        """重置组合"""
        self.cash = self.initial_cash
        self.positions = {}
        self.trade_history = []
        logger.info("组合已重置")
