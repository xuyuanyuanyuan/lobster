"""
daily_push_job.py — 定时推送任务

定时任务：
1. 早间简报 (开盘前)
2. 收盘复盘 (收盘后)

使用 schedule 或直接调用
"""
import logging
from datetime import date, datetime, time
from typing import Optional

logger = logging.getLogger(__name__)


class DailyPushJob:
    """
    每日推送任务
    
    整合各个模块的数据，生成推送内容
    """
    
    def __init__(
        self,
        pusher,
        data_pipeline=None,
        decision_engine=None,
        paper_executor=None,
    ):
        """
        初始化每日推送任务
        
        Args:
            pusher: WechatPush 实例
            data_pipeline: 数据管道（可选）
            decision_engine: 决策引擎（可选）
            paper_executor: 模拟执行器（可选）
        """
        self.pusher = pusher
        self.data_pipeline = data_pipeline
        self.decision_engine = decision_engine
        self.paper_executor = paper_executor
        
        logger.info("DailyPushJob 初始化完成")
    
    def run_morning_brief(
        self,
        trade_date: date,
        symbols: list[str],
    ) -> bool:
        """
        执行早间简报推送
        
        Args:
            trade_date: 交易日期
            symbols: 关注的股票列表
            
        Returns:
            是否成功
        """
        logger.info(f"执行早间简报: {trade_date}")
        
        try:
            # 1. 获取每日简报
            if self.data_pipeline:
                from lobster_app.data_pipeline import build_daily_brief
                brief = build_daily_brief(symbols, trade_date)
                market_state = brief.sections[0].data if brief.sections else {}
            else:
                market_state = {"overall": "NEUTRAL", "sentiment": 0.5}
            
            # 2. 获取决策建议
            if self.decision_engine:
                from lobster_app.decision import make_decision
                decision = make_decision(trade_date, symbols)
                position_suggestion = {
                    "action": decision.position_suggestion.action,
                    "target_ratio": decision.position_suggestion.target_ratio,
                    "reasoning": decision.position_suggestion.reasoning,
                }
                hot_topics = [
                    {"topic": t.topic, "sentiment": t.sentiment}
                    for t in decision.hot_topics[:3]
                ]
            else:
                position_suggestion = {"action": "MAINTAIN", "target_ratio": 0.5, "reasoning": "默认建议"}
                hot_topics = []
            
            # 3. 获取账户状态
            if self.paper_executor:
                account_summary = self.paper_executor.get_account_summary()
            else:
                account_summary = {"cash": 100000, "total_assets": 100000, "positions_count": 0}
            
            # 4. 推送
            result = self.pusher.push_morning_brief(
                trade_date=trade_date,
                market_state=market_state.get("overall", "NEUTRAL"),
                sentiment_score=market_state.get("sentiment", 0.5),
                hot_topics=hot_topics,
                position_suggestion=position_suggestion,
                account_summary=account_summary,
            )
            
            logger.info(f"早间简报推送结果: {result.success}")
            return result.success
            
        except Exception as e:
            logger.error(f"早间简报推送失败: {e}", exc_info=True)
            self.pusher.push_error_alert(
                error_type="PUSH",
                error_message=f"早间简报推送失败: {str(e)}"
            )
            return False
    
    def run_closing_review(
        self,
        trade_date: date,
    ) -> bool:
        """
        执行收盘复盘推送
        
        Args:
            trade_date: 交易日期
            
        Returns:
            是否成功
        """
        logger.info(f"执行收盘复盘: {trade_date}")
        
        try:
            # 1. 获取交易记录
            if self.paper_executor:
                # 获取持仓
                positions = []
                for symbol, pos in self.paper_executor.get_positions().items():
                    positions.append({
                        "symbol": symbol,
                        "quantity": pos["quantity"],
                        "pnl_pct": 0,  # 简化
                    })
                
                # 简化：假设有交易记录
                trades = self.paper_executor.portfolio.trade_history[-5:] if self.paper_executor.portfolio.trade_history else []
                
                # 账户摘要
                account_summary = self.paper_executor.get_account_summary()
                
                # 计算当日盈亏
                daily_pnl = sum(
                    t.get("amount", 0) * (-1 if t.get("action") == "BUY" else 1)
                    for t in trades
                )
                daily_pnl_pct = daily_pnl / account_summary.get("total_assets", 100000) * 100
            else:
                positions = []
                trades = []
                account_summary = {"cash": 100000, "total_assets": 100000, "return_pct": 0}
                daily_pnl = 0
                daily_pnl_pct = 0
            
            # 2. 推送
            result = self.pusher.push_closing_review(
                trade_date=trade_date,
                trades=trades,
                account_summary=account_summary,
                positions=positions,
                daily_pnl=daily_pnl,
                daily_pnl_pct=daily_pnl_pct,
            )
            
            logger.info(f"收盘复盘推送结果: {result.success}")
            return result.success
            
        except Exception as e:
            logger.error(f"收盘复盘推送失败: {e}", exc_info=True)
            self.pusher.push_error_alert(
                error_type="PUSH",
                error_message=f"收盘复盘推送失败: {str(e)}"
            )
            return False


# ==================== 定时调度 ====================

def schedule_daily_jobs(
    pusher,
    morning_time: time = time(8, 30),  # 早8:30
    closing_time: time = time(15, 5),   # 收盘后
):
    """
    调度每日任务（使用 schedule 库）
    
    示例：
    ```python
    import schedule
    from lobster_app.push import WechatPush, schedule_daily_jobs
    
    pusher = WechatPush()
    scheduler = schedule_daily_jobs(pusher)
    
    # 运行调度
    while True:
        schedule.run_pending()
    ```
    """
    try:
        import schedule
    except ImportError:
        logger.warning("schedule 库未安装，请手动调用任务")
        return None
    
    job = DailyPushJob(pusher)
    
    # 早间简报
    schedule.every().day.at(morning_time.strftime("%H:%M")).do(
        job.run_morning_brief,
        trade_date=date.today(),
        symbols=["600519.SH", "000858.SZ"]
    )
    
    # 收盘复盘
    schedule.every().day.at(closing_time.strftime("%H:%M")).do(
        job.run_closing_review,
        trade_date=date.today()
    )
    
    logger.info(f"定时任务已设置: 早间 {morning_time}, 收盘 {closing_time}")
    return schedule
