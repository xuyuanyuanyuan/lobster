"""
lobster_app.push - 微信推送模块

提供四类推送：
1. 早间简报 - 开盘前
2. 盘中异动提醒 - 触发时
3. 收盘复盘 - 收盘后
4. 异常告警 - 系统错误时

⚠️ 当前阶段仅支持控制台输出，微信/MCP 后续接入

主要组件：
- WechatPush: 推送器
- AlertPusher: 告警推送器
- DailyPushJob: 定时任务
- PushTemplate: 消息模板

使用示例：
```python
from lobster_app.push import WechatPush, AlertPusher, DailyPushJob
from datetime import date

# 初始化推送器
pusher = WechatPush(channel="CONSOLE")

# 推送早间简报
pusher.push_morning_brief(
    trade_date=date.today(),
    market_state="NEUTRAL",
    sentiment_score=0.5,
    hot_topics=[{"topic": "两 会", "sentiment": "positive"}],
    position_suggestion={"action": "MAINTAIN", "target_ratio": 0.5, "reasoning": "建议"},
    account_summary={"cash": 50000, "total_assets": 100000, "positions_count": 1}
)

# 告警推送
alerts = AlertPusher(pusher)
alerts.notify_risk_reject(date.today(), "600519.SH", "BUY", ["资金不足"])
```
"""
from .push_template import PushTemplate
from .wechat_push import WechatPush, PushMessage, PushResult, create_pusher
from .daily_push_job import DailyPushJob, schedule_daily_jobs
from .alert_push_job import AlertPusher

__all__ = [
    # 模板
    "PushTemplate",
    # 推送器
    "WechatPush",
    "create_pusher",
    "PushMessage",
    "PushResult",
    # 任务
    "DailyPushJob",
    "schedule_daily_jobs",
    # 告警
    "AlertPusher",
]
