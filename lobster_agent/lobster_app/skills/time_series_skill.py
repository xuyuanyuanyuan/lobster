"""
time_series_skill.py - 时序分析技能

职责：
- 计算技术指标（RSI, MACD, 布林带, KDJ, ADX 等）
- 基于规则的信号判断
- 简单机器学习/统计模型预测（可选）
- 输出 UnifiedSignal 列表

扩展点：
- 可接入 alpha_core/indicators.py 的指标计算
- 可接入 alpha_core/strategies/*.py 的策略信号

输出：TimeSeriesAnalysis (含 UnifiedSignal 列表)
"""

import time
from datetime import date, datetime, timedelta
from typing import Optional
from loguru import logger

from .schemas import (
    UnifiedSignal,
    TimeSeriesAnalysis,
    IndicatorValue,
    SignalDirection,
    SignalSource,
    RiskLevel,
    SkillConfig,
    DEFAULT_SKILL_CONFIG,
)


class TimeSeriesSkill:
    """
    时序分析技能
    
    用法：
        from lobster_app.skills.time_series_skill import TimeSeriesSkill
        
        skill = TimeSeriesSkill()
        
        # 方式1：输入 OHLCV 数据
        analysis = skill.analyze_with_ohlcv(symbol="600519.SH", ohlcv_list=[...])
        
        # 方式2：从 data_pipeline 获取数据（待实现）
        # analysis = skill.analyze(symbol="600519.SH", days=30)
        
        # 获取信号
        signals = analysis.signals
    """
    
    def __init__(self, config: Optional[SkillConfig] = None):
        self.config = config or DEFAULT_SKILL_CONFIG
    
    # ============================================================
    # 公开接口
    # ============================================================
    
    def analyze_with_ohlcv(
        self,
        symbol: str,
        ohlcv_list: list[dict],
        trade_date: Optional[date] = None
    ) -> TimeSeriesAnalysis:
        """
        使用 OHLCV 数据进行时序分析
        
        Args:
            symbol: 股票代码
            ohlcv_list: K线数据列表 [{"timestamp": ..., "open": ..., "high": ..., "low": ..., "close": ..., "volume": ...}]
            trade_date: 交易日期
            
        Returns:
            TimeSeriesAnalysis: 分析结果
        """
        start_time = time.time()
        
        if trade_date is None:
            trade_date = date.today()
        
        if not ohlcv_list or len(ohlcv_list) < 5:
            logger.warning(f"{symbol} 数据不足，跳过时序分析")
            return self._empty_analysis(symbol, trade_date)
        
        # 提取价格序列
        closes = [k["close"] for k in ohlcv_list]
        highs = [k["high"] for k in ohlcv_list]
        lows = [k["low"] for k in ohlcv_list]
        volumes = [k["volume"] for k in ohlcv_list]
        
        # 计算技术指标
        indicators = self._calculate_indicators(closes, highs, lows, volumes)
        
        # 规则信号判断
        rule_signals = self._generate_rule_signals(indicators, closes)
        
        # 生成 UnifiedSignal
        signals = self._build_signals(symbol, trade_date, indicators, rule_signals, closes)
        
        # 构建结果
        current_price = closes[-1]
        price_change_pct = ((closes[-1] / closes[0]) - 1) * 100 if closes[0] > 0 else 0
        volume_avg = sum(volumes) / len(volumes)
        
        analysis = TimeSeriesAnalysis(
            symbol=symbol,
            trade_date=trade_date,
            price_current=current_price,
            price_change_pct=round(price_change_pct, 2),
            volume_avg=volume_avg,
            indicators=indicators,
            rule_signals=rule_signals,
            signals=signals,
            data_source="mock",
            analysis_time_ms=int((time.time() - start_time) * 1000)
        )
        
        logger.info(f"时序分析完成: {symbol} -> {len(signals)} 个信号")
        return analysis
    
    def analyze_with_market_snapshot(
        self,
        market_snapshot: dict
    ) -> TimeSeriesAnalysis:
        """
        使用 MarketSnapshot 进行分析（适配 data_pipeline）
        
        Args:
            market_snapshot: MarketSnapshot 字典
            
        Returns:
            TimeSeriesAnalysis: 分析结果
        """
        symbol = market_snapshot.get("symbol", "UNKNOWN")
        trade_date_str = market_snapshot.get("end_date")
        
        if trade_date_str:
            trade_date = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
        else:
            trade_date = date.today()
        
        # 转换 OHLCV
        ohlcv_list = []
        for item in market_snapshot.get("ohlcv_list", []):
            if isinstance(item, dict):
                ohlcv_list.append(item)
            else:
                # Pydantic model
                ohlcv_list.append(item.model_dump())
        
        return self.analyze_with_ohlcv(symbol, ohlcv_list, trade_date)
    
    # ============================================================
    # 技术指标计算（可接入 alpha_core/indicators.py）
    # ============================================================
    
    def _calculate_indicators(
        self,
        closes: list[float],
        highs: list[float],
        lows: list[float],
        volumes: list[float]
    ) -> list[IndicatorValue]:
        """计算技术指标"""
        indicators = []
        
        # RSI
        rsi = self._calculate_rsi(closes, period=14)
        indicators.append(IndicatorValue(
            name="RSI",
            value=round(rsi, 2),
            threshold=70.0,
            signal="OVERBOUGHT" if rsi > 70 else "OVERSOLD" if rsi < 30 else "NEUTRAL"
        ))
        
        # MACD
        macd, signal, hist = self._calculate_macd(closes)
        indicators.append(IndicatorValue(
            name="MACD",
            value=round(macd, 2),
            threshold=0.0,
            signal="GOLDEN_CROSS" if macd > signal else "DEATH_CROSS" if macd < signal else "NEUTRAL"
        ))
        
        # 布林带
        bb_upper, bb_middle, bb_lower = self._calculate_bollinger_bands(closes)
        indicators.append(IndicatorValue(
            name="BB_UPPER",
            value=round(bb_upper, 2)
        ))
        indicators.append(IndicatorValue(
            name="BB_MIDDLE",
            value=round(bb_middle, 2)
        ))
        indicators.append(IndicatorValue(
            name="BB_LOWER",
            value=round(bb_lower, 2)
        ))
        
        # KDJ
        k, d, j = self._calculate_kdj(highs, lows, closes)
        indicators.append(IndicatorValue(
            name="KDJ_K",
            value=round(k, 2)
        ))
        indicators.append(IndicatorValue(
            name="KDJ_D",
            value=round(d, 2)
        ))
        indicators.append(IndicatorValue(
            name="KDJ_J",
            value=round(j, 2),
            signal="OVERBOUGHT" if j > 100 else "OVERSOLD" if j < 0 else "NEUTRAL"
        ))
        
        # MA
        ma5 = self._calculate_ma(closes, 5)
        ma10 = self._calculate_ma(closes, 10)
        ma20 = self._calculate_ma(closes, 20)
        
        indicators.append(IndicatorValue(name="MA5", value=round(ma5, 2)))
        indicators.append(IndicatorValue(name="MA10", value=round(ma10, 2)))
        indicators.append(IndicatorValue(name="MA20", value=round(ma20, 2)))
        
        # ATR
        atr = self._calculate_atr(highs, lows, closes)
        indicators.append(IndicatorValue(
            name="ATR",
            value=round(atr, 2)
        ))
        
        return indicators
    
    def _calculate_rsi(self, closes: list[float], period: int = 14) -> float:
        """计算 RSI"""
        if len(closes) < period + 1:
            return 50.0  # 默认中性
        
        deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
        gains = [d if d > 0 else 0 for d in deltas[-period:]]
        losses = [-d if d < 0 else 0 for d in deltas[-period:]]
        
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(self, closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
        """计算 MACD"""
        if len(closes) < slow:
            return 0.0, 0.0, 0.0
        
        def ema(data, period):
            multiplier = 2 / (period + 1)
            ema_val = data[0]
            for price in data[1:]:
                ema_val = (price - ema_val) * multiplier + ema_val
            return ema_val
        
        fast_ema = ema(closes, fast)
        slow_ema = ema(closes, slow)
        macd = fast_ema - slow_ema
        
        # Signal line (simplified)
        signal_val = macd * 0.9  # 简化计算
        hist = macd - signal_val
        
        return macd, signal_val, hist
    
    def _calculate_bollinger_bands(self, closes: list[float], period: int = 20, std_dev: int = 2):
        """计算布林带"""
        if len(closes) < period:
            return closes[-1], closes[-1], closes[-1]
        
        recent = closes[-period:]
        middle = sum(recent) / period
        
        variance = sum((x - middle) ** 2 for x in recent) / period
        std = variance ** 0.5
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        return upper, middle, lower
    
    def _calculate_kdj(self, highs: list[float], lows: list[float], closes: list[float], period: int = 9):
        """计算 KDJ"""
        if len(closes) < period:
            return 50.0, 50.0, 50.0
        
        recent_highs = highs[-period:]
        recent_lows = lows[-period:]
        
        highest_high = max(recent_highs)
        lowest_low = min(recent_lows)
        
        rsv = 100 * (closes[-1] - lowest_low) / (highest_high - lowest_low) if highest_high != lowest_low else 50
        
        k = 2/3 * 50 + 1/3 * rsv
        d = 2/3 * 50 + 1/3 * k
        j = 3 * k - 2 * d
        
        return k, d, j
    
    def _calculate_ma(self, closes: list[float], period: int) -> float:
        """计算移动平均"""
        if len(closes) < period:
            return closes[-1] if closes else 0
        return sum(closes[-period:]) / period
    
    def _calculate_atr(self, highs: list[float], lows: list[float], closes: list[float], period: int = 14):
        """计算 ATR"""
        if len(closes) < period + 1:
            return 0.0
        
        trs = []
        for i in range(1, len(closes)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            trs.append(tr)
        
        return sum(trs[-period:]) / period if trs else 0.0
    
    # ============================================================
    # 规则信号生成
    # ============================================================
    
    def _generate_rule_signals(self, indicators: list[IndicatorValue], closes: list[float]) -> dict:
        """基于规则生成信号"""
        signals = {}
        
        # 转换为 dict 方便查询
        ind_dict = {ind.name: ind for ind in indicators}
        
        # RSI 信号
        if "RSI" in ind_dict:
            rsi = ind_dict["RSI"].value
            signals["rsi"] = "BUY" if rsi < 30 else "SELL" if rsi > 70 else "HOLD"
        
        # MACD 信号
        if "MACD" in ind_dict:
            macd = ind_dict["MACD"].value
            signals["macd"] = "BUY" if macd > 0 else "SELL" if macd < 0 else "HOLD"
        
        # KDJ 信号
        if "KDJ_J" in ind_dict:
            kdj_j = ind_dict["KDJ_J"].value
            signals["kdj"] = "BUY" if kdj_j < 20 else "SELL" if kdj_j > 80 else "HOLD"
        
        # 均线信号
        if all(k in ind_dict for k in ["MA5", "MA10", "MA20"]) and len(closes) > 0:
            ma5 = ind_dict["MA5"].value
            ma10 = ind_dict["MA10"].value
            ma20 = ind_dict["MA20"].value
            current = closes[-1]
            
            # 多头排列
            if ma5 > ma10 > ma20:
                signals["ma"] = "BULLISH"
            # 空头排列
            elif ma5 < ma10 < ma20:
                signals["ma"] = "BEARISH"
            else:
                signals["ma"] = "NEUTRAL"
        
        return signals
    
    def _build_signals(
        self,
        symbol: str,
        trade_date: date,
        indicators: list[IndicatorValue],
        rule_signals: dict,
        closes: list[float]
    ) -> list[UnifiedSignal]:
        """根据分析结果构建交易信号"""
        signals = []
        
        # 转换为 dict
        ind_dict = {ind.name: ind for ind in indicators}
        
        # 综合评分
        buy_score = 0
        sell_score = 0
        
        # RSI 评分
        if "RSI" in ind_dict:
            rsi = ind_dict["RSI"].value
            if rsi < 30:
                buy_score += 2
            elif rsi > 70:
                sell_score += 2
        
        # MACD 评分
        if "MACD" in ind_dict:
            if ind_dict["MACD"].value > 0:
                buy_score += 1
            else:
                sell_score += 1
        
        # KDJ 评分
        if "KDJ_J" in ind_dict:
            kdj_j = ind_dict["KDJ_J"].value
            if kdj_j < 20:
                buy_score += 1
            elif kdj_j > 80:
                sell_score += 1
        
        # 均线评分
        if rule_signals.get("ma") == "BULLISH":
            buy_score += 2
        elif rule_signals.get("ma") == "BEARISH":
            sell_score += 2
        
        # 生成信号
        if buy_score > sell_score + 1:
            confidence = min(0.5 + buy_score * 0.1, 0.9)
            direction = SignalDirection.LONG
            reasons = []
            
            if rule_signals.get("rsi") == "BUY":
                reasons.append("RSI 超卖")
            if rule_signals.get("macd") == "BUY":
                reasons.append("MACD 金叉")
            if rule_signals.get("kdj") == "BUY":
                reasons.append("KDJ 超卖")
            if rule_signals.get("ma") == "BULLISH":
                reasons.append("均线多头排列")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=direction,
                confidence=confidence,
                source=SignalSource.TIME_SERIES,
                trade_date=trade_date,
                reasons=reasons,
                indicators={ind.name: ind.value for ind in indicators},
                risk_level=RiskLevel.MEDIUM,
                risk_note="时序信号仅供参考，不构成投资建议"
            ))
            
        elif sell_score > buy_score + 1:
            confidence = min(0.5 + sell_score * 0.1, 0.9)
            direction = SignalDirection.SHORT
            reasons = []
            
            if rule_signals.get("rsi") == "SELL":
                reasons.append("RSI 超买")
            if rule_signals.get("macd") == "SELL":
                reasons.append("MACD 死叉")
            if rule_signals.get("kdj") == "SELL":
                reasons.append("KDJ 超买")
            if rule_signals.get("ma") == "BEARISH":
                reasons.append("均线空头排列")
            
            signals.append(UnifiedSignal(
                symbol=symbol,
                direction=direction,
                confidence=confidence,
                source=SignalSource.TIME_SERIES,
                trade_date=trade_date,
                reasons=reasons,
                indicators={ind.name: ind.value for ind in indicators},
                risk_level=RiskLevel.MEDIUM,
                risk_note="时序信号仅供参考，不构成投资建议"
            ))
        
        return signals
    
    def _empty_analysis(self, symbol: str, trade_date: date) -> TimeSeriesAnalysis:
        """返回空分析结果"""
        return TimeSeriesAnalysis(
            symbol=symbol,
            trade_date=trade_date,
            price_current=0,
            price_change_pct=0,
            volume_avg=0,
            signals=[]
        )


