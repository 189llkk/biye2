# src/infrastructure/database/adapter.py
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.infrastructure.database.readers import DataReaderFactory
from src.infrastructure.database.cleaners import DataCleaner, CleanStats
from src.utils.exceptions import DataSourceError
from src.utils.logging import logger


class DataAdapter:
    """数据适配器"""

    def __init__(self):
        self._df: Optional[pd.DataFrame] = None
        self._cleaned_df: Optional[pd.DataFrame] = None
        self._stats: Optional[CleanStats] = None
        self._cleaner = DataCleaner()
        self._source_type: Optional[str] = None

    @property
    def raw_data(self) -> Optional[pd.DataFrame]:
        return self._df

    @property
    def cleaned_data(self) -> Optional[pd.DataFrame]:
        return self._cleaned_df

    @property
    def stats(self) -> Optional[CleanStats]:
        return self._stats

    def is_loaded(self) -> bool:
        return self._df is not None

    def load(
            self,
            path: Path,
            file_type: Optional[str] = None,
            auto_clean: bool = True,
            json_orient: str = 'auto',
            **kwargs
    ) -> CleanStats:
        self._source_type = file_type or path.suffix.lstrip('.').lower()

        if self._source_type in ['json', 'jsonl', 'ndjson']:
            self._df = DataReaderFactory.read_file(
                path,
                file_type,
                orient=json_orient,
                **kwargs
            )
        else:
            self._df = DataReaderFactory.read_file(path, file_type, **kwargs)

        if auto_clean:
            if self._source_type in ['json', 'jsonl', 'ndjson']:
                self._cleaner = DataCleaner(flatten_nested=True, handle_mixed_types=True)

            self._cleaned_df, self._stats = self._cleaner.clean(self._df)
        else:
            self._cleaned_df = self._df.copy()
            self._stats = self._create_empty_stats()

        return self._stats

    def get_text_data(self, text_column: Optional[str] = None) -> List[str]:
        if self._cleaned_df is None:
            raise DataSourceError("数据未加载")

        df = self._cleaned_df

        if text_column and text_column in df.columns:
            texts = df[text_column].astype(str).tolist()
            valid_texts = [t for t in texts if t.strip() and t != 'nan']
            if valid_texts:
                return valid_texts

        if self._source_type in ['json', 'jsonl', 'ndjson']:
            return self._generate_text_for_json(df)

        return self._generate_text_from_numeric(df)

    def _generate_text_for_json(self, df: pd.DataFrame) -> List[str]:
        texts = []

        string_cols = df.select_dtypes(include=['object']).columns.tolist()
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        priority_keywords = ['name', 'title', 'desc', 'description', 'content', 'text',
                             '摘要', '名称', '标题', '内容', '描述', 'comment', 'message']

        selected_text_cols = []
        for col in string_cols:
            col_lower = str(col).lower()
            if any(kw in col_lower for kw in priority_keywords):
                selected_text_cols.append(col)

        if not selected_text_cols and string_cols:
            selected_text_cols = string_cols[:3]

        for _, row in df.iterrows():
            parts = []

            for col in selected_text_cols:
                val = row.get(col)
                if pd.notna(val) and str(val).strip():
                    parts.append(f"{col}: {str(val)[:200]}")

            for col in numeric_cols[:5]:
                val = row.get(col)
                if pd.notna(val):
                    if isinstance(val, float):
                        parts.append(f"{col}={val:.2f}")
                    else:
                        parts.append(f"{col}={val}")

            if parts:
                texts.append(" | ".join(parts))
            else:
                all_parts = [f"{k}={v}" for k, v in row.items() if pd.notna(v)]
                texts.append(" | ".join(all_parts[:10]))

        return texts

    def _generate_text_from_numeric(self, df: pd.DataFrame) -> List[str]:
        texts = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(numeric_cols) == 0:
            return self._generate_text_from_all_columns(df)

        for _, row in df.iterrows():
            parts = []
            for col in numeric_cols:
                val = row[col]
                if pd.notna(val):
                    if isinstance(val, float):
                        parts.append(f"{col}:{val:.2f}")
                    else:
                        parts.append(f"{col}:{val}")
            texts.append(", ".join(parts))

        return texts

    def _generate_text_from_all_columns(self, df: pd.DataFrame) -> List[str]:
        texts = []
        for _, row in df.iterrows():
            parts = []
            for col in df.columns:
                val = row[col]
                if pd.notna(val) and str(val).strip():
                    parts.append(f"{col}:{str(val)[:100]}")
            texts.append(" | ".join(parts[:15]))
        return texts

    def get_column_info(self) -> List[Dict[str, Any]]:
        if self._df is None:
            raise DataSourceError("数据未加载")

        numeric_cols = set(self._df.select_dtypes(include=[np.number]).columns)

        return [
            {
                "column_name": col,
                "original_name": col,
                "is_numeric": col in numeric_cols,
                "dtype": str(self._df[col].dtype)
            }
            for col in self._df.columns
        ]

    def get_records(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        if self._cleaned_df is None:
            raise DataSourceError("数据未加载")

        df = self._cleaned_df.head(limit) if limit else self._cleaned_df
        records = df.replace({np.nan: None}).to_dict('records')
        return records

    def reset(self):
        self._df = None
        self._cleaned_df = None
        self._stats = None
        logger.info("数据适配器已重置")

    def _create_empty_stats(self) -> CleanStats:
        return CleanStats(
            original_rows=len(self._df),
            cleaned_rows=len(self._df),
            original_cols=len(self._df.columns),
            cleaned_cols=len(self._df.columns),
            removed_rows=0,
            removed_cols=0,
            removed_col_names=[],
            retention_rate=100.0,
            numeric_cols=list(self._df.select_dtypes(include=[np.number]).columns)
        )