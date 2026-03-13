# src/api/routers/search.py
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Body

# 使用 src. 前缀的绝对导入
from ..dependencies import get_search_service, require_ready_engine, get_history_service
from ..schemas import SearchRequest, BatchSearchRequest, BaseResponse
from src.services.search_service import SearchService
from src.services.history_service import HistoryService
from src.core.search_engine import SearchEngine

router = APIRouter(prefix="/search", tags=["🔍 语义检索"])



@router.post(
    "",
    response_model=BaseResponse,
    summary="单条语义检索"
)
async def search(
        request: SearchRequest = Body(...),
        service: SearchService = Depends(get_search_service),
        engine: SearchEngine = Depends(require_ready_engine),
        history_service: HistoryService = Depends(get_history_service)
):
    result = await service.search(
        query=request.query,
        topk=request.topk,
        confidence_threshold=request.confidence_threshold
    )

    # 添加搜索历史记录
    await history_service.add_record(
        query=request.query,
        is_batch=False,
        result_count=result['total']
    )

    return {
        "code": 200,
        "msg": f"检索成功，返回{result['total']}条结果",
        "data": result
    }


@router.get(
    "",
    response_model=BaseResponse,
    summary="GET方式检索（简化）"
)
async def search_get(
        q: str = Query(..., min_length=1, description="查询关键词"),
        topk: int = Query(default=5, ge=1, le=100),
        service: SearchService = Depends(get_search_service),
        engine: SearchEngine = Depends(require_ready_engine),
        history_service: HistoryService = Depends(get_history_service)
):
    result = await service.search(query=q, topk=topk)

    # 添加搜索历史记录
    await history_service.add_record(
        query=q,
        is_batch=False,
        result_count=result['total']
    )

    return {
        "code": 200,
        "msg": f"检索成功，返回{result['total']}条结果",
        "data": result
    }


@router.post(
    "/batch",
    response_model=BaseResponse,
    summary="批量语义检索"
)
async def batch_search(
        request: BatchSearchRequest = Body(...),
        service: SearchService = Depends(get_search_service),
        engine: SearchEngine = Depends(require_ready_engine),
        history_service: HistoryService = Depends(get_history_service)
):
    results = await service.batch_search(
        queries=request.queries,
        topk=request.topk,
        confidence_threshold=request.confidence_threshold
    )

    total_results = sum(len(r) for r in results["results"].values())

    # 添加搜索历史记录
    await history_service.add_record(
        query=f"批量查询: {', '.join(request.queries[:3])}{'...' if len(request.queries) > 3 else ''}",
        is_batch=True,
        result_count=total_results
    )

    return {
        "code": 200,
        "msg": f"批量检索完成，共{len(request.queries)}个查询，{total_results}条结果",
        "data": results
    }


@router.post(
    "/similar",
    response_model=BaseResponse,
    summary="查找相似项"
)
async def find_similar(
        index: int = Query(..., ge=0, description="数据索引"),
        topk: int = Query(default=5, ge=1, le=100),
        engine: SearchEngine = Depends(require_ready_engine)
):
    if index >= len(engine.data_adapter.cleaned_data):
        return {
            "code": 400,
            "msg": f"索引{index}超出范围",
            "data": None
        }

    texts = engine.data_adapter.get_text_data()
    query_text = texts[index]

    results = engine.search(query_text, topk=topk + 1)
    filtered = [r for r in results if r.index != index][:topk]

    return {
        "code": 200,
        "msg": f"找到{len(filtered)}条相似记录",
        "data": {
            "source_index": index,
            "source_text": query_text[:200],
            "similar": [
                {
                    "index": r.index,
                    "data": r.data,
                    "distance": r.distance,
                    "confidence": r.confidence
                }
                for r in filtered
            ]
        }
    }


@router.post(
    "/crawl",
    response_model=BaseResponse,
    summary="爬取相关在线数据"
)
async def crawl_related_data(
        query: str = Body(..., min_length=1, description="查询关键字"),
        num_results: int = Body(default=5, ge=1, le=20, description="结果数量")
):
    """爬取用户输入检索的关键字的相关在线数据"""
    try:
        from src.api.dependencies import get_web_crawler_service
        service = get_web_crawler_service()
        result = await service.crawl_and_analyze(query, num_results)
        return {
            "code": 200,
            "msg": f"爬取完成，找到{result['total_results']}条结果",
            "data": result
        }
    except Exception as e:
        from src.utils.logging import get_logger
        logger = get_logger()
        logger.error(f"爬取失败: {e}")
        return {
            "code": 500,
            "msg": f"爬取失败: {str(e)}",
            "data": None
        }


@router.get(
    "/crawl",
    response_model=BaseResponse,
    summary="GET方式爬取相关在线数据（简化）"
)
async def crawl_related_data_get(
        q: str = Query(..., min_length=1, description="查询关键字"),
        num: int = Query(default=5, ge=1, le=20, description="结果数量")
):
    """爬取用户输入检索的关键字的相关在线数据（GET方式）"""
    try:
        from src.api.dependencies import get_web_crawler_service
        service = get_web_crawler_service()
        result = await service.crawl_and_analyze(q, num)
        return {
            "code": 200,
            "msg": f"爬取完成，找到{result['total_results']}条结果",
            "data": result
        }
    except Exception as e:
        from src.utils.logging import get_logger
        logger = get_logger()
        logger.error(f"爬取失败: {e}")
        return {
            "code": 500,
            "msg": f"爬取失败: {str(e)}",
            "data": None
        }