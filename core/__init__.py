"""
核心引擎模块
"""

# src/core/__init__.py
from .search_engine import SearchEngine, SearchResult
from .vectorizer import Vectorizer
from .index_manager import IndexManager, IndexType

# 从本地models模块导入
from .models import BaseModel, SearchRequest, SearchResponse, VectorInfo, ModelInfo

__all__ = [
    "SearchEngine",
    "SearchResult",
    "Vectorizer",
    "IndexManager",
    "IndexType",
    "BaseModel",  # 现在指向正确的模块
    "SearchRequest",
    "SearchResponse",
    "VectorInfo",
    "ModelInfo"
]

# 全局向量化器缓存
_vectorizer_cache = {}


def get_cached_vectorizer(model_path=None, device="cpu", normalize=True):
    """获取缓存的向量化器实例"""
    from src.infrastructure.config import settings
    from pathlib import Path

    if model_path is None:
        model_path = settings.MODEL_PATH

    cache_key = f"{str(model_path)}_{device}_{normalize}"

    if cache_key not in _vectorizer_cache:
        _vectorizer_cache[cache_key] = Vectorizer(
            Path(model_path),
            device=device,
            normalize=normalize
        )

    return _vectorizer_cache[cache_key]