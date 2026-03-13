# src/infrastructure/database/cleaners.py
import json
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
import re
import inflect

from src.utils.logging import logger


@dataclass
class CleanStats:
    """清洗统计"""
    original_rows: int
    cleaned_rows: int
    original_cols: int
    cleaned_cols: int
    removed_rows: int
    removed_cols: int
    removed_col_names: List[str]
    retention_rate: float
    numeric_cols: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "original_rows": self.original_rows,
            "cleaned_rows": self.cleaned_rows,
            "row_removed": self.removed_rows,
            "original_cols": self.original_cols,
            "cleaned_cols": self.cleaned_cols,
            "cols_removed": self.removed_cols,
            "cols_removed_list": self.removed_col_names,
            "row_retention_rate": round(self.retention_rate, 2),
            "cleaned_numeric_cols": self.numeric_cols
        }


class DataCleaner:
    """数据清洗器"""

    def __init__(
            self,
            max_duplicate_ratio: float = 0.95,
            min_non_null_ratio: float = 0.3,
            enable_name_clean: bool = True,
            flatten_nested: bool = True,
            handle_mixed_types: bool = True
    ):
        self.max_duplicate_ratio = max_duplicate_ratio
        self.min_non_null_ratio = min_non_null_ratio
        self.enable_name_clean = enable_name_clean
        self.flatten_nested = flatten_nested
        self.handle_mixed_types = handle_mixed_types
        self.p = inflect.engine()
        self.numeric_pattern = re.compile(r'^[-+]?\d+(\.\d+)?$')

    def clean(self, df: pd.DataFrame) -> tuple[pd.DataFrame, CleanStats]:
        if df.empty:
            raise ValueError("输入数据为空")

        original_rows = len(df)
        original_cols = len(df.columns)

        if self.flatten_nested:
            df = self._flatten_nested_columns(df)

        df = self._infer_types_enhanced(df)
        df, removed_cols = self._clean_columns(df)
        df = self._clean_rows(df)
        df = self._handle_outliers(df)
        df = self._normalize_text(df)
        df = self._clean_json_residuals(df)

        cleaned_rows = len(df)
        cleaned_cols = len(df.columns)
        numeric_cols = list(df.select_dtypes(include=[np.number]).columns)

        stats = CleanStats(
            original_rows=original_rows,
            cleaned_rows=cleaned_rows,
            original_cols=original_cols,
            cleaned_cols=cleaned_cols,
            removed_rows=original_rows - cleaned_rows,
            removed_cols=original_cols - cleaned_cols,
            removed_col_names=removed_cols,
            retention_rate=(cleaned_rows / original_rows * 100) if original_rows > 0 else 0,
            numeric_cols=numeric_cols
        )

        logger.info(f"数据清洗完成: {stats.to_dict()}")
        return df, stats

    def _flatten_nested_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        complex_cols = []
        for col in df.columns:
            sample = df[col].dropna().iloc[0] if not df[col].empty else None
            if isinstance(sample, (dict, list)):
                complex_cols.append(col)

        if not complex_cols:
            return df

        logger.info(f"检测到嵌套列，执行扁平化: {complex_cols}")

        try:
            records = df.to_dict('records')
            flattened = pd.json_normalize(records, sep='.')
            col_mapping = {c: f"{c}_original" for c in complex_cols}
            flattened = flattened.rename(columns=col_mapping)
            logger.info(f"扁平化后列数: {len(flattened.columns)}")
            return flattened
        except Exception as e:
            logger.warning(f"扁平化失败，保留原始结构: {e}")
            return df

    def _infer_types_enhanced(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                continue

            if self._is_numeric_column(df[col]):
                df[col] = pd.to_numeric(df[col], errors='coerce')
                continue

            if self._is_bool_column(df[col]):
                df[col] = df[col].map({
                    'true': True, 'True': True, 'TRUE': True, '1': True, 1: True,
                    'false': False, 'False': False, 'FALSE': False, '0': False, 0: False
                }).fillna(df[col])
                continue

            if self._is_datetime_column(df[col]):
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                except:
                    pass

        return df

    def _is_numeric_column(self, series: pd.Series) -> bool:
        if series.isna().all():
            return False

        non_null = series.dropna()
        if len(non_null) == 0:
            return False

        convertible = sum(
            1 for v in non_null
            if self.numeric_pattern.match(str(v))
        )
        return (convertible / len(non_null)) > 0.8

    def _is_bool_column(self, series: pd.Series) -> bool:
        bool_values = {'true', 'false', 'True', 'False', 'TRUE', 'FALSE', '1', '0', 1, 0, True, False}
        non_null = series.dropna()
        if len(non_null) == 0:
            return False

        return all(str(v).lower() in {str(b).lower() for b in bool_values} for v in non_null)

    def _is_datetime_column(self, series: pd.Series) -> bool:
        if len(series) == 0:
            return False

        sample = series.dropna().head(10)
        date_patterns = [
            r'^\d{4}-\d{2}-\d{2}',
            r'^\d{2}/\d{2}/\d{4}',
            r'^\d{4}/\d{2}/\d{2}',
        ]

        for val in sample:
            val_str = str(val)
            for pattern in date_patterns:
                if re.match(pattern, val_str):
                    return True

        return False

    def _clean_columns(self, df: pd.DataFrame) -> tuple[pd.DataFrame, List[str]]:
        cols_to_drop = []

        for col in df.columns:
            non_null_ratio = df[col].notna().sum() / len(df)
            duplicate_ratio = df[col].duplicated().sum() / len(df)
            is_numeric = pd.api.types.is_numeric_dtype(df[col])

            max_dup = 0.99 if is_numeric else self.max_duplicate_ratio

            should_drop = False
            reason = ""

            if non_null_ratio < self.min_non_null_ratio:
                should_drop = True
                reason = f"非空率过低 ({non_null_ratio:.2%})"
            elif duplicate_ratio > max_dup and not is_numeric:
                should_drop = True
                reason = f"重复率过高 ({duplicate_ratio:.2%})"

            if should_drop:
                cols_to_drop.append(col)
                logger.warning(f"删除列 {col}: {reason}")

        df = df.drop(columns=cols_to_drop, errors='ignore')

        if self.enable_name_clean:
            df.columns = [self._clean_column_name(c) for c in df.columns]

        return df, cols_to_drop

    def _clean_column_name(self, name: str) -> str:
        if not name or not str(name).strip():
            return "unnamed_column"

        clean = str(name).strip()
        clean = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', clean)
        clean = re.sub(r'[_\s]+', ' ', clean).lower()

        words = clean.split()
        singular_words = [self.p.singular_noun(w) or w for w in words]

        return f"{name} ({' '.join(singular_words).title()})"

    def _clean_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.dropna(how='all')
        df = df.drop_duplicates()
        return df

    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            series = df[col].dropna()
            if len(series) == 0:
                continue

            mean = series.mean()
            std = series.std()
            median = series.median()
            # 对于整数列，median 可能出现 0.5（偶数个样本），会导致无法写回整型列
            is_int_col = pd.api.types.is_integer_dtype(df[col])
            fill_value = int(round(median)) if is_int_col and pd.notna(median) else median

            if std > 0:
                mask = (df[col] - mean).abs() > 3 * std
                df.loc[mask, col] = fill_value

            df[col] = df[col].fillna(fill_value)

        return df

    def _normalize_text(self, df: pd.DataFrame) -> pd.DataFrame:
        text_cols = df.select_dtypes(include=['object']).columns

        for col in text_cols:
            df[col] = df[col].apply(
                lambda x: str(x).strip() if pd.notna(x) else ""
            )

        return df

    def _clean_json_residuals(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in df.columns:
            has_complex = False
            for val in df[col].dropna().head(100):
                if isinstance(val, (list, dict)):
                    has_complex = True
                    break

            if has_complex:
                df[col] = df[col].apply(
                    lambda x: json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else x
                )

        return df