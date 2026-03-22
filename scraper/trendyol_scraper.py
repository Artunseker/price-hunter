import json
import re
import logging
from typing import Optional

from scraper.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class TrendyolScraper(BaseScraper):

    def get_price(self, url: str) -> Optional[dict]:
        if not self.is_allowed(url):
            logger.warning(f"Robots.txt izin vermiyor: {url}")
            return None

        try:
            response = self.fetch(url)
            soup     = self.parse(response.text)

            price, title = self._extract_from_script(response.text)

            if price is None:
                price = self._extract_from_html(soup)

            if title is None:
                title_tag = soup.find("h1", class_=re.compile(r"pr-new-br|product-name"))
                title = title_tag.get_text(strip=True) if title_tag else "Bilinmiyor"

            in_stock = self._check_stock(soup, response.text)

            if price is None:
                logger.warning(f"Trendyol fiyatı bulunamadı: {url}")
                return None

            return {
                "title":    title,
                "price":    price,
                "currency": "TRY",
                "in_stock": in_stock,
                "site":     "trendyol",
            }

        except Exception as exc:
            logger.error(f"Trendyol scrape hatası [{url}]: {exc}")
            return None

    def _extract_from_script(self, html: str):
        patterns = [
            r'"discountedPrice"\s*:\s*([\d.]+)',
            r'"price"\s*:\s*\{\s*"sellingPrice"\s*:\s*([\d.]+)',
            r'"originalPrice"\s*:\s*([\d.]+)',
        ]
        for pat in patterns:
            m = re.search(pat, html)
            if m:
                try:
                    price = float(m.group(1))
                    title_m = re.search(r'"name"\s*:\s*"([^"]+)"', html)
                    title = title_m.group(1) if title_m else None
                    return price, title
                except ValueError:
                    continue
        return None, None

    def _extract_from_html(self, soup) -> Optional[float]:
        selectors = [
            "span.prc-dsc",
            "span.prc-org",
            "[class*='price']",
        ]
        for sel in selectors:
            tag = soup.select_one(sel)
            if tag:
                p = self.clean_price(tag.get_text(strip=True))
                if p:
                    return p
        return None

    def _check_stock(self, soup, html: str) -> bool:
        if '"stockCount":0' in html or '"inStock":false' in html.lower():
            return False
        out_tag = soup.find(class_=re.compile(r"out-of-stock|sold-out"))
        return out_tag is None
