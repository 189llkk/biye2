# src/api/dependencies.py
"""
依赖注入系统
"""
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status

# 全局单例实例缓存
_instances: Dict[str, Any] = {}


def get_settings():
    """获取系统配置"""
    from src.infrastructure.config import get_settings
    return get_settings()


def get_logger():
    """获取日志器"""
    from src.utils.logging import get_logger
    return get_logger()


def get_search_engine() -> Any:
    """获取搜索引擎（核心依赖，单例模式）"""
    if "search_engine" not in _instances:
        from src.core.search_engine import SearchEngine
        from src.core.vectorizer import Vectorizer
        from src.core.index_manager import IndexManager
        from src.infrastructure.config import get_settings

        settings = get_settings()

        # 创建向量化器
        vectorizer = Vectorizer(
            model_path=settings.MODEL_PATH,
            device=settings.DEVICE
        )

        # 创建索引管理器
        from src.core.index_manager import IndexType
        index_manager = IndexManager(
            index_type=IndexType(settings.DEFAULT_INDEX_TYPE),
            params=settings.INDEX_PARAMS.dict()
        )

        # 创建搜索引擎
        engine = SearchEngine(
            vectorizer=vectorizer,
            index_manager=index_manager,
            confidence_threshold=settings.DEFAULT_CONFIDENCE_THRESHOLD,
            distance_threshold=settings.DEFAULT_DISTANCE_THRESHOLD
        )

        _instances["search_engine"] = engine

    return _instances["search_engine"]


def get_task_manager() -> Any:
    """获取任务管理器（单例模式）"""
    if "task_manager" not in _instances:
        from src.infrastructure.task_queue.manager import TaskManager
        from src.infrastructure.config import get_settings

        settings = get_settings()

        task_manager = TaskManager(
            max_workers=settings.MAX_CONCURRENT_TASKS
        )

        _instances["task_manager"] = task_manager

    return _instances["task_manager"]


def get_data_service() -> Any:
    """获取数据服务（单例模式）"""
    if "data_service" not in _instances:
        from src.services.data_service import DataService
        from src.core.search_engine import SearchEngine
        from src.infrastructure.task_queue.manager import TaskManager

        engine = get_search_engine()
        task_manager = get_task_manager()

        data_service = DataService(
            engine=engine,
            task_manager=task_manager
        )

        _instances["data_service"] = data_service

    return _instances["data_service"]


def get_search_service() -> Any:
    """获取搜索服务（单例模式）"""
    if "search_service" not in _instances:
        from src.services.search_service import SearchService
        from src.core.search_engine import SearchEngine

        engine = get_search_engine()

        search_service = SearchService(
            engine=engine
        )

        _instances["search_service"] = search_service

    return _instances["search_service"]


def get_performance_service() -> Any:
    """获取性能测试服务（单例模式）"""
    if "performance_service" not in _instances:
        from src.services.perf_service import PerformanceService
        from src.core.search_engine import SearchEngine

        engine = get_search_engine()

        performance_service = PerformanceService(
            engine=engine
        )

        _instances["performance_service"] = performance_service

    return _instances["performance_service"]


def get_visualization_service() -> Any:
    """获取可视化服务（单例模式）"""
    if "visualization_service" not in _instances:
        from src.services.viz_service import VisualizationService
        from src.core.search_engine import SearchEngine

        engine = get_search_engine()

        visualization_service = VisualizationService(
            engine=engine
        )

        _instances["visualization_service"] = visualization_service

    return _instances["visualization_service"]


def get_web_crawler_service() -> Any:
    """获取网络爬虫服务（单例模式）"""
    if "web_crawler_service" not in _instances:
        from src.services.web_crawler_service import WebCrawlerService

        web_crawler_service = WebCrawlerService()

        _instances["web_crawler_service"] = web_crawler_service

    return _instances["web_crawler_service"]


def get_history_service() -> Any:
    """获取历史服务（单例模式）"""
    if "history_service" not in _instances:
        from src.services.history_service import HistoryService

        history_service = HistoryService()

        _instances["history_service"] = history_service

    return _instances["history_service"]


def require_ready_engine() -> Any:
    """要求引擎已就绪的依赖项"""
    from fastapi import HTTPException, status

    engine = get_search_engine()

    if not hasattr(engine, 'is_ready') or not engine.is_ready:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": 400,
                "msg": "引擎未初始化，请先连接数据源",
                "data": None
            }
        )

    return engine


# 向后兼容别名
def get_engine() -> Any:
    """获取搜索引擎（向后兼容别名）"""
    return get_search_engine()


# 清理函数
def cleanup_instances():
    """清理所有单例实例"""
    for key, instance in list(_instances.items()):
        if hasattr(instance, 'reset'):
            instance.reset()
        elif hasattr(instance, 'cleanup'):
            import asyncio
            asyncio.run(instance.cleanup())

    _instances.clear()


# 依赖项快捷方式
settings = Depends(get_settings)
logger = Depends(get_logger)
search_engine = Depends(get_search_engine)
engine = Depends(get_engine)  # 别名
task_manager = Depends(get_task_manager)
data_service = Depends(get_data_service)
search_service = Depends(get_search_service)
performance_service = Depends(get_performance_service)
visualization_service = Depends(get_visualization_service)
history_service = Depends(get_history_service)
web_crawler_service = Depends(get_web_crawler_service)
ready_engine = Depends(require_ready_engine)

# 导出所有函数
__all__ = [
    # 核心依赖函数
    "get_settings",
    "get_logger",
    "get_search_engine",
    "get_engine",
    "get_task_manager",
    "get_data_service",
    "get_search_service",
    "get_performance_service",
    "get_visualization_service",
    "get_history_service",
    "get_web_crawler_service",
    "require_ready_engine",
    "cleanup_instances",

    # 依赖快捷方式
    "settings",
    "logger",
    "search_engine",
    "engine",
    "task_manager",
    "data_service",
    "search_service",
    "performance_service",
    "visualization_service",
    "history_service",
    "web_crawler_service",
    "ready_engine"
]