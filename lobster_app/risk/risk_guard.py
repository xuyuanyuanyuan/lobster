"""
risk_guard.py — 风控入口

整合所有风控规则，对决策建议进行校验

使用示例：
```python
from lobster_app.risk import RiskGuard, RiskConfig

# 初始化
guard = RiskGuard()

# 执行风控
result = guard.check(
    trade_date=date.today(),
    account=AccountSnapshot(...),
    positions=[...],
    market=MarketState(...),
    symbol='600519.SH',
    action='BUY',
    quantity=100,
    price=1800.0
)
print(result.action, result.reasons)
```
"""
import logging
import uuid
from datetime import datetime, date
from typing import Optional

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
from .position_limit import PositionLimitRule
from .stop_rules import StopLossRule
from .event_blocker import EventBlockerRule

logger = logging.getLogger(__name__)


class RiskGuard:
    """
    风控入口
    
    整合所有风控规则，执行多层检查：
    1. 事件拦截（财报前、数据异常、非交易时段）
    2. 止损止盈检查
    3. 仓位限制检查
    
    原则：保守优先，任何异常都禁止交易
    """
    
    def __init__(self, config: Optional[RiskConfig] = None):
        """
        初始化风控
        
        Args:
            config: 风控配置，默认使用 RiskConfig
        """
        self.config = config or RiskConfig()
        
        # 初始化各规则
        self.position_rule = PositionLimitRule(self.config)
        self.stop_loss_rule = StopLossRule(self.config)
        self.event_blocker = EventBlockerRule(self.config)
        
        logger.info(f"RiskGuard 初始化完成 (config={self.config.dict()})")
    
    def check(
        self,
        trade_date: date,
        account: AccountSnapshot,
        positions: list[Position],
        market: MarketState,
        symbol: str,
        action: str,
        quantity: Optional[int] = None,
        price: Optional[float] = None,
        confidence: float = 0.5,
        decision_id: Optional[str] = None,
    ) -> RiskOutput:
        """
        执行风控检查
        
        Args:
            trade_date: 交易日期
            account: 账户状态
            positions: 持仓列表
            market: 市场状态
            symbol: 股票代码
            action: 操作建议
            quantity: 数量
            price: 价格
            confidence: 置信度
            decision_id: 关联决策ID
            
        Returns:
            RiskOutput: 风控结果
        """
        logger.info(f"风控检查: {symbol} {action} {quantity}@{price}")
        
        # 构建输入
        risk_input = RiskInput(
            trade_date=trade_date,
            account=account,
            positions=positions,
            market=market,
            symbol=symbol,
            action=action,
            quantity=quantity,
            price=price,
            confidence=confidence,
        )
        
        # 初始化结果
        all_triggered = []
        all_reasons = []
        final_action = "ALLOW"
        adjusted_qty = quantity
        adjusted_price = price
        risk_level = RiskLevel(level="LOW", score=0)
        position_checks = {}
        
        try:
            # ===== 第一层：事件拦截 =====
            event_action, event_triggered = self.event_blocker.check(risk_input)
            all_triggered.extend(event_triggered)
            all_reasons.extend(event_action.reasons)
            
            if event_action.action == "REJECT":
                final_action = "REJECT"
            elif event_action.action == "WAIT":
                final_action = "WAIT"
            
            position_checks["event_blocker"] = event_action.action == "ALLOW"
            
            # ===== 第二层：止损止盈检查 =====
            # 只对已有持仓检查止损，新买入不检查
            if final_action != "REJECT":
                stop_action, stop_triggered, risk = self.stop_loss_rule.check(risk_input)
                all_triggered.extend(stop_triggered)
                all_reasons.extend(stop_action.reasons)
                risk_level = risk
                
                if stop_action.action == "REJECT":
                    final_action = "REJECT"
                
                position_checks["stop_loss"] = stop_action.action == "ALLOW"
            
            # ===== 第三层：仓位限制检查 =====
            # 只在允许交易时检查仓位
            if final_action in ["ALLOW", "WAIT"]:
                position_action, pos_triggered = self.position_rule.check(risk_input)
                all_triggered.extend(pos_triggered)
                all_reasons.extend(position_action.reasons)
                
                if position_action.action == "REJECT":
                    final_action = "REJECT"
                elif position_action.action == "ADJUST":
                    adjusted_qty = position_action.adjusted_quantity
                    if final_action == "ALLOW":
                        final_action = "ADJUST"
                
                position_checks["position_limit"] = position_action.action == "ALLOW"
            
            # ===== 汇总结果 =====
            # 如果有任何拒绝理由，标记为拒绝
            reject_keywords = ["REJECT", "禁止", "不足", "已达上限", "触发止损", "熔断", "数据缺失"]
            if final_action == "ALLOW":
                for reason in all_reasons:
                    if any(kw in reason for kw in reject_keywords):
                        final_action = "REJECT"
                        break
            
            # 如果是等待状态，添加等待理由
            if final_action == "WAIT":
                if not any("等待" in r for r in all_reasons):
                    all_reasons.append("建议等待合适时机")
            
        except Exception as e:
            logger.error(f"风控检查异常: {e}", exc_info=True)
            final_action = "REJECT"
            all_reasons.append(f"风控系统异常: {str(e)}")
            all_triggered.append("SYSTEM_ERROR")
        
        # 构建输出
        output = RiskOutput(
            decision_id=decision_id or str(uuid.uuid4()),
            trade_date=trade_date,
            checked_at=datetime.now().isoformat(),
            action=final_action,
            adjusted_quantity=adjusted_qty,
            adjusted_price=adjusted_price,
            reasons=all_reasons,
            risk_level=risk_level,
            triggered_rules=list(set(all_triggered)),
            position_checks=position_checks,
        )
        
        # 记录日志
        self._log_result(output)
        
        return output
    
    def _log_result(self, result: RiskOutput):
        """记录风控结果到日志"""
        if result.action == "ALLOW":
            logger.info(f"风控通过: {result.action}, rules={result.triggered_rules}")
        elif result.action == "ADJUST":
            logger.warning(f"风控调整: {result.action}, qty={result.adjusted_quantity}, reasons={result.reasons}")
        else:
            logger.warning(f"风控拒绝: {result.action}, reasons={result.reasons}")


# ==================== 便捷函数 ====================

def check_trade(
    trade_date: date,
    account: AccountSnapshot,
    positions: list[Position],
    market: MarketState,
    symbol: str,
    action: str,
    **kwargs
) -> RiskOutput:
    """
    便捷风控检查函数
    """
    guard = RiskGuard()
    return guard.check(
        trade_date=trade_date,
        account=account,
        positions=positions,
        market=market,
        symbol=symbol,
        action=action,
        **kwargs
    )
