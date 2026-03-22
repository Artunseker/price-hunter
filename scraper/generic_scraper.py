import logging
from typing import Optional
from urllib.parse import urlparse

from scraper.base_scraper import BaseScraper
from scraper.amazon_scraper import AmazonScraper
from scraper.trendyol_scraper import TrendyolScraper
from scraper.hepsiburada_scraper import HepsiburadaScraper

logger = logging.getLogger(__name__)

DEMO_SITE = "books.toscrape.com"


class BooksToScrapeScraper(BaseScraper):

    def get_price(self, url: str) -> Optional[dict]:
        try:
            response = self.fetch(url)
            soup     = self.parse(response.text)

            title_tag = soup.find("h1")
            title = title_tag.get_text(strip=True) if title_tag else "Bilinmiyor"

            price_tag = soup.find("p", class_="price_color")
            if not price_tag:
                return None
            price = self.clean_price(price_tag.get_text(strip=True))

            avail_tag = soup.find("p", class_="availability")
            in_stock  = avail_tag and "in stock" in avail_tag.get_text(strip=True).lower()

            if price is None:
                return None

            return {
                "title":    title,
                "price":    price,
                "currency": "GBP",
                "in_stock": bool(in_stock),
                "site":     "demo (books.toscrape.com)",
            }
        except Exception as exc:
            logger.error(f"Demo scrape hatası: {exc}")
            return None


def get_scraper(url: str) -> BaseScraper:
    domain = urlparse(url).netloc.lower()
    if "amazon" in domain:
        return AmazonScraper()
    if "trendyol" in domain:
        return TrendyolScraper()
    if "hepsiburada" in domain:
        return HepsiburadaScraper()
    if DEMO_SITE in domain:
        return BooksToScrapeScraper()
    return GenericScraper()


class GenericScraper(BaseScraper):

    def get_price(self, url: str) -> Optional[dict]:
        import json
        try:
            response = self.fetch(url)
            soup     = self.parse(response.text)

            title_tag = soup.find("h1")
            title = title_tag.get_text(strip=True) if title_tag else "Bilinmiyor"

            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    data   = json.loads(script.string)
                    offers = data.get("offers", {})
                    if isinstance(offers, list):
                        offers = offers[0]
                    p = offers.get("price") or offers.get("lowPrice")
                    if p:
                        currency = offers.get("priceCurrency", "TRY")
                        in_stock = "instock" in offers.get("availability", "").lower()
                        return {
                            "title":    data.get("name", title),
                            "price":    float(str(p).replace(",", ".")),
                            "currency": currency,
                            "in_stock": in_stock,
                            "site":     "generic",
                        }
                except Exception:
                    continue

            logger.warning(f"Bu site için scraper yazılmamış: {url}")
            return None

        except Exception as exc:
            logger.error(f"Generic scrape hatası [{url}]: {exc}")
            return None
