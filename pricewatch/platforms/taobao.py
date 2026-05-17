"""淘宝平台适配器"""

import re
import requests
from .base import BasePlatform, Product, SearchResult
from ..utils import common_headers, parse_price


class Taobao(BasePlatform):
    name = "淘宝"
    code = "taobao"
    base_url = "https://s.taobao.com"

    def search(self, keyword: str, max_results: int = 10) -> SearchResult:
        result = SearchResult(keyword=keyword, platform=self.code)
        try:
            headers = common_headers("https://www.taobao.com/")
            params = {"q": keyword, "sort": "_sale", "s": "0"}
            resp = requests.get(
                f"{self.base_url}/search",
                params=params,
                headers=headers,
                timeout=15,
            )
            resp.encoding = "utf-8"
            html = resp.text

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")

            # 淘宝新版页面使用 data-* 属性
            items = soup.select("[data-index]") or soup.select(".item") or []

            # 尝试从 window.__INITIAL_STATE__ 提取
            initial = re.search(
                r'window\.__INITIAL_STATE__\s*=\s*({.*?});',
                html, re.DOTALL
            )
            if initial:
                import json
                try:
                    data = json.loads(initial.group(1))
                    item_list = (
                        data.get("itemList", {})
                            .get("itemList", [])[:max_results]
                    )
                    for item in item_list:
                        title = (item.get("title", "") or "").strip()
                        price = parse_price(str(item.get("price", "0")))
                        if not title or price is None:
                            continue
                        pid = item.get("itemId", item.get("item_id", ""))
                        result.products.append(Product(
                            title=title,
                            price=price,
                            platform=self.code,
                            url=f"https://item.taobao.com/item.htm?id={pid}",
                            product_id=str(pid),
                            shop_name=item.get("shopName", item.get("nick", "")),
                            image_url=item.get("image", ""),
                        ))
                    result.total = len(result.products)
                    if result.products:
                        return result
                except (json.JSONDecodeError, KeyError):
                    pass

            # 后备：从 HTML 中解析
            for item in items:
                title_el = (item.select_one(".title a") or
                            item.select_one("a[title]") or
                            item.select_one("img[alt]"))
                title = ""
                if title_el:
                    title = (title_el.get("title") or
                             title_el.get("alt") or
                             title_el.text.strip())

                price_el = (item.select_one(".price") or
                            item.select_one("[class*=price]") or
                            item.select_one("strong"))
                price = parse_price(price_el.text if price_el else None)

                link_el = item.select_one("a[href*=item]") or item.select_one("a[href*=id]")
                url = ""
                pid = ""
                if link_el:
                    url = link_el.get("href", "")
                    if url and not url.startswith("http"):
                        url = "https:" + url
                    pid = re.search(r'id[=:](\d+)', url)
                    pid = pid.group(1) if pid else url

                if not title or price is None:
                    continue
                result.products.append(Product(
                    title=title.strip()[:100],
                    price=price,
                    platform=self.code,
                    url=url,
                    product_id=pid or url,
                ))

            result.total = len(result.products)
            if not result.products:
                result.error = "未找到商品或页面结构已变更"

        except requests.RequestException as e:
            result.error = f"请求失败: {e}"
        except Exception as e:
            result.error = f"解析失败: {e}"
        return result
