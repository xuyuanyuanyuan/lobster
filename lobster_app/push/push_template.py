"""
push_template.py — 推送消息模板

四类消息模板：
1. 早间简报 - 开盘前推送
2. 盘中异动提醒 - 触发风控/信号时推送
3. 收盘复盘 - 收盘后推送
4. 异常告警 - 系统异常时推送
"""
from typing import Optional, Any
from datetime import date, datetime


class PushTemplate:
    """推送消息模板"""
    
    # ==================== 1. 早间简报 ====================
    
    @staticmethod
    def morning_brief(
        trade_date: date,
        market_state: str,
        sentiment_score: float,
        hot_topics: list[dict],
        position_suggestion: dict,
        account_summary: dict,
    ) -> dict:
        """
        早间简报模板
        
        Args:
            trade_date: 交易日期
            market_state: 市场状态
            sentiment_score: 情绪评分
            hot_topics: 热点话题
            position_suggestion: 仓位建议
            account_summary: 账户摘要
        """
        # 情绪emoji
        sentiment_emoji = "🌞" if sentiment_score > 0.6 else "🌧️" if sentiment_score < 0.4 else "⛅"
        
        # 构建话题列表
        topics_text = ""
        for i, topic in enumerate(hot_topics[:3], 1):
            emoji = "📈" if topic.get("sentiment") == "positive" else "📉" if topic.get("sentiment") == "negative" else "📊"
            topics_text += f"{i}. {emoji} {topic.get('topic', 'N/A')}\n"
        
        if not topics_text:
            topics_text = "暂无热点话题"
        
        content = f"""📊 **每日简报** - {trade_date.strftime('%Y-%m-%d')}

{sentiment_emoji} **市场状态**: {market_state}
📈 **情绪评分**: {sentiment_score:.0%}

🔥 **热点话题**:
{topics_text}

💼 **仓位建议**: {position_suggestion.get('action', 'MAINTAIN')}
   目标仓位: {position_suggestion.get('target_ratio', 0):.0%}
   理由: {position_suggestion.get('reasoning', '无')[:50]}...

💰 **账户状态**:
   现金: ¥{account_summary.get('cash', 0):,.0f}
   总资产: ¥{account_summary.get('total_assets', 0):,.0f}
   持仓数: {account_summary.get('positions_count', 0)}

---
🦞 小龙虾量化交易助手"""
        
        return {
            "title": f"📊 每日简报 - {trade_date.strftime('%m月%d日')}",
            "content": content,
            "template": "morning_brief",
            "priority": "normal",
        }
    
    # ==================== 2. 盘中异动提醒 ====================
    
    @staticmethod
    def intraday_alert(
        trade_date: date,
        alert_type: str,
        symbol: str,
        action: str,
        reasons: list[str],
        risk_level: str = "MEDIUM",
        confidence: Optional[float] = None,
    ) -> dict:
        """
        盘中异动提醒模板
        
        Args:
            alert_type: 提醒类型 (SIGNAL/RISK/TRADE)
            symbol: 股票代码
            action: 操作建议
            reasons: 理由
            risk_level: 风险等级
            confidence: 置信度（可选）
        """
        # 类型emoji
        type_emoji = {
            "SIGNAL": "🎯",
            "RISK": "⚠️",
            "TRADE": "🔔",
        }.get(alert_type, "📢")
        
        # 风险emoji
        risk_emoji = {
            "LOW": "🟢",
            "MEDIUM": "🟡",
            "HIGH": "🔴",
            "CRITICAL": "🚨",
        }.get(risk_level, "⚪")
        
        # 操作emoji
        action_emoji = {
            "BUY": "🟢 买入",
            "SELL": "🔴 卖出",
            "HOLD": "⏳ 持有",
            "ADD": "➕ 加仓",
            "REDUCE": "➖ 减仓",
        }.get(action, action)
        
        reasons_text = "\n".join([f"• {r}" for r in reasons[:3]])
        
        content = f"""{type_emoji} **{alert_type}提醒** - {trade_date.strftime('%Y-%m-%d')}

{risk_emoji} **{symbol}**: {action_emoji}

📝 **理由**:
{reasons_text}

---
🦞 小龙虾量化交易助手"""
        
        return {
            "title": f"{type_emoji} {symbol} {action_emoji}",
            "content": content,
            "template": "intraday_alert",
            "priority": "high" if risk_level in ["HIGH", "CRITICAL"] else "normal",
        }
    
    # ==================== 3. 收盘复盘 ====================
    
    @staticmethod
    def closing_review(
        trade_date: date,
        trades: list[dict],
        account_summary: dict,
        positions: list[dict],
        daily_pnl: float,
        daily_pnl_pct: float,
    ) -> dict:
        """
        收盘复盘模板
        
        Args:
            trade_date: 交易日期
            trades: 当日交易记录
            account_summary: 账户摘要
            positions: 持仓列表
            daily_pnl: 当日盈亏
            daily_pnl_pct: 当日盈亏比例
        """
        # 盈亏emoji
        pnl_emoji = "🎉" if daily_pnl > 0 else "😢" if daily_pnl < 0 else "😐"
        
        # 交易记录
        trades_text = ""
        for t in trades[:5]:
            emoji = "🟢" if t.get("action") == "BUY" else "🔴"
            trades_text += f"{emoji} {t.get('action')} {t.get('symbol')} x{t.get('quantity')} @ ¥{t.get('price', 0):.2f}\n"
        
        if not trades_text:
            trades_text = "今日无交易"
        
        # 持仓列表
        positions_text = ""
        for p in positions[:5]:
            pnl_emoji = "🟢" if p.get("pnl_pct", 0) > 0 else "🔴" if p.get("pnl_pnl_pct", 0) < 0 else "⚪"
            positions_text += f"{pnl_emoji} {p.get('symbol')}: {p.get('quantity')}股 ({(p.get('pnl_pct', 0)):+.1f}%)\n"
        
        if not positions_text:
            positions_text = "暂无持仓"
        
        content = f"""📈 **收盘复盘** - {trade_date.strftime('%Y-%m-%d')}

{pnl_emoji} **当日盈亏**: ¥{daily_pnl:+,} ({daily_pnl_pct:+.2f}%)

📋 **今日交易** ({len(trades)}笔):
{trades_text}

💼 **当前持仓** ({len(positions)}只):
{positions_text}

💰 **账户资产**:
   总资产: ¥{account_summary.get('total_assets', 0):,.2f}
   收益率: {account_summary.get('return_pct', 0):+.2f}%

---
🦞 小龙虾量化交易助手"""
        
        return {
            "title": f"📈 收盘复盘 - {trade_date.strftime('%m月%d日')} {pnl_emoji}",
            "content": content,
            "template": "closing_review",
            "priority": "normal",
        }
    
    # ==================== 4. 异常告警 ====================
    
    @staticmethod
    def error_alert(
        error_type: str,
        error_message: str,
        context: Optional[dict] = None,
    ) -> dict:
        """
        异常告警模板
        
        Args:
            error_type: 错误类型
            error_message: 错误信息
            context: 上下文信息
        """
        # 错误类型emoji
        type_emoji = {
            "SYSTEM": "🔴 系统错误",
            "NETWORK": "🔴 网络错误",
            "DATA": "🟡 数据错误",
            "RISK": "🚨 风控触发",
            "TRADE": "🚨 交易错误",
        }.get(error_type, "❌ 错误")
        
        # 上下文
        context_text = ""
        if context:
            context_text = "\n📋 **上下文**:\n"
            for k, v in context.items():
                context_text += f"   • {k}: {v}\n"
        
        content = f"""🚨 **{type_emoji}**

📝 **错误信息**:
{error_message}
{context_text}

⚠️ 请及时检查系统状态

---
🦞 小龙虾量化交易助手"""
        
        return {
            "title": f"🚨 告警: {error_type}",
            "content": content,
            "template": "error_alert",
            "priority": "high",
        }
    
    # ==================== 便捷方法 ====================
    
    @staticmethod
    def format_price(price: float) -> str:
        """格式化价格"""
        return f"¥{price:,.2f}"
    
    @staticmethod
    def format_pnl(pnl: float) -> str:
        """格式化盈亏"""
        sign = "+" if pnl >= 0 else ""
        return f"{sign}¥{pnl:,.2f}"
    
    @staticmethod
    def format_pnl_pct(pct: float) -> str:
        """格式化盈亏比例"""
        sign = "+" if pct >= 0 else ""
        return f"{sign}{pct:.2f}%"
