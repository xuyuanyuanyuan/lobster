"""
daily_brief_builder.py - 每日简报构建器

职责：
- 汇总行情、新闻、财报、宏观数据
- 生成面向 LLM 决策的统一格式简报
- 支持 Markdown 和 JSON 两种输出

输出：DailyBrief (见 schemas.py)
"""

from datetime import date, datetime
from typing import Optional
from loguru import logger

from .schemas import (
    DailyBrief,
    DailyBriefSection,
    MarketSummary,
    SectorPerformance,
    NewsCollection,
    EarningsCollection,
    MacroCollection,
    FetcherConfig,
    FetcherResult,
)
from .market_fetcher import fetch_market_data
from .news_fetcher import fetch_news
from .earnings_fetcher import fetch_earnings
from .macro_fetcher import fetch_macro


class DailyBriefBuilder:
    """
    每日简报构建器
    
    整合所有数据源，生成供 LLM 决策使用的结构化简报
    """
    
    def __init__(self, config: Optional[FetcherConfig] = None):
        self.config = config or FetcherConfig(use_mock=True, mock_level="minimal")
        self.watchlist = []  # 关注股票列表
    
    def set_watchlist(self, symbols: list[str]) -> "DailyBriefBuilder":
        """设置关注股票列表"""
        self.watchlist = symbols
        return self
    
    def add_watchlist(self, symbol: str) -> "DailyBriefBuilder":
        """添加单个股票到关注列表"""
        if symbol not in self.watchlist:
            self.watchlist.append(symbol)
        return self
    
    def build(
        self,
        trade_date: Optional[date] = None,
        include_market: bool = True,
        include_sectors: bool = True,
        include_news: bool = True,
        include_earnings: bool = True,
        include_macro: bool = True
    ) -> DailyBrief:
        """
        构建每日简报
        
        Args:
            trade_date: 交易日期，默认今天
            include_*: 是否包含各维度数据
            
        Returns:
            DailyBrief: 完整的每日简报
        """
        if trade_date is None:
            trade_date = date.today()
        
        data_sources = []
        sections = []
        
        # 1. 获取市场行情
        market_summary = None
        if include_market and self.watchlist:
            try:
                # 获取上证指数作为市场代表
                result = fetch_market_data("000001.SH", days=1, config=self.config)
                if result.success and result.data.get("ohlcv_list"):
                    latest = result.data["ohlcv_list"][-1]
                    first = result.data["ohlcv_list"][0]
                    
                    change_pct = ((latest["close"] / first["open"]) - 1) * 100
                    
                    market_summary = MarketSummary(
                        index_name="上证指数",
                        close=latest["close"],
                        change_pct=round(change_pct, 2),
                        volume=latest["volume"]
                    )
                    
                    data_sources.append(result.data["source"])
                    logger.info(f"市场概况: {market_summary.close} ({market_summary.change_pct}%)")
            except Exception as e:
                logger.warning(f"获取市场行情失败: {e}")
        
        # 2. 获取板块表现（Mock）
        sector_performance = []
        if include_sectors:
            # TODO: 未来从真实数据源获取
            sector_performance = [
                SectorPerformance(
                    sector_name="食品饮料",
                    change_pct=1.25,
                    leading_stocks=["600519.SH", "000858.SZ"]
                ),
                SectorPerformance(
                    sector_name="新能源",
                    change_pct=-0.85,
                    leading_stocks=["300750.SZ", "002594.SZ"]
                ),
                SectorPerformance(
                    sector_name="半导体",
                    change_pct=0.42,
                    leading_stocks=["688981.SH", "002475.SZ"]
                ),
            ]
            
            sections.append(DailyBriefSection(
                section_type="sectors",
                title="📊 板块表现",
                content=self._format_sectors(sector_performance),
                data=[s.model_dump() for s in sector_performance]
            ))
        
        # 3. 获取新闻数据
        news_collection = None
        if include_news and self.watchlist:
            try:
                result = fetch_news(symbols=self.watchlist, days=5, config=self.config)
                if result.success:
                    news_collection = NewsCollection(**result.data)
                    data_sources.append(result.data.get("source", "mock"))
                    
                    sections.append(DailyBriefSection(
                        section_type="news",
                        title="📰 重点新闻",
                        content=self._format_news(news_collection),
                        data=result.data
                    ))
                    logger.info(f"获取新闻 {news_collection.total_count} 条")
            except Exception as e:
                logger.warning(f"获取新闻失败: {e}")
        
        # 4. 获取财报数据
        earnings_collection = None
        if include_earnings and self.watchlist:
            try:
                # 只取第一只股票的财报
                symbol = self.watchlist[0]
                result = fetch_earnings(symbol=symbol, years=2, config=self.config)
                if result.success:
                    earnings_collection = EarningsCollection(**result.data)
                    data_sources.append(result.data.get("reports", [{}])[0].get("raw_data", {}).get("source", "mock"))
                    
                    sections.append(DailyBriefSection(
                        section_type="earnings",
                        title="📈 财报要点",
                        content=self._format_earnings(earnings_collection),
                        data=result.data
                    ))
                    logger.info(f"获取财报 {len(earnings_collection.reports)} 份")
            except Exception as e:
                logger.warning(f"获取财报失败: {e}")
        
        # 5. 获取宏观数据
        macro_collection = None
        if include_macro:
            try:
                result = fetch_macro(indicators=["GDP", "CPI", "PMI"], config=self.config)
                if result.success:
                    macro_collection = MacroCollection(**result.data)
                    data_sources.append("mock")
                    
                    sections.append(DailyBriefSection(
                        section_type="macro",
                        title="🌐 宏观数据",
                        content=self._format_macro(macro_collection),
                        data=result.data
                    ))
                    logger.info(f"获取宏观指标 {len(macro_collection.indicators)} 个")
            except Exception as e:
                logger.warning(f"获取宏观数据失败: {e}")
        
        # 6. 构建最终简报
        brief = DailyBrief(
            trade_date=trade_date,
            market_summary=market_summary,
            sector_performance=sector_performance,
            watchlist=self.watchlist,
            news=news_collection,
            earnings=earnings_collection,
            macro=macro_collection,
            sections=sections,
            generated_at=datetime.now(),
            data_sources=list(set(data_sources)) if data_sources else ["mock"],
            is_mock=any("mock" in s for s in data_sources) if data_sources else True
        )
        
        return brief
    
    # ============================================================
    # 格式化方法
    # ============================================================
    
    def _format_sectors(self, sectors: list[SectorPerformance]) -> str:
        """格式化板块表现"""
        lines = ["", "**今日板块涨跌幅：**", ""]
        for s in sorted(sectors, key=lambda x: x.change_pct, reverse=True):
            emoji = "🟢" if s.change_pct > 0 else "🔴"
            lines.append(f"- {emoji} **{s.sector_name}**: {s.change_pct:+.2f}%")
        return "\n".join(lines)
    
    def _format_news(self, news: NewsCollection) -> str:
        """格式化新闻"""
        if not news.news_list:
            return "暂无新闻"
        
        lines = ["", "**今日重要新闻：**", ""]
        
        # 按情感分组
        positive = [n for n in news.news_list if n.sentiment == "positive"]
        negative = [n for n in news.news_list if n.sentiment == "negative"]
        neutral = [n for n in news.news_list if n.sentiment != "positive" and n.sentiment != "negative"]
        
        if positive:
            lines.append("**利好消息：**")
            for n in positive[:3]:
                lines.append(f"- 📈 {n.title}")
            lines.append("")
        
        if negative:
            lines.append("**风险提示：**")
            for n in negative[:2]:
                lines.append(f"- 📉 {n.title}")
            lines.append("")
        
        if neutral:
            lines.append("**中性消息：**")
            for n in neutral[:3]:
                lines.append(f"- 📰 {n.title}")
        
        return "\n".join(lines)
    
    def _format_earnings(self, earnings: EarningsCollection) -> str:
        """格式化财报"""
        if not earnings.reports:
            return "暂无财报数据"
        
        lines = ["", f"**{earnings.symbol} 财报要点：**", ""]
        
        latest = earnings.reports[0]  # 最新财报
        
        if latest.revenue:
            lines.append(f"- 营业收入: {latest.revenue.value} {latest.revenue.unit} (同比 {latest.revenue.yoy:+}%)")
        if latest.net_profit:
            lines.append(f"- 净利润: {latest.net_profit.value} {latest.net_profit.unit} (同比 {latest.net_profit.yoy:+}%)")
        if latest.eps:
            lines.append(f"- 每股收益: {latest.eps.value} {latest.eps.unit}")
        if latest.roe:
            lines.append(f"- ROE: {latest.roe.value}{latest.roe.unit}")
        
        return "\n".join(lines)
    
    def _format_macro(self, macro: MacroCollection) -> str:
        """格式化宏观数据"""
        lines = ["", "**最新宏观数据：**", ""]
        
        # 按指标名分组显示最新数据
        latest_by_name = {}
        for ind in macro.indicators:
            if ind.name not in latest_by_name:
                latest_by_name[ind.name] = ind
        
        for name, ind in latest_by_name.items():
            yoy_str = f" (同比 {ind.yoy:+}%)" if ind.yoy else ""
            mom_str = f" (环比 {ind.mom:+}%)" if ind.mom else ""
            lines.append(f"- **{name}**: {ind.value}{ind.unit}{yoy_str}{mom_str}")
        
        return "\n".join(lines)
    
    def to_markdown(self, brief: Optional[DailyBrief] = None) -> str:
        """
        将简报转换为 Markdown 格式
        
        用于直接展示或发送给用户
        """
        if brief is None:
            brief = self.build()
        
        lines = [
            f"# 📊 每日简报 - {brief.trade_date}",
            "",
            f"**生成时间**: {brief.generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**数据来源**: {', '.join(brief.data_sources)}",
            f"**是否为Mock**: {'是' if brief.is_mock else '否'}",
            "",
            "---",
            "",
        ]
        
        # 市场概况
        if brief.market_summary:
            lines.extend([
                f"## 🌤️ 市场概况",
                "",
                f"- **{brief.market_summary.index_name}**: {brief.market_summary.close:+.2f} ({brief.market_summary.change_pct:+.2f}%)",
                f"- 成交量: {brief.market_summary.volume:,.0f}",
                "",
            ])
        
        # 各维度章节
        for section in brief.sections:
            lines.extend([
                f"## {section.title}",
                "",
                section.content,
                "",
            ])
        
        # 关注股票
        if brief.watchlist:
            lines.extend([
                "## ⭐ 关注股票",
                "",
                ", ".join(brief.watchlist),
                "",
            ])
        
        return "\n".join(lines)


