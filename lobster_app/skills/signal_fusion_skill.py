"""
signal_fusion_skill.py - 信号融合技能

职责：
- 融合时序信号、新闻信号、财报信号
- 生成最终交易建议
- 一致性检查和风险评估

输入：TimeSeriesAnalysis, NewsAnalysis, EarningsAnalysis
输出：FusedSignal

扩展点：
- 可调整融合权重
- 可接入更多信号源
- 可使用 ML 模型进行融合
"""

from datetime import date, datetime
from typing import Optional
from loguru import logger

from .schemas import (
    UnifiedSignal,
    FusedSignal,
    TimeSeriesAnalysis,
    NewsAnalysis,
    EarningsAnalysis,
    SignalDirection,
    SignalSource,
    RiskLevel,
    SkillConfig,
    DEFAULT_SKILL_CONFIG,
)


class SignalFusionSkill:
    """
    信号融合技能
    
    用法：
        from lobster_app.skills.signal_fusion_skill import SignalFusionSkill
        
        fusion_skill = SignalFusionSkill()
        
        # 融合多个信号
        fused = fusion_skill.fuse(
            symbol="600519.SH",
            trade_date=date.today(),
            time_series_analysis=ts_analysis,
            news_analysis=news_result,
            earnings_analysis=earnings_result
        )
    """
    
    def __init__(self, config: Optional[SkillConfig] = None):
        self.config = config or DEFAULT_SKILL_CONFIG
        self.weights = self.config.fusion_weights
    
    # ============================================================
    # 公开接口
    # ============================================================
    
    def fuse(
        self,
        symbol: str,
        trade_date: date,
        time_series_analysis: Optional[TimeSeriesAnalysis] = None,
        news_analysis: Optional[NewsAnalysis] = None,
        earnings_analysis: Optional[EarningsAnalysis] = None,
        weights: Optional[dict] = None
    ) -> FusedSignal:
        """
        融合多个信号源
        
        Args:
            symbol: 股票代码
            trade_date: 交易日期
            time_series_analysis: 时序分析结果
            news_analysis: 新闻分析结果
            earnings_analysis: 财报分析结果
            weights: 融合权重（可选）
            
        Returns:
            FusedSignal: 融合后的信号
        """
        # 使用默认权重或自定义权重
        w = weights or self.weights
        
        # 收集各源信号
        signals = []
        if time_series_analysis and time_series_analysis.signals:
            signals.append(("time_series", w.get("time_series", 0.4), time_series_analysis.signals[0]))
        if news_analysis and news_analysis.signals:
            signals.append(("news", w.get("news", 0.3), news_analysis.signals[0]))
        if earnings_analysis and earnings_analysis.signals:
            signals.append(("earnings", w.get("earnings", 0.3), earnings_analysis.signals[0]))
        
        if not signals:
            # 无信号，返回 HOLD
            return self._empty_fused_signal(symbol, trade_date)
        
        # 计算加权置信度和方向
        final_direction, final_confidence = self._calculate_fused_signal(signals)
        
        # 一致性检查
        signal_agreement = self._calculate_agreement(signals)
        
        # 生成融合理由
        fusion_reason = self._generate_fusion_reason(signals, final_direction)
        
        # 风险评估
        risk_level, risk_notes, stop_loss_pct = self._assess_risk(
            time_series_analysis, news_analysis, earnings_analysis, final_direction
        )
        
        # 构建结果
        fused = FusedSignal(
            symbol=symbol,
            trade_date=trade_date,
            final_direction=final_direction,
            final_confidence=final_confidence,
            time_series_signal=signals[0][2] if signals and signals[0][0] == "time_series" else None,
            news_signal=next((s[2] for s in signals if s[0] == "news"), None),
            earnings_signal=next((s[2] for s in signals if s[0] == "earnings"), None),
            fusion_weights=w,
            fusion_reason=fusion_reason,
            risk_level=risk_level,
            risk_notes=risk_notes,
            stop_loss_pct=stop_loss_pct,
            signal_agreement=signal_agreement,
            timestamp=datetime.now(),
            sources_used=[s[0] for s in signals]
        )
        
        logger.info(
            f"信号融合完成: {symbol} -> {final_direction.value} "
            f"(置信度: {final_confidence:.2f}, 一致性: {signal_agreement:.2f})"
        )
        
        return fused
    
    def fuse_with_analysis_results(
        self,
        ts_result: Optional[dict] = None,
        news_result: Optional[dict] = None,
        earnings_result: Optional[dict] = None,
        symbol: str = "UNKNOWN",
        trade_date: Optional[date] = None
    ) -> FusedSignal:
        """
        使用字典格式的分析结果进行融合（适配 data_pipeline）
        
        Args:
            ts_result: TimeSeriesAnalysis 字典
            news_result: NewsAnalysis 字典
            earnings_result: EarningsAnalysis 字典
            symbol: 股票代码
            trade_date: 交易日期
            
        Returns:
            FusedSignal: 融合后的信号
        """
        if trade_date is None:
            trade_date = date.today()
        
        # 转换 TimeSeriesAnalysis
        ts_analysis = None
        if ts_result:
            # 检查是否有 signals
            if ts_result.get("signals"):
                from .schemas import TimeSeriesAnalysis as TSModel
                ts_analysis = TSModel(**ts_result)
        
        # 转换 NewsAnalysis
        news_analysis = None
        if news_result:
            if news_result.get("signals"):
                from .schemas import NewsAnalysis as NewsModel
                news_analysis = NewsModel(**news_result)
        
        # 转换 EarningsAnalysis
        earnings_analysis = None
        if earnings_result:
            if earnings_result.get("signals"):
                from .schemas import EarningsAnalysis as EarnModel
                earnings_analysis = EarnModel(**earnings_result)
        
        return self.fuse(symbol, trade_date, ts_analysis, news_analysis, earnings_analysis)
    
    # ============================================================
    # 融合计算
    # ============================================================
    
    def _calculate_fused_signal(
        self,
        signals: list[tuple[str, float, UnifiedSignal]]
    ) -> tuple[SignalDirection, float]:
        """
        计算融合信号
        
        Args:
            signals: [(source, weight, signal), ...]
            
        Returns:
            (方向, 置信度)
        """
        # 方向评分
        long_score = 0.0
        short_score = 0.0
        total_weight = 0.0
        
        for source, weight, signal in signals:
            direction = signal.direction
            
            if direction == SignalDirection.LONG:
                long_score += weight * signal.confidence
            elif direction == SignalDirection.SHORT:
                short_score += weight * signal.confidence
            # HOLD 不增加任何方向分数
            
            total_weight += weight
        
        # 归一化
        if total_weight > 0:
            long_score /= total_weight
            short_score /= total_weight
        
        # 确定最终方向
        if long_score > short_score + 0.1:
            direction = SignalDirection.LONG
            confidence = min(long_score + 0.3, 0.95)
        elif short_score > long_score + 0.1:
            direction = SignalDirection.SHORT
            confidence = min(short_score + 0.3, 0.95)
        else:
            # 方向不一致或都不明显，返回 HOLD
            direction = SignalDirection.HOLD
            confidence = 0.5
        
        return direction, confidence
    
    def _calculate_agreement(
        self,
        signals: list[tuple[str, float, UnifiedSignal]]
    ) -> float:
        """计算信号一致性"""
        if len(signals) <= 1:
            return 1.0
        
        # 统计方向
        directions = [s[2].direction for s in signals]
        
        # 计算一致比例
        most_common = max(set(directions), key=directions.count)
        agreement = directions.count(most_common) / len(directions)
        
        return agreement
    
    def _generate_fusion_reason(
        self,
        signals: list[tuple[str, float, UnifiedSignal]],
        final_direction: SignalDirection
    ) -> list[str]:
        """生成融合理由"""
        reasons = []
        
        # 各源信号理由
        source_names = {
            "time_series": "时序分析",
            "news": "新闻分析",
            "earnings": "财报分析"
        }
        
        for source, weight, signal in signals:
            source_name = source_names.get(source, source)
            
            if signal.direction == final_direction:
                reasons.append(f"{source_name}: {signal.direction.value} (置信度 {signal.confidence:.0%})")
            else:
                reasons.append(f"{source_name}: {signal.direction.value} (方向不一致)")
        
        # 添加总体评价
        if final_direction == SignalDirection.HOLD:
            reasons.append("各信号方向不一致，建议观望")
        
        return reasons
    
    def _assess_risk(
        self,
        ts_analysis: Optional[TimeSeriesAnalysis],
        news_analysis: Optional[NewsAnalysis],
        earnings_analysis: Optional[EarningsAnalysis],
        final_direction: SignalDirection
    ) -> tuple[RiskLevel, list[str], Optional[float]]:
        """评估风险"""
        risk_notes = []
        risk_score = 0
        
        # 检查时序信号风险
        if ts_analysis:
            for ind in ts_analysis.indicators:
                if ind.name == "RSI":
                    if ind.value > 80:
                        risk_notes.append("RSI 严重超买")
                        risk_score += 2
                    elif ind.value > 70:
                        risk_notes.append("RSI 超买")
                        risk_score += 1
                    elif ind.value < 20:
                        risk_notes.append("RSI 严重超卖")
                        risk_score += 2
                    elif ind.value < 30:
                        risk_notes.append("RSI 超卖")
                        risk_score += 1
        
        # 检查新闻信号风险
        if news_analysis and news_analysis.sentiment.overall == "negative":
            risk_notes.append("新闻情绪偏空")
            risk_score += 1
        
        # 检查财报信号风险
        if earnings_analysis:
            if earnings_analysis.financial_score < 40:
                risk_notes.append("财务评分较差")
                risk_score += 2
            elif earnings_analysis.financial_score < 60:
                risk_notes.append("财务评分一般")
                risk_score += 1
        
        # 确定风险等级
        if risk_score >= 4:
            risk_level = RiskLevel.HIGH
            stop_loss_pct = 0.03  # 3% 止损
        elif risk_score >= 2:
            risk_level = RiskLevel.MEDIUM
            stop_loss_pct = 0.05  # 5% 止损
        else:
            risk_level = RiskLevel.LOW
            stop_loss_pct = 0.08  # 8% 止损
        
        # 如果是 SHORT 反向理解
        if final_direction == SignalDirection.SHORT:
            stop_loss_pct = stop_loss_pct  # 保持不变
        
        # 添加总体风险提示
        if not risk_notes:
            risk_notes.append("各维度风险可控")
        
        return risk_level, risk_notes, stop_loss_pct
    
    def _empty_fused_signal(self, symbol: str, trade_date: date) -> FusedSignal:
        """返回空融合信号"""
        return FusedSignal(
            symbol=symbol,
            trade_date=trade_date,
            final_direction=SignalDirection.HOLD,
            final_confidence=0.0,
            fusion_reason=["无有效信号"],
            risk_level=RiskLevel.MEDIUM,
            risk_notes=["数据不足，无法评估"],
            signal_agreement=0.0
        )


