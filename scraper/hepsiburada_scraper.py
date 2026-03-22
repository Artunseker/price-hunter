import json
import re
import logging
from typing import Optional

from scraper.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class HepsiburadaScraper(BaseScraper):

    def get_price(self, url: str) -> Optional[dict]:
        if not self.is_allowed(url):
            return None

        try:
            response = self.fetch(url)
            soup     = self.parse(response.text)

            title_tag = soup.find("h1", id="product-name") or soup.find("h1")
            title = title_tag.get_text(strip=True) if title_tag else "Bilinmiyor"

            price = self._json_ld_price(soup)

            if price is None:
                price = self._html_price(soup)

            in_stock = self._check_stock(soup)

            if price is None:
                return None

            return {
                "title":    title,
                "price":    price,
                "currency": "TRY",
                "in_stock": in_stock,
                "site":     "hepsiburada",
            }

        except Exception as exc:
            logger.error(f"Hepsiburada scrape hatası [{url}]: {exc}")
            return None

    def _json_ld_price(self, soup) -> Optional[float]:
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.string)
                offers = data.get("offers", {})
                if isinstance(offers, list):
                    offers = offers[0]
                p = offers.get("price") or offers.get("lowPrice")
                if p:
                    return float(str(p).replace(",", "."))
            except Exception:
                continue
        return None

    def _html_price(self, soup) -> Optional[float]:
        selectors = [
            "[data-bind*='priceValue']",
            "span[itemprop='price']",
            ".product-price",
            ".price-value",
            "[class*='price']",
        ]
        for sel in selectors:
            tag = soup.select_one(sel)
            if tag:
                content = tag.get("content") or tag.get("data-price")
                if content:
                    p = self.clean_price(content)
                    if p:
                        return p
                p = self.clean_price(tag.get_text(strip=True))
                if p:
                    return p
        return None

    def _check_stock(self, soup) -> bool:
        no_stock = soup.find(class_=re.compile(r"outofstock|out-of-stock"))
        if no_stock:
            return False
        avail = soup.find(itemprop="availability")
        if avail:
            return "instock" in (avail.get("content", "").lower() + avail.get_text(strip=True).lower())
        return True
