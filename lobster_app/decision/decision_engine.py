"""
LLM 综合决策引擎

基于信息获取、时序分析、文本分析、信号融合结果，综合给出投资决策建议

注意：此模块只输出决策建议，不直接执行交易
"""
import json
import logging
from datetime import date, datetime
from typing import Optional, Literal
import uuid

from .decision_schema import (
    DecisionOutput,
    DecisionInput,
    EngineState,
    MarketState,
    HotTopic,
    CandidateAction,
    PositionSuggestion,
    RiskAssessment,
)
from .decision_prompt_builder import DecisionPromptBuilder

logger = logging.getLogger(__name__)


class DecisionEngine:
    """
    LLM 综合决策引擎
    
    功能：
    1. 收集各模块输出（行情/新闻/财报/时序/融合信号）
    2. 构建 Prompt 调用 LLM（或 Mock）
    3. 解析 LLM 输出为结构化决策
    4. 输出决策建议，不直接执行交易
    
    使用方式：
    ```python
    engine = DecisionEngine()
    decision = engine.decide(
        trade_date=date.today(),
        symbols=['600519.SH', '000858.SZ'],
        daily_brief=brief_json,
        time_series_analysis=ts_result_json,
        news_analysis=news_result_json,
        earnings_analysis=earnings_result_json,
        fused_signals=fused_signals_json,
    )
    ```
    """
    
    def __init__(
        self,
        use_mock: bool = True,
        llm_provider: Literal["mock", "openai", "anthropic", "local"] = "mock",
        openai_api_key: Optional[str] = None,
        openai_model: str = "gpt-4",
    ):
        """
        初始化决策引擎
        
        Args:
            use_mock: 是否使用 Mock（默认 True，开发阶段）
            llm_provider: LLM 提供商
            openai_api_key: OpenAI API Key
            openai_model: OpenAI 模型名称
        """
        self.use_mock = use_mock
        self.llm_provider = llm_provider
        self.openai_api_key = openai_api_key
        self.openai_model = openai_model
        
        self.prompt_builder = DecisionPromptBuilder()
        self.state = EngineState(
            is_ready=True,
            llm_provider=llm_provider if not use_mock else "mock"
        )
        
        logger.info(f"DecisionEngine 初始化完成 (provider={llm_provider}, mock={use_mock})")
    
    def decide(
        self,
        trade_date: date,
        symbols: list[str],
        daily_brief: Optional[str] = None,
        time_series_analysis: Optional[str] = None,
        news_analysis: Optional[str] = None,
        earnings_analysis: Optional[str] = None,
        fused_signals: Optional[str] = None,
        recent_trades: Optional[str] = None,
        current_positions: Optional[list[dict]] = None,
        cash_balance: Optional[float] = None,
    ) -> DecisionOutput:
        """
        执行综合决策
        
        Args:
            trade_date: 交易日期
            symbols: 关注的股票列表
            daily_brief: 每日简报
            time_series_analysis: 时序分析结果
            news_analysis: 新闻分析结果
            earnings_analysis: 财报分析结果
            fused_signals: 融合信号
            recent_trades: 近期交易摘要
            current_positions: 当前持仓
            cash_balance: 现金余额
            
        Returns:
            DecisionOutput: 结构化决策输出
        """
        logger.info(f"开始决策分析 (trade_date={trade_date}, symbols={symbols})")
        
        try:
            # 构建 Prompt
            system_prompt, user_prompt = self.prompt_builder.build(
                trade_date=trade_date,
                daily_brief=daily_brief,
                time_series_analysis=time_series_analysis,
                news_analysis=news_analysis,
                earnings_analysis=earnings_analysis,
                fused_signals=fused_signals,
                recent_trades=recent_trades,
                current_positions=current_positions,
                cash_balance=cash_balance,
            )
            
            # 调用 LLM 或 Mock
            if self.use_mock:
                raw_response = self._call_mock(trade_date, symbols)
            else:
                raw_response = self._call_llm(system_prompt, user_prompt)
            
            # 解析响应
            decision = self._parse_response(raw_response, trade_date)
            
            # 更新状态
            self.state.last_decision = decision
            self.state.error_message = None
            
            logger.info(f"决策完成 (decision_id={decision.decision_id}, risk={decision.risk_level.level})")
            return decision
            
        except Exception as e:
            error_msg = f"决策失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self.state.error_message = error_msg
            
            # 返回一个默认的安全决策
            return self._fallback_decision(trade_date, symbols, str(e))
    
    def _call_mock(self, trade_date: date, symbols: list[str]) -> dict:
        """调用 Mock LLM"""
        logger.debug("使用 Mock LLM")
        return self.prompt_builder.generate_mock_response(trade_date, symbols)
    
    def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        """调用真实 LLM（待实现）"""
        if self.llm_provider == "openai":
            return self._call_openai(system_prompt, user_prompt)
        elif self.llm_provider == "anthropic":
            return self._call_anthropic(system_prompt, user_prompt)
        else:
            raise NotImplementedError(f"不支持的 LLM 提供商: {self.llm_provider}")
    
    def _call_openai(self, system_prompt: str, user_prompt: str) -> dict:
        """调用 OpenAI API（待实现）"""
        # TODO: 实现 OpenAI API 调用
        raise NotImplementedError("OpenAI API 调用待实现")
    
    def _call_anthropic(self, system_prompt: str, user_prompt: str) -> dict:
        """调用 Anthropic API（待实现）"""
        # TODO: 实现 Anthropic API 调用
        raise NotImplementedError("Anthropic API 调用待实现")
    
    def _parse_response(self, raw: dict, trade_date: date) -> DecisionOutput:
        """解析 LLM 响应为结构化决策"""
        try:
            # 确保必要字段
            raw["trade_date"] = trade_date.isoformat()
            raw["generated_at"] = datetime.now().isoformat()
            
            if "decision_id" not in raw or not raw["decision_id"]:
                raw["decision_id"] = str(uuid.uuid4())
            
            # 验证并创建对象
            return DecisionOutput(**raw)
            
        except Exception as e:
            logger.warning(f"解析 LLM 响应失败，使用部分数据: {e}")
            # 返回部分解析结果
            return self._fallback_decision(trade_date, [], f"解析失败: {e}")
    
    def _fallback_decision(
        self,
        trade_date: date,
        symbols: list[str],
        error_msg: str,
    ) -> DecisionOutput:
        """生成降级决策（出错时使用）"""
        return DecisionOutput(
            decision_id=str(uuid.uuid4()),
            trade_date=trade_date,
            generated_at=datetime.now().isoformat(),
            market_state=MarketState(
                overall="NEUTRAL",
                indices={},
                sentiment_score=0.5
            ),
            hot_topics=[],
            candidate_actions=[],
            position_suggestion=PositionSuggestion(
                action="MAINTAIN",
                target_ratio=0.3,
                max_single_position=0.1,
                reasoning=f"系统异常，保持低仓位: {error_msg}"
            ),
            risk_level=RiskAssessment(
                level="HIGH",
                risk_factors=["决策系统异常"],
                mitigation=["保持低仓位", "等待系统恢复"]
            ),
            explanation=f"决策生成失败: {error_msg}\n\n建议保持低仓位操作，等待系统恢复。",
            supporting_evidence=[],
            is_mock=True,
            llm_model="fallback"
        )
    
    def get_state(self) -> EngineState:
        """获取引擎状态"""
        return self.state
    
    def set_mock_mode(self, enabled: bool):
        """切换 Mock/真实模式"""
        self.use_mock = enabled
        self.state.llm_provider = "mock" if enabled else self.llm_provider
        logger.info(f"切换为 {'Mock' if enabled else '真实'} 模式")


# ==================== 便捷函数 ====================

def make_decision(
    trade_date: date,
    symbols: list[str],
    **kwargs
) -> DecisionOutput:
    """
    便捷决策函数
    
    示例：
    ```python
    from datetime import date
    from lobster_app.decision import make_decision
    
    decision = make_decision(
        trade_date=date.today(),
        symbols=['600519.SH', '000858.SZ'],
        daily_brief=brief_json,
    )
    ```
    """
    engine = DecisionEngine(use_mock=True)
    return engine.decide(trade_date=trade_date, symbols=symbols, **kwargs)
