from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.graph.state import CompiledStateGraph

from .repository import ChatThreadRepository
from .models import ChatThread

from .exceptions import ChatThreadNotFoundError

from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage

from app.modules.chat_threads.schemas import ChatHistoryResponse,ChatMessageResponse


class ChatThreadService:
    # 初始化service
    def __init__(self, session: AsyncSession, agent:CompiledStateGraph): # 注入agent
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int , title: str):
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)

            return chat_thread
    # 查询列表
    async def list_by_user(self, user_id: int):
        return await self.repository.list_by_user(user_id)
        # 查询列表

    async def rename(self, thread_id: UUID, user_id: int, title: str):
        # 1 查询会话，校验会话是否属于当前用户
        chat_thread = await self.repository.find_owned(
            thread_id=thread_id,
            user_id=user_id,
        )
        if chat_thread is None:
            # 为None，说明不存在，或者不属于当前用户，抛出异常
            # raise: 就是指扔出去一个异常，代码会立刻终止，结束运行，把异常扔给调用者
            raise ChatThreadNotFoundError
        # 2 修改标题
        chat_thread.title = title
        # 3 提交事务：get_session 在请求结束时只会关闭 session，不会自动 commit，
        #   只 flush 的话事务会在 session 关闭时回滚，刷新页面后标题仍是旧值
        await self.session.commit()
        # 4 刷新数据，重新从数据库中查出最新值（如 updated_at）
        await self.session.refresh(chat_thread)
        # 5 返回重命名后的信息
        return chat_thread



    async def get_chat_history(
            self,
            thread_id: UUID,
            user_id: int,
    ) -> ChatHistoryResponse:
        # 1.校验会话归属
        thread = await self.repository.find_owned(thread_id, user_id)
        if thread is None:
            # raise:指抛出一个异常，代码会立即终止，结束运行
            raise ChatThreadNotFoundError()

        # 2.查询会话历史
        config = {"configurable": {"thread_id": str(thread_id)}}
        snapshot = await self.agent.aget_state(config)

        # 3.封装消息返回，只保留用户消息和AI消息

        messages = []
        for message in snapshot.values.get("messages", []): # 默认值为空，第一次没有历史消息
            # isinstance 判断消息类型，决定role的取值
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                continue

            if message.text: # 这里要取text，有时候content是一个列表，text既可以是是str，也可以是列表
                messages.append(ChatMessageResponse(role=role, content=message.text))

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
        )

    # 删除会话
    async def delete(
        self,
        thread_id: UUID,
        user_id: int,
    ) -> None:
        async with self.session.begin():
            # 1.校验会话归属
            thread = await self.repository.find_owned(thread_id, user_id)
            if thread is None:
                raise ChatThreadNotFoundError

            # 2.删除Checkpointer中的会话状态
            await self.agent.checkpointer.adelete_thread(str(thread_id))

            # 3.删除会话元数据
            await self.repository.delete(thread)