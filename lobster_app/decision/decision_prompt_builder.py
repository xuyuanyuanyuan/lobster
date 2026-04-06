"""
决策 Prompt 构建器

将各种分析结果组合成 LLM 可理解的 Prompt
"""
from typing import Optional
from datetime import date
import json


class DecisionPromptBuilder:
    """构建 LLM 决策 Prompt"""
    
    # ==================== 系统 Prompt ====================
    
    SYSTEM_PROMPT = """你是一个专业的A股量化交易分析师助手。

## 你的角色
你擅长综合分析市场行情、新闻资讯、财务报表和技术指标，给出专业的投资建议。

## 输出要求
1. 必须输出有效的 JSON 格式
2. 每个字段都要填写完整
3. 保持客观理性，提供充分的理由支撑你的决策
4. 特别注意风险控制，在不确定时倾向于保守

## 决策原则
- **安全第一**：永远把风险控制放在首位
- **趋势为王**：顺势而为，不逆势操作
- **分散风险**：不把鸡蛋放在一个篮子里
- **及时止损**：当持仓出现重大不利时，果断止损

## 输出格式
请严格按照以下 JSON Schema 输出：

```json
{
  "decision_id": "uuid或唯一标识",
  "trade_date": "YYYY-MM-DD",
  "generated_at": "YYYY-MM-DDTHH:MM:SS",
  "market_state": {
    "overall": "BULL|BEAR|NEUTRAL|VOLATILE",
    "indices": {"上证指数": {"close": xxx, "change_pct": xxx}},
    "sentiment_score": 0.0-1.0
  },
  "hot_topics": [
    {"topic": "话题", "sentiment": "positive|neutral|negative", "relevance": 0.0-1.0, "summary": "摘要"}
  ],
  "candidate_actions": [
    {"symbol": "600519.SH", "action": "BUY|SELL|HOLD|REDUCE|ADD", "quantity_ratio": 0.0-1.0, "confidence": 0.0-1.0, "reason": "理由"}
  ],
  "position_suggestion": {
    "action": "INCREASE|DECREASE|MAINTAIN",
    "target_ratio": 0.0-1.0,
    "max_single_position": 0.0-1.0,
    "reasoning": "理由"
  },
  "risk_level": {
    "level": "LOW|MEDIUM|HIGH|CRITICAL",
    "risk_factors": ["因素1", "因素2"],
    "mitigation": ["建议1", "建议2"]
  },
  "explanation": "完整决策解释（Markdown格式）",
  "supporting_evidence": ["证据1", "证据2"],
  "is_mock": false,
  "llm_model": "模型名称"
}
```
"""
    
    # ==================== 用户 Prompt 模板 ====================
    
    def __init__(self):
        self.template = self._build_template()
    
    def _build_template(self) -> str:
        """构建用户 Prompt 模板"""
        return """## 当前日期
{trade_date}

## 账户状态
- 现金余额: {cash_balance} 元
- 当前持仓: {positions}

## 市场概况
{daily_brief}

## 技术分析结果
{time_series_analysis}

## 新闻分析结果
{news_analysis}

## 财报分析结果
{earnings_analysis}

## 融合信号
{fused_signals}

## 近期交易记录
{recent_trades}

## 请基于以上信息，给出你的投资决策建议：
1. 当前市场状态如何？
2. 有哪些热点话题值得关注？
3. 对持仓股票有什么操作建议？
4. 仓位应该如何调整？
5. 有哪些风险需要关注？

请直接输出 JSON，不要包含其他内容。"""
    
    def build(
        self,
        trade_date: date,
        daily_brief: Optional[str] = None,
        time_series_analysis: Optional[str] = None,
        news_analysis: Optional[str] = None,
        earnings_analysis: Optional[str] = None,
        fused_signals: Optional[str] = None,
        recent_trades: Optional[str] = None,
        current_positions: Optional[list[dict]] = None,
        cash_balance: Optional[float] = None,
    ) -> tuple[str, str]:
        """
        构建完整的 Prompt
        
        Returns:
            (system_prompt, user_prompt)
        """
        # 格式化持仓信息
        if current_positions:
            positions_str = self._format_positions(current_positions)
        else:
            positions_str = "无持仓"
        
        # 格式化现金（保持为字符串，不做 f-string）
        if cash_balance is not None:
            cash_str = str(cash_balance)
        else:
            cash_str = "未知"
        
        # 填充模板
        user_prompt = self.template.format(
            trade_date=trade_date.isoformat(),
            cash_balance=cash_str,
            positions=positions_str,
            daily_brief=daily_brief or "无",
            time_series_analysis=time_series_analysis or "无",
            news_analysis=news_analysis or "无",
            earnings_analysis=earnings_analysis or "无",
            fused_signals=fused_signals or "无",
            recent_trades=recent_trades or "无",
        )
        
        return self.SYSTEM_PROMPT, user_prompt
    
    def _format_positions(self, positions: list[dict]) -> str:
        """格式化持仓信息"""
        if not positions:
            return "无持仓"
        
        lines = []
        for pos in positions:
            symbol = pos.get("symbol", "Unknown")
            quantity = pos.get("quantity", 0)
            avg_price = pos.get("avg_price", 0)
            pnl = pos.get("pnl_pct", 0)
            lines.append(f"- {symbol}: {quantity}股 (成本 {avg_price:.2f}, 盈亏 {pnl:+.2f}%)")
        
        return "\n".join(lines)
    
    # ==================== Mock 响应生成 ====================
    
    def generate_mock_response(
        self,
        trade_date: date,
        symbols: list[str],
    ) -> dict:
        """生成 Mock 决策响应（用于开发测试）"""
        import uuid
        from datetime import datetime
        
        # 根据日期生成伪随机但稳定的决策
        seed = trade_date.toordinal()
        
        # 简单伪随机
        market_conditions = ["BULL", "NEUTRAL", "BEAR"]
        idx = seed % len(market_conditions)
        overall = market_conditions[idx]
        
        # 生成候选操作
        candidate_actions = []
        for symbol in symbols[:3]:
            action_seed = (seed + hash(symbol)) % 5
            actions = ["BUY", "HOLD", "SELL", "HOLD", "HOLD"]
            conf = 0.6 + ((seed + hash(symbol)) % 40) / 100
            candidate_actions.append({
                "symbol": symbol,
                "action": actions[action_seed],
                "quantity_ratio": round(conf * 0.3, 2),
                "confidence": round(conf, 2),
                "reason": f"基于技术分析和市场环境综合评估"
            })
        
        return {
            "decision_id": str(uuid.uuid4()),
            "trade_date": trade_date.isoformat(),
            "generated_at": datetime.now().isoformat(),
            "market_state": {
                "overall": overall,
                "indices": {
                    "上证指数": {"close": 3388.45, "change_pct": -1.2},
                    "深证成指": {"close": 11226.78, "change_pct": -0.85}
                },
                "sentiment_score": round(0.4 + (idx * 0.2), 2)
            },
            "hot_topics": [
                {
                    "topic": "两 会政策",
                    "sentiment": "positive",
                    "relevance": 0.7,
                    "summary": "政策利好释放，市场信心提振"
                },
                {
                    "topic": "业绩预告",
                    "sentiment": "neutral",
                    "relevance": 0.6,
                    "summary": "多家上市公司发布业绩预告"
                }
            ],
            "candidate_actions": candidate_actions,
            "position_suggestion": {
                "action": "MAINTAIN" if overall == "NEUTRAL" else "INCREASE" if overall == "BULL" else "DECREASE",
                "target_ratio": 0.5 if overall == "NEUTRAL" else 0.7 if overall == "BULL" else 0.3,
                "max_single_position": 0.2,
                "reasoning": f"当前市场状态为{overall}，建议{'维持' if overall == 'NEUTRAL' else '加仓' if overall == 'BULL' else '减仓'}操作"
            },
            "risk_level": {
                "level": "LOW" if overall == "BULL" else "MEDIUM" if overall == "NEUTRAL" else "HIGH",
                "risk_factors": ["外围市场波动", "业绩地雷风险"] if overall != "BULL" else [],
                "mitigation": ["分散持仓", "设置止损"] if overall != "BULL" else ["保持现有仓位"]
            },
            "explanation": f"""## 决策说明

当前市场整体呈{overall}态势：

1. **市场状态**：上证指数表现平稳，市场情绪偏{overall}。

2. **操作建议**：对重点关注的股票给出如下建议：
   - {"建议逢低吸纳" if overall == "BULL" else "建议观望为主" if overall == "NEUTRAL" else "建议谨慎操作"}

3. **仓位建议**：建议仓位保持在50%左右，单只股票不超过20%。

4. **风险提示**：{'-' if overall == 'BULL' else '需关注外围市场波动和业绩风险'}

请根据自身风险承受能力酌情操作。
""",
            "supporting_evidence": [
                "市场整体趋势向好",
                "技术指标显示短线有机会",
                "政策面相对友好"
            ] if overall == "BULL" else [
                "市场走势不明朗",
                "建议保持谨慎"
            ],
            "is_mock": True,
            "llm_model": "mock-local"
        }
