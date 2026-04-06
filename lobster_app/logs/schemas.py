"""
logs/schemas.py - 记录模块统一数据结构定义

本模块定义所有日志的 JSON Schema，确保：
1. 统一的字段命名
2. 可追溯的时间线
3. 便于后续检索和复盘
"""

from datetime import datetime
from typing import Literal, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


# ============================================================
# 1. 通用日志头
# ============================================================

class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class BaseLog(BaseModel):
    """
    所有日志的通用字段
    
    每个日志条目都包含这些字段，确保可追溯性
    """
    # 必须字段
    timestamp: datetime = Field(default_factory=datetime.now)
    log_type: str  # 日志类型：system / analysis / trade / push
    
    # 可选字段
    level: LogLevel = LogLevel.INFO
    message: Optional[str] = None          # 人类可读的消息摘要
    details: Optional[dict] = None         # 详细信息（dict）
    error: Optional[str] = None            # 错误信息（如果有）


# ============================================================
# 2. System 日志（系统日志）
# ============================================================

class SystemEvent(str, Enum):
    """系统事件类型"""
    STARTUP = "STARTUP"                    # 系统启动
    SHUTDOWN = "SHUTDOWN"                  # 系统关闭
    MODULE_LOAD = "MODULE_LOAD"           # 模块加载
    MODULE_ERROR = "MODULE_ERROR"          # 模块错误
    SCHEDULED_TASK = "SCHEDULED_TASK"     # 定时任务
    CONFIG_CHANGE = "CONFIG_CHANGE"       # 配置变更
    UNKNOWN_ERROR = "UNKNOWN_ERROR"       # 未知错误


class SystemLog(BaseLog):
    """
    系统日志 - 记录系统级事件
    
    用于追踪：
    - 何时启动/关闭
    - 模块加载状态
    - 异常和错误
    - 配置变更
    """
    log_type: Literal["system"] = "system"
    event: SystemEvent
    module_name: Optional[str] = None      # 涉及的模块名
    duration_ms: Optional[int] = None       # 操作耗时（毫秒）
    
    # 运行环境
    environment: Optional[dict] = None     # 如 Python 版本、操作系统等


# ============================================================
# 3. Analysis 日志（分析日志）
# ============================================================

class AnalysisEvent(str, Enum):
    """分析事件类型"""
    DATA_FETCH = "DATA_FETCH"             # 数据获取
    NEWS_SUMMARY = "NEWS_SUMMARY"         # 新闻摘要
    TECHNICAL_ANALYSIS = "TECHNICAL_ANALYSIS"  # 技术分析
    LLM_DECISION_INPUT = "LLM_DECISION_INPUT"  # LLM 决策输入
    LLM_DECISION_OUTPUT = "LLM_DECISION_OUTPUT"  # LLM 决策输出
    SIGNAL_GENERATED = "SIGNAL_GENERATED" # 信号生成


class AnalysisLog(BaseLog):
    """
    分析日志 - 记录数据分析和 LLM 决策过程
    
    用于追踪：
    - 何时获取了哪些数据
    - 新闻/财报的摘要
    - 技术指标计算结果
    - LLM 的输入和输出
    - 生成的交易信号
    """
    log_type: Literal["analysis"] = "analysis"
    event: AnalysisEvent
    
    # 数据上下文
    symbols: list[str] = []                # 涉及的股票
    trade_date: Optional[str] = None      # 交易日期
    
    # 分析结果
    data_summary: Optional[dict] = None  # 数据摘要
    llm_prompt: Optional[str] = None      # LLM 输入（脱敏）
    llm_response: Optional[dict] = None  # LLM 输出（结构化）
    signals: list[dict] = []              # 生成的信号列表


# ============================================================
# 4. Trade 日志（交易日志）
# ============================================================

class TradeAction(str, Enum):
    """交易动作"""
    BUY = "BUY"                            # 买入
    SELL = "SELL"                         # 卖出
    CANCEL = "CANCEL"                     # 撤单
    POSITION_CHANGE = "POSITION_CHANGE"  # 持仓变动


class TradeStatus(str, Enum):
    """交易状态"""
    PENDING = "PENDING"                   # 待成交
    FILLED = "FILLED"                    # 已成交
    CANCELLED = "CANCELLED"              # 已撤单
    REJECTED = "REJECTED"                # 被拒绝
    FAILED = "FAILED"                    # 失败


class TradeLog(BaseLog):
    """
    交易日志 - 记录模拟盘所有交易操作
    
    用于追踪：
    - 何时下单、撤单
    - 成交价格和数量
    - 持仓变化
    - 风控拦截
    """
    log_type: Literal["trade"] = "trade"
    event: TradeAction
    
    # 订单信息
    order_id: Optional[str] = None        # 订单ID
    symbol: Optional[str] = None          # 股票代码
    quantity: Optional[int] = None        # 数量
    price: Optional[float] = None        # 价格
    order_type: Optional[str] = None      # 订单类型：MARKET / LIMIT
    
    # 执行结果
    status: TradeStatus = TradeStatus.PENDING
    filled_price: Optional[float] = None # 成交价
    filled_quantity: Optional[int] = None  # 成交数量
    filled_at: Optional[datetime] = None # 成交时间
    
    # 账户快照
    account_snapshot: Optional[dict] = None  # 下单前后账户状态
    
    # 风控
    risk_check_passed: bool = True       # 是否通过风控
    risk_reason: Optional[str] = None    # 风控拒绝原因（如有）


# ============================================================
# 5. Push 日志（推送日志）
# ============================================================

class PushChannel(str, Enum):
    """推送渠道"""
    WXPUSHER = "WXPUSHER"                # WxPusher
    WECHAT_WEBHOOK = "WECHAT_WEBHOOK"    # 企业微信 webhook
    EMAIL = "EMAIL"                       # 邮件
    DINGTALK = "DINGTALK"                # 钉钉


class PushStatus(str, Enum):
    """推送状态"""
    PENDING = "PENDING"                   # 待发送
    SENT = "SENT"                        # 已发送
    FAILED = "FAILED"                    # 发送失败


class PushLog(BaseLog):
    """
    推送日志 - 记录微信推送的所有内容
    
    用于追踪：
    - 何时发送了什么内容
    - 发送状态
    - 失败原因（如果有）
    """
    log_type: Literal["push"] = "push"
    channel: PushChannel
    
    # 推送内容
    title: Optional[str] = None           # 标题
    content: Optional[str] = None        # 内容（脱敏）
    recipients: list[str] = []           # 接收人/群
    
    # 发送状态
    status: PushStatus = PushStatus.PENDING
    sent_at: Optional[datetime] = None    # 发送时间
    response: Optional[dict] = None      # 第三方响应
    
    # 关联事件
    related_trade: Optional[dict] = None # 关联的交易（如有）
    related_decision: Optional[dict] = None  # 关联的决策（如有）


# ============================================================
# 6. 日志文件管理
# ============================================================

class LogFileConfig(BaseModel):
    """日志文件配置"""
    log_dir: str = "lobster_app/logs"    # 日志目录
    
    # 文件名模板
    system_log_file: str = "system_{date}.jsonl"
    analysis_log_file: str = "analysis_{date}.jsonl"
    trade_log_file: str = "trade_{date}.jsonl"
    push_log_file: str = "push_{date}.jsonl"
    
    # 保留策略
    retention_days: int = 90             # 保留 90 天


# 全局配置
DEFAULT_LOG_CONFIG = LogFileConfig()
