# src/infrastructure/database/readers.py
import json
import csv
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import pandas as pd
import numpy as np

from src.utils.exceptions import DataSourceError, FileTypeError
from src.utils.logging import logger


class DataReader(ABC):
    """数据读取器抽象基类"""

    @abstractmethod
    def read(self, path: Path, **kwargs) -> pd.DataFrame:
        """读取文件为DataFrame"""
        pass

    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        pass


class CSVReader(DataReader):
    """CSV/TXT读取器 - 改进版，自动处理数值类型"""

    def read(self, path: Path, delimiter: str = ',', **kwargs) -> pd.DataFrame:
        try:
            # 1. 首先尝试读取，不指定dtype，让pandas自动推断
            df = pd.read_csv(
                path,
                delimiter=delimiter,
                engine='python',
                encoding='utf-8',
                on_bad_lines='skip',
                **kwargs
            )

            logger.info(f"CSV读取成功: {path}, 形状: {df.shape}, 数据类型: {df.dtypes.to_dict()}")

            # 2. 优化数值列类型
            df = self._optimize_numeric_columns(df)

            logger.info(f"数据类型优化后: {df.dtypes.to_dict()}")

            return df

        except Exception as e:
            logger.error(f"CSV读取失败: {path}, 错误: {e}")
            raise DataSourceError(f"CSV读取失败: {e}", {"path": str(path)})

    def _optimize_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化数值列的数据类型"""
        for col in df.columns:
            # 只处理object类型的列，可能是字符串形式的数字
            if df[col].dtype == 'object':
                try:
                    # 尝试转换为数值类型
                    numeric_series = pd.to_numeric(df[col], errors='coerce')

                    # 如果转换成功（非全NaN）
                    if not numeric_series.isna().all():
                        # 检查是否是整数类型
                        if (numeric_series.dropna() % 1 == 0).all():
                            # 所有值都是整数，转换为int64
                            df[col] = numeric_series.astype('Int64')  # 使用可空的Int64
                        else:
                            # 有浮点数，转换为float64
                            df[col] = numeric_series.astype('float64')

                except Exception as e:
                    # 转换失败，保持原样
                    logger.debug(f"列'{col}'转换为数值类型失败: {e}")
                    continue

        return df

    def supported_extensions(self) -> List[str]:
        return ['.csv', '.txt', '.tsv']


class ExcelReader(DataReader):
    """Excel读取器"""

    def read(self, path: Path, sheet_name: Optional[str] = None, **kwargs) -> pd.DataFrame:
        try:
            df = pd.read_excel(
                path,
                engine='openpyxl',
                sheet_name=sheet_name or 0,
                **kwargs
            )

            logger.info(f"Excel读取成功: {path}, 形状: {df.shape}")

            # 同样优化数值列
            df = CSVReader._optimize_numeric_columns(self, df)

            return df
        except Exception as e:
            raise DataSourceError(f"Excel读取失败: {e}", {"path": str(path)})

    def supported_extensions(self) -> List[str]:
        return ['.xlsx', '.xls']


class ParquetReader(DataReader):
    """Parquet读取器"""

    def read(self, path: Path, **kwargs) -> pd.DataFrame:
        try:
            df = pd.read_parquet(path, **kwargs)
            logger.info(f"Parquet读取成功: {path}, 形状: {df.shape}")
            return df
        except Exception as e:
            raise DataSourceError(f"Parquet读取失败: {e}", {"path": str(path)})

    def supported_extensions(self) -> List[str]:
        return ['.parquet']


class JSONReader(DataReader):
    """JSON文件读取器 - 支持多种JSON格式"""

    def read(self, path: Path, orient: str = 'auto', **kwargs) -> pd.DataFrame:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            df = self._parse_json_data(data, orient)
            logger.info(f"JSON读取成功: {path}, 形状: {df.shape}, 格式: {orient}")

            # 优化数值列
            df = CSVReader._optimize_numeric_columns(self, df)

            return df

        except json.JSONDecodeError as e:
            raise DataSourceError(f"JSON解析失败: {e}", {"path": str(path)})
        except Exception as e:
            raise DataSourceError(f"JSON读取失败: {e}", {"path": str(path)})

    def _parse_json_data(self, data: Any, orient: str) -> pd.DataFrame:
        """解析JSON数据为DataFrame"""
        if orient == 'auto':
            orient = self._detect_orient(data)

        if orient == 'records':
            if isinstance(data, list):
                return pd.json_normalize(data, sep='.')
            else:
                raise DataSourceError("records格式需要JSON数组")

        elif orient == 'index':
            return pd.DataFrame.from_dict(data, orient='index')

        elif orient == 'split':
            return pd.DataFrame(
                data=data.get('data', []),
                index=data.get('index'),
                columns=data.get('columns')
            )

        elif orient == 'table':
            return pd.DataFrame(data.get('data', []))

        elif orient == 'nested':
            if isinstance(data, list):
                return pd.json_normalize(data, sep='.')
            elif isinstance(data, dict):
                return pd.json_normalize([data], sep='.')

        else:
            try:
                return pd.DataFrame(data)
            except Exception as e:
                raise DataSourceError(f"无法识别的JSON格式: {e}")

    def _detect_orient(self, data: Any) -> str:
        """自动检测JSON格式"""
        if not isinstance(data, (list, dict)):
            raise DataSourceError(f"不支持的JSON根类型: {type(data)}")

        if isinstance(data, list):
            if len(data) > 0 and isinstance(data[0], dict):
                return 'records'
            else:
                return 'nested'

        if isinstance(data, dict):
            keys = set(data.keys())

            if keys == {'columns', 'index', 'data'}:
                return 'split'

            if keys == {'schema', 'data'} or ('data' in keys and isinstance(data.get('data'), list)):
                return 'table'

            sample_keys = list(data.keys())[:5]
            if all(k.isdigit() for k in sample_keys):
                return 'index'

            return 'nested'

        return 'records'

    def supported_extensions(self) -> List[str]:
        return ['.json']


class JSONLinesReader(DataReader):
    """JSON Lines格式读取器"""

    def read(self, path: Path, **kwargs) -> pd.DataFrame:
        try:
            records = []
            with open(path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        logger.warning(f"第{line_num}行JSON解析失败: {e}")
                        continue

            if not records:
                raise DataSourceError("JSON Lines文件为空或无效")

            df = pd.json_normalize(records, sep='.')
            logger.info(f"JSON Lines读取成功: {path}, 记录数: {len(df)}")

            # 优化数值列
            df = CSVReader._optimize_numeric_columns(self, df)

            return df

        except Exception as e:
            raise DataSourceError(f"JSON Lines读取失败: {e}", {"path": str(path)})

    def supported_extensions(self) -> List[str]:
        return ['.jsonl', '.ndjson', '.jsonlines']


class DataReaderFactory:
    """读取器工厂"""

    _readers: List[DataReader] = [
        CSVReader(),
        ExcelReader(),
        ParquetReader(),
        JSONReader(),
        JSONLinesReader()
    ]

    _ext_map = {
        '.csv': 'csv',
        '.txt': 'csv',
        '.tsv': 'csv',
        '.xlsx': 'excel',
        '.xls': 'excel',
        '.parquet': 'parquet',
        '.json': 'json',
        '.jsonl': 'jsonl',
        '.ndjson': 'jsonl',
        '.jsonlines': 'jsonl'
    }

    @classmethod
    def create(cls, file_type: Optional[str] = None, path: Optional[Path] = None) -> DataReader:
        if file_type:
            file_type = file_type.lower()

            for reader in cls._readers:
                if file_type in [ext.lstrip('.') for ext in reader.supported_extensions()]:
                    return reader

            type_aliases = {
                'json': 'json',
                'jsonl': 'jsonl',
                'jsonlines': 'jsonl',
                'ndjson': 'jsonl',
                'csv': 'csv',
                'excel': 'excel',
                'xlsx': 'excel',
                'parquet': 'parquet'
            }

            if file_type in type_aliases:
                actual_type = type_aliases[file_type]
                for reader in cls._readers:
                    if actual_type in [ext.lstrip('.') for ext in reader.supported_extensions()]:
                        return reader

        if path:
            suffix = path.suffix.lower()
            if suffix in cls._ext_map:
                inferred_type = cls._ext_map[suffix]
                return cls.create(file_type=inferred_type)

        supported = []
        for reader in cls._readers:
            supported.extend(reader.supported_extensions())

        raise FileTypeError(
            f"不支持的文件类型: {file_type or path}",
            {"supported": list(set(supported))}
        )

    @classmethod
    def read_file(cls, path: Path, file_type: Optional[str] = None, **kwargs) -> pd.DataFrame:
        if not path.exists():
            raise DataSourceError(f"文件不存在: {path}")

        reader = cls.create(file_type, path)

        if isinstance(reader, JSONReader):
            return reader.read(path, **kwargs)

        return reader.read(path, **kwargs)

    @classmethod
    def get_supported_types(cls) -> List[str]:
        types = set()
        for reader in cls._readers:
            for ext in reader.supported_extensions():
                types.add(ext.lstrip('.'))
        return sorted(list(types))