"""
position_limit.py — 仓位限制规则

检查：
- 总仓位是否超过上限
- 单票仓位是否超过上限
- 是否有足够的资金进行交易
"""
import logging
from typing import Optional
from .risk_schema import RiskInput, RiskOutput, RiskAction, RiskLevel, RiskConfig

logger = logging.getLogger(__name__)


class PositionLimitRule:
    """仓位限制规则"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
    
    def check(self, risk_input: RiskInput) -> tuple[RiskAction, list[str]]:
        """
        检查仓位限制
        
        Returns:
            (action, triggered_rules)
        """
        triggered = []
        reasons = []
        action = "ALLOW"
        adjusted_qty = None
        
        total_assets = risk_input.account.total_assets
        positions = risk_input.positions
        symbol = risk_input.symbol
        action_type = risk_input.action
        quantity = risk_input.quantity or 0
        price = risk_input.price or 0
        
        # 1. 计算当前总持仓市值
        total_position_value = sum(p.market_value for p in positions)
        total_position_pct = total_position_value / total_assets if total_assets > 0 else 0
        
        logger.debug(f"当前总仓位: {total_position_pct:.1%}, 上限: {self.config.max_total_position_pct:.1%}")
        
        # 2. 检查总仓位上限
        if action_type == "BUY":
            trade_value = quantity * price
            new_total_pct = (total_position_value + trade_value) / total_assets
            
            if new_total_pct > self.config.max_total_position_pct:
                # 计算允许的最大仓位
                max_position_value = total_assets * self.config.max_total_position_pct
                available_value = max_position_value - total_position_value
                
                if available_value <= 0:
                    action = "REJECT"
                    triggered.append("TOTAL_POSITION_LIMIT")
                    reasons.append(f"总仓位已达上限 {self.config.max_total_position_pct:.0%}，禁止新增")
                else:
                    # 调整数量
                    max_qty = int(available_value / price)
                    if max_qty > 0:
                        action = "ADJUST"
                        adjusted_qty = max_qty
                        triggered.append("TOTAL_POSITION_LIMIT")
                        reasons.append(
                            f"总仓位限制：从 {quantity} 股调整为 {max_qty} 股 "
                            f"(新总仓位 {new_total_pct:.1%} → {self.config.max_total_position_pct:.0%})"
                        )
                    else:
                        action = "REJECT"
                        triggered.append("TOTAL_POSITION_LIMIT")
                        reasons.append("可用资金不足以买入最小单位")
        
        # 3. 检查单票仓位上限
        if action_type == "BUY":
            # 查找当前持仓
            current_pos = next((p for p in positions if p.symbol == symbol), None)
            current_value = current_pos.market_value if current_pos else 0
            new_value = current_value + (quantity * price if adjusted_qty is None else adjusted_qty * price)
            single_pct = new_value / total_assets
            
            if single_pct > self.config.max_single_position_pct:
                # 计算允许的最大持仓
                max_single_value = total_assets * self.config.max_single_position_pct
                available_single = max_single_value - current_value
                
                if available_single <= 0:
                    if action != "REJECT":
                        action = "REJECT"
                        triggered.append("SINGLE_POSITION_LIMIT")
                        reasons.append(f"单票 {symbol} 已达仓位上限 {self.config.max_single_position_pct:.0%}")
                else:
                    max_qty = int(available_single / price)
                    if action == "ADJUST":
                        # 取两个调整的较小值
                        adjusted_qty = min(adjusted_qty, max_qty)
                        reasons[-1] += f"，同时受单票限制约束"
                    else:
                        action = "ADJUST"
                        adjusted_qty = max_qty
                        triggered.append("SINGLE_POSITION_LIMIT")
                        reasons.append(
                            f"单票限制：从 {quantity} 股调整为 {max_qty} 股 "
                            f"(单票仓位 {single_pct:.1%} → {self.config.max_single_position_pct:.0%})"
                        )
        
        # 4. 检查资金是否充足
        if action_type == "BUY" and action != "REJECT":
            trade_value = (adjusted_qty or quantity) * price
            if trade_value > risk_input.account.available_cash:
                if action != "REJECT":
                    action = "REJECT"
                    triggered.append("INSUFFICIENT_CASH")
                    reasons.append(f"可用资金不足：需要 {trade_value:.2f}，可用 {risk_input.account.available_cash:.2f}")
        
        # 5. 对于卖出，检查持仓是否足够
        if action_type == "SELL":
            current_pos = next((p for p in positions if p.symbol == symbol), None)
            if current_pos:
                if quantity > current_pos.quantity:
                    # 调整为最大可卖出数量
                    action = "ADJUST"
                    adjusted_qty = current_pos.quantity
                    triggered.append("POSITION_QTY_ADJUST")
                    reasons.append(f"卖出数量超过持仓：从 {quantity} 调整为 {current_pos.quantity}")
            else:
                action = "REJECT"
                triggered.append("NO_POSITION")
                reasons.append(f"无持仓可卖出: {symbol}")
        
        if triggered:
            logger.info(f"仓位限制检查: {action}, triggered={triggered}")
        
        return RiskAction(
            action=action,
            adjusted_quantity=adjusted_qty,
            reasons=reasons
        ), triggered
