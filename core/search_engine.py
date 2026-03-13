# src/core/search_engine.py
"""
重构的检索引擎 - 职责分离，依赖注入
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Protocol
from pathlib import Path
import numpy as np
import pandas as pd


class VectorizerProtocol(Protocol):
    """向量化器协议"""

    def encode(self, texts: List[str]) -> np.ndarray:
        """文本转向量"""
        ...


class IndexManagerProtocol(Protocol):
    """索引管理器协议"""

    def build(self, vectors: np.ndarray) -> None:
        """构建索引"""
        ...

    def search(self, query_vector: np.ndarray, topk: int) -> tuple:
        """搜索"""
        ...


@dataclass
class SearchResult:
    """搜索结果"""
    index: int
    data: Dict[str, Any]
    distance: float
    confidence: float
    is_valid: bool = True


class SearchEngine:
    """检索引擎 - 依赖注入模式"""

    def __init__(
            self,
            vectorizer: VectorizerProtocol,
            index_manager: IndexManagerProtocol,
            confidence_threshold: float = 0.05,
            distance_threshold: float = 5.0
    ):
        self.vectorizer = vectorizer
        self.index_manager = index_manager
        self.confidence_threshold = confidence_threshold
        self.distance_threshold = distance_threshold
        self._is_ready = False
        self.data_adapter = None
        self.vector_dimension = 0

        # 延迟获取logger
        from src.utils.logging import get_logger
        self.logger = get_logger()

    def load_data(
            self,
            path: Path,
            file_type: Optional[str] = None,
            auto_clean: bool = True,
            json_orient: str = "auto",
            **kwargs
    ) -> Dict[str, Any]:
        """
        加载数据并构建向量索引，使引擎进入可检索状态。
        """
        from src.infrastructure.database.adapter import DataAdapter

        adapter = DataAdapter()
        stats = adapter.load(path, file_type=file_type, auto_clean=auto_clean, json_orient=json_orient, **kwargs)

        texts = adapter.get_text_data()
        if not texts:
            raise RuntimeError("数据为空或无法生成可向量化的文本")

        vectors = self.vectorizer.encode(texts)
        self.index_manager.build(vectors)

        self.data_adapter = adapter
        self.vector_dimension = int(vectors.shape[1]) if len(vectors.shape) == 2 else 0
        self.ready()  # 这里应该调用 ready() 方法，但可能有问题
        self._is_ready = True

        return {
            "status": "ready",
            "total_records": int(adapter.cleaned_data.shape[0]) if adapter.cleaned_data is not None else 0,
            "columns": adapter.get_column_info(),
            "vector_dimension": self.vector_dimension,
        }

    def search(
            self,
            query: str,
            topk: int = 5,
            confidence_threshold: Optional[float] = None,
            distance_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """搜索接口"""
        if not self._is_ready:
            raise RuntimeError("引擎未初始化")

        # 参数处理
        conf_thresh = confidence_threshold or self.confidence_threshold
        dist_thresh = distance_threshold or self.distance_threshold

        # 向量化
        query_vector = self.vectorizer.encode([query])[0]

        # 搜索
        distances, indices = self.index_manager.search(query_vector, topk)

        # 构建结果
        results = self._build_results(indices[0], distances[0])

        # 过滤结果
        filtered_results = self._filter_results(results, conf_thresh, dist_thresh)

        self.logger.info(f"搜索完成: '{query}' -> {len(filtered_results)} 结果")
        return filtered_results

    def batch_search(
            self,
            queries: List[str],
            topk: int = 5,
            confidence_threshold: Optional[float] = None
    ) -> Dict[str, List[SearchResult]]:
        """批量搜索接口"""
        if not self._is_ready:
            raise RuntimeError("引擎未初始化")

        # 参数处理
        conf_thresh = confidence_threshold or self.confidence_threshold
        dist_thresh = self.distance_threshold

        results = {}
        for query in queries:
            # 向量化
            query_vector = self.vectorizer.encode([query])[0]

            # 搜索
            distances, indices = self.index_manager.search(query_vector, topk)

            # 构建结果
            query_results = self._build_results(indices[0], distances[0])

            # 过滤结果
            filtered_results = self._filter_results(query_results, conf_thresh, dist_thresh)

            results[query] = filtered_results
            self.logger.info(f"批量搜索完成: '{query}' -> {len(filtered_results)} 结果")

        return results

    def _build_results(
            self,
            indices: np.ndarray,
            distances: np.ndarray
    ) -> List[SearchResult]:
        """构建搜索结果"""
        if self.data_adapter is None or self.data_adapter.cleaned_data is None:
            raise RuntimeError("数据未加载，无法构建结果")

        results = []
        for idx, dist in zip(indices, distances):
            idx = int(idx)
            if idx < 0:
                continue

            row_data: Dict[str, Any] = {}
            try:
                row = self.data_adapter.cleaned_data.iloc[idx]
                row_data = row.to_dict()
            except Exception:
                row_data = {}

            result = SearchResult(
                index=idx,
                data=row_data,
                distance=float(dist),
                confidence=self._calculate_confidence(dist)
            )
            results.append(result)

        return results

    def _calculate_confidence(self, distance: float) -> float:
        """计算置信度"""
        return max(0.0, 1.0 - (distance / self.distance_threshold))

    def _filter_results(
            self,
            results: List[SearchResult],
            confidence_threshold: float,
            distance_threshold: float
    ) -> List[SearchResult]:
        """过滤结果"""
        filtered = []
        for result in results:
            if (result.distance <= distance_threshold and
                    result.confidence >= confidence_threshold):
                filtered.append(result)
        return filtered

    def ready(self) -> None:
        """标记为就绪"""
        self._is_ready = True
        self.logger.info("检索引擎已就绪")

    def reset(self) -> None:
        """重置引擎状态（断开数据源）"""
        self._is_ready = False
        if self.data_adapter is not None:
            try:
                self.data_adapter.reset()
            except Exception:
                pass
        self.data_adapter = None

    @property
    def is_ready(self) -> bool:
        """更智能的就绪状态检查"""
        # 如果 _is_ready 为 True，直接返回
        if self._is_ready:
            return True

        # 否则检查是否有数据适配器和索引
        if hasattr(self, 'data_adapter') and self.data_adapter is not None:
            if hasattr(self.data_adapter, 'cleaned_data') and self.data_adapter.cleaned_data is not None:
                if hasattr(self, 'index_manager') and self.index_manager is not None:
                    # 如果数据适配器、数据、索引管理器都存在，自动标记为就绪
                    self._is_ready = True
                    self.logger.info("✅ 自动检测到引擎已就绪")
                    return True

        return self._is_ready

    def get_data_info(self) -> Dict[str, Any]:
        """提供给 /api/v1/data/info 的数据概览"""
        if self.data_adapter is None or self.data_adapter.cleaned_data is None:
            return {"status": "not_ready", "total_records": 0}
        
        # 获取数据清洗统计信息
        stats_dict = {}
        if hasattr(self.data_adapter, 'stats') and self.data_adapter.stats:
            stats_dict = self.data_adapter.stats.to_dict()
        
        return {
            "status": "ready",
            "total_records": int(self.data_adapter.cleaned_data.shape[0]),
            "columns": self.data_adapter.get_column_info(),
            **stats_dict
        }