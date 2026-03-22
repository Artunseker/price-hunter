# Price Hunter

CLI tool to watch product URLs across several shops, store price history in SQLite, and optionally send **WhatsApp** alerts when the price is at or below your target (via [CallMeBot](https://www.callmebot.com/blog/free-api-whatsapp-messages/)).

**Stack:** Python, BeautifulSoup, SQLAlchemy, APScheduler, matplotlib, Typer, Rich.

## Setup

```bash
cd firsat-avcisi
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # optional: WhatsApp
```

### WhatsApp (optional)

1. Follow CallMeBot’s steps to get an **apikey**.
2. In `.env`:

```env
WHATSAPP_PHONE=905551234567
WHATSAPP_API_KEY=your_key_here
```

Use international format **without** `+`. If `.env` is missing or keys are empty, alerts are printed to the terminal instead (“demo” mode).

## Usage

```bash
python main.py --help

python main.py demo
python main.py init
python main.py add --url "https://..." --name "Item" --threshold 99.99
python main.py list
python main.py check
python main.py start          # scheduled checks (every 30 min)
python main.py report
python main.py remove 1
```

Demo URLs use [books.toscrape.com](https://books.toscrape.com).

## Layout

- `scraper/` — site-specific and generic scrapers  
- `database/` — models + SQLite access  
- `alerts/whatsapp.py` — CallMeBot HTTP API  
- `reports/` — HTML report + charts  
- `scheduler.py` — APScheduler loop  

## Note

Respect each site’s terms and `robots.txt`. This project is for learning and personal use.
