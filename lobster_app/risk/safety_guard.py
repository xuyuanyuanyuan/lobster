"""
risk/safety_guard.py — 风控安全模块（骨架）

⚠️ 安全原则：所有交易指令必须先经过此模块校验，通过后才能执行。
"""

import os
from loguru import logger


# 安全常量 —— 禁止修改
PAPER_TRADE_ONLY: bool = os.getenv("PAPER_TRADE_ONLY", "true").lower() == "true"


class SafetyGuard:
    """
    风控校验器
    
    负责：
    - 强制模拟盘保护
    - 单标的仓位上限校验
    - 日亏损熔断
    """

    def __init__(
        self,
        max_position_pct: float = 0.3,
        max_daily_loss_pct: float = 0.05,
    ):
        self.max_position_pct = max_position_pct
        self.max_daily_loss_pct = max_daily_loss_pct
        self._daily_loss: float = 0.0

        if not PAPER_TRADE_ONLY:
            raise RuntimeError(
                "🔴 PAPER_TRADE_ONLY 必须为 True！拒绝启动真实交易模式。"
            )
        logger.info("✅ SafetyGuard 初始化完成（模拟盘模式）")

    def check_order(self, symbol: str, value: float, total_portfolio: float) -> bool:
        """
        校验下单请求是否合规。
        
        Args:
            symbol: 标的代码
            value: 本次交易金额（元）
            total_portfolio: 当前总资产（元）
            
        Returns:
            True 表示通过，False 表示拒绝
        """
        if value / total_portfolio > self.max_position_pct:
            logger.warning(
                f"⚠️ 风控拦截：{symbol} 单笔交易 {value:.0f} 超过仓位上限 "
                f"{self.max_position_pct*100:.0f}%"
            )
            return False
        return True

    def check_daily_loss(self, current_loss_pct: float) -> bool:
        """
        检查日亏损是否触发熔断。
        
        Args:
            current_loss_pct: 当日亏损比例（正数表示亏损）
            
        Returns:
            True 表示可以继续交易，False 表示熔断
        """
        if current_loss_pct >= self.max_daily_loss_pct:
            logger.error(
                f"🔴 熔断触发：当日亏损 {current_loss_pct*100:.2f}% 超过阈值 "
                f"{self.max_daily_loss_pct*100:.0f}%，停止今日交易。"
            )
            return False
        return True
