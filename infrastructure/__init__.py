"""
基础设施模块
包含配置、数据库、任务队列等基础设施组件
"""

from .config import settings, get_settings
from .database.adapter import DataAdapter
from .database.readers import DataReaderFactory, DataReader
from .task_queue.manager import TaskManager, Task, TaskStatus

# 数据库组件
from src.infrastructure.database.adapter import DataAdapter, DataReaderFactory, DataCleaner, CleanStats
from src.infrastructure.database.readers import DataReader

__all__ = [
    "settings", "get_settings",
    "TaskManager", "Task", "TaskStatus",
    "DataAdapter", "DataReaderFactory", "DataReader", "DataCleaner", "CleanStats"
]

# 初始化配置
try:
    settings.ensure_dirs()
except Exception as e:
    import warnings
    warnings.warn(f"配置验证失败: {e}")

# 全局任务管理器实例
_default_task_manager = None

def get_default_task_manager():
    """获取全局默认任务管理器"""
    global _default_task_manager
    if _default_task_manager is None:
        from .task_queue.manager import TaskManager
        _default_task_manager = TaskManager(max_workers=settings.MAX_CONCURRENT_TASKS)
    return _default_task_manager