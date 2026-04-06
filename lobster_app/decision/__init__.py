"""
lobster_app.decision - LLM 综合决策引擎

提供基于多源信息综合分析的投资决策建议

主要组件：
- DecisionEngine: 决策引擎核心
- DecisionPromptBuilder: Prompt 构建器
- DecisionOutput: 决策输出结构
- DecisionInput: 决策输入结构

使用示例：
```python
from datetime import date
from lobster_app.decision import DecisionEngine, make_decision

# 方式1: 使用便捷函数
decision = make_decision(
    trade_date=date.today(),
    symbols=['600519.SH', '000858.SZ'],
)

# 方式2: 使用引擎
engine = DecisionEngine(use_mock=True)
decision = engine.decide(
    trade_date=date.today(),
    symbols=['600519.SH'],
    daily_brief=brief_json,
)
```
"""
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
from .decision_engine import DecisionEngine, make_decision

__all__ = [
    # 核心引擎
    "DecisionEngine",
    "DecisionEngine",
    "make_decision",
    # Prompt 构建器
    "DecisionPromptBuilder",
    # 数据结构
    "DecisionOutput",
    "DecisionInput",
    "EngineState",
    "MarketState",
    "HotTopic",
    "CandidateAction",
    "PositionSuggestion",
    "RiskAssessment",
]
