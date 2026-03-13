# src/utils/exceptions.py
"""
异常类模块
"""
from typing import Optional, Dict, Any
from fastapi import HTTPException, status


class AppException(Exception):
    """应用基础异常"""
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class DataSourceError(AppException):
    """数据源错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="DATASOURCE_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )


class SearchParamError(AppException):
    """搜索参数错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="PARAM_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )


class FileTypeError(AppException):
    """文件类型错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="FILE_TYPE_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )


class ModelLoadError(AppException):
    """模型加载错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="MODEL_LOAD_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )


class ValidationError(AppException):
    """验证错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )


class ServiceError(AppException):
    """服务错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="SERVICE_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )


class DataLoadError(AppException):
    """数据加载错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="DATALOAD_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )


class SearchError(AppException):
    """搜索错误"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code="SEARCH_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )


def convert_to_http_exception(exc: AppException) -> HTTPException:
    """转换为FastAPI HTTPException"""
    return HTTPException(
        status_code=exc.status_code,
        detail={
            "code": exc.code,
            "msg": exc.message,
            "details": exc.details
        }
    )


# 导出所有异常类
__all__ = [
    "AppException",
    "DataSourceError",
    "SearchParamError",
    "FileTypeError",
    "ModelLoadError",
    "ValidationError",
    "ServiceError",
    "DataLoadError",
    "SearchError",
    "convert_to_http_exception"
]