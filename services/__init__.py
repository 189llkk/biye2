"""
业务服务模块
数据服务、搜索服务、历史服务等业务逻辑
"""

from .data_service import DataService
from .search_service import SearchService
from .history_service import HistoryService
from .viz_service import VisualizationService
from .perf_service import PerformanceService
from .web_crawler_service import WebCrawlerService

__all__ = [
    "DataService", "SearchService", "HistoryService",
    "VisualizationService", "PerformanceService", "WebCrawlerService"
]

# 服务实例缓存字典
_service_instances = {}

def get_service(service_class, *args, **kwargs):
    """获取服务实例（单例模式）"""
    if service_class not in _service_instances:
        _service_instances[service_class] = service_class(*args, **kwargs)
    return _service_instances[service_class]

def clear_service_cache():
    """清理服务实例缓存"""
    global _service_instances
    for instance in _service_instances.values():
        if hasattr(instance, 'cleanup'):
            instance.cleanup()
    _service_instances.clear()