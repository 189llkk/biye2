# src/utils/logging.py
"""
日志配置模块 - 唯一实现
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

# 全局 logger 实例
_global_logger: Optional[logging.Logger] = None


def get_logger() -> logging.Logger:
    """获取日志器（懒加载，避免循环导入）"""
    global _global_logger

    if _global_logger is not None:
        return _global_logger

    # 创建 logger
    _global_logger = logging.getLogger("semantic_search")
    _global_logger.setLevel(logging.DEBUG)

    # 清除现有处理器
    _global_logger.handlers.clear()

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)

    # 彩色格式化器
    class ColoredFormatter(logging.Formatter):
        COLORS = {
            'DEBUG': '\033[36m',  # 青色
            'INFO': '\033[32m',  # 绿色
            'WARNING': '\033[33m',  # 黄色
            'ERROR': '\033[31m',  # 红色
            'CRITICAL': '\033[35m',  # 紫色
        }
        RESET = '\033[0m'

        def format(self, record):
            log_color = self.COLORS.get(record.levelname, self.RESET)
            record.levelname = f"{log_color}{record.levelname}{self.RESET}"
            return super().format(record)

    console_format = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    _global_logger.addHandler(console_handler)

    return _global_logger


def configure_logging(debug: bool = True, log_to_file: bool = False) -> logging.Logger:
    """配置日志系统"""
    logger = get_logger()

    # 设置日志级别
    level = logging.DEBUG if debug else logging.INFO
    logger.setLevel(level)

    # 配置控制台处理器的级别
    for handler in logger.handlers:
        if isinstance(handler, logging.StreamHandler):
            handler.setLevel(level)

    # 配置文件处理器
    if log_to_file:
        try:
            from src.infrastructure.config import get_settings
            settings = get_settings()

            log_dir = settings.LOG_DIR
            log_dir.mkdir(parents=True, exist_ok=True)

            log_file = log_dir / "semantic_search.log"

            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.INFO)
            file_format = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s - [%(filename)s:%(lineno)d]'
            )
            file_handler.setFormatter(file_format)
            logger.addHandler(file_handler)

            logger.debug(f"配置文件日志: {log_file}")

        except ImportError as e:
            logger.warning(f"无法配置文件处理器: {e}")
        except Exception as e:
            logger.warning(f"配置文件处理器失败: {e}")

    return logger


# 默认配置
logger = get_logger()

# 导出
__all__ = [
    "get_logger",
    "configure_logging",
    "logger"
]