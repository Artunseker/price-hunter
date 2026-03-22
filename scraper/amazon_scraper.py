import re
import logging
from typing import Optional

from scraper.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class AmazonScraper(BaseScraper):

    PRICE_SELECTORS = [
        "span.a-price-whole",
        "#priceblock_ourprice",
        "#priceblock_dealprice",
        "span.a-offscreen",
        "#corePrice_feature_div span.a-price-whole",
    ]

    def get_price(self, url: str) -> Optional[dict]:
        if not self.is_allowed(url):
            logger.warning(f"Robots.txt izin vermiyor: {url}")
            return None

        try:
            response = self.fetch(url)
            soup     = self.parse(response.text)

            title_tag = soup.find("span", id="productTitle")
            title = title_tag.get_text(strip=True) if title_tag else "Bilinmiyor"

            price = self._extract_price(soup)

            in_stock = self._check_stock(soup)

            if price is None:
                logger.warning(f"Fiyat bulunamadı: {url}")
                return None

            return {
                "title":    title,
                "price":    price,
                "currency": "TRY",
                "in_stock": in_stock,
                "site":     "amazon",
            }

        except Exception as exc:
            logger.error(f"Amazon scrape hatası [{url}]: {exc}")
            return None

    def _extract_price(self, soup) -> Optional[float]:
        for selector in self.PRICE_SELECTORS:
            tag = soup.select_one(selector)
            if tag:
                raw = tag.get_text(strip=True)
                price = self.clean_price(raw)
                if price:
                    return price

        for script in soup.find_all("script", type="application/ld+json"):
            try:
                import json
                data = json.loads(script.string)
                offers = data.get("offers", {})
                if isinstance(offers, list):
                    offers = offers[0]
                p = offers.get("price")
                if p:
                    return float(p)
            except Exception:
                continue

        return None

    def _check_stock(self, soup) -> bool:
        avail = soup.find(id="availability")
        if avail:
            text = avail.get_text(strip=True).lower()
            return "stokta" in text or "in stock" in text or "available" in text
        return True
