"""拼多多平台适配器"""

import re
import requests
from .base import BasePlatform, Product, SearchResult
from ..utils import common_headers, parse_price


class PDD(BasePlatform):
    name = "拼多多"
    code = "pdd"
    base_url = "https://search.pinduoduo.com"

    def search(self, keyword: str, max_results: int = 10) -> SearchResult:
        result = SearchResult(keyword=keyword, platform=self.code)
        try:
            headers = common_headers("https://www.pinduoduo.com/")
            headers.update({
                "Accept": "application/json, text/plain, */*",
                "X-Requested-With": "XMLHttpRequest",
            })

            params = {
                "q": keyword,
                "searchType": "goods",
                "page": 1,
                "size": max_results,
                "sort": "default",
            }
            resp = requests.get(
                f"{self.base_url}/search",
                params=params,
                headers=headers,
                timeout=15,
            )
            data = resp.json()

            # 拼多多 API 返回 JSON
            goods_list = (
                data.get("result", {})
                    .get("goodsSearchResponse", {})
                    .get("goodsList", [])
            )
            if not goods_list:
                goods_list = (
                    data.get("goods_list", [])
                )

            for item in goods_list[:max_results]:
                title = (item.get("goodsName") or
                         item.get("goods_name") or "").strip()
                price_str = str(item.get("groupPrice", item.get("price", "0")))
                price = parse_price(price_str)
                if not title or price is None:
                    continue
                pid = str(item.get("goodsId", item.get("goods_id", "")))
                goods_url = item.get("goodsUrl", item.get("url", ""))
                if goods_url and not goods_url.startswith("http"):
                    goods_url = "https://mobile.yangkeduo.com/" + goods_url.lstrip("/")
                result.products.append(Product(
                    title=title[:100],
                    price=price,
                    platform=self.code,
                    url=goods_url or f"https://mobile.yangkeduo.com/goods.html?goods_id={pid}",
                    product_id=pid,
                    shop_name=item.get("mallName", item.get("shopName", "")),
                    image_url=item.get("thumbUrl", item.get("image", "")),
                ))

            result.total = len(result.products)
            if not result.products:
                # 后备：尝试 HTML 搜索
                result = self._search_html(keyword, max_results)

        except (requests.RequestException, ValueError,
                KeyError, TypeError) as e:
            # JSON 解析失败，回退到 HTML
            result = self._search_html(keyword, max_results)
            if not result.error:
                pass  # HTML 搜索成功
            elif result.products:
                result.error = None
            else:
                result.error = f"拼多多搜索失败: {e}"
        return result

    def _search_html(self, keyword: str, max_results: int = 10) -> SearchResult:
        """后备方案：通过 HTML 页面搜索"""
        result = SearchResult(keyword=keyword, platform=self.code)
        try:
            headers = common_headers("https://www.pinduoduo.com/")
            resp = requests.get(
                f"https://mobile.yangkeduo.com/search_result.html",
                params={"search_key": keyword},
                headers=headers,
                timeout=15,
            )
            resp.encoding = "utf-8"
            html = resp.text

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")

            items = soup.select(".goods-item") or soup.select("[class*=goods]") or []
            for item in items[:max_results]:
                title = (item.get("data-title") or
                         item.select_one("[class*=title]").text.strip()
                         if item.select_one("[class*=title]") else "")
                price_t = (item.get("data-price") or
                          (item.select_one("[class*=price]").text
                           if item.select_one("[class*=price]") else ""))
                price = parse_price(price_t)
                if not title or price is None:
                    continue
                result.products.append(Product(
                    title=title[:100],
                    price=price,
                    platform=self.code,
                    product_id=item.get("data-id", ""),
                ))

            result.total = len(result.products)
            if not result.products:
                result.error = "未找到商品"
        except Exception as e:
            result.error = f"HTML 搜索失败: {e}"
        return result
