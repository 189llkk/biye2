"""
数据库模块
数据读取、适配、清洗等数据库操作
"""

from .adapter import DataAdapter
from .readers import DataReaderFactory, DataReader
from .cleaners import DataCleaner, CleanStats

__all__ = [
    "DataAdapter", "DataReaderFactory", "DataReader",
    "DataCleaner", "CleanStats"
]

# 支持的文件格式
SUPPORTED_FORMATS = {
    "csv": [".csv", ".txt", ".tsv"],
    "excel": [".xlsx", ".xls"],
    "json": [".json"],
    "jsonl": [".jsonl", ".ndjson", ".jsonlines"],
    "parquet": [".parquet"]
}


# 文件类型检测函数
def detect_file_type(file_path: str) -> str:
    """根据文件后缀检测文件类型"""
    from pathlib import Path
    suffix = Path(file_path).suffix.lower()

    for file_type, extensions in SUPPORTED_FORMATS.items():
        if suffix in extensions:
            return file_type

    return "unknown"