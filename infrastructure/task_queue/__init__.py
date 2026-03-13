"""
任务队列模块
异步任务管理和调度
"""

from .manager import TaskManager, Task, TaskStatus

__all__ = [
    "TaskManager", "Task", "TaskStatus"
]

# 任务管理器单例实例
_task_manager_instance = None

def get_task_manager_instance(max_workers=5):
    """获取任务管理器单例实例"""
    global _task_manager_instance
    if _task_manager_instance is None:
        _task_manager_instance = TaskManager(max_workers=max_workers)
    return _task_manager_instance