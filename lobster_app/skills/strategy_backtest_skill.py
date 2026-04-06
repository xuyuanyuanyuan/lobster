"""
strategy_backtest_skill.py - 回测辅助技能

职责：
- 基于历史数据进行简单回测
- 计算策略绩效指标
- 生成回测报告

注意：
- 当前仅支持简单回测，不支持复杂高频策略
- 可与 alpha_core/SimulatedOrderExecutor 集成

输出：BacktestResult
"""

from datetime import date, datetime, timedelta
from typing import Optional, Callable
import random
from loguru import logger

from .schemas import (
    BacktestResult,
    BacktestTrade,
    SignalDirection,
    UnifiedSignal,
    SkillConfig,
    DEFAULT_SKILL_CONFIG,
)


class StrategyBacktestSkill:
    """
    回测辅助技能
    
    用法：
        from lobster_app.skills.strategy_backtest_skill import StrategyBacktestSkill
        
        bt_skill = StrategyBacktestSkill()
        
        # 方式1：使用信号生成器
        result = bt_skill.backtest_with_signals(
            symbol="600519.SH",
            start_date=date(2025, 1, 1),
            end_date=date(2026, 3, 28),
            signal_generator=lambda d: generate_signal(d)
        )
        
        # 方式2：使用历史信号列表
        result = bt_skill.backtest_with_history(
            symbol="600519.SH",
            signals=[...],  # 历史信号列表
            prices={...}    # 历史价格
        )
    """
    
    def __init__(self, config: Optional[SkillConfig] = None):
        self.config = config or DEFAULT_SKILL_CONFIG
    
    # ============================================================
    # 公开接口
    # ============================================================
    
    def backtest_with_signals(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        signal_generator: Callable[[date], Optional[UnifiedSignal]],
        initial_capital: float = 100000.0,
        commission_pct: float = 0.0003  # 万三手续费
    ) -> BacktestResult:
        """
        使用信号生成器进行回测
        
        Args:
            symbol: 股票代码
            start_date: 回测开始日期
            end_date: 回测结束日期
            signal_generator: 信号生成函数，输入日期，返回 UnifiedSignal 或 None
            initial_capital: 初始资金
            commission_pct: 手续费比例
            
        Returns:
            BacktestResult: 回测结果
        """
        logger.info(f"开始回测: {symbol} from {start_date} to {end_date}")
        
        # 生成模拟价格数据（Mock）
        prices = self._generate_mock_prices(symbol, start_date, end_date)
        
        # 模拟交易
        trades = []
        capital = initial_capital
        position = 0  # 持仓数量
        position_price = 0.0  # 持仓成本
        trade_id = 0
        
        current_date = start_date
        while current_date <= end_date:
            # 跳过周末
            if current_date.weekday() >= 5:
                current_date += timedelta(days=1)
                continue
            
            current_price = prices.get(current_date)
            if current_price is None:
                current_date += timedelta(days=1)
                continue
            
            # 获取信号
            signal = signal_generator(current_date)
            
            if signal and position == 0 and signal.direction == SignalDirection.LONG:
                # 买入
                max_shares = int(capital / current_price)
                if max_shares > 0:
                    # 扣除手续费
                    cost = max_shares * current_price * (1 + commission_pct)
                    if cost <= capital:
                        position = max_shares
                        position_price = current_price
                        capital -= cost
                        
                        trade_id += 1
                        trades.append(BacktestTrade(
                            trade_id=f"T{trade_id:04d}",
                            entry_date=current_date,
                            symbol=symbol,
                            direction=SignalDirection.LONG,
                            entry_price=current_price,
                            quantity=position
                        ))
                        
            elif signal and position > 0 and signal.direction in [SignalDirection.SHORT, SignalDirection.HOLD]:
                # 卖出（平仓）
                proceeds = position * current_price * (1 - commission_pct)
                capital += proceeds
                
                pnl_pct = (current_price - position_price) / position_price
                
                trades[-1].exit_date = current_date
                trades[-1].exit_price = current_price
                trades[-1].pnl_pct = round(pnl_pct * 100, 2)
                trades[-1].holding_days = (current_date - trades[-1].entry_date).days
                
                position = 0
                position_price = 0.0
            
            current_date += timedelta(days=1)
        
        # 如果还有持仓，最后平仓
        if position > 0:
            final_price = prices.get(end_date) or position_price
            proceeds = position * final_price * (1 - commission_pct)
            capital += proceeds
            
            pnl_pct = (final_price - position_price) / position_price
            trades[-1].exit_date = end_date
            trades[-1].exit_price = final_price
            trades[-1].pnl_pct = round(pnl_pct * 100, 2)
            trades[-1].holding_days = (end_date - trades[-1].entry_date).days
        
        # 计算统计指标
        result = self._calculate_statistics(
            symbol, start_date, end_date, trades, initial_capital, capital
        )
        
        logger.info(
            f"回测完成: {symbol} -> "
            f"收益率 {result.total_return_pct:.2f}%, 胜率 {result.win_rate:.1f}%"
        )
        
        return result
    
    def backtest_with_history(
        self,
        symbol: str,
        signals: list[dict],
        prices: dict,
        initial_capital: float = 100000.0,
        commission_pct: float = 0.0003
    ) -> BacktestResult:
        """
        使用历史信号列表进行回测
        
        Args:
            symbol: 股票代码
            signals: 历史信号列表
            prices: 价格字典 {date: price}
            initial_capital: 初始资金
            commission_pct: 手续费
            
        Returns:
            BacktestResult: 回测结果
        """
        # 转换信号
        def signal_generator(d: date) -> Optional[UnifiedSignal]:
            d_str = d.strftime("%Y-%m-%d")
            for s in signals:
                if s.get("date") == d_str:
                    return UnifiedSignal(**s)
            return None
        
        # 确定日期范围
        start_date = min(prices.keys()) if prices else date.today()
        end_date = max(prices.keys()) if prices else date.today()
        
        return self.backtest_with_signals(
            symbol, start_date, end_date, signal_generator, initial_capital, commission_pct
        )
    
    def compare_strategies(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        strategies: dict[str, Callable],
        initial_capital: float = 100000.0
    ) -> dict[str, BacktestResult]:
        """
        比较多个策略的回测表现
        
        Args:
            symbol: 股票代码
            start_date: 回测开始
            end_date: 回测结束
            strategies: 策略字典 {"策略名": signal_generator}
            initial_capital: 初始资金
            
        Returns:
            {策略名: BacktestResult}
        """
        results = {}
        
        for name, generator in strategies.items():
            logger.info(f"回测策略: {name}")
            result = self.backtest_with_signals(
                symbol, start_date, end_date, generator, initial_capital
            )
            result.strategy_name = name
            results[name] = result
        
        # 打印对比
        print("\n策略对比:")
        print(f"{'策略':<20} {'收益率':<12} {'胜率':<10} {'最大回撤':<12}")
        print("-" * 54)
        for name, result in results.items():
            print(f"{name:<20} {result.total_return_pct:>8.2f}% {result.win_rate:>7.1f}% {result.max_drawdown_pct:>9.2f}%")
        
        return results
    
    # ============================================================
    # 辅助方法
    # ============================================================
    
    def _generate_mock_prices(self, symbol: str, start_date: date, end_date: date) -> dict[date, float]:
        """生成 Mock 价格数据"""
        # 基础价格
        base_prices = {
            "600519.SH": 1800.0,
            "000858.SZ": 180.0,
            "000001.SH": 3400.0,
        }
        base = base_prices.get(symbol, 100.0)
        
        prices = {}
        current = base
        current_date = start_date
        
        while current_date <= end_date:
            if current_date.weekday() < 5:  # 工作日
                change = random.uniform(-0.02, 0.025)  # 略微偏向上涨
                current = current * (1 + change)
                prices[current_date] = round(current, 2)
            
            current_date += timedelta(days=1)
        
        return prices
    
    def _calculate_statistics(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        trades: list[BacktestTrade],
        initial_capital: float,
        final_capital: float
    ) -> BacktestResult:
        """计算统计指标"""
        # 统计交易
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t.pnl_pct and t.pnl_pct > 0])
        losing_trades = len([t for t in trades if t.pnl_pct and t.pnl_pct < 0])
        
        # 胜率
        win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
        
        # 平均盈亏
        winning_pnls = [t.pnl_pct for t in trades if t.pnl_pct and t.pnl_pct > 0]
        losing_pnls = [t.pnl_pct for t in trades if t.pnl_pct and t.pnl_pct < 0]
        
        avg_win = sum(winning_pnls) / len(winning_pnls) if winning_pnls else 0
        avg_loss = sum(losing_pnls) / len(losing_pnls) if losing_pnls else 0
        
        # 总收益率
        total_return_pct = (final_capital - initial_capital) / initial_capital * 100
        
        # 最大回撤（简化计算）
        max_price = 0
        max_drawdown = 0
        capital = initial_capital
        peak_capital = initial_capital
        
        for trade in trades:
            if trade.direction == SignalDirection.LONG and trade.exit_price:
                # 买入后价格变化模拟
                if trade.pnl_pct:
                    capital = capital * (1 + trade.pnl_pct / 100)
                    
                    if capital > peak_capital:
                        peak_capital = capital
                    
                    drawdown = (peak_capital - capital) / peak_capital * 100
                    if drawdown > max_drawdown:
                        max_drawdown = drawdown
        
        return BacktestResult(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=round(win_rate, 1),
            avg_win_pct=round(avg_win, 2),
            avg_loss_pct=round(avg_loss, 2),
            total_return_pct=round(total_return_pct, 2),
            max_drawdown_pct=round(max_drawdown, 2),
            trades=trades
        )


