# lobster_app/logs module

"""
logs - 记录模块

提供统一的日志记录接口，所有日志以 JSONL 格式写入 lobster_app/logs/ 目录：

- system_logger:    系统日志（启动/关闭/模块加载/错误）
- analysis_logger:  分析日志（数据获取/LLM决策/信号生成）
- trade_logger:     交易日志（下单/成交/持仓/风控拦截）
- push_logger:      推送日志（微信推送/发送状态）

日志文件按日期分割：
- system_2026-03-28.jsonl
- analysis_2026-03-28.jsonl
- trade_2026-03-28.jsonl
- push_2026-03-28.jsonl
"""

from .schemas import (
    # 通用
    BaseLog,
    LogLevel,
    # System
    SystemLog,
    SystemEvent,
    # Analysis
    AnalysisLog,
    AnalysisEvent,
    # Trade
    TradeLog,
    TradeAction,
    TradeStatus,
    # Push
    PushLog,
    PushChannel,
    PushStatus,
    # Config
    LogFileConfig,
    DEFAULT_LOG_CONFIG,
)

from .system_logger import SystemLogger, system_logger
from .analysis_logger import AnalysisLogger, analysis_logger
from .trade_logger import TradeLogger, trade_logger
from .push_logger import PushLogger, push_logger

__all__ = [
    # schemas
    "BaseLog",
    "LogLevel",
    "SystemLog",
    "SystemEvent",
    "AnalysisLog",
    "AnalysisEvent",
    "TradeLog",
    "TradeAction",
    "TradeStatus",
    "PushLog",
    "PushChannel",
    "PushStatus",
    "LogFileConfig",
    "DEFAULT_LOG_CONFIG",
    # loggers
    "SystemLogger",
    "system_logger",
    "AnalysisLogger",
    "analysis_logger",
    "TradeLogger",
    "trade_logger",
    "PushLogger",
    "push_logger",
]