# ============================================================
# 便捷函数
# ============================================================

def build_daily_brief(
    watchlist: Optional[list[str]] = None,
    trade_date: Optional[date] = None,
    config: Optional[FetcherConfig] = None
) -> DailyBrief:
    """
    便捷函数：构建每日简报
    
    Args:
        watchlist: 关注股票列表
        trade_date: 交易日期
        config: 配置
        
    Returns:
        DailyBrief: 每日简报
    """
    builder = DailyBriefBuilder(config=config)
    
    if watchlist:
        builder.set_watchlist(watchlist)
    else:
        # 默认关注
        builder.set_watchlist(["600519.SH", "000858.SZ", "600036.SH"])
    
    return builder.build(trade_date=trade_date)


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    from datetime import date
    
    print("=== 测试每日简报构建 ===\n")
    
    # 构建简报
    brief = build_daily_brief(
        watchlist=["600519.SH", "000858.SZ", "000001.SH"],
        trade_date=date.today()
    )
    
    # 输出 Markdown
    builder = DailyBriefBuilder()
    markdown = builder.to_markdown(brief)
    
    print(markdown)
    
    print("\n" + "="*50)
    print("JSON 结构预览:")
    print(f"  trade_date: {brief.trade_date}")
    print(f"  watchlist: {brief.watchlist}")
    print(f"  sections count: {len(brief.sections)}")
    print(f"  data_sources: {brief.data_sources}")
    print(f"  is_mock: {brief.is_mock}")
