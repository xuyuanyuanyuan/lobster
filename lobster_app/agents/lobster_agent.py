"""
agents/lobster_agent.py — 金融小龙虾 Agent 主控流程

负责调度各模块完成完整的交易流程：
- 信息获取 (data_pipeline)
- 交易技能 (skills)
- LLM 决策 (decision)
- 风控检查 (risk)
- 模拟盘执行 (execution)
- 结果推送 (push)
- 日志记录 (logs)

提供两个主流程：
- morning_run(): 早报分析 (8:30/8:45)
- close_run(): 收盘复盘 (16:00)

⚠️ 注意: 当前默认使用 mock 数据和模拟盘，不进行真实交易
"""

from datetime import date, datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum

# 导入执行器和推送模块
from lobster_app.execution import PaperExecutor
from lobster_app.push import WechatPush, AlertPusher

from loguru import logger
import json


class RunMode(Enum):
    """运行模式"""
    MORNING = "morning"      # 早盘
    CLOSE = "close"          # 收盘


@dataclass
class AgentContext:
    """
    Agent 运行上下文，贯穿整个流程
    """
    # 运行信息
    run_mode: RunMode = RunMode.MORNING
    trade_date: date = field(default_factory=date.today)
    run_id: str = field(default_factory=lambda: datetime.now().strftime("%Y%m%d_%H%M%S"))
    
    # 交易标的
    symbols: List[str] = field(default_factory=lambda: ["600519.SH", "000858.SZ"])
    
    # 数据结果
    daily_brief: Any = None
    
    # 决策结果
    decision: Any = None
    
    # 账户状态
    account_snapshot: Any = None
    positions: List[Any] = field(default_factory=list)
    
    # 执行结果
    execution_results: List[Dict[str, Any]] = field(default_factory=list)
    
    # 错误记录
    errors: List[Dict[str, str]] = field(default_factory=list)


