# src/services/data_service.py
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional

from src.core.search_engine import SearchEngine
from src.infrastructure.task_queue.manager import TaskManager, TaskStatus
from src.utils.logging import logger


class DataService:
    """数据服务"""

    def __init__(self, engine: SearchEngine, task_manager: TaskManager):
        self.engine = engine
        self.task_manager = task_manager

    async def load_data_async(
            self,
            file_path: str,  # 第一个位置参数
            file_type: Optional[str] = None,  # 后面的都是关键字参数
            auto_clean: bool = True,
            enable_name_clean: bool = False,
            json_orient: Optional[str] = None,
            index_type: str = "FLAT",
            **kwargs
    ) -> str:
        json_orient = kwargs.get('json_orient', 'auto')
        flatten_nested = kwargs.get('flatten_nested', True)
        is_upload = kwargs.get('is_upload', False)
        original_filename = kwargs.get('original_filename', Path(file_path).name)

        task = await self.task_manager.create(metadata={
            "file_path": file_path,
            "file_type": file_type,
            "original_filename": original_filename,
            "is_upload": is_upload
        })

        async def process():
            progress_map = [
                (10, "解析文件配置...", "parsing"),
                (30, "读取数据文件...", "reading"),
                (50, f"解析JSON结构({json_orient})..." if file_type in ['json', 'jsonl'] else "解析数据结构...",
                 "parsing"),
                (70, "清洗数据(扁平化嵌套)..." if flatten_nested else "清洗数据...", "cleaning"),
                (90, "生成向量索引...", "indexing"),
                (100, "处理完成", "completed")
            ]

            for progress, message, stage in progress_map:
                await self.task_manager.update(
                    task.task_id,
                    progress=progress,
                    message=message,
                    metadata={"stage": stage}
                )
                await asyncio.sleep(0.3)

            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._sync_load,
                file_path,
                file_type,
                auto_clean,
                json_orient
            )

            if is_upload:
                result['is_temporary'] = True
                result['temp_path'] = file_path
                result['original_filename'] = original_filename

            return result

        await self.task_manager.submit(task.task_id, process())

        return task.task_id


    async def connect(
            self,
            file_path: str,
            file_type: Optional[str] = None,
            auto_clean: bool = True,
            **kwargs
    ) -> str:
        """
        兼容 API 路由的连接方法。

        返回 task_id，前端可继续轮询 /api/v1/data/task/{task_id}.
        """
        return await self.load_data_async(
            file_path=file_path,
            file_type=file_type,
            auto_clean=auto_clean,
            **kwargs
        )
        """
        兼容 API 路由的连接方法。

        返回 task_id，前端可继续轮询 /api/v1/data/task/{task_id}.
        """
        return await self.load_data_async(
            file_path=file_path,
            file_type=file_type,
            auto_clean=auto_clean,
            **kwargs
        )

    def _sync_load(self, file_path: str, file_type: str, auto_clean: bool, json_orient: str) -> Dict[str, Any]:
        load_kwargs = {}
        if file_type in ['json', 'jsonl', 'ndjson']:
            load_kwargs['json_orient'] = json_orient

        return self.engine.load_data(
            Path(file_path),
            file_type,
            auto_clean,
            **load_kwargs
        )

    async def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        task = await self.task_manager.get(task_id)
        if not task:
            return None

        # 🔧 修复：确保 status 是字符串，不是枚举对象
        status_str = task.status
        if hasattr(task.status, 'value'):
            status_str = task.status.value
        elif isinstance(task.status, str) and task.status.startswith("TaskStatus."):
            # 处理 "TaskStatus.FAILED" 这种情况
            status_str = task.status.split('.')[-1].lower()

        return {
            "task_id": task.task_id,
            "status": status_str,  # 确保是字符串
            "progress": task.progress,
            "message": task.message,
            "stage": task.metadata.get("stage", "unknown"),
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
            "result": task.result if status_str.lower() == "completed" else None,
            "error": task.error if status_str.lower() in ["failed", "cancelled"] else None
        }

    def disconnect(self):
        self.engine.reset()
        logger.info("数据源已断开")

    def export_data(self, data_type: str, file_format: str, search_results: Optional[Dict[str, Any]] = None) -> str:
        """
        导出数据
        
        Args:
            data_type: 'cleaned' 表示导出所有清洗后的数据，'search' 表示导出搜索结果
            file_format: 导出文件格式，支持 'csv', 'json', 'excel'
            search_results: 搜索结果数据，当 data_type 为 'search' 时需要提供
            
        Returns:
            导出文件路径
        """
        import pandas as pd
        from pathlib import Path
        
        # 确保输出目录存在
        import os
        # 使用项目根目录的绝对路径
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        output_dir = Path(os.path.join(project_root, "output_data"))
        output_dir.mkdir(exist_ok=True)
        
        # 准备数据
        if data_type == 'cleaned':
            # 导出所有清洗后的数据
            if not hasattr(self.engine, 'data_adapter') or self.engine.data_adapter is None:
                raise ValueError("引擎未初始化，请先连接数据源")
            if not hasattr(self.engine.data_adapter, 'cleaned_data') or self.engine.data_adapter.cleaned_data is None:
                raise ValueError("没有可导出的清洗数据")
            cleaned_data = self.engine.data_adapter.cleaned_data
            if cleaned_data.empty:
                raise ValueError("没有可导出的清洗数据")
            df = pd.DataFrame(cleaned_data)
        elif data_type == 'search':
            # 导出搜索结果
            if not search_results:
                raise ValueError("搜索结果为空，请先执行搜索操作")
            results = search_results.get('results', [])
            if not results:
                raise ValueError("搜索结果为空，请先执行搜索操作或选择导出清洗后的数据")
            else:
                # 转换搜索结果为DataFrame
                result_data = []
                for result in results:
                    result_dict = {
                        'index': result.get('index'),
                        'confidence': result.get('confidence'),
                        'distance': result.get('distance')
                    }
                    # 添加原始数据
                    result_dict.update(result.get('data', {}))
                    result_data.append(result_dict)
                df = pd.DataFrame(result_data)
        else:
            raise ValueError("不支持的数据类型")
        
        # 生成文件名
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"export_{data_type}_{timestamp}"
        
        # 根据格式导出
        if file_format == 'csv':
            file_path = output_dir / f"{file_name}.csv"
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
        elif file_format == 'json':
            file_path = output_dir / f"{file_name}.json"
            df.to_json(file_path, orient='records', force_ascii=False, indent=2)
        elif file_format == 'excel':
            file_path = output_dir / f"{file_name}.xlsx"
            df.to_excel(file_path, index=False)
        else:
            raise ValueError("不支持的文件格式")
        
        logger.info(f"数据导出成功: {file_path}")
        return str(file_path)