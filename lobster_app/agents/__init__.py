# lobster_app/agents module

"""
agents - Agent 主控模块

提供金融小龙虾 Agent 的完整主控流程：

- LobsterAgent: 主控 Agent 类
- morning_run: 早报分析便捷函数
- close_run: 收盘复盘便捷函数
- AgentContext: 运行上下文
- RunMode: 运行模式枚举

使用示例：
```python
from lobster_app.agents import LobsterAgent, morning_run, close_run
from datetime import date

# 方式1: 使用便捷函数
result = morning_run(trade_date=date.today())

# 方式2: 使用 Agent 类
agent = LobsterAgent()
result = agent.morning_run(trade_date=date.today(), symbols=['600519.SH'])
result = agent.close_run(trade_date=date.today())

# 查看账户状态
summary = agent.get_account_summary()
```
"""

from .lobster_agent import (
    LobsterAgent,
    AgentContext,
    RunMode,
    morning_run,
    close_run,
)

__all__ = [
    "LobsterAgent",
    "AgentContext",
    "RunMode",
    "morning_run",
    "close_run",
]
