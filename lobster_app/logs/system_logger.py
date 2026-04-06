"""
system_logger.py - 系统日志模块

职责：
- 记录系统启动、关闭、模块加载
- 记录异常和错误
- 记录配置变更
- 所有日志写入 lobster_app/logs/system_{date}.jsonl

统一使用 JSONL 格式，便于后续检索和程序解析。
"""

import os
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional
from loguru import logger

from .schemas import (
    SystemLog,
    SystemEvent,
    LogLevel,
    DEFAULT_LOG_CONFIG,
)


class SystemLogger:
    """
    系统日志记录器
    
    用法：
        from lobster_app.logs.system_logger import system_logger
        
        # 记录启动
        system_logger.log_startup()
        
        # 记录模块加载
        system_logger.log_module_load("data_pipeline", success=True, duration_ms=150)
        
        # 记录错误
        system_logger.log_error("data_pipeline", "连接失败", error_detail="Connection timeout")
    """
    
    def __init__(self, config=None):
        self.config = config or DEFAULT_LOG_CONFIG
        self._log_dir = Path(self.config.log_dir)
        self._log_file = None
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        """确保日志目录存在"""
        self._log_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_log_file(self) -> Path:
        """获取今天的日志文件路径"""
        today = date.today().strftime("%Y-%m-%d")
        return self._log_dir / f"system_{today}.jsonl"
    
    def _write_log(self, log: SystemLog):
        """写入单条日志"""
        log_file = self._get_log_file()
        
        with open(log_file, "a", encoding="utf-8") as f:
            # 转换为 JSON 字符串
            log_json = log.model_dump_json()
            f.write(log_json + "\n")
        
        # 同时输出到 console（使用 loguru）
        level_emoji = {
            LogLevel.DEBUG: "🔍",
            LogLevel.INFO: "ℹ️",
            LogLevel.WARNING: "⚠️",
            LogLevel.ERROR: "❌",
            LogLevel.CRITICAL: "🚨",
        }
        
        emoji = level_emoji.get(log.level, "ℹ️")
        loguru_msg = f"{emoji} [{log.event.value}] {log.message or ''}"
        
        if log.level == LogLevel.ERROR or log.level == LogLevel.CRITICAL:
            logger.error(loguru_msg)
        elif log.level == LogLevel.WARNING:
            logger.warning(loguru_msg)
        else:
            logger.info(loguru_msg)
    
    # ============================================================
    # 便捷方法
    # ============================================================
    
    def log_startup(self, environment: Optional[dict] = None):
        """记录系统启动"""
        env = environment or {
            "python_version": __import__("sys").version,
            "platform": __import__("platform").platform(),
        }
        
        log = SystemLog(
            log_type="system",
            event=SystemEvent.STARTUP,
            level=LogLevel.INFO,
            message="金融小龙虾 Agent 启动",
            environment=env,
        )
        self._write_log(log)
        return log
    
    def log_shutdown(self, reason: Optional[str] = None):
        """记录系统关闭"""
        log = SystemLog(
            log_type="system",
            event=SystemEvent.SHUTDOWN,
            level=LogLevel.INFO,
            message=f"系统关闭: {reason or '正常退出'}",
        )
        self._write_log(log)
        return log
    
    def log_module_load(
        self,
        module_name: str,
        success: bool = True,
        duration_ms: Optional[int] = None,
        error: Optional[str] = None
    ):
        """记录模块加载"""
        event = SystemEvent.MODULE_LOAD if success else SystemEvent.MODULE_ERROR
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        log = SystemLog(
            log_type="system",
            event=event,
            level=level,
            message=f"模块 {module_name} 加载{'成功' if success else '失败'}",
            module_name=module_name,
            duration_ms=duration_ms,
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_scheduled_task(
        self,
        task_name: str,
        success: bool = True,
        duration_ms: Optional[int] = None,
        details: Optional[dict] = None,
        error: Optional[str] = None
    ):
        """记录定时任务执行"""
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        log = SystemLog(
            log_type="system",
            event=SystemEvent.SCHEDULED_TASK,
            level=level,
            message=f"定时任务 {task_name} {'完成' if success else '失败'}",
            module_name=task_name,
            duration_ms=duration_ms,
            details=details,
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_error(
        self,
        module_name: str,
        message: str,
        level: LogLevel = LogLevel.ERROR,
        error_detail: Optional[str] = None,
        details: Optional[dict] = None
    ):
        """记录错误"""
        log = SystemLog(
            log_type="system",
            event=SystemEvent.UNKNOWN_ERROR,
            level=level,
            message=message,
            module_name=module_name,
            error=error_detail,
            details=details,
        )
        self._write_log(log)
        return log
    
    def log_config_change(self, key: str, old_value: any, new_value: any):
        """记录配置变更"""
        log = SystemLog(
            log_type="system",
            event=SystemEvent.CONFIG_CHANGE,
            level=LogLevel.INFO,
            message=f"配置变更: {key}",
            details={
                "key": key,
                "old_value": str(old_value),
                "new_value": str(new_value),
            }
        )
        self._write_log(log)
        return log


# 全局单例
system_logger = SystemLogger()