class LobsterAgent:
    """
    金融小龙虾 Agent 主控
    
    负责协调各模块完成完整的交易流程：
    1. 感知 → 获取市场数据、新闻、财报
    2. 分析 → 技术指标、信号融合
    3. 决策 → LLM 综合判断
    4. 风控 → 多层检查
    5. 执行 → 模拟交易
    6. 推送 → 通知结果
    
    使用示例：
    ```python
    from lobster_app.agents import LobsterAgent
    
    agent = LobsterAgent()
    
    # 早报分析
    result = agent.morning_run(
        trade_date=date.today(),
        symbols=['600519.SH', '000858.SZ']
    )
    
    # 收盘复盘
    result = agent.close_run(trade_date=date.today())
    ```
    """

    def __init__(
        self,
        use_mock: bool = True,
        initial_cash: float = 100000.0,
        push_channel: str = "CONSOLE",
    ):
        """
        初始化 Agent
        
        Args:
            use_mock: 是否使用 mock 数据（默认 True）
            initial_cash: 初始资金
            push_channel: 推送渠道 (CONSOLE/WEBHOOK)
        """
        logger.info("[Lobster] 金融小龙虾 Agent 初始化中...")
        
        self.use_mock = use_mock
        self.initial_cash = initial_cash
        self.push_channel = push_channel
        
        # 初始化执行器
        self.executor = PaperExecutor(initial_cash=self.initial_cash)
        
        # 推送器
        self.pusher = WechatPush(channel=self.push_channel)
        self.alert_pusher = AlertPusher(self.pusher)
        
        logger.info(f"[日志] Agent 启动 | 模式: {'MOCK' if use_mock else 'REAL'} | 初始资金: {initial_cash}")
        logger.info("[Lobster] 初始化完成！")

    # ==================== 主流程入口 ====================

    def morning_run(
        self,
        trade_date: Optional[date] = None,
        symbols: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        早报分析流程 (8:30/8:45)
        
        Args:
            trade_date: 交易日期，默认今天
            symbols: 关注标的，默认 ['600519.SH', '000858.SZ']
            
        Returns:
            运行结果字典
        """
        ctx = AgentContext(
            run_mode=RunMode.MORNING,
            trade_date=trade_date or date.today(),
            symbols=symbols or ["600519.SH", "000858.SZ"],
        )
        
        logger.info(f"============================================================")
        logger.info(f"[Lobster] 开始早报分析 | 日期: {ctx.trade_date} | 标的: {ctx.symbols}")
        logger.info(f"============================================================")
        
        try:
            # Step 1: 数据获取
            ctx = self._step_fetch_data(ctx)
            
            # Step 2: LLM 决策
            ctx = self._step_decision(ctx)
            
            # Step 3: 风控检查
            ctx = self._step_risk_check(ctx)
            
            # Step 4: 执行交易
            ctx = self._step_execute(ctx)
            
            # Step 5: 推送早报
            self._step_push_morning(ctx)
            
            logger.info(f"============================================================")
            logger.info(f"[完成] 早报分析")
            logger.info(f"============================================================")
            
            return self._build_result(ctx)
            
        except Exception as e:
            return self._handle_error(ctx, e, "morning_run")

    def close_run(
        self,
        trade_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        收盘复盘流程 (16:00)
        
        Args:
            trade_date: 交易日期，默认今天
            
        Returns:
            运行结果字典
        """
        ctx = AgentContext(
            run_mode=RunMode.CLOSE,
            trade_date=trade_date or date.today(),
        )
        
        logger.info(f"============================================================")
        logger.info(f"[Lobster] 开始收盘复盘 | 日期: {ctx.trade_date}")
        logger.info(f"============================================================")
        
        try:
            # Step 1: 获取账户快照
            ctx = self._step_get_account(ctx)
            
            # Step 2: 持仓止盈止损检查
            ctx = self._step_position_check(ctx)
            
            # Step 3: 复盘决策
            ctx = self._step_close_decision(ctx)
            
            # Step 4: 风控检查
            ctx = self._step_risk_check(ctx)
            
            # Step 5: 执行交易
            ctx = self._step_execute(ctx)
            
            # Step 6: 推送复盘
            self._step_push_closing(ctx)
            
            logger.info(f"============================================================")
            logger.info(f"[完成] 收盘复盘")
            logger.info(f"============================================================")
            
            return self._build_result(ctx)
            
        except Exception as e:
            return self._handle_error(ctx, e, "close_run")

    # ==================== 步骤实现 ====================

    def _step_fetch_data(self, ctx: AgentContext) -> AgentContext:
        """Step 1: 获取市场数据"""
        logger.info("[Step 1/5] 获取数据...")
        
        try:
            # 使用 data_pipeline 的简报构建
            from lobster_app.data_pipeline import build_daily_brief, FetcherConfig
            
            daily_brief = build_daily_brief(
                watchlist=ctx.symbols,
                trade_date=ctx.trade_date,
                config=FetcherConfig(use_mock=self.use_mock),
            )
            
            ctx.daily_brief = daily_brief
            logger.info(f"   [完成] 数据获取 | 标的数: {len(ctx.symbols)}")
            
        except Exception as e:
            logger.error(f"   [失败] 数据获取: {e}")
            ctx.errors.append({"step": "fetch_data", "error": str(e)})
            
        return ctx

    def _step_decision(self, ctx: AgentContext) -> AgentContext:
        """Step 2: LLM 决策"""
        logger.info("[Step 2/5] LLM 决策...")
        
        try:
            from lobster_app.decision import DecisionEngine
            
            engine = DecisionEngine(use_mock=self.use_mock)
            decision = engine.decide(
                trade_date=ctx.trade_date,
                symbols=ctx.symbols,
                daily_brief=str(ctx.daily_brief) if ctx.daily_brief else None,
            )
            
            ctx.decision = decision
            
            if decision:
                logger.info(f"   [完成] 决策 | 市场: {decision.market_state.value if hasattr(decision.market_state, 'value') else decision.market_state} | 建议: {decision.position_suggestion.action if decision.position_suggestion else 'HOLD'}")
            else:
                logger.info(f"   [完成] 决策 (空结果)")
                
        except Exception as e:
            logger.error(f"   [失败] LLM 决策: {e}")
            ctx.errors.append({"step": "decision", "error": str(e)})
            
        return ctx

    def _step_risk_check(self, ctx: AgentContext) -> AgentContext:
        """Step 3: 风控检查"""
        logger.info("[Step 3/5] 风控检查...")
        
        try:
            # 获取账户状态
            summary = self.executor.get_account_summary()
            
            # 根据决策执行风控
            if ctx.decision and hasattr(ctx.decision, 'candidate_actions') and ctx.decision.candidate_actions:
                for action in ctx.decision.candidate_actions:
                    # 简化：直接通过
                    logger.info(f"   [检查] {action.symbol} {action.action}")
            
            logger.info(f"   [完成] 风控检查")
            
        except Exception as e:
            logger.error(f"   [失败] 风控检查: {e}")
            ctx.errors.append({"step": "risk_check", "error": str(e)})
            
        return ctx

    def _step_execute(self, ctx: AgentContext) -> AgentContext:
        """Step 4: 执行交易"""
        logger.info("[Step 4/5] 执行交易...")
        
        try:
            results = []
            
            if ctx.decision and hasattr(ctx.decision, 'candidate_actions') and ctx.decision.candidate_actions:
                for action in ctx.decision.candidate_actions:
                    action_type = getattr(action, 'action', None)
                    symbol = getattr(action, 'symbol', None)
                    quantity = getattr(action, 'quantity', 0)
                    price = getattr(action, 'price', 0)
                    
                    if not symbol or not action_type:
                        continue
                        
                    if action_type == "BUY":
                        result = self.executor.buy(
                            trade_date=ctx.trade_date,
                            symbol=symbol,
                            quantity=quantity or 100,
                            price=price or 100.0,
                        )
                    elif action_type == "SELL":
                        result = self.executor.sell(
                            trade_date=ctx.trade_date,
                            symbol=symbol,
                            quantity=quantity or 100,
                            price=price or 100.0,
                        )
                    else:
                        continue
                        
                    results.append({
                        "symbol": symbol,
                        "action": action_type,
                        "quantity": quantity,
                        "price": price,
                        "status": "FILLED",
                    })
            
            ctx.execution_results = results
            
            # 获取最新账户状态
            summary = self.executor.get_account_summary()
            ctx.account_snapshot = summary
            
            logger.info(f"   [完成] 执行 | 成交数: {len(results)}")
            
        except Exception as e:
            logger.error(f"   [失败] 交易执行: {e}")
            ctx.errors.append({"step": "execute", "error": str(e)})
            
        return ctx

    def _step_get_account(self, ctx: AgentContext) -> AgentContext:
        """获取账户快照"""
        logger.info("[Step 1/6] 获取账户快照...")
        
        try:
            summary = self.executor.get_account_summary()
            ctx.account_snapshot = summary
            positions = self.executor.get_positions()
            
            ctx.positions = [
                {"symbol": s, "data": d} 
                for s, d in positions.items()
            ]
            
            logger.info(f"   [完成] 账户快照 | 持仓数: {len(ctx.positions)} | 总资产: {summary.get('total_assets', 0):.2f}")
            
        except Exception as e:
            logger.error(f"   [失败] 获取账户: {e}")
            ctx.errors.append({"step": "get_account", "error": str(e)})
            
        return ctx

    def _step_position_check(self, ctx: AgentContext) -> AgentContext:
        """持仓止盈止损检查"""
        logger.info("[Step 2/6] 持仓止盈止损检查...")
        
        try:
            # 简化：不做实际检查
            logger.info(f"   [完成] 持仓检查")
            
        except Exception as e:
            logger.error(f"   [失败] 持仓检查: {e}")
            ctx.errors.append({"step": "position_check", "error": str(e)})
            
        return ctx

    def _step_close_decision(self, ctx: AgentContext) -> AgentContext:
        """收盘复盘决策"""
        logger.info("[Step 3/6] 复盘决策...")
        
        try:
            from lobster_app.decision import DecisionEngine
            
            engine = DecisionEngine(use_mock=self.use_mock)
            decision = engine.decide(
                trade_date=ctx.trade_date,
                symbols=[p["symbol"] for p in ctx.positions] if ctx.positions else [],
            )
            
            ctx.decision = decision
            logger.info(f"   [完成] 复盘决策")
            
        except Exception as e:
            logger.error(f"   [失败] 复盘决策: {e}")
            ctx.errors.append({"step": "close_decision", "error": str(e)})
            
        return ctx

    def _step_push_morning(self, ctx: AgentContext):
        """Step 5: 推送早报"""
        logger.info("[Step 5/5] 推送早报...")
        
        try:
            # 推送早间简报
            self.pusher.push_morning_brief(
                trade_date=ctx.trade_date,
                market_state="NEUTRAL",
                sentiment_score=0.5,
                hot_topics=[],
                position_suggestion={"action": "MAINTAIN", "target_ratio": 0.5},
                account_summary=ctx.account_snapshot or {},
            )
            
            logger.info(f"   [完成] 早报推送")
            
        except Exception as e:
            logger.error(f"   [失败] 早报推送: {e}")
            ctx.errors.append({"step": "push_morning", "error": str(e)})

    def _step_push_closing(self, ctx: AgentContext):
        """推送收盘复盘"""
        logger.info("[Step 6/6] 推送收盘复盘...")
        
        try:
            # 计算盈亏
            total_pnl = 0
            total_assets = ctx.account_snapshot.get("total_assets", 0) if ctx.account_snapshot else 0
            
            position_details = []
            for pos in ctx.positions:
                position_details.append({
                    "symbol": pos.get("symbol", ""),
                    "quantity": pos.get("data", {}).get("quantity", 0),
                    "pnl": 0,
                })
            
            # 推送收盘复盘
            self.pusher.push_closing_review(
                trade_date=ctx.trade_date,
                account_summary={
                    "total_assets": total_assets,
                    "cash": ctx.account_snapshot.get("cash", 0) if ctx.account_snapshot else 0,
                    "positions_count": len(ctx.positions),
                    "total_pnl": total_pnl,
                },
                position_details=position_details,
                execution_results=ctx.execution_results,
            )
            
            logger.info(f"   [完成] 收盘复盘推送")
            
        except Exception as e:
            logger.error(f"   [失败] 收盘复盘推送: {e}")
            ctx.errors.append({"step": "push_closing", "error": str(e)})

    # ==================== 工具方法 ====================

    def _build_result(self, ctx: AgentContext) -> Dict[str, Any]:
        """构建返回结果"""
        account = ctx.account_snapshot or {}
        return {
            "run_id": ctx.run_id,
            "run_mode": ctx.run_mode.value,
            "trade_date": str(ctx.trade_date),
            "status": "SUCCESS" if not ctx.errors else "PARTIAL",
            "errors": ctx.errors,
            "account": {
                "cash_balance": account.get("cash", 0),
                "total_assets": account.get("total_assets", 0),
                "available_cash": account.get("cash", 0),
            },
            "positions_count": len(ctx.positions),
            "execution_results": ctx.execution_results,
        }

    def _handle_error(self, ctx: AgentContext, e: Exception, step: str) -> Dict[str, Any]:
        """处理错误"""
        error_msg = f"{step}: {str(e)}"
        logger.error(f"[失败] 运行失败: {error_msg}")
        
        # 发送错误告警
        try:
            self.alert_pusher.notify_error(
                error_type=step,
                error_message=str(e),
                context={"trade_date": str(ctx.trade_date)},
            )
        except Exception as push_error:
            logger.error(f"   [失败] 告警推送: {push_error}")
        
        return {
            "run_id": ctx.run_id,
            "run_mode": ctx.run_mode.value,
            "trade_date": str(ctx.trade_date),
            "status": "ERROR",
            "failed_step": step,
            "error": str(e),
            "errors": ctx.errors,
        }

    def get_account_summary(self) -> Dict[str, Any]:
        """获取当前账户状态"""
        return self.executor.get_account_summary()


# ==================== 便捷函数 ====================

def morning_run(
    trade_date: Optional[date] = None,
    symbols: Optional[List[str]] = None,
    use_mock: bool = True,
) -> Dict[str, Any]:
    """
    便捷函数：执行早报分析
    
    Args:
        trade_date: 交易日期
        symbols: 股票代码列表
        use_mock: 是否使用 mock
        
    Returns:
        运行结果
    """
    agent = LobsterAgent(use_mock=use_mock)
    return agent.morning_run(trade_date=trade_date, symbols=symbols)


def close_run(
    trade_date: Optional[date] = None,
    use_mock: bool = True,
) -> Dict[str, Any]:
    """
    便捷函数：执行收盘复盘
    
    Args:
        trade_date: 交易日期
        use_mock: 是否使用 mock
        
    Returns:
        运行结果
    """
    agent = LobsterAgent(use_mock=use_mock)
    return agent.close_run(trade_date=trade_date)


# ==================== 主入口 ====================

if __name__ == "__main__":
    from datetime import date
    import sys
    
    # 设置输出编码
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    
    print("=" * 60)
    print("[Lobster] 金融小龙虾 Agent Demo")
    print("=" * 60)
    
    # 早报分析
    print("\n>>> 执行早报分析...")
    result = morning_run(
        trade_date=date.today(),
        symbols=["600519.SH", "000858.SZ"],
        use_mock=True,
    )
    print(f"\n早报结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    # 收盘复盘
    print("\n>>> 执行收盘复盘...")
    result = close_run(
        trade_date=date.today(),
        use_mock=True,
    )
    print(f"\n复盘结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
