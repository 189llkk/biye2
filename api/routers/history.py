# src/api/routers/history.py
from typing import Optional
from fastapi import APIRouter, Depends, Query

from ..schemas import BaseResponse
from src.services.history_service import HistoryService
from ..dependencies import get_history_service

router = APIRouter(prefix="/history", tags=["📜 检索历史"])


@router.get(
    "",
    response_model=BaseResponse,
    summary="获取搜索历史"
)
async def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    service: HistoryService = Depends(get_history_service)
):
    history = await service.get_history(limit)
    return {
        "code": 200,
        "msg": f"获取{len(history)}条历史记录",
        "data": history
    }


@router.post(
    "/clear",
    response_model=BaseResponse,
    summary="清空历史记录"
)
async def clear_history(
    service: HistoryService = Depends(get_history_service)
):
    await service.clear_history()
    return {
        "code": 200,
        "msg": "历史记录已清空",
        "data": None
    }


@router.get(
    "/stats",
    response_model=BaseResponse,
    summary="历史统计"
)
async def get_history_stats(
    service: HistoryService = Depends(get_history_service)
):
    stats = await service.get_stats()
    return {
        "code": 200,
        "msg": "获取历史统计成功",
        "data": stats
    }