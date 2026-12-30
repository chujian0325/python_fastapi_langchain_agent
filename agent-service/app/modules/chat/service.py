# 校验会话并调用 Agent
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from .schemas import ChatRequest
from app.modules.chat_threads.exceptions import ChatThreadNotFoundError
from app.modules.chat_threads.repository import ChatThreadRepository
from fastapi.sse import EventSourceResponse,ServerSentEvent


class ChatService:
    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def chat_stream(
        self,
        user_id: int,
        request: ChatRequest,
    ) -> str:
        """实现流式对话的函数"""
        # 1.校验会话是否属于当前用户
        thread = await self.repository.find_owned(
            request.thread_id,
            user_id,
        )
        if thread is None:
            raise ChatThreadNotFoundError

        # 2.调用Agent
        # 2.1.消息输入
        _input = {"messages": [HumanMessage(content=request.message)]}
        # 2.2.会话ID
        config = {"configurable": {"thread_id": str(request.thread_id)}}
        # 2.3.调用
        result = await self.agent.astream_events(
            _input,
            config,
            version='v3')

        # 3.返回结果，异步的需要加async
        async for message in result.messages:
            async for chunk in message.text:
                # Generator yield 不断生成内容，形成动态列表
                yield ServerSentEvent(data=chunk, event="message")

        yield ServerSentEvent(data="END", event="done")
