# src/utils/__init__.py
"""
工具模块
"""
# 导出异常类
from .exceptions import (
    AppException,
    DataSourceError,
    SearchParamError,
    FileTypeError,
    ModelLoadError,
    ValidationError,
    ServiceError,
    DataLoadError,
    SearchError,
    convert_to_http_exception
)

# 导出序列化器
from .serializers import (
    serialize,
    deserialize,
    to_jsonable,
    from_jsonable,
    to_json,
    from_json
)

# 导出验证器
from .validators import (
    validate_file_path,
    validate_query,
    validate_threshold,
    validate_integer,
    validate_file_type,
    validate_json_structure,
    validate_column_names,
    validate_date_format,
    validate_email,
    validate_phone,
    validate_url,
    bulk_validate
)

# 导出日志工具
from .logging import (
    get_logger,
    configure_logging,
    logger
)

# 定义 __all__
__all__ = [
    # 异常类
    "AppException",
    "DataSourceError",
    "SearchParamError",
    "FileTypeError",
    "ModelLoadError",
    "ValidationError",
    "ServiceError",
    "DataLoadError",
    "SearchError",
    "convert_to_http_exception",

    # 序列化器
    "serialize",
    "deserialize",
    "to_jsonable",
    "from_jsonable",
    "to_json",
    "from_json",

    # 验证器
    "validate_file_path",
    "validate_query",
    "validate_threshold",
    "validate_integer",
    "validate_file_type",
    "validate_json_structure",
    "validate_column_names",
    "validate_date_format",
    "validate_email",
    "validate_phone",
    "validate_url",
    "bulk_validate",

    # 日志工具
    "get_logger",
    "configure_logging",
    "logger"
]