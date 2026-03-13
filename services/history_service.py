# src/services/history_service.py
import json
import time
import os
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional

from src.infrastructure.config import settings


class HistoryService:
    """历史记录服务"""

    def __init__(self):
        self.file_path = settings.DATA_DIR / "search_history.json"
        self._lock = asyncio.Lock()
        self._ensure_file()

    def _ensure_file(self):
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding='utf-8')

    async def _read_history(self) -> List[Dict]:
        async with self._lock:
            try:
                content = self.file_path.read_text(encoding='utf-8')
                return json.loads(content) if content else []
            except:
                return []

    async def _write_history(self, history: List[Dict]):
        async with self._lock:
            self.file_path.write_text(
                json.dumps(history, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )

    async def add_record(
            self,
            query: str,
            is_batch: bool = False,
            result_count: int = 0
    ) -> Dict[str, Any]:
        history = await self._read_history()

        record = {
            "id": int(time.time() * 1000),
            "timestamp": datetime.now().isoformat(),
            "query": query[:200],
            "is_batch": is_batch,
            "result_count": result_count
        }

        history.insert(0, record)
        history = history[:50]  # 保留50条

        await self._write_history(history)
        return record

    async def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        history = await self._read_history()
        return history[:limit]

    async def clear_history(self):
        await self._write_history([])

    async def get_stats(self) -> Dict[str, Any]:
        history = await self._read_history()

        if not history:
            return {"total": 0}

        batch_count = sum(1 for h in history if h.get('is_batch'))

        return {
            "total": len(history),
            "batch_queries": batch_count,
            "single_queries": len(history) - batch_count,
            "avg_results": sum(h.get('result_count', 0) for h in history) / len(history)
        }