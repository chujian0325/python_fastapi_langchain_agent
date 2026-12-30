from sqlalchemy.ext.asyncio import AsyncSession

from .models import ChatThread
from sqlalchemy import select
from uuid import UUID


class ChatThreadRepository:

    def __init__(self, session:AsyncSession):
        self.session = session
    # 新增
    async def add(self, chat_thread: ChatThread):
        self.session.add(chat_thread)

    # 查询当前用户的会话列表
    async def list_by_user(self, user_id: int) -> list[ChatThread]:
        # 根据user_id查询会话
        result = await self.session.scalars(
            # SELECT * FROM chat_threads WHRER user_id = 1
            select(ChatThread)
            .where(ChatThread.user_id == user_id)
            .order_by(
                ChatThread.updated_at.desc(),
                ChatThread.created_at.desc(),
            )
        )
        return list(result.all())


    async def find_owned(
            self,
            thread_id: UUID,
            user_id: int,
    ) -> ChatThread | None:
        """校验指定会话是否属于指定用户"""
        # select * from chat_threads where user_id = 1 and thread_id = ''
        return await self.session.scalar(
            select(ChatThread).where(
                ChatThread.id == thread_id,
                ChatThread.user_id == user_id,
            )
        )
    # 删除会话
    async def delete(self, thread: ChatThread) -> None:
        await self.session.delete(thread)
