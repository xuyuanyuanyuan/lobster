"""
push_logger.py - 推送日志模块

职责：
- 记录微信推送内容与发送状态
- 记录发送成功/失败
- 所有日志写入 lobster_app/logs/push_{date}.jsonl
"""

import os
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Any
from loguru import logger

from .schemas import (
    PushLog,
    PushChannel,
    PushStatus,
    LogLevel,
    DEFAULT_LOG_CONFIG,
)


class PushLogger:
    """
    推送日志记录器
    
    用法：
        from lobster_app.logs.push_logger import push_logger
        
        # 记录推送
        push_logger.log_push(
            channel="WXPUSHER",
            title="今日决策",
            content="买入 600519.SH 100股",
            recipients=["user1"],
            related_decision={"action": "BUY", "symbol": "600519.SH"}
        )
        
        # 记录发送成功
        push_logger.log_sent(
            push_log,
            response={"code": 0, "msg": "success"}
        )
        
        # 记录发送失败
        push_logger.log_failed(
            push_log,
            error="网络超时"
        )
    """
    
    def __init__(self, config=None):
        self.config = config or DEFAULT_LOG_CONFIG
        self._log_dir = Path(self.config.log_dir)
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        self._log_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_log_file(self) -> Path:
        today = date.today().strftime("%Y-%m-%d")
        return self._log_dir / f"push_{today}.jsonl"
    
    def _write_log(self, log: PushLog):
        log_file = self._get_log_file()
        
        with open(log_file, "a", encoding="utf-8") as f:
            log_json = log.model_dump_json()
            f.write(log_json + "\n")
        
        # 输出到 console
        emoji = "✅" if log.status == PushStatus.SENT else "❌" if log.status == PushStatus.FAILED else "⏳"
        logger.info(f"{emoji} [{log.channel.value}] {log.title or log.message or ''}")
    
    # ============================================================
    # 便捷方法
    # ============================================================
    
    def log_push(
        self,
        channel: str,
        title: Optional[str] = None,
        content: Optional[str] = None,
        recipients: Optional[list[str]] = None,
        related_trade: Optional[dict] = None,
        related_decision: Optional[dict] = None,
        status: PushStatus = PushStatus.PENDING
    ) -> PushLog:
        """
        记录推送请求
        
        Args:
            channel: 推送渠道（"WXPUSHER" / "WECHAT_WEBHOOK" / "EMAIL"）
            title: 标题
            content: 内容
            recipients: 接收人列表
            related_trade: 关联的交易
            related_decision: 关联的决策
            status: 状态
            
        Returns:
            PushLog: 日志对象
        """
        # 脱敏处理
        sanitized_content = self._sanitize_content(content)
        
        log = PushLog(
            log_type="push",
            channel=PushChannel(channel),
            level=LogLevel.INFO,
            message=f"推送: {title}",
            title=title,
            content=sanitized_content,
            recipients=recipients or [],
            related_trade=related_trade,
            related_decision=related_decision,
            status=status,
        )
        self._write_log(log)
        return log
    
    def log_sent(
        self,
        log: PushLog,
        response: Optional[dict] = None
    ):
        """记录发送成功"""
        log.status = PushStatus.SENT
        log.sent_at = datetime.now()
        log.response = self._sanitize_response(response)
        log.level = LogLevel.INFO
        log.message = f"推送成功: {log.title}"
        
        self._write_log(log)
        return log
    
    def log_failed(
        self,
        log: PushLog,
        error: str,
        response: Optional[dict] = None
    ):
        """记录发送失败"""
        log.status = PushStatus.FAILED
        log.sent_at = datetime.now()
        log.error = error
        log.response = self._sanitize_response(response)
        log.level = LogLevel.ERROR
        log.message = f"推送失败: {log.title} - {error}"
        
        self._write_log(log)
        return log
    
    def log_alert(
        self,
        channel: str,
        alert_type: str,
        title: str,
        content: str,
        recipients: Optional[list[str]] = None,
        related_trade: Optional[dict] = None
    ):
        """
        记录告警推送
        
        用于：
        - 风控熔断告警
        - 异常停止告警
        - 亏损超限告警
        """
        log = PushLog(
            log_type="push",
            channel=PushChannel(channel),
            level=LogLevel.WARNING,
            message=f"告警: {title}",
            title=f"🚨 {alert_type}: {title}",
            content=content,
            recipients=recipients or [],
            related_trade=related_trade,
            status=PushStatus.PENDING,
        )
        self._write_log(log)
        return log
    
    @staticmethod
    def _sanitize_content(content: Optional[str]) -> Optional[str]:
        """脱敏内容"""
        if not content:
            return content
        
        # 脱敏处理
        import re
        
        # 脱敏手机号
        content = re.sub(r'\d{3}\d{4}\d{4}', '***', content)
        # 脱敏邮箱
        content = re.sub(r'\w+@\w+\.\w+', '***@***.***', content)
        
        return content
    
    @staticmethod
    def _sanitize_response(response: Optional[dict]) -> Optional[dict]:
        """脱敏响应"""
        if not response:
            return response
        
        sensitive_keys = ["token", "secret", "key", "password"]
        sanitized = {}
        
        for k, v in response.items():
            if any(sk in k.lower() for sk in sensitive_keys):
                sanitized[k] = "***"
            else:
                sanitized[k] = v
        
        return sanitized


# 全局单例
push_logger = PushLogger()