# 全局实例
time_series_skill = TimeSeriesSkill()


# ============================================================
# 便捷函数
# ============================================================

def analyze_time_series(
    symbol: str,
    ohlcv_list: list[dict],
    trade_date: Optional[date] = None
) -> TimeSeriesAnalysis:
    """便捷函数：时序分析"""
    return time_series_skill.analyze_with_ohlcv(symbol, ohlcv_list, trade_date)


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    from datetime import datetime
    
    print("=== 测试时序分析技能 ===\n")
    
    # 生成 Mock OHLCV 数据
    import random
    base_price = 1800.0
    ohlcv_list = []
    
    for i in range(30):
        date_str = f"2026-03-{28-i:02d}"
        change = random.uniform(-0.02, 0.02)
        open_p = base_price * (1 + random.uniform(-0.01, 0.01))
        close_p = open_p * (1 + change)
        high_p = max(open_p, close_p) * random.uniform(1.0, 1.01)
        low_p = min(open_p, close_p) * random.uniform(0.99, 1.0)
        volume = random.uniform(1e6, 1e7)
        
        ohlcv_list.append({
            "timestamp": datetime.strptime(date_str, "%Y-%m-%d"),
            "open": round(open_p, 2),
            "high": round(high_p, 2),
            "low": round(low_p, 2),
            "close": round(close_p, 2),
            "volume": round(volume, 0)
        })
        
        base_price = close_p
    
    # 分析
    analysis = analyze_time_series("600519.SH", ohlcv_list)
    
    print(f"股票: {analysis.symbol}")
    print(f"当前价: {analysis.price_current}")
    print(f"涨跌幅: {analysis.price_change_pct}%")
    print(f"分析耗时: {analysis.analysis_time_ms}ms")
    print(f"\n技术指标:")
    for ind in analysis.indicators:
        print(f"  {ind.name}: {ind.value} {ind.signal or ''}")
    print(f"\n规则信号: {analysis.rule_signals}")
    print(f"\n生成信号: {len(analysis.signals)} 个")
    for sig in analysis.signals:
        print(f"  - {sig.direction.value} | 置信度: {sig.confidence}")
        print(f"    原因: {', '.join(sig.reasons)}")
