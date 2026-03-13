# src/infrastructure/task_queue/manager.py
import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, Any


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """任务定义"""
    task_id: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    progress: int = 0
    message: str = ""
    result: Any = None
    error: Optional[str] = None
    metadata: Dict = field(default_factory=dict)


class TaskManager:
    """异步任务管理器"""

    def __init__(self, max_workers: int = 5):
        self._tasks: Dict[str, Task] = {}
        self._lock = asyncio.Lock()
        self._max_workers = max_workers

    async def create(self, metadata: Optional[Dict] = None) -> Task:
        task_id = str(uuid.uuid4())
        now = datetime.now()

        task = Task(
            task_id=task_id,
            status=TaskStatus.PENDING,
            created_at=now,
            updated_at=now,
            metadata=metadata or {}
        )

        async with self._lock:
            self._tasks[task_id] = task

        from src.utils.logging import logger
        logger.info(f"任务创建: {task_id}")
        return task

    async def update(
            self,
            task_id: str,
            status: Optional[TaskStatus] = None,
            progress: Optional[int] = None,
            message: Optional[str] = None,
            result: Any = None,
            error: Optional[str] = None,
            metadata: Optional[Dict] = None
    ):
        async with self._lock:
            if task_id not in self._tasks:
                return

            task = self._tasks[task_id]

            if status:
                # 确保status是TaskStatus枚举值
                if isinstance(status, str):
                    # 尝试从字符串创建TaskStatus枚举值
                    try:
                        task.status = TaskStatus(status)
                    except ValueError:
                        # 如果字符串不是有效的TaskStatus值，使用FAILED
                        task.status = TaskStatus.FAILED
                else:
                    task.status = status
            if progress is not None:
                task.progress = max(0, min(100, progress))
            if message:
                task.message = message
            if result is not None:
                task.result = result
            if error:
                task.error = error
            if metadata:
                task.metadata.update(metadata)

            task.updated_at = datetime.now()

    async def get(self, task_id: str) -> Optional[Task]:
        async with self._lock:
            return self._tasks.get(task_id)

    async def submit(self, task_id: str, coro):
        """提交异步任务"""
        await self.update(task_id, status=TaskStatus.RUNNING, progress=0)

        async def wrapper():
            try:
                result = await coro
                await self.update(
                    task_id,
                    status=TaskStatus.COMPLETED,
                    progress=100,
                    result=result
                )
            except asyncio.CancelledError:
                await self.update(
                    task_id,
                    status=TaskStatus.CANCELLED,
                    message="任务已取消"
                )
            except Exception as e:
                await self.update(
                    task_id,
                    status=TaskStatus.FAILED,
                    error=str(e),
                    message=f"执行失败: {e}"
                )

        asyncio.create_task(wrapper())

    async def cleanup(self, max_age_hours: int = 24):
        """清理过期任务"""
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(hours=max_age_hours)

        async with self._lock:
            expired = [
                tid for tid, task in self._tasks.items()
                if task.updated_at < cutoff and task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
            ]
            for tid in expired:
                del self._tasks[tid]