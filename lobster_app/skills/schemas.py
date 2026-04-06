"""
skills/schemas.py - 交易技能统一数据结构定义

本模块定义所有 Skills 模块的输入输出 Schema：
1. 统一交易信号格式（UnifiedSignal）
2. 时序分析结果（TimeSeriesAnalysis）
3. 文本分析结果（TextAnalysis）
4. 融合信号（FusedSignal）

所有输出格式与 alpha_core 兼容，便于后续集成。
"""

from datetime import datetime, date
from typing import Literal, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


# ============================================================
# 1. 交易方向
# ============================================================

class SignalDirection(str, Enum):
    """交易信号方向"""
    LONG = "LONG"           # 做多
    SHORT = "SHORT"         # 做空
    CLOSE_LONG = "CLOSE_LONG"   # 平多
    CLOSE_SHORT = "CLOSE_SHORT" # 平空
    HOLD = "HOLD"           # 持有/观望


class SignalSource(str, Enum):
    """信号来源"""
    TIME_SERIES = "TIME_SERIES"       # 时序分析
    NEWS_ANALYSIS = "NEWS_ANALYSIS"   # 新闻分析
    EARNINGS_ANALYSIS = "EARNINGS_ANALYSIS"  # 财报分析
    FUSION = "FUSION"                 # 融合信号
    LLM_DECISION = "LLM_DECISION"     # LLM 决策


class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# ============================================================
# 2. 统一交易信号
# ============================================================

class UnifiedSignal(BaseModel):
    """
    统一交易信号
    
    这是所有 Skills 模块的输出标准格式：
    - time_series_skill → UnifiedSignal
    - news_finance_skill → UnifiedSignal
    - signal_fusion_skill → FusedSignal (包含多个 UnifiedSignal)
    """
    # 必须字段
    symbol: str                          # 股票代码
    direction: SignalDirection           # 交易方向
    confidence: float = Field(ge=0.0, le=1.0)  # 置信度 0-1
    
    # 可选字段
    source: SignalSource                 # 信号来源
    timestamp: datetime = Field(default_factory=datetime.now)
    trade_date: Optional[date] = None   # 交易日期
    
    # 分析详情
    reasons: list[str] = []             # 原因/逻辑
    indicators: dict = {}                # 使用的技术指标
    risk_level: RiskLevel = RiskLevel.MEDIUM
    risk_note: Optional[str] = None     # 风险提示
    
    # 扩展字段（供 alpha_core 集成使用）
    raw_data: Optional[dict] = None      # 原始分析数据
    metadata: Optional[dict] = None      # 元数据


# ============================================================
# 3. 时序分析结果
# ============================================================

class IndicatorValue(BaseModel):
    """单个技术指标值"""
    name: str
    value: float
    threshold: Optional[float] = None    # 阈值
    signal: Optional[str] = None         # 信号方向


class TimeSeriesAnalysis(BaseModel):
    """
    时序分析结果
    
    包含：
    - 技术指标计算结果
    - 规则判断信号
    - 简单 ML 模型预测（如有）
    """
    symbol: str
    trade_date: date
    
    # K线数据摘要
    price_current: float                # 当前价格
    price_change_pct: float             # 涨跌幅
    volume_avg: float                   # 平均成交量
    
    # 技术指标
    indicators: list[IndicatorValue] = []
    
    # 规则信号
    rule_signals: dict = {}             # 规则触发情况
    
    # 简单预测（可选）
    prediction: Optional[dict] = None    # 如 {"direction": "UP", "probability": 0.65}
    
    # 生成的分析信号
    signals: list[UnifiedSignal] = []
    
    # 元数据
    data_source: str = "mock"
    analysis_time_ms: Optional[int] = None


# ============================================================
# 4. 文本分析结果
# ============================================================

class TextSentiment(BaseModel):
    """文本情感"""
    overall: Literal["positive", "neutral", "negative"]
    score: float = Field(ge=-1.0, le=1.0)  # -1 到 1
    
    # 各维度情感
    sentiment_price: Optional[float] = None   # 价格情绪
    sentiment_growth: Optional[float] = None # 成长情绪
    sentiment_risk: Optional[float] = None    # 风险情绪


