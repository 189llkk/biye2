# src/utils/validators.py
"""
验证器工具模块
"""

import re
from pathlib import Path
from typing import Optional, Union, List, Dict, Any, Tuple, Callable
import pandas as pd
import numpy as np
from datetime import datetime


def validate_file_path(
        file_path: str,
        must_exist: bool = False,
        allowed_extensions: Optional[List[str]] = None
) -> Tuple[bool, str]:
    """验证文件路径"""
    try:
        path = Path(file_path)

        if must_exist and not path.exists():
            return False, f"文件不存在: {file_path}"

        if must_exist and path.exists() and not path.is_file():
            return False, f"路径不是文件: {file_path}"

        if allowed_extensions:
            ext = path.suffix.lower()
            if ext not in allowed_extensions:
                allowed_str = ", ".join(allowed_extensions)
                return False, f"不支持的文件类型: {ext}，支持的类型: {allowed_str}"

        return True, "文件路径有效"

    except Exception as e:
        return False, f"文件路径验证失败: {str(e)}"


def validate_file_type(
        file_path: str,
        allowed_types: Optional[List[str]] = None
) -> Tuple[bool, str, str]:
    """验证文件类型"""
    try:
        path = Path(file_path)

        if not path.exists():
            return False, f"文件不存在: {file_path}", "unknown"

        ext = path.suffix.lower()

        # 支持的文件格式
        supported_formats = {'.csv', '.json', '.jsonl', '.xlsx', '.xls', '.parquet', '.txt'}

        if allowed_types is not None:
            supported_formats = {ext.lower() for ext in allowed_types}

        if ext not in supported_formats:
            supported_str = ", ".join(sorted(supported_formats))
            return False, f"不支持的文件类型: {ext}，支持的类型: {supported_str}", ext

        return True, f"文件类型有效: {ext}", ext

    except Exception as e:
        return False, f"文件类型验证失败: {str(e)}", "unknown"


# 其他验证函数保持不变，但移除 validate_file_type 中的 settings 导入
def validate_query(
        query: str,
        min_length: int = 1,
        max_length: int = 1000,
        allow_empty: bool = False
) -> Tuple[bool, str]:
    """验证查询字符串"""
    if query is None:
        if allow_empty:
            return True, "空查询允许"
        return False, "查询不能为None"

    if not isinstance(query, str):
        return False, f"查询必须是字符串，实际类型: {type(query)}"

    query_clean = query.strip()

    if not query_clean:
        if allow_empty:
            return True, "空查询允许"
        return False, "查询不能为空"

    if len(query_clean) < min_length:
        return False, f"查询太短，最小长度: {min_length}"

    if len(query_clean) > max_length:
        return False, f"查询太长，最大长度: {max_length}"

    if query_clean.isspace():
        return False, "查询不能只包含空格"

    return True, "查询有效"


def validate_threshold(
        value: Union[int, float, str],
        min_val: float = 0.0,
        max_val: float = 1.0,
        allow_none: bool = False
) -> Tuple[bool, str]:
    """验证阈值"""
    if value is None:
        if allow_none:
            return True, "None值允许"
        return False, "阈值不能为None"

    try:
        num = float(value)
    except (ValueError, TypeError):
        return False, f"阈值必须是数字，实际值: {value}"

    if not (min_val <= num <= max_val):
        return False, f"阈值必须在 {min_val} 到 {max_val} 之间，实际值: {num}"

    return True, f"阈值有效: {num}"


def validate_integer(
        value: Union[int, str],
        min_val: int = 1,
        max_val: int = 100,
        allow_zero: bool = False
) -> Tuple[bool, str]:
    """验证整数"""
    if value is None:
        return False, "整数不能为None"

    try:
        num = int(value)
    except (ValueError, TypeError):
        return False, f"必须是整数，实际值: {value}"

    if not allow_zero and num == 0:
        return False, "整数不能为0"

    if num < min_val:
        return False, f"整数不能小于 {min_val}，实际值: {num}"

    if num > max_val:
        return False, f"整数不能大于 {max_val}，实际值: {num}"

    return True, f"整数有效: {num}"


