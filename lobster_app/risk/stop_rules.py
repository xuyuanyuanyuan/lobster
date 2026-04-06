"""
stop_rules.py — 止损止盈规则

检查：
- 是否触发止损线
- 是否触发止盈线
- 日亏损是否触发熔断
"""
import logging
from datetime import date
from typing import Optional
from .risk_schema import RiskInput, RiskAction, RiskLevel, RiskConfig

logger = logging.getLogger(__name__)


class StopLossRule:
    """止损规则"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
    
    def check(self, risk_input: RiskInput) -> tuple[RiskAction, list[str], RiskLevel]:
        """
        检查止损止盈
        
        Returns:
            (action, triggered_rules, risk_level)
        """
        triggered = []
        reasons = []
        action = "ALLOW"
        adjusted_qty = None
        risk_factors = []
        
        symbol = risk_input.symbol
        positions = risk_input.positions
        action_type = risk_input.action
        quantity = risk_input.quantity or 0
        
        # 查找当前持仓
        current_pos = next((p for p in positions if p.symbol == symbol), None)
        
        # 1. 检查是否需要强制止损
        if current_pos and current_pos.pnl_pct <= self.config.stop_loss_pct:
            action = "REJECT"
            triggered.append("STOP_LOSS_TRIGGERED")
            reasons.append(
                f"触发止损：{symbol} 亏损 {current_pos.pnl_pct:.1%} "
                f"超过止损线 {self.config.stop_loss_pct:.0%}"
            )
            risk_factors.append(f"{symbol} 触发止损")
            logger.warning(f"风控: 触发止损 {symbol}, pnl={current_pos.pnl_pct:.1%}")
        
        # 2. 检查是否触发止盈（建议部分止盈）
        elif current_pos and current_pos.pnl_pct >= self.config.take_profit_pct:
            # 如果建议买入，不做干预；如果是卖出，检查是否应该卖出
            if action_type == "SELL":
                action = "ALLOW"
                triggered.append("TAKE_PROFIT_ZONE")
                reasons.append(
                    f"{symbol} 已达止盈线 {self.config.take_profit_pct:.0%}，可以卖出"
                )
            else:
                # 买入建议时，提醒风险
                triggered.append("TAKE_PROFIT_WARNING")
                reasons.append(
                    f"注意：{symbol} 已盈利 {current_pos.pnl_pct:.1%}，"
                    f"接近止盈线 {self.config.take_profit_pct:.0%}，追高风险较大"
                )
                risk_factors.append("接近止盈线，追高风险")
        
        # 3. 日亏损熔断检查
        # 计算当日总盈亏
        total_pnl = sum(p.pnl for p in positions)
        total_assets = risk_input.account.total_assets
        daily_pnl_pct = total_pnl / total_assets if total_assets > 0 else 0
        
        if daily_pnl_pct <= self.config.daily_loss_circuit_breaker_pct:
            action = "REJECT"
            triggered.append("DAILY_LOSS_CIRCUIT_BREAKER")
            reasons.append(
                f"日亏损熔断：当日亏损 {daily_pnl_pct:.1%} "
                f"超过熔断线 {self.config.daily_loss_circuit_breaker_pct:.0%}，禁止交易"
            )
            risk_factors.append("日亏损触发熔断")
            logger.error(f"风控: 日亏损熔断触发 {daily_pnl_pct:.1%}")
        
        # 4. 风险评分计算
        risk_score = 0
        if "STOP_LOSS" in triggered:
            risk_score += 50
        if "DAILY_LOSS" in triggered:
            risk_score += 40
        if current_pos and current_pos.pnl_pct < -0.03:
            risk_score += 20
        
        risk_level = RiskLevel(
            level="HIGH" if risk_score >= 60 else "MEDIUM" if risk_score >= 30 else "LOW",
            score=min(risk_score, 100),
            factors=risk_factors
        )
        
        if triggered:
            logger.info(f"止损止盈检查: {action}, triggered={triggered}")
        
        return RiskAction(
            action=action,
            adjusted_quantity=adjusted_qty,
            reasons=reasons
        ), triggered, risk_level
