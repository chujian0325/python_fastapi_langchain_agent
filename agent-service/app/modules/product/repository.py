# Repository 只负责数据库访问，不处理接口参数，也不组装响应对象
from sqlalchemy.ext.asyncio import AsyncSession
from .models import Product
from sqlalchemy import select
from decimal import Decimal
class ProductRepository:
    def __init__(self, session:AsyncSession):
        self.session = session
    async def query_by_category(self, category:str|None=None)->list[Product]:
        # select * from "products"
        # where status = 'active' and category = 'life'
        # 1. 动态条件
        # 1.1 产品必须是上架的产品
        conditions = [Product.status == 'active']
        # 1.2 如果category不为空，则添加分类查询条件
        if category:
            conditions.append(Product.category == category)
        # 2. 执行查询sql
        result = await  self.session.scalars(
            select(Product)
            .where(*conditions) # *表示解构
            .order_by(Product.id.asc())
        )
        return result.all() # 把结果转成列表返回

    # 根据分类和保费查询，还可以限制查询数量
    async def find_limited_by_category(
            self,
            category: str,
            premium_min: Decimal | None,
            limit: int,
    ) -> list[Product]:
        conditions = [
            Product.status == "active",
            Product.category == category,
        ]
        if premium_min is not None:
            conditions.append(Product.min_premium < premium_min)

        products = await self.session.scalars(
            select(Product)
            .where(*conditions)
            .order_by(
                Product.min_premium.asc().nullslast(),
                Product.id.asc(),
            )
            .limit(limit)
        )
        return products.all()