# 全局实例
strategy_backtest_skill = StrategyBacktestSkill()


# ============================================================
# 便捷函数
# ============================================================

def backtest(
    symbol: str,
    start_date: date,
    end_date: date,
    signal_generator: Callable,
    initial_capital: float = 100000.0
) -> BacktestResult:
    """便捷函数：回测"""
    return strategy_backtest_skill.backtest_with_signals(
        symbol, start_date, end_date, signal_generator, initial_capital
    )


# ============================================================
# 测试入口
# ============================================================

if __name__ == "__main__":
    from datetime import date
    import random
    
    print("=== 测试回测技能 ===\n")
    
    # 简单的双均线策略
    def ma_cross_strategy(target_date: date) -> Optional[UnifiedSignal]:
        """双均线策略"""
        # Mock: 随机生成信号
        if random.random() < 0.1:  # 10% 概率产生信号
            direction = random.choice([SignalDirection.LONG, SignalDirection.SHORT])
            return UnifiedSignal(
                symbol="600519.SH",
                direction=direction,
                confidence=0.7,
                source=SignalSource.TIME_SERIES,
                trade_date=target_date,
                reasons=["双均线金叉/死叉"]
            )
        return None
    
    # 回测
    result = backtest(
        symbol="600519.SH",
        start_date=date(2025, 1, 1),
        end_date=date(2026, 3, 28),
        signal_generator=ma_cross_strategy,
        initial_capital=100000.0
    )
    
    print(f"回测结果: {result.symbol}")
    print(f"  周期: {result.start_date} ~ {result.end_date}")
    print(f"  总交易次数: {result.total_trades}")
    print(f"  盈利次数: {result.winning_trades}")
    print(f"  亏损次数: {result.losing_trades}")
    print(f"  胜率: {result.win_rate}%")
    print(f"  平均盈利: {result.avg_win_pct}%")
    print(f"  平均亏损: {result.avg_loss_pct}%")
    print(f"  总收益率: {result.total_return_pct}%")
    print(f"  最大回撤: {result.max_drawdown_pct}%")
    
    if result.trades:
        print(f"\n最近5笔交易:")
        for trade in result.trades[-5:]:
            pnl_str = f"+{trade.pnl_pct}%" if trade.pnl_pct and trade.pnl_pct > 0 else f"{trade.pnl_pct}%"
            print(f"  {trade.trade_id}: {trade.entry_date} 买入 {trade.quantity}股 @{trade.entry_price} -> {trade.exit_date} @{trade.exit_price} ({pnl_str})")
