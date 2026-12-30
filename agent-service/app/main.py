import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import configure_logging, get_logger

# 初始化日志系统
configure_logging(settings.logging.level)
logger = get_logger(__name__)
from contextlib import asynccontextmanager

# 生命周期管理（预留）
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】应用启动中...")
    # 导入数据库管理函数，完成初始化
    from app.infra.database import check_database, close_database
    import sys
    from app.infra.checkpointer import close_checkpointer, init_checkpointer
    from app.agents.insurance_advisor import init_insurance_agent

    try:
        # 1.检查业务数据库连接
        await check_database()
        # 2.初始化Checkpointer
        checkpointer = await init_checkpointer()
        # 3.初始化保险顾问Agent,并将其保存在FastAPI的全局State中，一切进入FastAPI的请求都共享这个State
        app.state.agent =  init_insurance_agent(checkpointer)

        yield
    finally:
        logger.info("应用关闭中...关闭数据库连接 ")
        # 4.关闭Checkpointer连接池
        await close_checkpointer()
        # 5.关闭SQLAlchemy连接池
        await close_database()


app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan,
)
from app.modules.product.router import router as product_router
# 创建 app 后注册路由
app.include_router(product_router)
# 注册会话路由
from app.modules.chat_threads.router import router as chat_thread_router
app.include_router(chat_thread_router)

from app.modules.chat.router import router as chat_router
app.include_router(chat_router)



from app.core.exceptions import ApplicationError
# 统一处理异常信息，发现是ChatThreadNotFoundError，返回对应的错误状态码和错误信息
@app.exception_handler(ApplicationError)
async def handle_exception(request: Request, exc: ApplicationError):
    logger.error(f"处理异常, 请求路径: {request.url}, 异常信息: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,  # http状态码
        content={
            "code": exc.code,        # 错误码 error_code
            "message": exc.message,  # 错误消息 error_message
        },
    )
# http://0.0.0.0:8001/health
@app.get("/health", summary="健康检测接口")
async def health_check() -> dict[str, str]:
    logger.info("执行健康检查")
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False
    )