# src/api/schemas.py
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict


# ============== 枚举类型 ==============

class FileType(str, Enum):
    """支持的文件类型"""
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    JSONL = "jsonl"
    PARQUET = "parquet"
    TXT = "txt"


class IndexType(str, Enum):
    """索引类型"""
    FLAT = "FLAT"
    IVF_FLAT = "IVF_FLAT"
    HNSW = "HNSW"


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JSONOrient(str, Enum):
    """JSON格式类型"""
    AUTO = "auto"
    RECORDS = "records"
    INDEX = "index"
    SPLIT = "split"
    TABLE = "table"
    NESTED = "nested"


# ============== 基础响应模型 ==============

class BaseResponse(BaseModel):
    """统一响应基类"""
    code: int = Field(default=200, ge=100, le=599)
    msg: str = "success"
    data: Optional[Any] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "code": 200,
                "msg": "success",
                "data": {}
            }
        }
    )


# ============== 数据连接模型 ==============

class ConnectRequest(BaseModel):
    """连接数据源请求"""
    file_path: str = Field(..., min_length=1, description="文件绝对路径")
    file_type: Optional[FileType] = Field(
        default=None,
        description="文件类型，None则自动识别"
    )
    auto_clean: bool = Field(default=True, description="是否自动清洗数据")
    enable_name_clean: bool = Field(default=False, description="是否清洗列名")

    # JSON专用
    json_orient: JSONOrient = Field(
        default=JSONOrient.AUTO,
        description="JSON结构格式"
    )
    flatten_nested: bool = Field(
        default=True,
        description="是否扁平化嵌套对象"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_path": "/data/products.json",
                "file_type": "json",
                "auto_clean": True,
                "json_orient": "auto",
                "flatten_nested": True
            }
        }
    )


# ============== 检索模型 ==============

class SearchRequest(BaseModel):
    """检索请求"""
    query: str = Field(..., min_length=1, max_length=1000, description="检索关键词")
    topk: int = Field(default=5, ge=1, le=100, description="返回结果数量")
    confidence_threshold: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="置信度阈值，None则使用全局默认值"
    )


class BatchSearchRequest(BaseModel):
    """批量检索请求"""
    queries: List[str] = Field(..., min_length=1, max_length=100, description="查询列表")
    topk: int = Field(default=5, ge=1, le=100)
    confidence_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("queries")
    @classmethod
    def validate_queries(cls, v: List[str]) -> List[str]:
        if not all(q.strip() for q in v):
            raise ValueError("查询列表中包含空字符串")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "queries": ["手机", "电脑", "耳机"],
                "topk": 5
            }
        }
    )

# ============== 数据信息模型 ==============

class ColumnInfo(BaseModel):
    """列信息"""
    column_name: str
    original_name: str
    cleaned_cols: int
    cols_removed: int
    cols_removed_list: List[str]
    row_retention_rate: float
    cleaned_numeric_cols: List[str]

class DataInfoResponse(BaseResponse):
    """数据信息响应"""
    data: Dict[str, Any] = Field(
        default_factory=lambda: {
            "status": "not_ready",
            "total_records": 0,
            "columns": [],
            "vector_dimension": 0,
            "index_type": "FLAT",
            "index_vectors": 0
        }
    )

# ============== 文件上传模型 ==============

class UploadResponse(BaseResponse):
    """文件上传响应"""
    data: Dict[str, Any] = Field(
        default_factory=lambda: {
            "task_id": "",
            "filename": "",
            "file_type": ""
        }
    )

# ============== 历史记录模型 ==============

class HistoryRecord(BaseModel):
    """历史记录项"""
    id: int
    timestamp: str
    query: str
    is_batch: bool
    result_count: int


class HistoryResponse(BaseResponse):
    """历史记录响应"""
    data: List[HistoryRecord] = Field(default_factory=list)

# ============== 可视化模型 ==============

