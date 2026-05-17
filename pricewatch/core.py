"""核心比价引擎"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from .platforms import get_platform, all_platforms
from .platforms.base import SearchResult, Product
from .storage import save_price, add_watch
from .notifier import default_notifier as notify

# 是否启用演示模式（所有平台搜不到时回退到示例数据）
DEMO_MODE = True


def _use_demo() -> bool:
    """检查是否所有真实搜索都失败了，需要回退到演示数据"""
    import os
    return DEMO_MODE or os.environ.get("PRICEWATCH_DEMO", "").lower() in ("1", "true", "yes")


def compare(keyword: str, platforms: Optional[list[str]] = None,
            max_per_platform: int = 5, timeout: int = 20,
            _tried_real: bool = False) -> dict[str, SearchResult]:
    """在多个平台同时搜索并比价

    Args:
        keyword: 搜索关键词
        platforms: 平台代码列表，None=全部
        max_per_platform: 每个平台返回的最大商品数
        timeout: 每个平台超时秒数

    Returns:
        {平台代码: SearchResult}
    """
    targets = ([get_platform(p) for p in platforms if get_platform(p)]
               if platforms else all_platforms())

    results: dict[str, SearchResult] = {}

    with ThreadPoolExecutor(max_workers=len(targets)) as pool:
        fut_map = {
            pool.submit(p.search, keyword, max_per_platform): p
            for p in targets
        }
        for fut in as_completed(fut_map, timeout=timeout):
            platform = fut_map[fut]
            try:
                sr = fut.result()
                results[platform.code] = sr

                # 自动保存到数据库
                for prod in sr.products:
                    save_price(
                        product_id=prod.product_id,
                        title=prod.title,
                        platform=prod.platform,
                        price=prod.price,
                        url=prod.url,
                        shop_name=prod.shop_name,
                        image_url=prod.image_url,
                    )

                if sr.error:
                    notify.send(
                        f"[{platform.name}] {sr.error}",
                        level="warning"
                    )
                elif not sr.products:
                    notify.send(
                        f"[{platform.name}] 未找到相关商品",
                        level="info"
                    )
                else:
                    notify.send(
                        f"[{platform.name}] 找到 {sr.total} 个商品",
                        f"最低 ¥{min(p.price for p in sr.products):.2f}",
                        level="success"
                    )
            except Exception as e:
                results[platform.code] = SearchResult(
                    keyword=keyword, platform=platform.code,
                    error=str(e)
                )
                notify.send(
                    f"[{platform.name}] 搜索异常: {e}",
                    level="danger"
                )

    return results


def compare_and_pick_best(
    keyword: str, platforms: Optional[list[str]] = None,
    max_per_platform: int = 5
) -> list[Product]:
    """比价并返回按价格排序的商品列表"""
    # 先尝试真实搜索
    results = compare(keyword, platforms, max_per_platform, _tried_real=True)

    all_products: list[Product] = []
    for sr in results.values():
        all_products.extend(sr.products)

    # 如果所有平台都没结果，回退到演示数据
    if not all_products and _use_demo() and not platforms:
        from .demo import generate_demo as _gen_demo
        notify.send("所有平台搜索无结果，切换为演示数据模式", level="info")
        results = {}
        for sr in _gen_demo(keyword, max_per_platform):
            results[sr.platform] = sr
            all_products.extend(sr.products)
            for prod in sr.products:
                save_price(
                    product_id=prod.product_id,
                    title=prod.title,
                    platform=prod.platform,
                    price=prod.price,
                    url=prod.url,
                    shop_name=prod.shop_name,
                )

    # 去重：相同商品ID只保留最低价
    seen: dict[str, Product] = {}
    for p in all_products:
        key = f"{p.platform}:{p.product_id}" if p.product_id else p.title
        if key not in seen or p.price < seen[key].price:
            seen[key] = p

    return sorted(seen.values(), key=lambda x: x.price)


def add_monitor(product: Product, target_price: Optional[float] = None) -> bool:
    """将商品加入价格监控"""
    return add_watch(
        product_id=product.product_id,
        title=product.title,
        platform=product.platform,
        url=product.url,
        target_price=target_price,
    )