class KeyEvent(BaseModel):
    """关键事件"""
    event_type: str                      # 事件类型
    title: str
    impact: Literal["positive", "neutral", "negative"]
    sentiment_score: float


class NewsAnalysis(BaseModel):
    """新闻分析结果"""
    symbol: str
    trade_date: date
    
    # 情感分析
    sentiment: TextSentiment
    
    # 关键事件
    key_events: list[KeyEvent] = []
    
    # 摘要
    summary: str = ""
    
    # 生成的分析信号
    signals: list[UnifiedSignal] = []
    
    # 元数据
    data_source: str = "mock"
    news_count: int = 0


class EarningsAnalysis(BaseModel):
    """财报分析结果"""
    symbol: str
    fiscal_year: int
    report_type: str                      # 年报/半年报等
    
    # 财务指标
    revenue_growth: float                 # 营收增长
    profit_growth: float                  # 净利润增长
    roe: float                           # ROE
    debt_ratio: Optional[float] = None    # 资产负债率
    
    # 财务评分
    financial_score: float = Field(ge=0.0, le=100.0)
    
    # 生成的分析信号
    signals: list[UnifiedSignal] = []
    
    # 元数据
    data_source: str = "mock"


# ============================================================
# 5. 融合信号
# ============================================================

class FusedSignal(BaseModel):
    """
    融合信号
    
    整合时序分析 + 新闻分析 + 财报分析的最终信号
    """
    symbol: str
    trade_date: date
    
    # 融合结果
    final_direction: SignalDirection
    final_confidence: float = Field(ge=0.0, le=1.0)
    
    # 各维度信号
    time_series_signal: Optional[UnifiedSignal] = None
    news_signal: Optional[UnifiedSignal] = None
    earnings_signal: Optional[UnifiedSignal] = None
    
    # 融合详情
    fusion_weights: dict = {}            # 各信号权重
    fusion_reason: list[str] = []        # 融合理由
    
    # 风险评估
    risk_level: RiskLevel = RiskLevel.MEDIUM
    risk_notes: list[str] = []           # 风险提示
    stop_loss_pct: Optional[float] = None  # 建议止损比例
    
    # 一致性检查
    signal_agreement: float = Field(ge=0.0, le=1.0)  # 信号一致性 0-1
    
    # 元数据
    timestamp: datetime = Field(default_factory=datetime.now)
    sources_used: list[str] = []          # 使用的数据源


# ============================================================
# 6. 回测结果
# ============================================================

class BacktestTrade(BaseModel):
    """回测单笔交易"""
    trade_id: str
    entry_date: date
    exit_date: Optional[date] = None
    
    symbol: str
    direction: SignalDirection
    
    entry_price: float
    exit_price: Optional[float] = None
    
    quantity: int
    pnl_pct: Optional[float] = None       # 盈亏比例
    holding_days: Optional[int] = None    # 持仓天数


class BacktestResult(BaseModel):
    """回测结果"""
    symbol: str
    start_date: date
    end_date: date
    
    # 统计指标
    total_trades: int
    winning_trades: int
    losing_trades: int
    
    win_rate: float                      # 胜率
    avg_win_pct: float                   # 平均盈利
    avg_loss_pct: float                  # 平均亏损
    
    total_return_pct: float              # 总收益率
    max_drawdown_pct: float              # 最大回撤
    
    # 交易列表
    trades: list[BacktestTrade] = []
    
    # 元数据
    strategy_name: str = "default"
    timestamp: datetime = Field(default_factory=datetime.now)


# ============================================================
# 7. Skill 配置
# ============================================================

class SkillConfig(BaseModel):
    """Skill 配置"""
    use_mock: bool = True                 # 使用 Mock 数据
    enable_ml: bool = False               # 启用 ML 模型（可选）
    fusion_weights: dict = {              # 融合权重
        "time_series": 0.4,
        "news": 0.3,
        "earnings": 0.3,
    }
    
    # 风控参数
    min_confidence: float = 0.5           # 最低置信度
    max_position_pct: float = 0.2        # 最大仓位比例


# 全局默认配置
DEFAULT_SKILL_CONFIG = SkillConfig()
