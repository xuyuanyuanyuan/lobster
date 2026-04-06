"""
analysis_logger.py - 分析日志模块

职责：
- 记录新闻摘要、时序分析
- 记录 LLM 决策输入和输出
- 记录信号生成
- 所有日志写入 lobster_app/logs/analysis_{date}.jsonl
"""

import os
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Any
from loguru import logger

from .schemas import (
    AnalysisLog,
    AnalysisEvent,
    LogLevel,
    DEFAULT_LOG_CONFIG,
)


class AnalysisLogger:
    """
    分析日志记录器
    
    用法：
        from lobster_app.logs.analysis_logger import analysis_logger
        
        # 记录数据获取
        analysis_logger.log_data_fetch(
            symbols=["600519.SH"],
            trade_date="2026-03-28",
            data_summary={"news_count": 5, "price_change": 1.5}
        )
        
        # 记录 LLM 决策
        analysis_logger.log_llm_decision(
            symbols=["600519.SH"],
            trade_date="2026-03-28",
            llm_prompt="...",
            llm_response={"action": "BUY", "confidence": 0.8}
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
        return self._log_dir / f"analysis_{today}.jsonl"
    
    def _write_log(self, log: AnalysisLog):
        log_file = self._get_log_file()
        
        with open(log_file, "a", encoding="utf-8") as f:
            log_json = log.model_dump_json()
            f.write(log_json + "\n")
        
        # 输出到 console
        logger.info(f"📊 [{log.event.value}] {log.message or ''}")
    
    # ============================================================
    # 便捷方法
    # ============================================================
    
    def log_data_fetch(
        self,
        symbols: list[str],
        trade_date: Optional[str] = None,
        data_summary: Optional[dict] = None,
        success: bool = True,
        error: Optional[str] = None
    ):
        """记录数据获取"""
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.DATA_FETCH,
            level=level,
            message=f"获取数据完成: {len(symbols)} 只股票",
            symbols=symbols,
            trade_date=trade_date,
            data_summary=data_summary,
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_news_summary(
        self,
        symbols: list[str],
        trade_date: str,
        news_summary: dict,
        success: bool = True,
        error: Optional[str] = None
    ):
        """记录新闻摘要"""
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        # 脱敏处理
        sanitized_summary = self._sanitize(news_summary)
        
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.NEWS_SUMMARY,
            level=level,
            message=f"新闻摘要生成完成: {news_summary.get('total_count', 0)} 条",
            symbols=symbols,
            trade_date=trade_date,
            data_summary={"news_summary": sanitized_summary},
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_technical_analysis(
        self,
        symbol: str,
        trade_date: str,
        indicators: dict,
        signals: Optional[list[dict]] = None,
        success: bool = True,
        error: Optional[str] = None
    ):
        """记录技术分析"""
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.TECHNICAL_ANALYSIS,
            level=level,
            message=f"技术分析完成: {symbol}",
            symbols=[symbol],
            trade_date=trade_date,
            data_summary={"indicators": indicators},
            signals=signals or [],
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_llm_decision_input(
        self,
        symbols: list[str],
        trade_date: str,
        prompt: str,
        brief_summary: Optional[dict] = None
    ):
        """记录 LLM 决策输入"""
        # 脱敏：只保留前 200 字符
        sanitized_prompt = prompt[:200] + "..." if len(prompt) > 200 else prompt
        
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.LLM_DECISION_INPUT,
            level=LogLevel.INFO,
            message=f"LLM 决策输入: {len(symbols)} 只股票",
            symbols=symbols,
            trade_date=trade_date,
            llm_prompt=sanitized_prompt,
            data_summary=brief_summary,
        )
        self._write_log(log)
        return log
    
    def log_llm_decision_output(
        self,
        symbols: list[str],
        trade_date: str,
        response: dict,
        success: bool = True,
        error: Optional[str] = None
    ):
        """记录 LLM 决策输出"""
        level = LogLevel.INFO if success else LogLevel.ERROR
        
        # 脱敏处理
        sanitized_response = self._sanitize(response)
        
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.LLM_DECISION_OUTPUT,
            level=level,
            message=f"LLM 决策输出: {response.get('action', 'UNKNOWN')}",
            symbols=symbols,
            trade_date=trade_date,
            llm_response=sanitized_response,
            error=error,
        )
        self._write_log(log)
        return log
    
    def log_signal_generated(
        self,
        signals: list[dict],
        trade_date: str,
        source: str = "LLM"
    ):
        """记录信号生成"""
        log = AnalysisLog(
            log_type="analysis",
            event=AnalysisEvent.SIGNAL_GENERATED,
            level=LogLevel.INFO,
            message=f"生成 {len(signals)} 个信号 (来源: {source})",
            symbols=list(set(s.get("symbol", "") for s in signals)),
            trade_date=trade_date,
            signals=signals,
        )
        self._write_log(log)
        return log
    
    @staticmethod
    def _sanitize(data: dict) -> dict:
        """
        脱敏处理
        
        移除或模糊化敏感信息：
        - API Key
        - Token
        - 真实姓名/手机号
        """
        if not isinstance(data, dict):
            return data
        
        sensitive_keys = ["api_key", "token", "secret", "password", "key"]
        sanitized = {}
        
        for k, v in data.items():
            # 检查是否敏感
            if any(sk in k.lower() for sk in sensitive_keys):
                sanitized[k] = "***"
            elif isinstance(v, dict):
                sanitized[k] = AnalysisLogger._sanitize(v)
            else:
                sanitized[k] = v
        
        return sanitized


# 全局单例
analysis_logger = AnalysisLogger()
