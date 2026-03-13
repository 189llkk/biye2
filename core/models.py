# src/core/models.py
"""
数据模型模块
包含所有核心数据模型定义
"""

from pydantic import BaseModel as PydanticBaseModel
from typing import Any, Dict, Optional, List
from datetime import datetime


class BaseModel(PydanticBaseModel):
    """自定义基础模型，扩展Pydantic BaseModel"""

    class Config:
        # 允许任意类型
        arbitrary_types_allowed = True

        # JSON序列化配置
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，兼容Pydantic"""
        return self.model_dump()

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return self.model_dump_json()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseModel':
        """从字典创建模型实例"""
        return cls(**data)


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str
    topk: int = 5
    confidence_threshold: Optional[float] = None


class SearchResponse(BaseModel):
    """搜索响应模型"""
    results: List[Dict[str, Any]]
    total: int
    query: str


class DataStats(BaseModel):
    """数据统计模型"""
    original_rows: int
    cleaned_rows: int
    original_cols: int
    cleaned_cols: int
    removed_rows: int
    removed_cols: int
    retention_rate: float


class VectorInfo(BaseModel):
    """向量信息模型"""
    dimension: int
    count: int
    model_name: str
    index_type: str


class ModelInfo(BaseModel):
    """模型信息模型"""
    name: str
    path: str
    dimension: int
    device: str
    is_loaded: bool


# 导出
__all__ = [
    "BaseModel",
    "SearchRequest",
    "SearchResponse",
    "DataStats",
    "VectorInfo",
    "ModelInfo"
]