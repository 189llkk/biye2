# src/infrastructure/config.py
"""
系统配置模块
"""
from functools import lru_cache
from pathlib import Path
from typing import Dict, Any, Optional, List
from pydantic import Field, field_validator, BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class IndexParams(BaseModel):
    """索引参数模型"""
    FLAT: Dict[str, Any] = Field(default_factory=dict)
    IVF_FLAT: Dict[str, Any] = Field(default_factory=lambda: {"nlist": 100})
    HNSW: Dict[str, Any] = Field(default_factory=lambda: {"M": 16, "ef_construction": 200})


class Settings(BaseSettings):
    """FastAPI风格统一配置"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # 服务配置
    APP_NAME: str = "Semantic Search API"
    APP_VERSION: str = "2.1.0"
    DEBUG: bool = Field(default=True)
    HOST: str = "0.0.0.0"
    PORT: int = Field(default=8000, ge=1, le=65535)

    # 路径配置
    ROOT_DIR: Path = Path(__file__).parent.parent.parent.absolute()
    STATIC_DIR: Path = Path(__file__).parent.parent / "static"
    MODEL_DIR: Path = ROOT_DIR / "src" / "models"
    DATA_DIR: Path = ROOT_DIR / "data"
    LOG_DIR: Path = ROOT_DIR / "logs"

    # 模型配置
    DEFAULT_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    MODEL_PATH: Path = MODEL_DIR / DEFAULT_MODEL
    COMPARE_MODEL: str = "all-MiniLM-L6-v2"
    COMPARE_MODEL_PATH: Path = MODEL_DIR / COMPARE_MODEL

    DEVICE: str = "cpu"
    BATCH_SIZE: int = Field(default=32, ge=1, le=256)

    # 检索配置
    DEFAULT_CONFIDENCE_THRESHOLD: float = Field(default=0.05, ge=0.0, le=1.0)
    DEFAULT_DISTANCE_THRESHOLD: float = Field(default=5.0, gt=0.0)
    DEFAULT_TOPK: int = Field(default=5, ge=1, le=100)
    MAX_TOPK: int = 100

    # 索引配置
    DEFAULT_INDEX_TYPE: str = "FLAT"
    INDEX_PARAMS: IndexParams = Field(default_factory=IndexParams)

    # 数据清洗配置
    AUTO_CLEAN: bool = True
    MAX_DUPLICATE_RATIO: float = Field(default=0.95, ge=0.0, le=1.0)
    MIN_NON_NULL_RATIO: float = Field(default=0.3, ge=0.0, le=1.0)

    # 任务配置
    TASK_TIMEOUT: int = Field(default=300, ge=10)
    MAX_CONCURRENT_TASKS: int = Field(default=5, ge=1, le=20)

    @field_validator("ROOT_DIR", "STATIC_DIR", "MODEL_DIR", "MODEL_PATH", "COMPARE_MODEL_PATH", mode="before")
    @classmethod
    def convert_to_path(cls, v: Any) -> Path:
        if isinstance(v, str):
            return Path(v)
        return v

    def ensure_dirs(self) -> "Settings":
        """确保必要目录存在"""
        for dir_path in [self.STATIC_DIR, self.MODEL_DIR, self.DATA_DIR, self.LOG_DIR]:
            dir_path.mkdir(parents=True, exist_ok=True)
        return self


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    settings = Settings()
    settings.ensure_dirs()
    return settings


# 创建全局配置实例
settings = get_settings()


# 确保导出
__all__ = ["Settings", "IndexParams", "settings", "get_settings"]