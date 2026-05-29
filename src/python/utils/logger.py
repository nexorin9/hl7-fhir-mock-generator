"""
统一日志模块
支持 CLI 和 Web 两种输出模式
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器（用于 CLI）"""

    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m',
    }

    def format(self, record):
        if hasattr(sys, 'stdout') and sys.stdout.isatty():
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        return super().format(record)


class LogManager:
    """统一日志管理器"""

    _instance: Optional['LogManager'] = None

    def __init__(self):
        self.loggers: dict = {}
        self.log_dir: Optional[Path] = None
        self.cli_mode: bool = True

    @classmethod
    def get_instance(cls) -> 'LogManager':
        if cls._instance is None:
            cls._instance = LogManager()
        return cls._instance

    def set_log_dir(self, log_dir: str | Path):
        """设置日志目录"""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def set_cli_mode(self, cli_mode: bool = True):
        """设置 CLI 模式（彩色输出）"""
        self.cli_mode = cli_mode

    def get_logger(self, name: str) -> logging.Logger:
        """获取日志记录器"""
        if name in self.loggers:
            return self.loggers[name]

        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)

        if name not in logging.Logger.manager.loggerDict:
            if self.cli_mode:
                console_handler = self._create_console_handler()
                logger.addHandler(console_handler)

            if self.log_dir:
                file_handler = self._create_file_handler(name)
                logger.addHandler(file_handler)

        self.loggers[name] = logger
        return logger

    def _create_console_handler(self) -> logging.Handler:
        """创建控制台处理器"""
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)

        if self.cli_mode:
            formatter = ColoredFormatter(
                '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        else:
            formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        handler.setFormatter(formatter)
        return handler

    def _create_file_handler(self, name: str) -> logging.Handler:
        """创建文件处理器"""
        log_file = self.log_dir / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
        handler = logging.FileHandler(log_file, encoding='utf-8')
        handler.setLevel(logging.DEBUG)

        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        return handler


def get_logger(name: str) -> logging.Logger:
    """快捷函数：获取日志记录器"""
    return LogManager.get_instance().get_logger(name)


def configure_logging(
    log_dir: Optional[str] = None,
    cli_mode: bool = True,
    default_level: int = logging.INFO
):
    """配置日志系统"""
    manager = LogManager.get_instance()

    if log_dir:
        manager.set_log_dir(log_dir)
    manager.set_cli_mode(cli_mode)

    root_logger = logging.getLogger()
    root_logger.setLevel(default_level)


# 便捷日志函数
def log_info(name: str, message: str):
    get_logger(name).info(message)


def log_debug(name: str, message: str):
    get_logger(name).debug(message)


def log_warning(name: str, message: str):
    get_logger(name).warning(message)


def log_error(name: str, message: str):
    get_logger(name).error(message)


def log_critical(name: str, message: str):
    get_logger(name).critical(message)