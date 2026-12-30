# schemas就是接口的请求参数和响应结果约束，严格按照接口文档要求定义即可
from decimal import Decimal
from pydantic import BaseModel


class ProductResponse(BaseModel):
    """保险产品响应结果"""

    id: int
    name: str
    clause_name: str
    category: str
    insurer: str
    image_url: str
    description: str
    min_premium: Decimal | None
    max_premium: Decimal | None
    target_group: str | None
    highlights: list[str]
    status: str