# 全局实例
signal_fusion_skill = SignalFusionSkill()


# ============================================================
# 便捷函数
# ============================================================

def fuse_signals(
    symbol: str,
    trade_date: date,
    time_series_analysis: Optional[TimeSeriesAnalysis] = None,
    news_analysis: Optional[NewsAnalysis] = None,
    earnings_analysis: Optional[EarningsAnalysis] = None
) -> FusedSignal:
    """便捷函数：融合信号"""
    return signal_fusion_skill.fuse(
        symbol, trade_date, time_series_analysis, news_analysis, earnings_analysis
    )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    from datetime import date
    import random
    
    print("=== 测试信号融合技能 ===\n")
    
    # 创建模拟的分析结果
    # 时序分析
    from .time_series_skill import TimeSeriesSkill
    ts_skill = TimeSeriesSkill()
    
    # 生成 Mock OHLCV
    base_price = 1800.0
    ohlcv_list = []
    for i in range(30):
        close = base_price * (1 + random.uniform(-0.02, 0.02))
        ohlcv_list.append({
            "timestamp": date(2026, 3, 28-i),
            "open": close * 0.99,
            "high": close * 1.01,
            "low": close * 0.98,
            "close": close,
            "volume": random.uniform(1e6, 1e7)
        })
        base_price = close
    
    ts_analysis = ts_skill.analyze_with_ohlcv("600519.SH", ohlcv_list)
    
    # 新闻分析
    from .news_finance_skill import NewsFinanceSkill
    nf_skill = NewsFinanceSkill()
    
    mock_news = [
        {"title": "贵州茅台发布业绩预告", "sentiment": "positive", "tags": ["业绩"]},
        {"title": "机构上调目标价", "sentiment": "positive", "tags": ["研报"]},
    ]
    news_analysis = nf_skill.analyze_news("600519.SH", mock_news)
    
    # 财报分析
    mock_reports = [{
        "fiscal_year": 2024,
        "report_type": "年报",
        "revenue": {"value": 1200, "yoy": 15.0},
        "net_profit": {"value": 300, "yoy": 12.0},
        "roe": {"value": 18.5},
        "debt_ratio": {"value": 25.0}
    }]
    earnings_analysis = nf_skill.analyze_earnings("600519.SH", mock_reports)
    
    # 融合
    fused = fuse_signals(
        symbol="600519.SH",
        trade_date=date.today(),
        time_series_analysis=ts_analysis,
        news_analysis=news_analysis,
        earnings_analysis=earnings_analysis
    )
    
    print(f"融合结果: {fused.symbol}")
    print(f"  最终方向: {fused.final_direction.value}")
    print(f"  置信度: {fused.final_confidence:.2%}")
    print(f"  一致性: {fused.signal_agreement:.2%}")
    print(f"  风险等级: {fused.risk_level.value}")
    print(f"  止损比例: {fused.stop_loss_pct:.1%}")
    print(f"\n融合理由:")
    for reason in fused.fusion_reason:
        print(f"  - {reason}")
    print(f"\n风险提示:")
    for note in fused.risk_notes:
        print(f"  - {note}")
    print(f"\n使用的数据源: {fused.sources_used}")
