"""
news_finance_skill.py - 新闻与财报分析技能

职责：
- 分析新闻文本的情感和关键事件
- 分析财报数据的财务健康度
- 生成基于文本的分析信号

扩展点：
- 可接入 LLM 进行深度语义分析
- 可接入情感分析模型

输出：NewsAnalysis / EarningsAnalysis (含 UnifiedSignal 列表)
"""

from datetime import date, datetime
from typing import Optional
from loguru import logger

from .schemas import (
    UnifiedSignal,
    NewsAnalysis,
    EarningsAnalysis,
    TextSentiment,
    KeyEvent,
    SignalDirection,
    SignalSource,
    RiskLevel,
    SkillConfig,
    DEFAULT_SKILL_CONFIG,
)


class NewsFinanceSkill:
    """
    新闻与财报分析技能
    
    用法：
        from lobster_app.skills.news_finance_skill import NewsFinanceSkill
        
        skill = NewsFinanceSkill()
        
        # 新闻分析
        news_result = skill.analyze_news(symbol="600519.SH", news_list=[...])
        
        # 财报分析
        earnings_result = skill.analyze_earnings(symbol="600519.SH", reports=[...])
    """
    
    def __init__(self, config: Optional[SkillConfig] = None):
        self.config = config or DEFAULT_SKILL_CONFIG
    
    # ============================================================
    # 新闻分析
    # ============================================================
    
    def analyze_news(
        self,
        symbol: str,
        news_list: list[dict],
        trade_date: Optional[date] = None
    ) -> NewsAnalysis:
        """
        分析新闻列表
        
        Args:
            symbol: 股票代码
            news_list: 新闻列表
            trade_date: 交易日期
            
        Returns:
            NewsAnalysis: 分析结果
        """
        if trade_date is None:
            trade_date = date.today()
        
        if not news_list:
            return self._empty_news_analysis(symbol, trade_date)
        
        # 情感分析
        sentiment = self._analyze_sentiment(news_list)
        
        # 关键事件提取
        key_events = self._extract_key_events(news_list)
        
        # 生成摘要
        summary = self._generate_summary(news_list, sentiment)
        
        # 生成信号
        signals = self._build_signals_from_news(symbol, trade_date, sentiment, key_events)
        
        result = NewsAnalysis(
            symbol=symbol,
            trade_date=trade_date,
            sentiment=sentiment,
            key_events=key_events,
            summary=summary,
            signals=signals,
            data_source="mock",
            news_count=len(news_list)
        )
        
        logger.info(f"新闻分析完成: {symbol} -> {len(news_list)} 条新闻, {len(signals)} 个信号")
        return result
    
    def analyze_with_news_collection(
        self,
        news_collection: dict
    ) -> NewsAnalysis:
        """适配 data_pipeline 的 NewsCollection"""
        symbol = news_collection.get("symbols", ["UNKNOWN"])[0] if news_collection.get("symbols") else "UNKNOWN"
        trade_date_str = news_collection.get("end_date")
        
        if trade_date_str:
            trade_date = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
        else:
            trade_date = date.today()
        
        # 转换新闻列表
        news_list = []
        for item in news_collection.get("news_list", []):
            if isinstance(item, dict):
                news_list.append(item)
            else:
                news_list.append(item.model_dump())
        
        return self.analyze_news(symbol, news_list, trade_date)
    
    def _analyze_sentiment(self, news_list: list[dict]) -> TextSentiment:
        """分析整体情感（Mock 实现）"""
        # 统计情感分布
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for news in news_list:
            sentiment = news.get("sentiment", "neutral")
            if sentiment == "positive":
                positive_count += 1
            elif sentiment == "negative":
                negative_count += 1
            else:
                neutral_count += 1
        
        total = len(news_list)
        
        # 计算情感分数
        if total == 0:
            return TextSentiment(overall="neutral", score=0.0)
        
        score = (positive_count - negative_count) / total
        
        # 确定整体情感
        if score > 0.2:
            overall = "positive"
        elif score < -0.2:
            overall = "negative"
        else:
            overall = "neutral"
        
        return TextSentiment(
            overall=overall,
            score=round(score, 2),
            sentiment_price=round(score * 0.8, 2),
            sentiment_growth=round(score * 0.5, 2),
            sentiment_risk=round(-score * 0.3, 2)
        )
    
    def _extract_key_events(self, news_list: list[dict]) -> list[KeyEvent]:
        """提取关键事件"""
        events = []
        
        # Mock: 根据新闻标签提取事件
        event_keywords = {
            "业绩预告": "EARNINGS",
            "券商研报": "RESEARCH",
            "政策": "POLICY",
            "澄清公告": "ANNOUNCEMENT",
            "股东大会": "CORPORATE",
        }
        
        for news in news_list[:5]:  # 取前5条
            tags = news.get("tags", [])
            title = news.get("title", "")
            
            for keyword, event_type in event_keywords.items():
                if keyword in title:
                    # 判断影响
                    sentiment = news.get("sentiment", "neutral")
                    impact = "positive" if sentiment == "positive" else "negative" if sentiment == "negative" else "neutral"
                    
                    events.append(KeyEvent(
                        event_type=event_type,
                        title=title[:50],
                        impact=impact,
                        sentiment_score=1.0 if impact == "positive" else -1.0 if impact == "negative" else 0.0
                    ))
                    break
        
        return events
    
    def _generate_summary(self, news_list: list[dict], sentiment: TextSentiment) -> str:
        """生成摘要"""
        if not news_list:
            return "暂无新闻"
        
        # Mock 摘要生成
        summary_parts = []
        
        if sentiment.overall == "positive":
            summary_parts.append("市场情绪偏多")
        elif sentiment.overall == "negative":
            summary_parts.append("市场情绪偏空")
        else:
            summary_parts.append("市场情绪中性")
        
        summary_parts.append(f"共 {len(news_list)} 条新闻")
        
        return ", ".join(summary_parts)
    
    def _build_signals_from_news(
        self,
        symbol: str,
        trade_date: date,
        sentiment: TextSentiment,
        key_events: list[KeyEvent]
    ) -> list[UnifiedSignal]:
        """从新闻分析生成信号"""
        signals = []
        
        # 情感阈值
        if sentiment.score > 0.3:
            confidence = min(0.5 + sentiment.score * 0.5, 0.8)
            reasons = ["新闻情感积极"]
            
            # 检查是否有利好事件
            positive_events = [e for e in key_events if e.impact == "positive"]
            if positive_events:
                reasons.append(f"存在 {len(positive_events)} 个利好事件")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=SignalDirection.LONG,
                confidence=confidence,
                source=SignalSource.NEWS_ANALYSIS,
                trade_date=trade_date,
                reasons=reasons,
                risk_level=RiskLevel.MEDIUM,
                risk_note="新闻分析仅供参考，注意市场风险"
            ))
            
        elif sentiment.score < -0.3:
            confidence = min(0.5 + abs(sentiment.score) * 0.5, 0.8)
            reasons = ["新闻情感偏空"]
            
            # 检查是否有利空事件
            negative_events = [e for e in key_events if e.impact == "negative"]
            if negative_events:
                reasons.append(f"存在 {len(negative_events)} 个利空事件")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=SignalDirection.SHORT,
                confidence=confidence,
                source=SignalSource.NEWS_ANALYSIS,
                trade_date=trade_date,
                reasons=reasons,
                risk_level=RiskLevel.MEDIUM,
                risk_note="新闻分析仅供参考，注意市场风险"
            ))
        
        return signals
    
    def _empty_news_analysis(self, symbol: str, trade_date: date) -> NewsAnalysis:
        """返回空分析结果"""
        return NewsAnalysis(
            symbol=symbol,
            trade_date=trade_date,
            sentiment=TextSentiment(overall="neutral", score=0.0),
            signals=[]
        )
    
    # ============================================================
    # 财报分析
    # ============================================================
    
    def analyze_earnings(
        self,
        symbol: str,
        reports: list[dict],
        trade_date: Optional[date] = None
    ) -> EarningsAnalysis:
        """
        分析财报数据
        
        Args:
            symbol: 股票代码
            reports: 财报列表
            trade_date: 交易日期
            
        Returns:
            EarningsAnalysis: 分析结果
        """
        if trade_date is None:
            trade_date = date.today()
        
        if not reports:
            return self._empty_earnings_analysis(symbol)
        
        # 取最新财报
        latest = reports[0]
        
        # 提取指标
        revenue_growth = latest.get("revenue", {}).get("yoy", 0) or 0
        profit_growth = latest.get("net_profit", {}).get("yoy", 0) or 0
        roe = latest.get("roe", {}).get("value", 0) or 0
        debt_ratio = latest.get("debt_ratio", {}).get("value") or None
        
        # 计算财务评分
        financial_score = self._calculate_financial_score(
            revenue_growth, profit_growth, roe, debt_ratio
        )
        
        # 生成信号
        signals = self._build_signals_from_earnings(
            symbol, trade_date, revenue_growth, profit_growth, roe, financial_score
        )
        
        result = EarningsAnalysis(
            symbol=symbol,
            fiscal_year=latest.get("fiscal_year", 2024),
            report_type=latest.get("report_type", "年报"),
            revenue_growth=revenue_growth,
            profit_growth=profit_growth,
            roe=roe,
            debt_ratio=debt_ratio,
            financial_score=financial_score,
            signals=signals,
            data_source="mock"
        )
        
        logger.info(f"财报分析完成: {symbol} -> 财务评分 {financial_score:.1f}")
        return result
    
    def _calculate_financial_score(
        self,
        revenue_growth: float,
        profit_growth: float,
        roe: float,
        debt_ratio: Optional[float]
    ) -> float:
        """计算财务评分 (0-100)"""
        score = 50.0  # 基础分
        
        # 营收增长 (+/- 20)
        score += min(revenue_growth, 20) if revenue_growth > 0 else max(revenue_growth, -20)
        
        # 净利润增长 (+/- 20)
        score += min(profit_growth, 20) if profit_growth > 0 else max(profit_growth, -20)
        
        # ROE (+/- 10)
        if roe > 15:
            score += 10
        elif roe > 10:
            score += 5
        elif roe > 0:
            score += 0
        else:
            score -= 10
        
        # 资产负债率 (-10 if > 70%)
        if debt_ratio and debt_ratio > 70:
            score -= 10
        elif debt_ratio and debt_ratio > 50:
            score -= 5
        
        # 限制范围
        return max(0, min(100, score))
    
    def _build_signals_from_earnings(
        self,
        symbol: str,
        trade_date: date,
        revenue_growth: float,
        profit_growth: float,
        roe: float,
        financial_score: float
    ) -> list[UnifiedSignal]:
        """从财报分析生成信号"""
        signals = []
        
        if financial_score >= 70:
            confidence = 0.5 + (financial_score - 70) / 30 * 0.4
            reasons = [f"财务评分 {financial_score:.0f} (优秀)"]
            
            if revenue_growth > 10:
                reasons.append(f"营收增长 {revenue_growth:.1f}%")
            if profit_growth > 10:
                reasons.append(f"净利润增长 {profit_growth:.1f}%")
            if roe > 15:
                reasons.append(f"ROE {roe:.1f}% (优秀)")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=SignalDirection.LONG,
                confidence=min(confidence, 0.85),
                source=SignalSource.EARNINGS_ANALYSIS,
                trade_date=trade_date,
                reasons=reasons,
                risk_level=RiskLevel.LOW if financial_score >= 80 else RiskLevel.MEDIUM,
                risk_note="财报分析仅供参考，投资需谨慎"
            ))
            
        elif financial_score <= 40:
            confidence = 0.5 + (40 - financial_score) / 40 * 0.4
            reasons = [f"财务评分 {financial_score:.0f} (较差)"]
            
            if revenue_growth < 0:
                reasons.append(f"营收下降 {abs(revenue_growth):.1f}%")
            if profit_growth < 0:
                reasons.append(f"净利润下降 {abs(profit_growth):.1f}%")
            if roe < 0:
                reasons.append(f"ROE 为负")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=SignalDirection.SHORT,
                confidence=min(confidence, 0.85),
                source=SignalSource.EARNINGS_ANALYSIS,
                trade_date=trade_date,
                reasons=reasons,
                risk_level=RiskLevel.HIGH,
                risk_note="财报分析仅供参考，投资需谨慎"
            ))
        
        return signals
    
    def _empty_earnings_analysis(self, symbol: str) -> EarningsAnalysis:
        """返回空分析结果"""
        return EarningsAnalysis(
            symbol=symbol,
            fiscal_year=2024,
            report_type="年报",
            revenue_growth=0,
            profit_growth=0,
            roe=0,
            financial_score=50,
            signals=[]
        )


