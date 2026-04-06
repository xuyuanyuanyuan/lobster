"""
trade_logger.py - 交易日志模块

职责：
- 记录模拟盘下单、成交、持仓变化
- 记录风控拦截
- 所有日志写入 lobster_app/logs/trade_{date}.jsonl
"""

import os
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Any
from loguru import logger

from .schemas import (
    TradeLog,
    TradeAction,
    TradeStatus,
    LogLevel,
    DEFAULT_LOG_CONFIG,
)


class TradeLogger:
    """
    交易日志记录器
    
    用法：
        from lobster_app.logs.trade_logger import trade_logger
        
        # 记录下单
        trade_logger.log_order(
            action="BUY",
            symbol="600519.SH",
            quantity=100,
            price=1800.0,
            order_type="MARKET",
            account_snapshot={"cash": 98000, "total_assets": 100000}
        )
        
        # 记录成交
        trade_logger.log_fill(
            order_id="ORDER_001",
            filled_price=1800.5,
            filled_quantity=100
        )
        
        # 记录风控拦截
        trade_logger.log_risk_rejected(
            action="BUY",
            symbol="600519.SH",
            reason="超出仓位上限 20%"
        )
    """
    
    def __init__(self, config=None):
        self.config = config or DEFAULT_LOG_CONFIG
        self._log_dir = Path(self.config.log_dir)
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        self._log_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_log_file(self) -> Path:
        today = date.today().strftime("%Y-%m-%d")
        return self._log_dir / f"trade_{today}.jsonl"
    
    def _write_log(self, log: TradeLog):
        log_file = self._get_log_file()
        
        with open(log_file, "a", encoding="utf-8") as f:
            log_json = log.model_dump_json()
            f.write(log_json + "\n")
        
        # 输出到 console
        emoji = "🟢" if log.status == TradeStatus.FILLED else "🟡" if log.status == TradeStatus.PENDING else "🔴"
        logger.info(f"{emoji} [{log.event.value}] {log.message or ''}")
    
    # ============================================================
    # 便捷方法
    # ============================================================
    
    def log_order(
        self,
        action: str,
        symbol: str,
        quantity: int,
        price: Optional[float] = None,
        order_type: str = "MARKET",
        account_snapshot: Optional[dict] = None,
        order_id: Optional[str] = None
    ):
        """记录下单"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction(action),
            level=LogLevel.INFO,
            message=f"下单: {action} {symbol} x{quantity}",
            order_id=order_id,
            symbol=symbol,
            quantity=quantity,
            price=price,
            order_type=order_type,
            status=TradeStatus.PENDING,
            account_snapshot=account_snapshot,
        )
        self._write_log(log)
        return log
    
    def log_fill(
        self,
        order_id: str,
        filled_price: float,
        filled_quantity: int,
        account_snapshot: Optional[dict] = None
    ):
        """记录成交"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction.BUY if filled_quantity > 0 else TradeAction.SELL,
            level=LogLevel.INFO,
            message=f"成交: 订单 {order_id} 以 {filled_price} 成交 {filled_quantity} 股",
            order_id=order_id,
            status=TradeStatus.FILLED,
            filled_price=filled_price,
            filled_quantity=filled_quantity,
            account_snapshot=account_snapshot,
        )
        self._write_log(log)
        return log
    
    def log_cancel(
        self,
        order_id: str,
        symbol: str,
        reason: Optional[str] = None
    ):
        """记录撤单"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction.CANCEL,
            level=LogLevel.INFO,
            message=f"撤单: {symbol} (订单 {order_id})",
            order_id=order_id,
            symbol=symbol,
            status=TradeStatus.CANCELLED,
            details={"reason": reason} if reason else None,
        )
        self._write_log(log)
        return log
    
    def log_position_change(
        self,
        symbol: str,
        position_before: int,
        position_after: int,
        avg_price_before: Optional[float] = None,
        avg_price_after: Optional[float] = None,
        account_snapshot: Optional[dict] = None
    ):
        """记录持仓变动"""
        change = position_after - position_before
        emoji = "📈" if change > 0 else "📉" if change < 0 else "➡️"
        
        log = TradeLog(
            log_type="trade",
            event=TradeAction.POSITION_CHANGE,
            level=LogLevel.INFO,
            message=f"{emoji} 持仓变动: {symbol} {position_before} -> {position_after}",
            symbol=symbol,
            quantity=abs(change),
            account_snapshot=account_snapshot,
            details={
                "position_before": position_before,
                "position_after": position_after,
                "avg_price_before": avg_price_before,
                "avg_price_after": avg_price_after,
            }
        )
        self._write_log(log)
        return log
    
    def log_risk_rejected(
        self,
        action: str,
        symbol: str,
        reason: str,
        details: Optional[dict] = None
    ):
        """记录风控拦截"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction(action),
            level=LogLevel.WARNING,
            message=f"风控拦截: {action} {symbol} - {reason}",
            symbol=symbol,
            status=TradeStatus.REJECTED,
            risk_check_passed=False,
            risk_reason=reason,
            details=details,
        )
        self._write_log(log)
        return log
    
    def log_rejected(
        self,
        action: str,
        symbol: str,
        reason: str,
        order_id: Optional[str] = None
    ):
        """记录订单被拒绝"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction(action),
            level=LogLevel.ERROR,
            message=f"订单被拒绝: {action} {symbol} - {reason}",
            order_id=order_id,
            symbol=symbol,
            status=TradeStatus.REJECTED,
            error=reason,
        )
        self._write_log(log)
        return log
    
    def log_failed(
        self,
        action: str,
        symbol: str,
        error: str,
        order_id: Optional[str] = None
    ):
        """记录交易失败"""
        log = TradeLog(
            log_type="trade",
            event=TradeAction(action),
            level=LogLevel.ERROR,
            message=f"交易失败: {action} {symbol} - {error}",
            order_id=order_id,
            symbol=symbol,
            status=TradeStatus.FAILED,
            error=error,
        )
        self._write_log(log)
        return log


# 全局单例
trade_logger = TradeLogger()
