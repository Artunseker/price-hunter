import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = f"sqlite:///{BASE_DIR / 'data' / 'tracker.db'}"

DATA_DIR    = BASE_DIR / "data"
OUTPUT_DIR  = BASE_DIR / "output"
CHARTS_DIR  = OUTPUT_DIR / "charts"

for d in [DATA_DIR, OUTPUT_DIR, CHARTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

REQUEST_DELAY_MIN = 2
REQUEST_DELAY_MAX = 5
MAX_RETRIES       = 3
RETRY_WAIT        = 5

CHECK_INTERVAL_MINUTES = 30

WHATSAPP_PHONE = os.getenv("WHATSAPP_PHONE", "")
WHATSAPP_API_KEY = os.getenv("WHATSAPP_API_KEY", "YOUR_WHATSAPP_API_KEY_HERE")

DEFAULT_HEADERS = {
    "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate",
    "Connection":      "keep-alive",
    "DNT":             "1",
}

CHART_COLORS = ["#6C63FF", "#FF6584", "#43C6AC", "#F7971E", "#FFD200"]
CHART_BG     = "#1E1E2E"
CHART_FG     = "#CDD6F4"
