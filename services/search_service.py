# src/services/search_service.py
from typing import List, Dict, Any, Optional

from src.core.search_engine import SearchEngine, SearchResult
from src.utils.serializers import serialize


class SearchService:
    """搜索服务"""

    def __init__(self, engine: SearchEngine):
        self.engine = engine

    async def search(
            self,
            query: str,
            topk: int = 5,
            confidence_threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        import asyncio
        loop = asyncio.get_event_loop()

        results = await loop.run_in_executor(
            None,
            self.engine.search,
            query,
            topk,
            confidence_threshold
        )

        return {
            "query": query,
            "total": len(results),
            "threshold": confidence_threshold or self.engine.confidence_threshold,
            "results": [self._format_result(r) for r in results]
        }

    async def batch_search(
            self,
            queries: List[str],
            topk: int = 5,
            confidence_threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        import asyncio
        loop = asyncio.get_event_loop()

        results = await loop.run_in_executor(
            None,
            self.engine.batch_search,
            queries,
            topk,
            confidence_threshold
        )

        return {
            "queries": queries,
            "total_queries": len(queries),
            "results": {
                q: [self._format_result(r) for r in res]
                for q, res in results.items()
            }
        }

    def _format_result(self, result: SearchResult) -> Dict[str, Any]:
        from src.utils.serializers import serialize

        formatted = {
            "index": int(result.index) if hasattr(result.index, 'item') else int(result.index),
            "data": serialize(result.data),
            "distance": float(result.distance) if hasattr(result.distance, 'item') else float(
                round(result.distance, 4)),
            "confidence": float(result.confidence) if hasattr(result.confidence, 'item') else float(
                round(result.confidence, 4)),
            "is_valid": bool(result.is_valid) if hasattr(result.is_valid, 'item') else result.is_valid
        }

        return serialize(formatted)  # 确保整个结果都被序列化