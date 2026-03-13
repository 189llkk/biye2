# src/core/vectorizer.py
from pathlib import Path
from typing import List, Optional
import numpy as np
from sentence_transformers import SentenceTransformer

from src.utils.exceptions import ModelLoadError
from src.utils.logging import logger


class Vectorizer:
    """文本向量化器"""

    def __init__(
            self,
            model_path: Path,
            device: str = "cpu",
            normalize: bool = True
    ):
        self.model_path = model_path
        self.device = device
        self.normalize = normalize
        self._model: Optional[SentenceTransformer] = None
        self._dimension: Optional[int] = None

        self._load_model()

    def _load_model(self):
        try:
            if not self.model_path.exists():
                raise ModelLoadError(f"模型路径不存在: {self.model_path}")

            logger.info(f"加载模型: {self.model_path}")
            self._model = SentenceTransformer(
                str(self.model_path),
                device=self.device,
                local_files_only=True
            )
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"模型加载成功, 维度: {self._dimension}")

        except Exception as e:
            raise ModelLoadError(f"模型加载失败: {e}")

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            raise ModelLoadError("模型未加载")
        return self._dimension

    def encode(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        if not self._model:
            raise ModelLoadError("模型未加载")

        valid_texts = [str(t) for t in texts if t and str(t).strip()]
        if not valid_texts:
            raise ValueError("无有效文本")

        logger.debug(f"编码 {len(valid_texts)} 条文本")

        vectors = self._model.encode(
            valid_texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=self.normalize
        )

        return vectors.astype(np.float32)

    def encode_queries(self, queries: List[str]) -> np.ndarray:
        return self.encode(queries)

    def unload(self):
        self._model = None
        import gc
        gc.collect()
        logger.info("模型已卸载")