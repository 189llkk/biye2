# src/api/__init__.py
"""
API模块
"""
# 避免循环导入，只导出必要的常量
API_VERSION = "v1.0.0"
API_PREFIX = "/api/v1"

# 延迟导入，避免循环
def get_app():
    """延迟获取应用实例"""
    from .main import app
    return app

def get_create_app():
    """延迟获取应用创建函数"""
    from .main import create_app
    return create_app

# 从依赖模块导出
from .dependencies import (
    get_settings, get_logger, get_search_engine, get_engine,
    get_task_manager, get_data_service, get_search_service,
    get_history_service, get_performance_service, get_visualization_service,
    require_ready_engine
)

# 从模式模块导出
from .schemas import (
    BaseResponse, ErrorResponse, ConnectRequest,
    SearchRequest, BatchSearchRequest, HistoryRecord
)

# 从路由模块导出
from .routers import (
    data_router, search_router, history_router,
    visualization_router, performance_router, api_router
)

__all__ = [
    # 应用相关
    "get_app", "get_create_app", "API_VERSION", "API_PREFIX",

    # 依赖函数
    "get_settings", "get_logger", "get_search_engine", "get_engine",
    "get_task_manager", "get_data_service", "get_search_service",
    "get_history_service", "get_performance_service", "get_visualization_service",
    "require_ready_engine",

    # 模式
    "BaseResponse", "ErrorResponse", "ConnectRequest",
    "SearchRequest", "BatchSearchRequest", "HistoryRecord",

    # 路由器
    "data_router", "search_router", "history_router",
    "visualization_router", "performance_router", "api_router"
]