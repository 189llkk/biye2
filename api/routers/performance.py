# src/api/routers/performance.py
"""
性能测试路由
"""
from fastapi import APIRouter, Depends, Query, Body
from typing import List, Optional, Dict, Any
from ..schemas import BaseResponse
from ..dependencies import get_performance_service, require_ready_engine
from src.core.search_engine import SearchEngine

router = APIRouter(prefix="/performance", tags=["⚡ 性能测试"])


@router.post("/test", response_model=BaseResponse, summary="运行性能测试")
async def run_performance_test(
        test_queries: List[str] = Body(default=["测试查询1", "测试查询2", "测试查询3"]),
        topk: int = Query(default=5, ge=1, le=100),
        performance_service=Depends(get_performance_service),
        engine: SearchEngine = Depends(require_ready_engine)
) -> Dict[str, Any]:
    """运行性能测试"""
    try:
        # 调用性能测试服务
        result = await performance_service.run_single_search_test(
            test_queries=test_queries,
            topk=topk
        )

        return {
            "code": 200,
            "msg": "性能测试完成",
            "data": result
        }

    except Exception as e:
        from src.utils.logging import get_logger
        logger = get_logger()
        logger.error(f"性能测试失败: {e}")
        raise Exception(f"性能测试失败: {str(e)}")


@router.get("/model-info", response_model=BaseResponse, summary="模型信息")
async def get_model_info(
        engine: SearchEngine = Depends(require_ready_engine)
) -> Dict[str, Any]:
    """获取模型信息"""
    from src.infrastructure.config import get_settings
    settings = get_settings()

    return {
        "code": 200,
        "msg": "获取模型信息成功",
        "data": {
            "model_name": settings.DEFAULT_MODEL,
            "model_path": str(settings.MODEL_PATH),
            "vector_dimension": engine.vector_dimension if hasattr(engine, 'is_ready') and engine.is_ready else None,
            "device": settings.DEVICE,
            "is_loaded": engine.is_ready if hasattr(engine, 'is_ready') else False
        }
    }