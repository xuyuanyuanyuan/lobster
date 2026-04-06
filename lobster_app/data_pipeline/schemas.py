"""
data_pipeline 统一数据结构定义

本模块定义所有 fetcher 输出数据的 JSON Schema，确保下游模块（decision / agents）
能以统一格式处理不同数据源的信息。
"""

from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


# ============================================================
# 1. 行情数据 (Market Data)
# ============================================================

class OHLCV(BaseModel):
    """单条 K 线数据（Open/High/Low/Close/Volume）"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: Optional[float] = None  # 成交额


class MarketSnapshot(BaseModel):
    """市场快照 - 某只股票/指数在某时间段内的行情汇总"""
    symbol: str                          # 股票代码，如 "600519.SH"
    name: Optional[str] = None           # 股票名称，如 "贵州茅台"
    start_date: date
    end_date: date
    timeframe: Literal["daily", "60min", "30min", "15min", "5min"]
    ohlcv_list: list[OHLCV]
    
    # 衍生统计
    latest_price: Optional[float] = None
    change_pct: Optional[float] = None    # 涨跌幅
    volume_avg: Optional[float] = None    # 日均成交量
    
    # 元数据
    source: str                          # 数据来源，如 "akshare", "tushare", "mock"
    fetched_at: datetime


# ============================================================
# 2. 新闻数据 (News Data)
# ============================================================

class NewsItem(BaseModel):
    """单条新闻"""
    id: str                              # 新闻唯一标识
    title: str
    content: Optional[str] = None        # 摘要或全文
    url: Optional[str] = None
    published_at: datetime
    source: str                          # 新闻来源，如 "新浪财经", "华尔街日报"
    sentiment: Optional[Literal["positive", "neutral", "negative"]] = None
    tags: list[str] = []                 # 标签，如 ["新能源", "政策"]


class NewsCollection(BaseModel):
    """新闻集合 - 某时间段内的新闻列表"""
    symbols: list[str]                   # 相关股票代码
    start_date: date
    end_date: date
    news_list: list[NewsItem]
    total_count: int
    
    # 元数据
    sources: list[str]                   # 涉及的所有来源
    fetched_at: datetime


# ============================================================
# 3. 财报数据 (Earnings Data)
# ============================================================

class FinancialMetric(BaseModel):
    """单个财务指标"""
    name: str                            # 指标名称，如 "净利润"
    value: Optional[float] = None
    unit: str                            # 单位，如 "亿元", "%"
    yoy: Optional[float] = None          # 同比增长（Year-over-Year）


class EarningsReport(BaseModel):
    """单份财报"""
    symbol: str
    report_type: Literal["年报", "半年报", "一季报", "三季报"]
    fiscal_year: int                     # 财年，如 2025
    report_date: date                     # 公告日期
    
    # 主要财务指标
    revenue: Optional[FinancialMetric] = None     # 营业收入
    net_profit: Optional[FinancialMetric] = None # 净利润
    eps: Optional[FinancialMetric] = None        # 每股收益
    roe: Optional[FinancialMetric] = None        # 净资产收益率
    debt_ratio: Optional[FinancialMetric] = None # 资产负债率
    
    # 原始 JSON（供调试）
    raw_data: Optional[dict] = None


class EarningsCollection(BaseModel):
    """财报集合 - 某股票/行业的财报列表"""
    symbol: str
    reports: list[EarningsReport]
    
    # 元数据
    fetched_at: datetime


# ============================================================
# 4. 宏观数据 (Macro Data)
# ============================================================

class MacroIndicator(BaseModel):
    """单个宏观指标"""
    name: str                            # 指标名称，如 "GDP", "CPI", "PMI"
    value: float
    unit: str                            # 单位
    period: str                          # 周期，如 "2025Q1", "2025-02"
    date: date
    
    # 变化
    yoy: Optional[float] = None          # 同比增长
    mom: Optional[float] = None          # 环比增长


class MacroCollection(BaseModel):
    """宏观指标集合"""
    indicators: list[MacroIndicator]
    
    # 元数据
    country: Literal["CN", "US", "global"] = "CN"
    fetched_at: datetime


# ============================================================
# 5. 每日简报 (Daily Brief) - 供 LLM 决策使用
# ============================================================

class MarketSummary(BaseModel):
    """市场概况"""
    index_name: str                      # 指数名称，如 "上证指数", "创业板指"
    close: float
    change_pct: float
    volume: float
    turnover_rate: Optional[float] = None


class SectorPerformance(BaseModel):
    """行业/板块表现"""
    sector_name: str
    change_pct: float
    leading_stocks: list[str]            # 领涨股票


class DailyBriefSection(BaseModel):
    """每日简报的单个章节"""
    section_type: Literal["market", "sectors", "news", "earnings", "macro", "risk_alert"]
    title: str
    content: str                         # Markdown 格式
    data: Optional[dict | list] = None   # 原始结构化数据（dict 或 list）


class DailyBrief(BaseModel):
    """
    每日简报 - 供 LLM 综合决策使用的统一输入格式
    
    汇总行情、新闻、财报、宏观数据，输出结构化 Markdown + 原始 JSON
    """
    trade_date: date
    
    # 市场概况
    market_summary: Optional[MarketSummary] = None
    sector_performance: list[SectorPerformance] = []
    
    # 重点关注
    watchlist: list[str] = []            # 关注股票列表，如 ["600519.SH", "000858.SZ"]
    
    # 各维度数据
    news: Optional[NewsCollection] = None
    earnings: Optional[EarningsCollection] = None
    macro: Optional[MacroCollection] = None
    
    # 各维度章节（Markdown 格式，供 LLM 直接读取）
    sections: list[DailyBriefSection] = []
    
    # 元数据
    generated_at: datetime
    data_sources: list[str]              # 本次简报使用了哪些数据源
    is_mock: bool = False                # 是否使用 Mock 数据


# ============================================================
# 6. Fetcher 基础接口
# ============================================================

class FetcherConfig(BaseModel):
    """Fetcher 配置"""
    use_mock: bool = False                # 是否使用 Mock 数据（无 API 时）
    mock_level: Literal["empty", "minimal", "full"] = "minimal"
    cache_enabled: bool = True            # 是否启用缓存
    cache_ttl_seconds: int = 3600        # 缓存有效期


class FetcherResult(BaseModel):
    """Fetcher 返回结果包装"""
    success: bool
    data: Optional[dict] = None          # 具体数据类型
    error: Optional[str] = None
    used_mock: bool = False              # 本次是否使用了 Mock 数据
    cached: bool = False                 # 本次是否命中缓存
