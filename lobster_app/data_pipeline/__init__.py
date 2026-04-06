# lobster_app/data_pipeline module

"""
data_pipeline - 信息获取模块

提供统一的数据获取接口，支持多数据源抽象：
- market_fetcher: 行情数据（K线）
- news_fetcher: 新闻资讯
- earnings_fetcher: 财务报告
- macro_fetcher: 宏观经济指标
- daily_brief_builder: 每日简报汇总

所有 Fetcher 支持 Mock 数据运行，无 API 时自动降级。
"""

# 数据结构
from .schemas import (
    # 行情
    OHLCV,
    MarketSnapshot,
    # 新闻
    NewsItem,
    NewsCollection,
    # 财报
    FinancialMetric,
    EarningsReport,
    EarningsCollection,
    # 宏观
    MacroIndicator,
    MacroCollection,
    # 简报
    MarketSummary,
    SectorPerformance,
    DailyBriefSection,
    DailyBrief,
    # 配置
    FetcherConfig,
    FetcherResult,
)

# Fetcher
from .market_fetcher import (
    BaseMarketFetcher,
    get_market_fetcher,
    fetch_market_data,
)

from .news_fetcher import (
    BaseNewsFetcher,
    get_news_fetcher,
    fetch_news,
)

from .earnings_fetcher import (
    BaseEarningsFetcher,
    get_earnings_fetcher,
    fetch_earnings,
)

from .macro_fetcher import (
    BaseMacroFetcher,
    get_macro_fetcher,
    fetch_macro,
)

from .daily_brief_builder import (
    DailyBriefBuilder,
    build_daily_brief,
)

__all__ = [
    # schemas
    "OHLCV",
    "MarketSnapshot",
    "NewsItem",
    "NewsCollection",
    "FinancialMetric",
    "EarningsReport",
    "EarningsCollection",
    "MacroIndicator",
    "MacroCollection",
    "MarketSummary",
    "SectorPerformance",
    "DailyBriefSection",
    "DailyBrief",
    "FetcherConfig",
    "FetcherResult",
    # market
    "BaseMarketFetcher",
    "get_market_fetcher",
    "fetch_market_data",
    # news
    "BaseNewsFetcher",
    "get_news_fetcher",
    "fetch_news",
    # earnings
    "BaseEarningsFetcher",
    "get_earnings_fetcher",
    "fetch_earnings",
    # macro
    "BaseMacroFetcher",
    "get_macro_fetcher",
    "fetch_macro",
    # daily brief
    "DailyBriefBuilder",
    "build_daily_brief",
]
