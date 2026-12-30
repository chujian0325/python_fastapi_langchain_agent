from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import *
from .service import ChatThreadService
router = APIRouter(prefix="/api/v1/chat-threads", tags=["会话管理的接口"])

# 获取服务
def get_service(
        request: Request,
        session: AsyncSession = Depends(get_session)):
    return ChatThreadService(
        session= session,
        agent=request.app.state.agent,)

# 创建会话
@router.post("", response_model=ChatThreadResponse)
async def create_chat_thread(
        request: ChatThreadCreate,
        user_id: Annotated[int, Header(alias="x-user-id")],# fastapi获取请求头的x-user-id
        service: ChatThreadService = Depends(get_service), # 依赖注入的方式获取服务
):
    """创建会话，并返回结果"""

    return await service.add(user_id, request.title)


# 查询会话列表
@router.get("", response_model=list[ChatThreadResponse]) # 响应类型是一个列表，用list包裹
async def list_by_user(
        user_id: Annotated[int, Header(alias="x-user-id")],# fastapi获取请求头的x-user-id
        service: ChatThreadService = Depends(get_service), # 依赖注入的方式获取服务
):
    """查询会话列表，并返回结果"""

    return await service.list_by_user(user_id)

# 重命名会话
@router.patch("/{thread_id}", response_model=ChatThreadResponse)
async def rename(
    thread_id: UUID,
    request: ChatThreadCreate,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatThreadService = Depends(get_service),
):
    """重命名会话；会话不存在/越权时由全局 ApplicationError 处理器统一返回 404"""
    return await service.rename(
        thread_id=thread_id,
        user_id=user_id,
        title=request.title,
    )

# 查询历史会话
@router.get("/{thread_id}/messages", response_model=ChatHistoryResponse)
async def get_chat_history(
    thread_id: UUID,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatThreadService = Depends(get_service),
):
    return await service.get_chat_history(
        user_id=user_id,
        thread_id=thread_id,
    )

# 删除历史会话:删除会话及其 Checkpoint 状态
from fastapi import Response, status

# 删除会话
@router.delete(
    "/{thread_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_chat_thread(
    thread_id: UUID,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatThreadService = Depends(get_service),
) -> Response:
    """删除指定会话"""

    await service.delete(thread_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

