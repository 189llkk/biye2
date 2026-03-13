from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse

from src.infrastructure.config import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import AppException, convert_to_http_exception
from src.api.dependencies import cleanup_instances
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = get_logger()
    settings = get_settings()

    logger.info(f"🚀 启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    settings.ensure_dirs()

    yield

    logger.info("👋 应用关闭，清理资源...")
    cleanup_instances()


def create_app() -> FastAPI:
    settings = get_settings()
    logger = get_logger()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="语义检索平台API - 支持JSON/CSV/Excel/Parquet等多种数据源",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # 调试中间件（放在这里）
    @app.middleware("http")
    async def debug_middleware(request: Request, call_next):
        response = await call_next(request)
        print(f"🔍 调试 - {request.url.path}")
        print(f"  Status: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('content-type')}")
        return response

    # 静态文件
    static_dir = settings.STATIC_DIR
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")
        logger.info(f"📁 静态文件目录: {static_dir}")
    else:
        logger.warning(f"⚠️ 静态文件目录不存在: {static_dir}")

    # 注册 API 路由（否则前端调用 /api/v1/... 会 404）
    logger.info("🔌 注册API路由...")
    from src.api.routers import api_router

    app.include_router(api_router, prefix="/api/v1")
    logger.info("🎯 API路由注册完成")

    # 首页路由（关键）
    @app.get("/", include_in_schema=False)
    async def root():
        logger = get_logger()
        settings = get_settings()
        static_dir = settings.STATIC_DIR
        html_path = static_dir / "index.html"

        logger.info(f"📁 尝试加载首页: {html_path}")
        logger.info(f"📁 文件是否存在: {html_path.exists()}")

        if html_path.exists():
            html_content = html_path.read_text(encoding="utf-8")
            return HTMLResponse(
                content=html_content,
                media_type="text/html; charset=utf-8",
            )
        else:
            logger.error(f"❌ HTML文件不存在: {html_path}")
            return HTMLResponse(
                content=f"""
                <!DOCTYPE html>
                <html>
                <head><title>文件未找到</title></head>
                <body>
                    <h1>HTML文件未找到</h1>
                    <p>预期位置: {html_path}</p>
                    <p>请确保在静态目录中有 index.html 文件</p>
                    <a href="/docs">访问API文档</a>
                </body>
                </html>
                """,
                status_code=404,
            )

    # 调试路由：查看已注册路由
    @app.get("/debug/routes", include_in_schema=False)
    async def debug_routes():
        routes = []
        for route in app.routes:
            if hasattr(route, "path"):
                info = {"path": route.path, "name": route.name or ""}
                if hasattr(route, "methods"):
                    info["methods"] = list(route.methods)
                routes.append(info)
        return JSONResponse(content={"routes": routes})

    # 健康检查
    @app.get("/health")
    async def health_check():
        from src.api.dependencies import get_search_engine

        engine = get_search_engine()
        engine_status = (
            "ready" if engine and hasattr(engine, "is_ready") and engine.is_ready else "not_ready"
        )

        return {
            "code": 200,
            "msg": f"{settings.APP_NAME} 正在运行",
            "data": {
                "status": "healthy",
                "version": settings.APP_VERSION,
                "debug": settings.DEBUG,
                "engine": engine_status,
            },
        }

    # 就绪检查
    @app.get("/ready")
    async def ready_check():
        from src.api.dependencies import get_search_engine

        engine = get_search_engine()
        if engine and hasattr(engine, "is_ready") and engine.is_ready:
            return {"code": 200, "msg": "应用已就绪", "data": {"status": "ready"}}
        return JSONResponse(
            status_code=503,
            content={"code": 503, "msg": "应用未就绪，请先连接数据源", "data": {"status": "not_ready"}},
        )

    # 全局异常处理
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return convert_to_http_exception(exc)

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger = get_logger()
        logger.error(f"未处理异常: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"code": 500, "msg": f"服务器内部错误: {str(exc)[:100]}", "data": None},
        )

    return app


app = create_app()