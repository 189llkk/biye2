import sys
from pathlib import Path
import uvicorn

# 项目根目录
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


if __name__ == "__main__":
    # 默认配置
    port = 8000
    host = "0.0.0.0"
    debug = True

    try:
        from src.infrastructure.config import get_settings

        settings = get_settings()
        port = settings.PORT
        debug = settings.DEBUG
        host = settings.HOST
        print(f"✅ 配置加载成功: 端口={port}, 调试={debug}")
    except Exception as e:
        print(f"⚠️ 使用默认配置: {e}")

    print("=" * 50)
    print(f"🚀 语义检索系统 v2.1.0")
    print(f"🌐 访问地址: http://localhost:{port}")
    print(f"📄 API文档: http://localhost:{port}/docs")
    print(f"⚙️ 调试模式: {'启用' if debug else '禁用'}")
    print("=" * 50)

    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info",
    )