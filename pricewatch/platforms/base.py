"""平台基类 — 所有电商平台适配器的基础"""

from typing import Optional
from dataclasses import dataclass, field


@dataclass
class Product:
    """统一商品数据模型"""
    title: str
    price: float
    platform: str          # 平台代码: taobao, jd, pdd
    url: str = ""
    product_id: str = ""
    shop_name: str = ""
    image_url: str = ""
    currency: str = "CNY"
    raw_price_text: str = ""


@dataclass
class SearchResult:
    """搜索结果"""
    keyword: str
    platform: str
    products: list[Product] = field(default_factory=list)
    total: int = 0
    error: Optional[str] = None


class BasePlatform:
    """电商平台适配器基类"""

    name: str = ""            # 中文名，如"淘宝"
    code: str = ""            # 英文代码，如"taobao"
    base_url: str = ""

    def search(self, keyword: str, max_results: int = 10) -> SearchResult:
        """搜索商品"""
        raise NotImplementedError

    def _make_product_id(self, url: str) -> str:
        """从 URL 中提取商品 ID"""
        return url
