"""
语义检索系统
版本: 2.1.0
"""

__version__ = "2.1.0"
__author__ = "Semantic Search Team"
__description__ = "基于语义向量的智能检索与分析平台"

# 主应用
from src.api.main import app, create_app

# 核心组件
from .core.search_engine import SearchEngine, SearchResult
from .core.vectorizer import Vectorizer
from .core.index_manager import IndexManager, IndexType

# 基础设施
from .infrastructure.config import settings, get_settings
from .infrastructure.task_queue.manager import TaskManager, Task, TaskStatus

# 服务
from .services.data_service import DataService
from .services.search_service import SearchService
from .services.history_service import HistoryService

# 工具
from .utils.logging import logger
from .utils.exceptions import AppException, convert_to_http_exception
from .utils.serializers import serialize

__all__ = [
    "app", "create_app", "__version__", "__author__", "__description__",
    "SearchEngine", "SearchResult", "Vectorizer", "IndexManager", "IndexType",
    "settings", "get_settings", "TaskManager", "Task", "TaskStatus",
    "DataService", "SearchService", "HistoryService",
    "logger", "AppException", "convert_to_http_exception", "serialize"
]

