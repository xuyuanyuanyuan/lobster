"""
wechat_push.py — 微信推送基础

提供统一的推送接口：
- 控制台打印
- 写入 push_log
- 预留 webhook 接口

⚠️ 当前阶段不依赖真实微信接口（MCP后续接入）
"""
import json
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

from .push_template import PushTemplate

logger = logging.getLogger(__name__)


@dataclass
class PushMessage:
    """推送消息"""
    title: str
    content: str
    template: str = "default"
    priority: str = "normal"  # normal / high
    recipients: list[str] = field(default_factory=list)
    
    # 元数据
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )
    trade_date: Optional[date] = None


@dataclass
class PushResult:
    """推送结果"""
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None
    channel: str = "console"  # console / webhook / wechat


class WechatPush:
    """
    微信推送器
    
    支持多种推送渠道：
    - CONSOLE: 控制台打印（开发调试用）
    - WEBHOOK: Webhook（预留）
    - WECHAT: 微信（待 MCP 接入）
    
    使用示例：
    ```python
    from lobster_app.push import WechatPush, PushMessage
    from lobster_app.push.push_template import PushTemplate
    
    pusher = WechatPush()
    
    # 方式1: 使用模板
    msg = PushTemplate.morning_brief(...)
    pusher.push(msg)
    
    # 方式2: 直接推送
    message = PushMessage(title="测试", content="Hello")
    pusher.push(message)
    ```
    """
    
    def __init__(
        self,
        channel: str = "CONSOLE",
        webhook_url: Optional[str] = None,
        log_dir: Optional[str] = None,
    ):
        """
        初始化推送器
        
        Args:
            channel: 推送渠道 (CONSOLE / WEBHOOK / WECHAT)
            webhook_url: Webhook 地址
            log_dir: 日志目录
        """
        self.channel = channel.upper()
        self.webhook_url = webhook_url
        self.template = PushTemplate()
        
        # 日志目录
        self.log_dir = Path(log_dir) if log_dir else Path(__file__).parent / "logs"
        self.log_dir.mkdir(exist_ok=True)
        
        logger.info(f"WechatPush 初始化: channel={self.channel}")
    
    def push(self, message: PushMessage | dict) -> PushResult:
        """
        推送消息
        
        Args:
            message: PushMessage 或 dict
            
        Returns:
            PushResult: 推送结果
        """
        # 转换为 PushMessage
        if isinstance(message, dict):
            message = PushMessage(**message)
        
        logger.info(f"推送消息: {message.title}")
        
        # 1. 记录到日志
        self._log_message(message)
        
        # 2. 根据渠道发送
        if self.channel == "CONSOLE":
            return self._send_to_console(message)
        elif self.channel == "WEBHOOK":
            return self._send_to_webhook(message)
        elif self.channel == "WECHAT":
            return self._send_to_wechat(message)
        else:
            return PushResult(
                success=False,
                error=f"未知渠道: {self.channel}"
            )
    
    def _log_message(self, message: PushMessage):
        """记录消息到日志"""
        log_file = self.log_dir / f"push_{date.today()}.jsonl"
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "title": message.title,
            "template": message.template,
            "priority": message.priority,
            "trade_date": message.trade_date.isoformat() if message.trade_date else None,
        }
        
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    
    def _send_to_console(self, message: PushMessage) -> PushResult:
        """发送到控制台"""
        # 打印分隔线
        print("\n" + "=" * 50)
        print(f"📤 推送消息 [{message.priority.upper()}]")
        print("=" * 50)
        print(f"📌 标题: {message.title}")
        print(f"📋 模板: {message.template}")
        print("-" * 50)
        print(message.content)
        print("=" * 50 + "\n")
        
        return PushResult(
            success=True,
            message_id=f"console_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            channel="console"
        )
    
    def _send_to_webhook(self, message: PushMessage) -> PushResult:
        """发送到 Webhook（预留）"""
        if not self.webhook_url:
            logger.warning("未配置 webhook_url，回退到控制台")
            return self._send_to_console(message)
        
        # TODO: 实现 webhook 发送
        logger.info(f"Webhook 发送（预留）: {self.webhook_url}")
        
        return PushResult(
            success=True,
            message_id=f"webhook_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            channel="webhook"
        )
    
    def _send_to_wechat(self, message: PushMessage) -> PushResult:
        """发送到微信（预留 MCP）"""
        logger.info("微信发送（预留 MCP 接口）")
        
        # TODO: 接入 MCP 微信推送
        return PushResult(
            success=False,
            error="微信推送需接入 MCP，暂时仅支持控制台和 webhook"
        )
    
    # ==================== 便捷方法 ====================
    
    def push_morning_brief(self, **kwargs) -> PushResult:
        """推送早间简报"""
        msg_dict = PushTemplate.morning_brief(**kwargs)
        return self.push(PushMessage(**msg_dict, trade_date=kwargs.get("trade_date")))
    
    def push_intraday_alert(self, **kwargs) -> PushResult:
        """推送盘中异动"""
        msg_dict = PushTemplate.intraday_alert(**kwargs)
        return self.push(PushMessage(**msg_dict, trade_date=kwargs.get("trade_date")))
    
    def push_closing_review(self, **kwargs) -> PushResult:
        """推送收盘复盘"""
        msg_dict = PushTemplate.closing_review(**kwargs)
        return self.push(PushMessage(**msg_dict, trade_date=kwargs.get("trade_date")))
    
    def push_error_alert(self, **kwargs) -> PushResult:
        """推送异常告警"""
        msg_dict = PushTemplate.error_alert(**kwargs)
        return self.push(PushMessage(**msg_dict))


# ==================== 便捷函数 ====================

def create_pusher(channel: str = "CONSOLE") -> WechatPush:
    """
    创建推送器
    
    示例：
    ```python
    from lobster_app.push import create_pusher
    
    pusher = create_pusher("CONSOLE")
    pusher.push_morning_brief(...)
    ```
    """
    return WechatPush(channel=channel)
