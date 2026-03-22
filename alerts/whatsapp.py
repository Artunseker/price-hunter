import logging
import urllib.parse
import urllib.request
from typing import Optional

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import WHATSAPP_PHONE, WHATSAPP_API_KEY

logger = logging.getLogger(__name__)

CALLMEBOT_URL = "https://api.callmebot.com/whatsapp.php"


def send_whatsapp(
    message: str,
    phone: Optional[str] = None,
    apikey: Optional[str] = None,
) -> bool:
    _phone = (phone or WHATSAPP_PHONE or "").replace("+", "").replace(" ", "")
    _key = apikey or WHATSAPP_API_KEY

    if _key in ("", "YOUR_WHATSAPP_API_KEY_HERE", None):
        logger.warning(
            "No WhatsApp API key. Copy .env.example to .env and set "
            "WHATSAPP_PHONE and WHATSAPP_API_KEY (CallMeBot)."
        )
        print(f"\n[DEMO] WhatsApp message would be:\n{message}\n")
        return False

    if not _phone:
        logger.warning("WHATSAPP_PHONE is not set (international format, no +, e.g. 905551234567).")
        print(f"\n[DEMO] WhatsApp message would be:\n{message}\n")
        return False

    qs = urllib.parse.urlencode(
        {"phone": _phone, "text": message, "apikey": _key},
        encoding="utf-8",
    )
    url = f"{CALLMEBOT_URL}?{qs}"

    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="replace").lower()
        if "error" in body:
            logger.error(f"CallMeBot response: {body[:200]}")
            return False
        logger.info("WhatsApp message sent.")
        return True
    except Exception as exc:
        logger.error(f"WhatsApp send error: {exc}")
        return False


def build_price_drop_message(
    product_name: str,
    current_price: float,
    threshold: float,
    currency: str = "TRY",
    url: str = "",
) -> str:
    saving = threshold - current_price
    lines = [
        "🎯 *Price drop — at or below your target*",
        "",
        f"📦 Product: {product_name}",
        f"💰 Current: {current_price:,.2f} {currency}",
        f"🎯 Your target: {threshold:,.2f} {currency}",
        f"✅ Difference: {saving:,.2f} {currency}",
    ]
    if url:
        lines.append(f"🔗 {url}")
    return "\n".join(lines)


def build_back_in_stock_message(
    product_name: str, price: float, currency: str, url: str
) -> str:
    lines = [
        "📦 *Back in stock*",
        "",
        f"🛒 Product: {product_name}",
        f"💰 Price: {price:,.2f} {currency}",
    ]
    if url:
        lines.append(f"🔗 {url}")
    return "\n".join(lines)