# 全局实例
news_finance_skill = NewsFinanceSkill()


# ============================================================
# 便捷函数
# ============================================================

def analyze_news(
    symbol: str,
    news_list: list[dict],
    trade_date: Optional[date] = None
) -> NewsAnalysis:
    """便捷函数：新闻分析"""
    return news_finance_skill.analyze_news(symbol, news_list, trade_date)


def analyze_earnings(
    symbol: str,
    reports: list[dict],
    trade_date: Optional[date] = None
) -> EarningsAnalysis:
    """便捷函数：财报分析"""
    return news_finance_skill.analyze_earnings(symbol, reports, trade_date)


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    print("=== 测试新闻与财报分析技能 ===\n")
    
    # Mock 新闻数据
    mock_news = [
        {"title": "贵州茅台发布2025年度业绩预告", "sentiment": "positive", "tags": ["业绩预告"]},
        {"title": "机构上调茅台目标价至2000元", "sentiment": "positive", "tags": ["券商研报"]},
        {"title": "白酒行业迎政策利好", "sentiment": "positive", "tags": ["政策"]},
    ]
    
    # 新闻分析
    news_result = analyze_news("600519.SH", mock_news)
    print(f"新闻分析: {news_result.symbol}")
    print(f"  情感: {news_result.sentiment.overall} ({news_result.sentiment.score})")
    print(f"  摘要: {news_result.summary}")
    print(f"  信号: {len(news_result.signals)} 个")
    for sig in news_result.signals:
        print(f"    - {sig.direction.value} | 置信度: {sig.confidence}")
    
    print()
    
    # Mock 财报数据
    mock_reports = [
        {
            "fiscal_year": 2024,
            "report_type": "年报",
            "revenue": {"value": 1200, "yoy": 15.0},
            "net_profit": {"value": 300, "yoy": 12.0},
            "roe": {"value": 18.5},
            "debt_ratio": {"value": 25.0}
        }
    ]
    
    # 财报分析
    earnings_result = analyze_earnings("600519.SH", mock_reports)
    print(f"\n财报分析: {earnings_result.symbol}")
    print(f"  营收增长: {earnings_result.revenue_growth}%")
    print(f"  净利润增长: {earnings_result.profit_growth}%")
    print(f"  ROE: {earnings_result.roe}%")
    print(f"  财务评分: {earnings_result.financial_score}")
    print(f"  信号: {len(earnings_result.signals)} 个")
    for sig in earnings_result.signals:
        print(f"    - {sig.direction.value} | 置信度: {sig.confidence}")