def validate_json_structure(
        data: Any,
        require_dict: bool = True
) -> Tuple[bool, str]:
    """验证JSON结构"""
    if data is None:
        return False, "JSON数据不能为None"

    if require_dict and not isinstance(data, dict):
        return False, f"JSON数据必须是字典，实际类型: {type(data)}"

    if isinstance(data, (dict, list)) and len(data) == 0:
        return False, "JSON数据不能为空"

    return True, "JSON结构有效"


def validate_column_names(
        columns: List[str],
        df: Optional[pd.DataFrame] = None
) -> Tuple[bool, str, List[str]]:
    """验证列名"""
    if not columns:
        return False, "列名列表不能为空", []

    if not isinstance(columns, list):
        return False, f"列名必须是列表，实际类型: {type(columns)}", []

    clean_columns = []
    for col in columns:
        if not isinstance(col, str):
            return False, f"列名必须是字符串，实际值: {col}", []

        clean_col = col.strip()
        if not clean_col:
            return False, "列名不能为空", []

        clean_columns.append(clean_col)

    if len(clean_columns) != len(set(clean_columns)):
        duplicates = [col for col in clean_columns if clean_columns.count(col) > 1]
        duplicates = list(set(duplicates))
        return False, f"列名重复: {duplicates}", clean_columns

    if df is not None:
        missing = [col for col in clean_columns if col not in df.columns]
        if missing:
            return False, f"列不存在于数据框: {missing}", clean_columns

    return True, "列名有效", clean_columns


def validate_date_format(
        date_str: str,
        format_str: str = "%Y-%m-%d"
) -> Tuple[bool, str, Optional[datetime]]:
    """验证日期格式"""
    if not date_str or not isinstance(date_str, str):
        return False, "日期字符串不能为空", None

    try:
        date_obj = datetime.strptime(date_str, format_str)
        return True, f"日期格式有效: {date_str}", date_obj
    except ValueError as e:
        return False, f"日期格式无效: {date_str}，期望格式: {format_str}", None


def validate_email(email: str) -> Tuple[bool, str]:
    """验证邮箱格式"""
    if not email or not isinstance(email, str):
        return False, "邮箱不能为空"

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if re.match(pattern, email):
        return True, "邮箱格式有效"

    return False, "邮箱格式无效"


def validate_phone(phone: str) -> Tuple[bool, str]:
    """验证手机号码格式（中国手机号）"""
    if not phone or not isinstance(phone, str):
        return False, "手机号不能为空"

    clean_phone = re.sub(r'[\s\-\(\)\+]', '', phone)
    pattern = r'^1[3-9]\d{9}$'

    if re.match(pattern, clean_phone):
        return True, "手机号格式有效"

    return False, "手机号格式无效"


def validate_url(url: str) -> Tuple[bool, str]:
    """验证URL格式"""
    if not url or not isinstance(url, str):
        return False, "URL不能为空"

    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    if re.match(pattern, url, re.IGNORECASE):
        return True, "URL格式有效"

    return False, "URL格式无效"


def bulk_validate(
        validations: List[Tuple[Callable, tuple, dict]]
) -> Tuple[bool, List[str]]:
    """批量验证"""
    all_valid = True
    errors = []

    for i, (validator, args, kwargs) in enumerate(validations):
        try:
            is_valid, message = validator(*args, **kwargs)
            if not is_valid:
                all_valid = False
                errors.append(f"验证 {i + 1} 失败: {message}")
        except Exception as e:
            all_valid = False
            errors.append(f"验证 {i + 1} 异常: {str(e)}")

    return all_valid, errors


# 导出所有验证函数
__all__ = [
    "validate_file_path",
    "validate_file_type",
    "validate_query",
    "validate_threshold",
    "validate_integer",
    "validate_json_structure",
    "validate_column_names",
    "validate_date_format",
    "validate_email",
    "validate_phone",
    "validate_url",
    "bulk_validate"
]