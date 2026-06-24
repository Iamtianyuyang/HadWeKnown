"""结构化日志系统 — 统一日志格式和输出

支持：
- 控制台输出（带颜色）
- 文件输出（按日期滚动）
- 结构化 JSON 格式
- 前端日志面板集成
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # 添加额外字段
        if hasattr(record, "request_id"):
            log_entry["request_id"] = record.request_id
        if hasattr(record, "timeline"):
            log_entry["timeline"] = record.timeline
        if hasattr(record, "day"):
            log_entry["day"] = record.day
        if hasattr(record, "agent_id"):
            log_entry["agent_id"] = record.agent_id
        if hasattr(record, "latency"):
            log_entry["latency"] = record.latency
        if hasattr(record, "tokens"):
            log_entry["tokens"] = record.tokens

        # 添加异常信息
        if record.exc_info and record.exc_info[0] is not None:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry, ensure_ascii=False)


class ColoredConsoleFormatter(logging.Formatter):
    """彩色控制台格式化器"""

    COLORS = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[35m",  # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, self.RESET)
        timestamp = datetime.fromtimestamp(record.created).strftime("%H:%M:%S")
        level = f"{color}{record.levelname:>7}{self.RESET}"
        logger_name = record.name.split(".")[-1][:15]
        message = record.getMessage()

        # 添加上下文信息
        context_parts = []
        if hasattr(record, "request_id"):
            context_parts.append(f"[{record.request_id}]")
        if hasattr(record, "timeline"):
            context_parts.append(f"T={record.timeline}")
        if hasattr(record, "day"):
            context_parts.append(f"D={record.day}")

        context = " ".join(context_parts)
        if context:
            return f"{timestamp} {level} {logger_name:>15} {context} {message}"
        return f"{timestamp} {level} {logger_name:>15} {message}"


class LogManager:
    """日志管理器"""

    _instance: Optional["LogManager"] = None
    _initialized: bool = False

    def __new__(cls) -> "LogManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(
        self,
        log_dir: Optional[Path] = None,
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        json_file: bool = True,
    ) -> None:
        """初始化日志系统

        Args:
            log_dir: 日志文件目录（None 则不写文件）
            console_level: 控制台日志级别
            file_level: 文件日志级别
            json_file: 是否同时写 JSON 格式日志
        """
        if self._initialized:
            return

        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(console_level)
        console_handler.setFormatter(ColoredConsoleFormatter())
        root_logger.addHandler(console_handler)

        # 文件处理器
        if log_dir:
            log_dir.mkdir(parents=True, exist_ok=True)

            # 文本格式日志
            from logging.handlers import RotatingFileHandler
            file_handler = RotatingFileHandler(
                log_dir / "simulation.log",
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setLevel(file_level)
            file_handler.setFormatter(logging.Formatter(
                "%(asctime)s [%(levelname)-7s] %(name)s: %(message)s"
            ))
            root_logger.addHandler(file_handler)

            # JSON 格式日志
            if json_file:
                json_handler = RotatingFileHandler(
                    log_dir / "simulation.jsonl",
                    maxBytes=10 * 1024 * 1024,
                    backupCount=5,
                    encoding="utf-8",
                )
                json_handler.setLevel(file_level)
                json_handler.setFormatter(StructuredFormatter())
                root_logger.addHandler(json_handler)

        self._initialized = True

    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """获取命名日志器"""
        return logging.getLogger(name)


def setup_logging(
    log_dir: Optional[Path] = None,
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
) -> LogManager:
    """便捷函数：设置日志系统"""
    manager = LogManager()
    manager.initialize(
        log_dir=log_dir,
        console_level=console_level,
        file_level=file_level,
    )
    return manager
