# src/api/routers/data.py
"""
数据源管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Dict, Any
from ..schemas import BaseResponse, ConnectRequest, ExportRequest
from ..dependencies import get_data_service, get_search_engine

router = APIRouter(prefix="/data", tags=["📁 数据源管理"])

@router.post("/connect", response_model=BaseResponse, summary="连接数据源")
async def connect_data_source(
        request: ConnectRequest,
        data_service=Depends(get_data_service)
) -> Dict[str, Any]:
    """连接数据源"""
    try:
        from src.utils.logging import get_logger
        logger = get_logger()

        logger.info(f"连接数据源: {request.file_path}, 类型: {request.file_type}")

        # 调用数据服务（异步任务，返回 task_id）
        task_id = await data_service.connect(
            file_path=request.file_path,
            file_type=request.file_type,
            auto_clean=request.auto_clean,
            enable_name_clean=request.enable_name_clean,
            json_orient=request.json_orient,
            flatten_nested=request.flatten_nested,
        )

        return {
            "code": 200,
            "msg": "连接请求已接收",
            "data": {"task_id": task_id}
        }

    except Exception as e:
        from src.utils.logging import get_logger
        logger = get_logger()
        logger.error(f"连接失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"连接失败: {str(e)}",
                "data": None
            }
        )


@router.get("/task/{task_id}", response_model=BaseResponse, summary="获取任务状态")
async def get_task_status(
        task_id: str,
        data_service=Depends(get_data_service)
) -> Dict[str, Any]:
    """获取任务状态"""
    from src.utils.logging import get_logger
    logger = get_logger()

    logger.info(f"查询任务状态: {task_id}")

    try:
        # 调用数据服务获取任务状态
        status_info = await data_service.get_task_status(task_id)

        return {
            "code": 200,
            "msg": "任务状态查询成功",
            "data": status_info
        }

    except Exception as e:
        logger.error(f"获取任务状态失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"获取任务状态失败: {str(e)}",
                "data": None
            }
        )


@router.get("/info", response_model=BaseResponse, summary="获取数据信息")
async def get_data_info(
        search_engine=Depends(get_search_engine)
) -> Dict[str, Any]:
    """获取数据信息"""
    from src.utils.logging import get_logger
    logger = get_logger()

    logger.info("获取数据信息")

    try:
        if hasattr(search_engine, 'is_ready') and search_engine.is_ready:
            if hasattr(search_engine, 'get_data_info'):
                info = search_engine.get_data_info()
                return {
                    "code": 200,
                    "msg": "数据信息获取成功",
                    "data": info
                }

        return {
            "code": 200,
            "msg": "引擎未就绪",
            "data": {
                "status": "not_ready",
                "total_records": 0
            }
        }

    except Exception as e:
        logger.error(f"获取数据信息失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"获取数据信息失败: {str(e)}",
                "data": None
            }
        )


@router.get("/preview", response_model=BaseResponse, summary="获取清洗后数据")
async def get_data_preview(
        search_engine=Depends(get_search_engine)
) -> Dict[str, Any]:
    """获取清洗后数据"""
    from src.utils.logging import get_logger
    from src.utils.serializers import serialize
    logger = get_logger()

    logger.info("获取清洗后数据")

    try:
        if hasattr(search_engine, 'is_ready') and search_engine.is_ready:
            if hasattr(search_engine, 'data_adapter') and search_engine.data_adapter is not None:
                if hasattr(search_engine.data_adapter, 'cleaned_data') and search_engine.data_adapter.cleaned_data is not None:
                    # 获取前20行数据作为预览
                    preview_data = search_engine.data_adapter.cleaned_data.head(20).to_dict(orient='records')
                    return {
                        "code": 200,
                        "msg": "清洗后数据获取成功",
                        "data": {
                            "preview": serialize(preview_data),
                            "total_records": len(search_engine.data_adapter.cleaned_data)
                        }
                    }

        return {
            "code": 200,
            "msg": "引擎未就绪",
            "data": {
                "preview": [],
                "total_records": 0
            }
        }

    except Exception as e:
        logger.error(f"获取清洗后数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"获取清洗后数据失败: {str(e)}",
                "data": None
            }
        )


@router.post("/disconnect", response_model=BaseResponse, summary="断开数据源")
async def disconnect_data_source(
        data_service=Depends(get_data_service)
) -> Dict[str, Any]:
    """断开数据源"""
    from src.utils.logging import get_logger
    logger = get_logger()

    logger.info("断开数据源")

    try:
        data_service.disconnect()
        return {
            "code": 200,
            "msg": "数据源已断开",
            "data": None
        }

    except Exception as e:
        logger.error(f"断开数据源失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"断开数据源失败: {str(e)}",
                "data": None
            }
        )


@router.post("/export", response_model=BaseResponse, summary="导出数据")
async def export_data(
        request: ExportRequest,
        data_service=Depends(get_data_service)
) -> Dict[str, Any]:
    """导出数据"""
    from src.utils.logging import get_logger
    logger = get_logger()

    data_type = request.data_type
    file_format = request.file_format
    search_results = request.search_results
    
    logger.info(f"导出数据: 类型={data_type}, 格式={file_format}")

    try:
        # 验证参数
        if data_type not in ['cleaned', 'search']:
            raise ValueError("不支持的数据类型，支持 'cleaned' 和 'search'")
        
        if file_format not in ['csv', 'json', 'excel']:
            raise ValueError("不支持的文件格式，支持 'csv', 'json', 'excel'")
        
        if data_type == 'search' and not search_results:
            raise ValueError("导出搜索结果时需要提供搜索结果数据")
        
        # 调用数据服务导出数据
        file_path = data_service.export_data(
            data_type=data_type,
            file_format=file_format,
            search_results=search_results
        )
        
        return {
            "code": 200,
            "msg": "数据导出成功",
            "data": {
                "file_path": file_path,
                "file_name": file_path.split("\\")[-1]
            }
        }

    except Exception as e:
        logger.error(f"导出数据失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "code": 500,
                "msg": f"导出数据失败: {str(e)}",
                "data": None
            }
        )