import sys
import os
import logging
import subprocess
from urllib.parse import urlparse

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

sys.path.insert(0, os.path.dirname(__file__))
logging.basicConfig(level=logging.WARNING, format="%(levelname)s – %(message)s")

from database.db import (
    init_db, add_product, get_all_products, remove_product,
    record_price, get_price_history
)
from scraper.generic_scraper import get_scraper
from alerts.whatsapp import send_whatsapp, build_price_drop_message
from reports.report_generator import generate_report

app = typer.Typer(
    help="Price Hunter — multi-site price tracking with optional WhatsApp alerts.",
    add_completion=False,
)
console = Console()


@app.callback(invoke_without_command=True)
def main_callback(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        console.print(
            "Price Hunter — track prices, get WhatsApp alerts when they hit your target.\n"
            "Run [cyan]python main.py --help[/cyan] for commands.\n"
        )


@app.command("init")
def cmd_init():
    """Create database tables."""
    init_db()
    console.print("[bold green]Database ready.[/bold green]")


@app.command("add")
def cmd_add_product(
    url: str = typer.Option(..., "--url", "-u", help="Product page URL"),
    name: str = typer.Option(..., "--name", "-n", help="Display name"),
    threshold: float = typer.Option(..., "--threshold", "-t", help="Target price (alert when at or below)"),
):
    """Add a product to the watch list."""
    init_db()
    domain = urlparse(url).netloc.lower()
    site = (
        "amazon" if "amazon" in domain else
        "trendyol" if "trendyol" in domain else
        "hepsiburada" if "hepsiburada" in domain else
        "demo" if "toscrape" in domain else
        "generic"
    )
    add_product(name=name, url=url, threshold=threshold, site=site)
    console.print(Panel(
        f"[bold green]Added[/bold green]\n\n"
        f"  Name : [bold]{name}[/bold]\n"
        f"  Site : {site}\n"
        f"  Target: {threshold:,.2f}\n"
        f"  URL  : [dim]{url[:70]}[/dim]",
        title="Price Hunter",
        border_style="green",
    ))


@app.command("list")
def cmd_list():
    """List watched products."""
    init_db()
    products = get_all_products()
    if not products:
        console.print("[yellow]No products yet.[/yellow]")
        return

    table = Table(title="Watch list", border_style="bright_blue", show_lines=True)
    table.add_column("ID", style="dim", width=4)
    table.add_column("Product", style="bold", min_width=20)
    table.add_column("Target", style="cyan", justify="right")
    table.add_column("Current", style="green", justify="right")
    table.add_column("Stock", justify="center")
    table.add_column("Site", style="magenta")
    table.add_column("Status", justify="center")

    for p in products:
        history = get_price_history(p.id)
        latest = history[-1] if history else None
        price_str = f"{latest.price:,.2f}" if latest else "—"
        stock_str = "✅" if (latest and latest.in_stock) else "❌"
        is_opp = latest and latest.price <= p.threshold and latest.in_stock
        status = (
            "🎯 Deal!" if is_opp else
            ("No stock" if latest and not latest.in_stock else "Watching")
        )
        table.add_row(
            str(p.id), p.name, f"{p.threshold:,.2f}", price_str, stock_str,
            p.site or "—", status,
        )

    console.print(table)


@app.command("remove")
def cmd_remove(product_id: int = typer.Argument(..., help="Product ID to remove")):
    """Remove a product from the watch list."""
    init_db()
    if remove_product(product_id):
        console.print(f"[green]Removed product #{product_id}.[/green]")
    else:
        console.print(f"[red]Product #{product_id} not found.[/red]")


@app.command("check")
def cmd_check():
    """Fetch current prices once for all products."""
    init_db()
    products = get_all_products()
    if not products:
        console.print("[yellow]No products to check.[/yellow]")
        return

    console.rule("[bold cyan]Price check[/bold cyan]")
    for product in products:
        with Progress(
            SpinnerColumn(),
            TextColumn(f"[cyan]{product.name}[/cyan] …"),
            transient=True,
            console=console,
        ) as prog:
            prog.add_task("fetch", total=None)
            scraper = get_scraper(product.url)
            result = scraper.get_price(product.url)

        if result is None:
            console.print(f"  [red]✗ {product.name}: could not read price[/red]")
            continue

        price = result["price"]
        in_stock = result["in_stock"]
        currency = result["currency"]

        record_price(product.id, price, in_stock)

        is_opp = price <= product.threshold and in_stock
        color = "bright_yellow" if is_opp else ("green" if in_stock else "red")
        icon = "🎯" if is_opp else ("💰" if in_stock else "❌")

        console.print(
            f"  {icon} [bold]{product.name}[/bold]  "
            f"[{color}]{price:,.2f} {currency}[/{color}]  "
            f"(target: {product.threshold:,.2f})  "
            f"{'✅' if in_stock else '❌ out of stock'}"
        )

        if is_opp:
            msg = build_price_drop_message(product.name, price, product.threshold, currency, product.url)
            send_whatsapp(msg)
            console.print("  [bold green]  WhatsApp notification sent.[/bold green]")

    console.print()


@app.command("start")
def cmd_start():
    """Run scheduled checks every 30 minutes (blocking)."""
    init_db()
    from scheduler import start_scheduler
    start_scheduler()


@app.command("report")
def cmd_report():
    """Build HTML report and open it (macOS: open)."""
    init_db()
    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]Building report…[/cyan]"),
        transient=True,
        console=console,
    ) as prog:
        prog.add_task("r", total=None)
        out = generate_report()

    console.print(f"\n[bold green]Report ready:[/bold green] [link={out}]{out}[/link]")
    try:
        subprocess.run(["open", str(out)], check=False)
    except Exception:
        pass


@app.command("demo")
def cmd_demo():
    """Add three demo products from books.toscrape.com, check prices, build report."""
    init_db()
    console.print(Panel(
        "[bold]Demo[/bold]\nAdding 3 products from books.toscrape.com.",
        border_style="cyan",
    ))

    demo_products = [
        ("A Light in the Attic",
         "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", 15.0),
        ("Tipping the Velvet",
         "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html", 10.0),
        ("Soumission",
         "https://books.toscrape.com/catalogue/soumission_998/index.html", 10.0),
    ]

    for name, url, threshold in demo_products:
        add_product(name=name, url=url, threshold=threshold, site="demo")

    console.print("[green]Demo products added.[/green]")
    console.print("\n[bold]Checking prices…[/bold]\n")
    cmd_check()
    console.print("\n[bold]Building report…[/bold]")
    cmd_report()


if __name__ == "__main__":
    app()
