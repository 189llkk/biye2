# src/services/viz_service.py
"""
可视化服务模块
提供数据可视化、模型对比、索引性能分析等功能
"""

import asyncio
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from pathlib import Path
import json
import pandas as pd

from src.core.search_engine import SearchEngine
from src.utils.serializers import serialize


class VisualizationService:
    """可视化服务"""

    def __init__(self, engine: SearchEngine):
        self.engine = engine
        # ✅ 延迟获取 logger
        from src.utils.logging import logger
        self.logger = logger

    async def get_model_comparison(self) -> Dict[str, Any]:
        """获取模型性能对比数据"""
        # ✅ 延迟导入 settings
        from src.infrastructure.config import settings

        try:
            # 模拟的模型性能数据
            models = [
                "paraphrase-multilingual-MiniLM-L12-v2",  # 主模型
                "all-MiniLM-L6-v2",  # 对比模型
                "paraphrase-multilingual-mpnet-base-v2",  # 其他可选模型
                "distiluse-base-multilingual-cased-v2"  # 其他可选模型
            ]

            # 性能指标数据（模拟）
            latency = [45.2, 28.7, 62.3, 53.8]  # 平均检索耗时(ms)
            accuracy = [89.5, 85.2, 92.1, 87.6]  # 检索准确率(%)
            embedding_dim = [384, 384, 768, 512]  # 向量维度
            memory_usage = [420, 240, 850, 520]  # 内存占用(MB)
            qps = [220, 350, 180, 210]  # 查询每秒

            return {
                "models": models,
                "latency": latency,
                "accuracy": accuracy,
                "embedding_dim": embedding_dim,
                "memory_usage": memory_usage,
                "qps": qps,
                "current_model": settings.DEFAULT_MODEL,
                "compare_model": settings.COMPARE_MODEL
            }

        except Exception as e:
            self.logger.error(f"获取模型对比数据失败: {e}")
            return {
                "models": [],
                "latency": [],
                "accuracy": [],
                "embedding_dim": [],
                "memory_usage": [],
                "qps": [],
                "current_model": settings.DEFAULT_MODEL,
                "compare_model": settings.COMPARE_MODEL
            }

    async def get_index_comparison(self) -> Dict[str, Any]:
        """获取索引性能对比数据"""
        try:
            # FAISS索引类型对比
            indexes = [
                "FLAT",
                "IVF_FLAT (nlist=100)",
                "IVF_FLAT (nlist=500)",
                "HNSW (M=16)",
                "HNSW (M=32)"
            ]

            # 性能数据（模拟）
            build_time = [12.5, 8.2, 15.7, 18.3, 25.6]  # 构建时间(s)
            search_time = [5.3, 2.1, 1.8, 1.5, 1.2]  # 检索时间(ms)
            qps = [190, 480, 550, 670, 830]  # 查询每秒
            memory = [512, 420, 450, 380, 350]  # 内存占用(MB)
            accuracy = [100, 98.5, 97.8, 96.2, 94.7]  # 检索准确率(%)

            return {
                "indexes": indexes,
                "build_time": build_time,
                "search_time": search_time,
                "qps": qps,
                "memory": memory,
                "accuracy": accuracy,
                "recommendation": {
                    "high_accuracy": "FLAT",
                    "fast_search": "HNSW (M=32)",
                    "balanced": "IVF_FLAT (nlist=100)"
                }
            }

        except Exception as e:
            self.logger.error(f"获取索引对比数据失败: {e}")
            return {
                "indexes": [],
                "build_time": [],
                "search_time": [],
                "qps": [],
                "memory": [],
                "accuracy": []
            }

    async def get_vector_visualization(
            self,
            max_items: int = 200,
            dims: int = 2
    ) -> Dict[str, Any]:
        """获取语义向量可视化数据"""
        if not self.engine.is_ready:
            return {"error": "引擎未初始化"}

        try:
            # 获取数据适配器
            adapter = self.engine.data_adapter

            # 获取文本数据
            texts = adapter.get_text_data()
            if not texts:
                return {"error": "无文本数据"}

            # 限制数量
            sample_size = min(max_items, len(texts))
            if sample_size < 10:
                return {"error": "数据量不足"}

            sample_indices = np.random.choice(len(texts), sample_size, replace=False)
            sample_texts = [texts[i] for i in sample_indices]

            # 获取向量
            vectors = self.engine.vectorizer.encode(sample_texts)

            # 降维处理
            from sklearn.decomposition import PCA

            if vectors.shape[1] > dims:
                pca = PCA(n_components=dims, random_state=42)
                reduced_vectors = pca.fit_transform(vectors)
                explained_variance_ratio = pca.explained_variance_ratio_.tolist()
                total_explained_variance = float(sum(explained_variance_ratio))
            else:
                reduced_vectors = vectors
                explained_variance_ratio = [1.0] * dims
                total_explained_variance = 1.0

            # 生成类别标签
            categories = []
            for text in sample_texts:
                length = len(text)
                if length < 50:
                    categories.append("短文本")
                elif length < 200:
                    categories.append("中文本")
                else:
                    categories.append("长文本")

            # 准备可视化数据
            vis_data = []
            for i, (vec, text, category) in enumerate(zip(reduced_vectors, sample_texts, categories)):
                item = {
                    "id": int(sample_indices[i]),
                    "category": category,
                    "label": i,
                    "text": text[:100] + "..." if len(text) > 100 else text,
                    "x": float(vec[0]),
                    "y": float(vec[1]),
                    "explained_variance": float(
                        explained_variance_ratio[0] if dims == 2 else explained_variance_ratio[0])
                }

                if dims == 3:
                    item["z"] = float(vec[2])

                vis_data.append(item)

            return {
                "vis_data": vis_data,
                "pca_metrics": {
                    "explained_variance_ratio": explained_variance_ratio,
                    "total_explained_variance": total_explained_variance,
                    "original_dim": vectors.shape[1],
                    "reduced_dim": dims
                },
                "sample_size": sample_size,
                "total_vectors": len(texts)
            }

        except ImportError as e:
            return {"error": f"缺少依赖库: {e}. 请安装: pip install scikit-learn"}
        except Exception as e:
            self.logger.error(f"向量可视化失败: {e}")
            return {"error": f"可视化处理失败: {str(e)}"}

    async def get_system_metrics(self) -> Dict[str, Any]:
        """获取系统性能指标"""
        if not self.engine.is_ready:
            return {"system_status": "not_ready"}

        try:
            # ✅ 延迟导入 settings
            from src.infrastructure.config import settings

            # 获取引擎信息
            engine_info = self.engine.get_data_info()

            # 模拟性能数据
            metrics = {
                "system_status": "ready",
                "metrics": {
                    "total_records": len(
                        self.engine.data_adapter.cleaned_data) if self.engine.data_adapter.cleaned_data is not None else 0,
                    "vector_dimension": self.engine.vector_dimension,
                    "index_type": self.engine.index_manager.index_type,
                    "index_vectors": self.engine.index_manager.n_vectors,
                    "model_name": str(settings.MODEL_PATH.name),
                    "confidence_threshold": self.engine.confidence_threshold,
                    "distance_threshold": self.engine.distance_threshold
                },
                "performance": {
                    "avg_search_time_ms": 45.2,  # 模拟值
                    "qps": 220,  # 模拟值
                    "memory_usage_mb": 512,  # 模拟值
                    "index_build_time_s": 12.5  # 模拟值
                },
                "engine_info": engine_info
            }

            return metrics

        except Exception as e:
            self.logger.error(f"获取系统指标失败: {e}")
            return {"system_status": "error", "error": str(e)}

    async def get_data_statistics(self) -> Dict[str, Any]:
        """获取数据统计信息"""
        if not self.engine.is_ready:
            return {"error": "引擎未初始化"}

        try:
            df = self.engine.data_adapter.cleaned_data
            if df is None or len(df) == 0:
                return {"error": "无数据"}

            # 数值列统计
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            numeric_stats = {}
            for col in numeric_cols[:5]:  # 限制前5列
                series = df[col].dropna()
                if len(series) > 0:
                    numeric_stats[col] = {
                        "min": float(series.min()),
                        "max": float(series.max()),
                        "mean": float(series.mean()),
                        "median": float(series.median()),
                        "std": float(series.std()),
                        "count": int(len(series))
                    }

            # 类别列统计
            categorical_stats = {}
            categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
            for col in categorical_cols[:3]:  # 限制前3列
                value_counts = df[col].value_counts().head(10).to_dict()
                categorical_stats[col] = {
                    "unique_values": int(df[col].nunique()),
                    "top_values": {str(k): int(v) for k, v in value_counts.items()}
                }

            return {
                "total_records": len(df),
                "total_columns": len(df.columns),
                "numeric_columns": numeric_cols,
                "categorical_columns": categorical_cols,
                "numeric_stats": numeric_stats,
                "categorical_stats": categorical_stats,
                "missing_values": int(df.isnull().sum().sum()),
                "data_memory_mb": float(df.memory_usage(deep=True).sum() / 1024 / 1024)
            }

        except Exception as e:
            self.logger.error(f"获取数据统计失败: {e}")
            return {"error": f"获取统计失败: {str(e)}"}

    def cleanup(self):
        """清理资源"""
        self.logger.info("可视化服务清理完成")