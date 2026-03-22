import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import CHARTS_DIR, CHART_BG, CHART_FG, CHART_COLORS

logger = logging.getLogger(__name__)


def _apply_theme(fig, ax):
    fig.patch.set_facecolor(CHART_BG)
    ax.set_facecolor(CHART_BG)
    ax.tick_params(colors=CHART_FG, labelsize=10)
    ax.xaxis.label.set_color(CHART_FG)
    ax.yaxis.label.set_color(CHART_FG)
    ax.title.set_color(CHART_FG)
    for spine in ax.spines.values():
        spine.set_edgecolor("#333355")
    ax.grid(color="#333355", linestyle="--", linewidth=0.6, alpha=0.6)


def plot_price_history(product_id: int, product_name: str,
                       threshold: float, price_records) -> Optional[Path]:
    if not price_records:
        return None

    dates  = [r.recorded_at for r in price_records]
    prices = [r.price for r in price_records]

    fig, ax = plt.subplots(figsize=(10, 5))
    _apply_theme(fig, ax)

    ax.plot(dates, prices, color=CHART_COLORS[0], linewidth=2.5,
            marker="o", markersize=5, label="Fiyat")
    ax.axhline(y=threshold, color=CHART_COLORS[1], linewidth=1.8,
               linestyle="--", label=f"Eşik: {threshold:,.0f}")

    ax.fill_between(dates, prices, threshold,
                    where=[p < threshold for p in prices],
                    color=CHART_COLORS[2], alpha=0.25, label="Fırsat Bölgesi")

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%H:%M"))
    fig.autofmt_xdate()

    ax.set_title(f"Fiyat Geçmişi – {product_name}", fontsize=14, pad=15)
    ax.set_ylabel("Fiyat")
    legend = ax.legend(facecolor="#333355", edgecolor="#555577", labelcolor=CHART_FG)

    out = CHARTS_DIR / f"product_{product_id}_history.png"
    plt.tight_layout()
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Grafik kaydedildi: {out}")
    return out


def plot_price_comparison(products_data: list[dict]) -> Optional[Path]:
    if not products_data:
        return None

    df = pd.DataFrame(products_data)
    names     = [n[:25] for n in df["name"]]
    prices    = df["price"]
    thresholds= df["threshold"]

    x = range(len(names))
    fig, ax = plt.subplots(figsize=(max(8, len(names) * 1.4), 6))
    _apply_theme(fig, ax)

    bars = ax.bar([i - 0.2 for i in x], prices,    0.38, label="Güncel Fiyat",  color=CHART_COLORS[0])
    ax.bar(       [i + 0.2 for i in x], thresholds, 0.38, label="Hedef Eşik",    color=CHART_COLORS[1])

    for i, (p, t) in enumerate(zip(prices, thresholds)):
        if p < t:
            ax.annotate("🎯 FIRSAT!", (i - 0.2, p + (max(prices) * 0.01)),
                        ha="center", color=CHART_COLORS[2], fontsize=9, fontweight="bold")

    ax.set_xticks(list(x))
    ax.set_xticklabels(names, rotation=20, ha="right")
    ax.set_title("Ürün Fiyatı vs Hedef Eşik Karşılaştırması", fontsize=14, pad=15)
    ax.set_ylabel("Fiyat")
    ax.legend(facecolor="#333355", edgecolor="#555577", labelcolor=CHART_FG)

    out = CHARTS_DIR / "price_comparison.png"
    plt.tight_layout()
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out
