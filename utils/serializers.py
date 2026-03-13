# src/utils/serializers.py
"""
序列化工具模块
"""
import json
import numpy as np
import pandas as pd
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Union, Dict, List
from pathlib import Path
import uuid


def serialize(obj: Any) -> Any:
    """递归序列化为JSON兼容类型"""
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple, set)):
        return [serialize(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, bytes):
        try:
            return obj.decode('utf-8')
        except UnicodeDecodeError:
            return str(obj)
    elif isinstance(obj, Path):
        return str(obj)
    elif isinstance(obj, uuid.UUID):
        return str(obj)
    elif hasattr(obj, 'to_dict'):
        return serialize(obj.to_dict())
    elif hasattr(obj, '__dict__'):
        return serialize(obj.__dict__)
    else:
        return obj


def deserialize(data: Any) -> Any:
    """反序列化JSON兼容类型为Python对象"""
    if isinstance(data, dict):
        return {k: deserialize(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [deserialize(item) for item in data]
    else:
        return data


def to_jsonable(obj: Any) -> Any:
    """转换为JSON可序列化的对象（serialize的别名）"""
    return serialize(obj)


def from_jsonable(data: Any) -> Any:
    """从JSON可序列化对象转换（deserialize的别名）"""
    return deserialize(data)


def to_json(obj: Any, **kwargs) -> str:
    """转换为JSON字符串"""
    return json.dumps(serialize(obj), **kwargs)


def from_json(json_str: str, **kwargs) -> Any:
    """从JSON字符串解析"""
    return deserialize(json.loads(json_str, **kwargs))


# 导出所有函数
__all__ = [
    "serialize",
    "deserialize",
    "to_jsonable",
    "from_jsonable",
    "to_json",
    "from_json"
]