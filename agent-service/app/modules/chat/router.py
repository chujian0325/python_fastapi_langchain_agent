# 定义 HTTP 接口
from fastapi import APIRouter,Depends,Request,Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.infra.database import get_session

from fastapi.sse import EventSourceResponse,ServerSentEvent

from .schemas import ChatRequest
from .service import ChatService
from typing import Annotated

router = APIRouter(prefix="/api/v1/chat", tags=["与AI对话接口"])

def get_chat_service(
        http_request:Request,
        session: AsyncSession=Depends(get_session)):
    # 1. 创建chatService
    agent = http_request.app.state.agent
    return ChatService(session,agent)

@router.post("",response_class=EventSourceResponse)
async def chat(
        request:ChatRequest,
        user_id: Annotated[int, Header(alias="x-user-id")],  # fastapi获取请求头的x-user-id
        service:ChatService=Depends(get_chat_service)):
        async for sse  in service.chat_stream(user_id, request):
            yield sse
