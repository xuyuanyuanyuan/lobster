"""
alert_push_job.py — 告警推送任务

实时告警场景：
1. 风控拦截 - 交易被风控拒绝
2. 止损触发 - 持仓触发止损
3. 信号生成 - 产生交易信号
4. 系统异常 - 程序出错

使用方式：
```python
from lobster_app.push import AlertPusher

alerts = AlertPusher(pusher)
alerts.notify_risk_reject(symbol, reasons)
alerts.notify_stop_loss(symbol, pnl_pct)
```
"""
import logging
from datetime import date
from typing import Optional

logger = logging.getLogger(__name__)


class AlertPusher:
    """
    告警推送器
    
    实时推送各类告警信息
    """
    
    def __init__(self, pusher):
        """
        初始化告警推送器
        
        Args:
            pusher: WechatPush 实例
        """
        self.pusher = pusher
        
        # 告警计数（用于限流）
        self.alert_counts: dict[str, int] = {}
        
        logger.info("AlertPusher 初始化完成")
    
    def notify_risk_reject(
        self,
        trade_date: date,
        symbol: str,
        action: str,
        reasons: list[str],
        risk_level: str = "MEDIUM",
    ) -> bool:
        """
        通知风控拦截
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            action: 原始操作
            reasons: 拒绝原因
            risk_level: 风险等级
            
        Returns:
            是否成功
        """
        logger.info(f"风控拦截告警: {symbol} {action}")
        
        return self.pusher.push_intraday_alert(
            trade_date=trade_date,
            alert_type="RISK",
            symbol=symbol,
            action=action,
            reasons=reasons,
            risk_level=risk_level,
        ).success
    
    def notify_stop_loss(
        self,
        trade_date: date,
        symbol: str,
        pnl_pct: float,
        current_price: float,
    ) -> bool:
        """
        通知止损触发
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            pnl_pct: 盈亏比例
            current_price: 当前价格
        """
        logger.warning(f"止损触发告警: {symbol} {pnl_pct:.1f}%")
        
        reasons = [
            f"亏损 {pnl_pct:.1f}% 触发止损线",
            f"当前价格 ¥{current_price:.2f}",
            "建议执行止损操作"
        ]
        
        return self.pusher.push_intraday_alert(
            trade_date=trade_date,
            alert_type="RISK",
            symbol=symbol,
            action="SELL",
            reasons=reasons,
            risk_level="HIGH",
        ).success
    
    def notify_signal(
        self,
        trade_date: date,
        symbol: str,
        action: str,
        confidence: float,
        reasons: list[str],
    ) -> bool:
        """
        通知交易信号
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            action: 操作建议
            confidence: 置信度
            reasons: 理由
        """
        logger.info(f"交易信号告警: {symbol} {action}")
        
        # 置信度决定风险等级
        risk_level = "LOW" if confidence > 0.7 else "MEDIUM" if confidence > 0.5 else "HIGH"
        
        # 添加置信度到理由
        reasons = reasons + [f"置信度 {confidence:.0%}"]
        
        return self.pusher.push_intraday_alert(
            trade_date=trade_date,
            alert_type="SIGNAL",
            symbol=symbol,
            action=action,
            reasons=reasons,
            risk_level=risk_level,
        ).success
    
    def notify_trade_executed(
        self,
        trade_date: date,
        symbol: str,
        action: str,
        quantity: int,
        price: float,
    ) -> bool:
        """
        通知交易执行
        
        Args:
            trade_date: 交易日期
            symbol: 股票代码
            action: 操作
            quantity: 数量
            price: 价格
        """
        logger.info(f"交易执行告警: {symbol} {action}")
        
        reasons = [
            f"{action} {quantity} 股",
            f"成交价 ¥{price:.2f}",
            f"成交金额 ¥{quantity * price:,.0f}"
        ]
        
        return self.pusher.push_intraday_alert(
            trade_date=trade_date,
            alert_type="TRADE",
            symbol=symbol,
            action=action,
            reasons=reasons,
            risk_level="LOW",
        ).success
    
    def notify_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[dict] = None,
    ) -> bool:
        """
        通知系统异常
        
        Args:
            error_type: 错误类型
            error_message: 错误信息
            context: 上下文
        """
        logger.error(f"系统异常告警: {error_type} - {error_message}")
        
        return self.pusher.push_error_alert(
            error_type=error_type,
            error_message=error_message,
            context=context,
        ).success
    
    # ==================== 限流控制 ====================
    
    def _check_rate_limit(self, alert_type: str, max_per_hour: int = 10) -> bool:
        """
        检查告警限流
        
        Args:
            alert_type: 告警类型
            max_per_hour: 每小时最大次数
            
        Returns:
            是否允许发送
        """
        import time
        
        current_hour = int(time.time() / 3600)
        key = f"{alert_type}_{current_hour}"
        
        count = self.alert_counts.get(key, 0)
        
        if count >= max_per_hour:
            logger.warning(f"告警限流: {alert_type} 达到每小时上限 {max_per_hour}")
            return False
        
        self.alert_counts[key] = count + 1
        return True
