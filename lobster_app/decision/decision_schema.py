"""
决策模块统一数据结构定义

定义 LLM 综合决策引擎的输入输出数据结构
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import date


# ==================== 决策输出 Schema ====================

class MarketState(BaseModel):
    """市场状态评估"""
    overall: Literal["BULL", "BEAR", "NEUTRAL", "VOLATILE"] = Field(
        description="整体市场状态"
    )
    indices: dict[str, dict] = Field(
        default_factory=dict,
        description="主要指数表现"
    )
    sentiment_score: float = Field(
        ge=0, le=1,
        description="市场情绪评分 0-1"
    )


class HotTopic(BaseModel):
    """热点话题"""
    topic: str = Field(description="话题名称")
    sentiment: Literal["positive", "neutral", "negative"] = Field(
        description="话题情感"
    )
    relevance: float = Field(
        ge=0, le=1,
        description="与持仓相关性"
    )
    summary: str = Field(description="话题摘要")


class CandidateAction(BaseModel):
    """候选操作建议"""
    symbol: str = Field(description="股票代码")
    action: Literal["BUY", "SELL", "HOLD", "REDUCE", "ADD"] = Field(
        description="操作类型"
    )
    quantity_ratio: Optional[float] = Field(
        default=None,
        ge=0, le=1,
        description="建议仓位比例"
    )
    confidence: float = Field(
        ge=0, le=1,
        description="置信度"
    )
    reason: str = Field(description="操作理由")


class PositionSuggestion(BaseModel):
    """仓位建议"""
    action: Literal["INCREASE", "DECREASE", "MAINTAIN"] = Field(
        description="仓位调整方向"
    )
    target_ratio: float = Field(
        ge=0, le=1,
        description="目标仓位比例"
    )
    max_single_position: float = Field(
        ge=0, le=1,
        description="单只股票最大仓位"
    )
    reasoning: str = Field(description="仓位调整理由")


class RiskAssessment(BaseModel):
    """风险评估"""
    level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        description="风险等级"
    )
    risk_factors: list[str] = Field(
        default_factory=list,
        description="风险因素列表"
    )
    mitigation: list[str] = Field(
        default_factory=list,
        description="风险缓解建议"
    )


class DecisionOutput(BaseModel):
    """LLM 综合决策输出"""
    # 基本信息
    decision_id: str = Field(
        description="决策唯一标识"
    )
    trade_date: date = Field(
        description="交易日期"
    )
    generated_at: str = Field(
        description="决策生成时间"
    )
    
    # 决策内容
    market_state: MarketState = Field(
        description="市场状态评估"
    )
    hot_topics: list[HotTopic] = Field(
        default_factory=list,
        description="热点话题列表"
    )
    candidate_actions: list[CandidateAction] = Field(
        default_factory=list,
        description="候选操作建议"
    )
    position_suggestion: PositionSuggestion = Field(
        description="仓位建议"
    )
    risk_level: RiskAssessment = Field(
        description="风险评估"
    )
    
    # 可解释性
    explanation: str = Field(
        description="完整决策解释"
    )
    supporting_evidence: list[str] = Field(
        default_factory=list,
        description="支撑决策的证据"
    )
    
    # 元数据
    is_mock: bool = Field(
        default=True,
        description="是否为 Mock 输出"
    )
    llm_model: Optional[str] = Field(
        default=None,
        description="使用的 LLM 模型"
    )


# ==================== 决策输入 Schema ====================

class DecisionInput(BaseModel):
    """LLM 综合决策输入"""
    trade_date: date = Field(description="交易日期")
    
    # 每日简报
    daily_brief_json: Optional[str] = Field(
        default=None,
        description="每日简报 JSON 字符串"
    )
    
    # 时序分析结果
    time_series_analysis_json: Optional[str] = Field(
        default=None,
        description="时序分析结果 JSON"
    )
    
    # 文本分析结果
    news_analysis_json: Optional[str] = Field(
        default=None,
        description="新闻分析 JSON"
    )
    earnings_analysis_json: Optional[str] = Field(
        default=None,
        description="财报分析 JSON"
    )
    
    # 信号融合结果
    fused_signals_json: Optional[str] = Field(
        default=None,
        description="融合信号 JSON"
    )
    
    # 历史日志摘要
    recent_trades_summary: Optional[str] = Field(
        default=None,
        description="近期交易摘要"
    )
    
    # 当前持仓
    current_positions: Optional[list[dict]] = Field(
        default=None,
        description="当前持仓列表"
    )
    cash_balance: Optional[float] = Field(
        default=None,
        description="现金余额"
    )


# ==================== 决策引擎状态 ====================

class EngineState(BaseModel):
    """决策引擎状态"""
    is_ready: bool = Field(default=False)
    llm_provider: Literal["mock", "openai", "anthropic", "local"] = Field(
        default="mock"
    )
    last_decision: Optional[DecisionOutput] = Field(default=None)
    error_message: Optional[str] = Field(default=None)
