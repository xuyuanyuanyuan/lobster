"""
event_blocker.py — 事件拦截规则

检查：
- 财报发布前禁交易
- 数据缺失/异常时禁止交易
- 市场数据质量检查
"""
import logging
from datetime import date, timedelta
from typing import Optional
from .risk_schema import RiskInput, RiskAction, RiskLevel, RiskConfig

logger = logging.getLogger(__name__)


class EventBlockerRule:
    """事件拦截规则"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
        
        # 模拟财报发布日期（实际应从数据源获取）
        # 这里使用 mock 数据
        self._mock_earnings_dates = {
            "600519.SH": [date(2026, 4, 25)],  # 茅台一季报
            "000858.SZ": [date(2026, 4, 28)],  # 五粮液一季报
            "000001.SH": [date(2026, 4, 30)],  # 平安银行一季报
        }
    
    def check(self, risk_input: RiskInput) -> tuple[RiskAction, list[str]]:
        """
        检查事件拦截
        
        Returns:
            (action, triggered_rules)
        """
        triggered = []
        reasons = []
        action = "ALLOW"
        
        symbol = risk_input.symbol
        trade_date = risk_input.trade_date
        action_type = risk_input.action
        
        # 1. 财报前禁交易日检查
        if action_type == "BUY":
            earnings_blocked = self._check_earnings_blackout(symbol, trade_date)
            if earnings_blocked:
                action = "REJECT"
                triggered.append("EARNINGS_BLACKOUT")
                reasons.append(earnings_blocked)
                logger.warning(f"风控: 财报前禁交易 {symbol}")
        
        # 2. 数据质量检查
        data_blocked = self._check_data_quality(risk_input)
        if data_blocked:
            action = "REJECT"
            triggered.append("DATA_QUALITY")
            reasons.append(data_blocked)
            logger.warning(f"风控: 数据质量拦截 {symbol}")
        
        # 3. 非交易时段检查
        if not risk_input.market.is_trading_hours and action_type == "BUY":
            # 盘后只允许卖出，不允许买入
            action = "WAIT"
            triggered.append("AFTER_HOURS")
            reasons.append("非交易时段，建议等待")
        
        # 4. 高波动市场警告
        if risk_input.market.overall == "VOLATILE" and action_type == "BUY":
            triggered.append("VOLATILE_MARKET_WARNING")
            reasons.append("当前市场波动较大，建议谨慎操作")
        
        if triggered:
            logger.info(f"事件拦截检查: {action}, triggered={triggered}")
        
        return RiskAction(
            action=action,
            reasons=reasons
        ), triggered
    
    def _check_earnings_blackout(self, symbol: str, trade_date: date) -> Optional[str]:
        """
        检查是否在财报禁易期内
        
        Returns:
            None 表示不禁易，str 表示禁易原因
        """
        if symbol not in self._mock_earnings_dates:
            return None
        
        earnings_dates = self._mock_earnings_dates[symbol]
        
        for earnings_date in earnings_dates:
            # 财报前 N 天到财报发布后 1 天为禁易期
            blackout_start = earnings_date - timedelta(days=self.config.earnings_blackout_days)
            blackout_end = earnings_date + timedelta(days=1)
            
            if blackout_start <= trade_date <= blackout_end:
                days_until = (earnings_date - trade_date).days
                return (
                    f"{symbol} 即将发布财报（{earnings_date.strftime('%m月%d日')}），"
                    f"距离 {self.config.earnings_blackout_days} 天禁易期，"
                    f"还有 {days_until} 天，建议等待"
                )
        
        return None
    
    def _check_data_quality(self, risk_input: RiskInput) -> Optional[str]:
        """检查数据质量"""
        market = risk_input.market
        
        # 1. 数据缺失
        if market.data_quality == "MISSING":
            if not self.config.allow_missing_data:
                return f"数据缺失：{risk_input.symbol} 市场数据不可用，禁止交易"
        
        # 2. 数据延迟
        elif market.data_quality == "DELAYED":
            if not self.config.allow_delayed_data:
                return f"数据延迟：{risk_input.symbol} 数据延迟，不建议交易"
        
        return None
    
    def update_earnings_dates(self, symbol: str, dates: list[date]):
        """更新财报发布日期（外部数据源接入）"""
        self._mock_earnings_dates[symbol] = dates
