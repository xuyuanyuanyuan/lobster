# lobster_app/skills module

"""
skills - 交易技能模块

提供各类分析技能，用于生成交易信号：

- time_series_skill:    时序分析（技术指标 + 规则信号）
- news_finance_skill:   新闻与财报分析（文本情感 + 财务评分）
- signal_fusion_skill:  信号融合（多源信号加权融合）
- strategy_backtest_skill: 回测辅助（绩效统计 + 策略对比）

所有技能输出统一的 UnifiedSignal 格式，便于后续处理。
"""

from .schemas import (
    # 通用
    UnifiedSignal,
    SignalDirection,
    SignalSource,
    RiskLevel,
    # 分析结果
    TimeSeriesAnalysis,
    IndicatorValue,
    NewsAnalysis,
    TextSentiment,
    KeyEvent,
    EarningsAnalysis,
    FusedSignal,
    # 回测
    BacktestResult,
    BacktestTrade,
    # 配置
    SkillConfig,
    DEFAULT_SKILL_CONFIG,
)

from .time_series_skill import (
    TimeSeriesSkill,
    time_series_skill,
    analyze_time_series,
)

from .news_finance_skill import (
    NewsFinanceSkill,
    news_finance_skill,
    analyze_news,
    analyze_earnings,
)

from .signal_fusion_skill import (
    SignalFusionSkill,
    signal_fusion_skill,
    fuse_signals,
)

from .strategy_backtest_skill import (
    StrategyBacktestSkill,
    strategy_backtest_skill,
    backtest,
)

__all__ = [
    # schemas
    "UnifiedSignal",
    "SignalDirection",
    "SignalSource",
    "RiskLevel",
    "TimeSeriesAnalysis",
    "IndicatorValue",
    "NewsAnalysis",
    "TextSentiment",
    "KeyEvent",
    "EarningsAnalysis",
    "FusedSignal",
    "BacktestResult",
    "BacktestTrade",
    "SkillConfig",
    "DEFAULT_SKILL_CONFIG",
    # time_series
    "TimeSeriesSkill",
    "time_series_skill",
    "analyze_time_series",
    # news_finance
    "NewsFinanceSkill",
    "news_finance_skill",
    "analyze_news",
    "analyze_earnings",
    # signal_fusion
    "SignalFusionSkill",
    "signal_fusion_skill",
    "fuse_signals",
    # backtest
    "StrategyBacktestSkill",
    "strategy_backtest_skill",
    "backtest",
]
