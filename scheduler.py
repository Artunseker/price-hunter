import logging
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from rich.console import Console

from config import CHECK_INTERVAL_MINUTES
from database.db import init_db, get_active_products, record_price, log_alert
from scraper.generic_scraper import get_scraper
from alerts.whatsapp import send_whatsapp, build_price_drop_message, build_back_in_stock_message

logger = logging.getLogger(__name__)
console = Console()

_prev_stock: dict[int, bool] = {}


def check_prices():
    products = get_active_products()
    if not products:
        console.print("[yellow]No active products to watch.[/yellow]")
        return

    console.rule(f"[bold cyan]Price check — {len(products)} product(s)[/bold cyan]")

    for product in products:
        console.print(f"  🔍 Checking: [bold]{product.name}[/bold]")

        scraper = get_scraper(product.url)
        result = scraper.get_price(product.url)

        if result is None:
            console.print("  [red]✗ Could not read price.[/red]")
            continue

        price = result["price"]
        in_stock = result["in_stock"]
        currency = result["currency"]

        record_price(product.id, price, in_stock)

        console.print(
            f"  💰 Price: [bold green]{price:,.2f} {currency}[/bold green]  "
            f"Target: {product.threshold:,.2f}  "
            f"Stock: {'✅' if in_stock else '❌'}"
        )

        if price <= product.threshold and in_stock:
            msg = build_price_drop_message(
                product.name, price, product.threshold, currency, product.url
            )
            send_whatsapp(msg)
            log_alert(product.id, price, product.threshold, msg)
            console.print("  [bold green]WhatsApp notification sent.[/bold green]")

        prev_in_stock = _prev_stock.get(product.id, True)
        if in_stock and not prev_in_stock:
            msg = build_back_in_stock_message(product.name, price, currency, product.url)
            send_whatsapp(msg)
            log_alert(product.id, price, product.threshold, msg)
            console.print("  [bold blue]Back-in-stock notification sent.[/bold blue]")

        _prev_stock[product.id] = in_stock

    console.print()


def start_scheduler():
    init_db()
    check_prices()

    scheduler = BlockingScheduler(timezone="Europe/Istanbul")
    scheduler.add_job(
        check_prices,
        trigger=IntervalTrigger(minutes=CHECK_INTERVAL_MINUTES),
        id="price_check",
        max_instances=1,
        replace_existing=True,
    )
    console.print(
        f"\n[bold green]Scheduler started — checking every "
        f"{CHECK_INTERVAL_MINUTES} minutes.[/bold green]"
    )
    console.print("[dim]Ctrl+C to stop[/dim]\n")

    try:
        scheduler.start()
    except KeyboardInterrupt:
        console.print("\n[yellow]Scheduler stopped.[/yellow]")
        scheduler.shutdown()