class VisualizationRequest(BaseModel):
    """可视化请求"""
    max_items: int = Field(default=200, ge=10, le=1000)
    text_column: int = Field(default=0, ge=0)
    dims: int = Field(default=2, ge=2, le=3)


class VectorPoint(BaseModel):
    """向量点"""
    id: int
    category: str
    label: int
    text: str
    x: float
    y: float
    z: Optional[float] = None
    explained_variance: float

class PCAMetrics(BaseModel):
    """PCA指标"""
    explained_variance_ratio: List[float]
    total_explained_variance: float
    original_dim: int
    reduced_dim: int


class VisualizationResponse(BaseResponse):
    """可视化响应"""
    data: Dict[str, Any] = Field(
        default_factory=lambda: {
            "vis_data": [],
            "pca_metrics": {}
        }
    )

# ============== 错误响应模型 ==============

class ErrorDetail(BaseModel):
    """错误详细信息"""
    error_code: str = Field(description="错误代码")
    error_type: str = Field(description="错误类型")
    detail: Optional[str] = Field(default=None, description="详细错误信息")
    suggestion: Optional[str] = Field(default=None, description="解决建议")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="错误发生时间")
    path: Optional[str] = Field(default=None, description="发生错误的API路径")
    trace_id: Optional[str] = Field(default=None, description="跟踪ID，用于日志追踪")


class ErrorResponse(BaseResponse):
    """统一错误响应"""
    code: int = Field(default=500, ge=400, le=599, description="HTTP错误状态码")
    msg: str = Field(default="error", description="错误消息")
    data: Optional[ErrorDetail] = Field(default=None, description="错误详情")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": {
                "bad_request": {
                    "summary": "请求参数错误",
                    "value": {
                        "code": 400,
                        "msg": "请求参数验证失败",
                        "data": {
                            "error_code": "BAD_REQUEST_001",
                            "error_type": "ValidationError",
                            "detail": "文件路径不能为空",
                            "suggestion": "请提供有效的文件路径",
                            "timestamp": "2024-01-01T00:00:00.000Z"
                        }
                    }
                },
                "not_found": {
                    "summary": "资源未找到",
                    "value": {
                        "code": 404,
                        "msg": "请求的资源不存在",
                        "data": {
                            "error_code": "NOT_FOUND_001",
                            "error_type": "NotFound",
                            "detail": "文件不存在: /data/nonexistent.csv",
                            "suggestion": "请检查文件路径是否正确",
                            "timestamp": "2024-01-01T00:00:00.000Z"
                        }
                    }
                },
                "server_error": {
                    "summary": "服务器内部错误",
                    "value": {
                        "code": 500,
                        "msg": "服务器内部错误",
                        "data": {
                            "error_code": "SERVER_ERROR_001",
                            "error_type": "InternalServerError",
                            "detail": "数据库连接失败",
                            "suggestion": "请稍后重试或联系管理员",
                            "timestamp": "2024-01-01T00:00:00.000Z"
                        }
                    }
                }
            }
        }
    )


# 如果需要，可以添加更多特定的错误响应
class ValidationErrorResponse(ErrorResponse):
    """参数验证错误响应"""
    code: int = 400
    msg: str = "参数验证失败"


class NotFoundErrorResponse(ErrorResponse):
    """资源未找到错误响应"""
    code: int = 404
    msg: str = "请求的资源不存在"


class InternalErrorResponse(ErrorResponse):
    """服务器内部错误响应"""
    code: int = 500
    msg: str = "服务器内部错误"


class FileUploadErrorResponse(ErrorResponse):
    """文件上传错误响应"""
    code: int = 400
    msg: str = "文件上传失败"


class ExportRequest(BaseModel):
    """导出数据请求"""
    data_type: str = Field("cleaned", description="导出数据类型: cleaned 或 search")
    file_format: str = Field("csv", description="导出文件格式: csv, json, excel")
    search_results: Optional[Dict[str, Any]] = Field(None, description="搜索结果数据，当 data_type 为 search 时需要提供")