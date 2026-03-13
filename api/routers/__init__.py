# src/api/routers/__init__.py
"""
路由模块
"""

from fastapi import APIRouter
# 移除可能导致循环导入的 .main 导入

from .data import router as data_router
from .search import router as search_router
from .history import router as history_router
from .visualization import router as visualization_router
from .performance import router as performance_router

# 创建API路由器
api_router = APIRouter()

# 注册所有路由
api_router.include_router(data_router, tags=["📁 数据源管理"])
api_router.include_router(search_router, tags=["🔍 语义检索"])
api_router.include_router(history_router, tags=["📜 检索历史"])
api_router.include_router(visualization_router, tags=["📊 可视化"])
api_router.include_router(performance_router, tags=["⚡ 性能测试"])

# 路由列表
routers = [
    data_router,
    search_router,
    history_router,
    visualization_router,
    performance_router
]

# ✅ 只导出必要的内容，移除 app 和 create_app
__all__ = [
    "api_router",  # 只导出 api_router
    "data_router", "search_router", "history_router",
    "visualization_router", "performance_router", "routers"
]