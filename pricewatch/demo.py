"""演示数据生成 — 首次体验用，无需真实 API"""

import random
from datetime import datetime, timedelta
from .platforms.base import Product, SearchResult

# 样本数据
_SAMPLE_PRODUCTS = {
    "机械键盘": [
        ("Keychron K8 Pro 87键 无线机械键盘", 399, "taobao", "Keychron旗舰店"),
        ("RK RK100 100键 机械键盘 三模", 229, "jd", "RK官方旗舰店"),
        ("VGN N75 机械键盘 热插拔 Gasket", 159, "pdd", "VGN外设旗舰店"),
        ("京东京造 K1 SE 无线机械键盘", 349, "jd", "京东自营"),
        ("Razer 黑寡妇蜘蛛V3 竞技版", 599, "taobao", "雷蛇官方旗舰店"),
        ("腹灵 MK870 机械键盘 三模", 299, "pdd", "腹灵官方旗舰店"),
        ("IKBC C87 樱桃轴机械键盘", 289, "jd", "IKBC京东自营"),
        ("罗技 G Pro X 机械键盘", 899, "taobao", "罗技官方旗舰店"),
        ("达尔优 A98 机械键盘 三模热插拔", 279, "pdd", "达尔优旗舰店"),
        ("Akr 75% 机械键盘 旋钮版", 199, "taobao", "Akr旗舰店"),
    ],
    "无线耳机": [
        ("AirPods Pro 2 闪电接口", 1399, "jd", "Apple京东自营"),
        ("小米 Buds 4 Pro", 799, "taobao", "小米官方旗舰店"),
        ("华为 FreeBuds Pro 3", 999, "jd", "华为京东自营"),
        ("Sony WF-1000XM5", 1699, "taobao", "索尼官方旗舰店"),
        ("漫步者 G2 SE 无线耳机", 89, "pdd", "漫步者旗舰店"),
        ("OPPO Enco Air3", 199, "pdd", "OPPO旗舰店"),
        ("三星 Galaxy Buds2 Pro", 899, "jd", "三星京东自营"),
        ("Redmi Buds 5 降噪版", 199, "taobao", "Redmi旗舰店"),
    ],
    "iPhone": [
        ("iPhone 16 Pro 256GB", 8999, "jd", "Apple京东自营"),
        ("iPhone 16 128GB", 4999, "jd", "Apple京东自营"),
        ("iPhone 16 Pro Max 512GB", 10999, "taobao", "Apple旗舰店"),
        ("iPhone 15 128GB", 4399, "pdd", "苹果专营店"),
        ("iPhone 15 Pro 256GB", 6499, "pdd", "百亿补贴旗舰店"),
        ("iPhone 16 Plus 256GB", 6999, "taobao", "Apple旗舰店"),
    ],
    "显示器": [
        ("小米 Redmi 27寸 4K 显示器", 1299, "taobao", "小米官方旗舰店"),
        ("戴尔 S2722QC 27寸 4K", 2499, "jd", "戴尔京东自营"),
        ("华硕 VG27AQ3A 27寸 2K 165Hz", 1599, "jd", "华硕京东自营"),
        ("AOC U27N3C 27寸 4K Type-C", 1799, "pdd", "AOC旗舰店"),
        ("LG 27UP600 27寸 4K", 1599, "pdd", "LG专营店"),
        ("三星 27寸 Odyssey G7 2K 240Hz", 3299, "taobao", "三星旗舰店"),
    ],
}

_DEFAULT = [
    ("商品A 标准版", 99.9, "taobao", "旗舰店"),
    ("商品A 升级款", 129, "jd", "京东自营"),
    ("商品A 性价比款", 79.9, "pdd", "百亿补贴"),
    ("商品B 标准版", 199, "jd", "旗舰店"),
    ("商品B 基础款", 169, "pdd", "专营店"),
    ("商品C Pro 版本", 299, "taobao", "官方旗舰店"),
]


def generate_demo(keyword: str, max_results: int = 10) -> list[SearchResult]:
    """根据关键词生成演示数据（平台分开返回）"""
    from .platforms import all_platforms

    products = _SAMPLE_PRODUCTS.get(keyword, _DEFAULT)
    platform_data: dict[str, list] = {"taobao": [], "jd": [], "pdd": []}

    for title, price, platform, shop in products:
        pid = f"demo_{hash(title) & 0xFFFFFF:06x}"
        platform_data[platform].append(Product(
            title=title,
            price=price,
            platform=platform,
            url=f"https://www.example.com/item/{pid}",
            product_id=pid,
            shop_name=shop,
        ))

    results = []
    for plat_cls in all_platforms():
        plat_list = platform_data.get(plat_cls.code, [])[:max_results]
        sr = SearchResult(
            keyword=keyword,
            platform=plat_cls.code,
            products=plat_list,
            total=len(plat_list),
        )
        results.append(sr)

    return results
