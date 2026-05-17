"""京东平台适配器"""

import re
import requests
from .base import BasePlatform, Product, SearchResult
from ..utils import common_headers, parse_price


class JD(BasePlatform):
    name = "京东"
    code = "jd"
    base_url = "https://search.jd.com"

    def search(self, keyword: str, max_results: int = 10) -> SearchResult:
        result = SearchResult(keyword=keyword, platform=self.code)
        try:
            headers = common_headers("https://www.jd.com/")
            params = {
                "keyword": keyword,
                "enc": "utf-8",
                "pvid": "",
                "page": "1",
                "s": "1",
                "click": "1",
            }
            resp = requests.get(
                f"{self.base_url}/Search",
                params=params,
                headers=headers,
                timeout=15,
            )
            resp.encoding = "utf-8"
            html = resp.text

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")

            # JD 商品列表
            items = soup.select(".gl-item") or soup.select("[class*=jItem]")

            # 尝试 JSON 数据
            page_data = re.search(
                r'window\.(?:pageConfig|searchResult)\s*=\s*({.*?});',
                html, re.DOTALL
            )
            json_fallback = []
            if page_data:
                import json
                try:
                    raw = page_data.group(1)
                    # 清理 JS 注释
                    raw = re.sub(r'//.*?\n', '', raw)
                    data = json.loads(raw)
                    warehouse = data.get("warehouseList", {})
                    json_fallback = list(warehouse.values())[:max_results]
                except (json.JSONDecodeError, KeyError, AttributeError):
                    pass

            # 优先用 JSON 数据
            for item_data in json_fallback:
                title = item_data.get("wn", "")
                price = parse_price(str(item_data.get("jdPrice", "")))
                pid = str(item_data.get("skuId", ""))
                if not title or price is None:
                    continue
                result.products.append(Product(
                    title=title.strip(),
                    price=price,
                    platform=self.code,
                    url=f"https://item.jd.com/{pid}.html",
                    product_id=pid,
                    shop_name=item_data.get("shopName", ""),
                    image_url=item_data.get("imageUrl", ""),
                ))

            if result.products:
                result.total = len(result.products)
                return result

            # 后备：HTML 解析
            for item in items:
                title_el = item.select_one(".p-name a") or item.select_one(".p-name")
                title = title_el.text.strip() if title_el else ""

                price_el = item.select_one(".p-price") or item.select_one("[class*=price]")
                price = parse_price(price_el.text if price_el else None)

                link_el = item.select_one(".p-name a")
                url = ""
                pid = ""
                if link_el:
                    url = link_el.get("href", "")
                    if url and not url.startswith("http"):
                        url = "https:" + url
                    m = re.search(r'/(\d+)\.html', url)
                    pid = m.group(1) if m else ""

                shop_el = item.select_one(".p-shop a") or item.select_one(".curr-shop")
                shop = shop_el.text.strip() if shop_el else ""

                img_el = item.select_one(".p-img img")
                img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
                if img and img.startswith("//"):
                    img = "https:" + img

                if not title or price is None:
                    continue
                result.products.append(Product(
                    title=title[:100],
                    price=price,
                    platform=self.code,
                    url=url,
                    product_id=pid or url,
                    shop_name=shop,
                    image_url=img,
                ))

            result.total = len(result.products)
            if not result.products:
                result.error = "未找到商品，京东可能需要处理反爬验证"

        except requests.RequestException as e:
            result.error = f"请求失败: {e}"
        except Exception as e:
            result.error = f"解析失败: {e}"
        return result
