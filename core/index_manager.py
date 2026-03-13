# src/core/index_manager.py
from enum import Enum
from typing import Dict, Any, Optional, Tuple, List
import numpy as np
import faiss

from src.utils.exceptions import DataSourceError
from src.utils.logging import logger


class IndexType(str, Enum):
    FLAT = "FLAT"
    IVF_FLAT = "IVF_FLAT"
    HNSW = "HNSW"


class IndexManager:
    """FAISS索引管理器"""

    DEFAULT_PARAMS = {
        IndexType.FLAT: {},
        IndexType.IVF_FLAT: {"nlist": 100},
        IndexType.HNSW: {"M": 16, "ef_construction": 200}
    }

    def __init__(
            self,
            index_type: IndexType = IndexType.FLAT,
            params: Optional[Dict[str, Any]] = None
    ):
        self.index_type = index_type
        self.params = params or self.DEFAULT_PARAMS[index_type].copy()
        self._index: Optional[faiss.Index] = None
        self._dimension: Optional[int] = None
        self._n_vectors: int = 0

    @property
    def is_trained(self) -> bool:
        return self._index is not None and self._index.is_trained

    @property
    def n_vectors(self) -> int:
        return self._n_vectors

    def build(self, vectors: np.ndarray) -> 'IndexManager':
        if len(vectors) == 0:
            raise DataSourceError("空向量数据")

        vectors = vectors.astype(np.float32)
        self._dimension = vectors.shape[1]
        self._n_vectors = len(vectors)

        builder = getattr(self, f"_build_{self.index_type.value.lower()}")
        self._index = builder(vectors)
        self._index.add(vectors)

        logger.info(
            f"索引构建完成: {self.index_type.value}, "
            f"向量数: {self._n_vectors}, 维度: {self._dimension}"
        )
        return self

    def _build_flat(self, vectors: np.ndarray) -> faiss.Index:
        return faiss.IndexFlatL2(self._dimension)

    def _build_ivf_flat(self, vectors: np.ndarray) -> faiss.Index:
        nlist = min(self.params.get("nlist", 100), int(np.sqrt(len(vectors))))
        quantizer = faiss.IndexFlatL2(self._dimension)
        index = faiss.IndexIVFFlat(quantizer, self._dimension, nlist, faiss.METRIC_L2)
        index.train(vectors)
        return index

    def _build_hnsw(self, vectors: np.ndarray) -> faiss.Index:
        M = self.params.get("M", 16)
        ef_construction = self.params.get("ef_construction", 200)

        index = faiss.IndexHNSWFlat(self._dimension, M, faiss.METRIC_L2)
        index.hnsw.efConstruction = ef_construction
        return index

    def search(
            self,
            query_vectors: np.ndarray,
            topk: int = 5
    ) -> Tuple[np.ndarray, np.ndarray]:
        if self._index is None:
            raise DataSourceError("索引未构建")

        if query_vectors.ndim == 1:
            query_vectors = query_vectors.reshape(1, -1)

        query_vectors = query_vectors.astype(np.float32)

        if self.index_type == IndexType.HNSW:
            self._index.hnsw.efSearch = min(500, topk * 10)

        distances, indices = self._index.search(query_vectors, topk)
        return distances, indices

    def clear(self):
        self._index = None
        self._n_vectors = 0
        logger.info("索引已清空")

    def save(self, path: str):
        if self._index is None:
            raise DataSourceError("索引未构建")
        faiss.write_index(self._index, path)
        logger.info(f"索引已保存: {path}")

    def load(self, path: str, dimension: int):
        self._index = faiss.read_index(path)
        self._dimension = dimension
        self._n_vectors = self._index.ntotal
        logger.info(f"索引已加载: {path}, 向量数: {self._n_vectors}")