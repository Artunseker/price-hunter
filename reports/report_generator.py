import base64
import logging
from datetime import datetime
from pathlib import Path

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import OUTPUT_DIR, CHARTS_DIR
from database.db import get_all_products, get_price_history
from analysis.price_chart import plot_price_history, plot_price_comparison

logger = logging.getLogger(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Price Hunter — report</title>
<style>
  :root{{
    --bg:#0f0f1a;--card:#1a1a2e;--card2:#16213e;--text:#e8e8f0;--muted:#8888aa;
    --accent:#6c63ff;--green:#43c6ac;--red:#ff6584;--gold:#ffd200;--border:#2a2a4a;
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh}}
  header{{background:linear-gradient(135deg,#6c63ff,#43c6ac);padding:2.5rem 2rem;color:#fff}}
  header h1{{font-size:2.4rem;font-weight:800;letter-spacing:-1px}}
  header p{{margin-top:.5rem;opacity:.9;font-size:1rem}}
  .container{{max-width:1200px;margin:0 auto;padding:2rem}}
  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem;margin-bottom:2rem}}
  .stat-card{{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.2rem;text-align:center}}
  .stat-card .value{{font-size:2rem;font-weight:800;color:var(--accent)}}
  .stat-card .label{{font-size:.8rem;color:var(--muted);margin-top:.25rem;text-transform:uppercase;letter-spacing:1px}}
  .section-title{{font-size:1.3rem;font-weight:700;margin:2rem 0 1rem;color:var(--accent);display:flex;align-items:center;gap:.5rem}}
  .product-card{{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:1.5rem;margin-bottom:1.5rem}}
  .product-header{{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:1rem}}
  .product-name{{font-size:1.15rem;font-weight:700}}
  .badge{{padding:.3rem .8rem;border-radius:99px;font-size:.75rem;font-weight:700;text-transform:uppercase}}
  .badge-green{{background:rgba(67,198,172,.2);color:var(--green);border:1px solid var(--green)}}
  .badge-red{{background:rgba(255,101,132,.2);color:var(--red);border:1px solid var(--red)}}
  .badge-gold{{background:rgba(255,210,0,.15);color:var(--gold);border:1px solid var(--gold)}}
  .price-info{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.8rem;margin:1rem 0}}
  .price-box{{background:var(--card2);border-radius:12px;padding:.8rem;text-align:center}}
  .price-box .p-val{{font-size:1.4rem;font-weight:800}}
  .price-box .p-lbl{{font-size:.7rem;color:var(--muted);text-transform:uppercase}}
  .chart-img{{width:100%;border-radius:12px;margin-top:1rem;border:1px solid var(--border)}}
  table{{width:100%;border-collapse:collapse;background:var(--card);border-radius:12px;overflow:hidden;margin-top:1rem}}
  th{{background:var(--card2);padding:.75rem 1rem;text-align:left;font-size:.8rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px}}
  td{{padding:.7rem 1rem;border-top:1px solid var(--border);font-size:.9rem}}
  tr:hover td{{background:rgba(108,99,255,.05)}}
  .url-link{{color:var(--accent);text-decoration:none}}
  .url-link:hover{{text-decoration:underline}}
  footer{{text-align:center;padding:2rem;color:var(--muted);font-size:.85rem;border-top:1px solid var(--border);margin-top:2rem}}
</style>
</head>
<body>
<header>
  <h1>Price Hunter</h1>
  <p>Price tracking report • {generated_at}</p>
</header>
<div class="container">
  <div class="stats">
    <div class="stat-card"><div class="value">{total_products}</div><div class="label">Watched products</div></div>
    <div class="stat-card"><div class="value" style="color:var(--green)">{opportunity_count}</div><div class="label">At target</div></div>
    <div class="stat-card"><div class="value" style="color:var(--gold)">{total_checks}</div><div class="label">Total checks</div></div>
    <div class="stat-card"><div class="value" style="color:var(--red)">{out_of_stock}</div><div class="label">Out of stock</div></div>
  </div>

  {comparison_chart}

  <div class="section-title">📦 Products</div>
  {products_html}

  <div class="section-title">📜 Price history</div>
  <table>
    <thead><tr><th>Product</th><th>Price</th><th>Stock</th><th>Date</th></tr></thead>
    <tbody>{history_rows}</tbody>
  </table>
</div>
<footer>Price Hunter</footer>
</body>
</html>"""


def _img_tag(path: Path) -> str:
    if not path or not path.exists():
        return ""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f'<img class="chart-img" src="data:image/png;base64,{b64}" alt="chart">'


def generate_report() -> Path:
    products = get_all_products()
    out_path = OUTPUT_DIR / "report.html"

    opportunity_count = 0
    out_of_stock      = 0
    total_checks      = 0
    products_html_parts = []
    all_history_rows    = []
    comparison_data     = []

    for product in products:
        history = get_price_history(product.id)
        total_checks += len(history)
        latest = history[-1] if history else None

        current_price = latest.price    if latest else None
        in_stock      = latest.in_stock if latest else True

        if not in_stock:
            out_of_stock += 1

        is_opportunity = current_price is not None and current_price <= product.threshold and in_stock
        if is_opportunity:
            opportunity_count += 1

        chart_path = plot_price_history(product.id, product.name, product.threshold, history)
        chart_html = _img_tag(chart_path) if chart_path else ""

        price_change_html = ""
        if len(history) >= 2:
            delta = history[-1].price - history[-2].price
            color = "var(--red)" if delta > 0 else "var(--green)"
            arrow = "▲" if delta > 0 else "▼"
            price_change_html = f'<span style="color:{color}">{arrow} {abs(delta):,.2f}</span>'

        badge = (
            '<span class="badge badge-gold">🎯 At target</span>' if is_opportunity
            else ('<span class="badge badge-red">❌ Out of stock</span>' if not in_stock
                  else '<span class="badge badge-green">✅ Watching</span>')
        )

        products_html_parts.append(f"""
        <div class="product-card">
          <div class="product-header">
            <div class="product-name">{product.name}</div>
            {badge}
          </div>
          <div class="price-info">
            <div class="price-box">
              <div class="p-val" style="color:{'var(--gold)' if is_opportunity else 'var(--text)'}">
                {f'{current_price:,.2f}' if current_price else '—'}
              </div>
              <div class="p-lbl">Current price {price_change_html}</div>
            </div>
            <div class="price-box">
              <div class="p-val" style="color:var(--muted)">{product.threshold:,.2f}</div>
              <div class="p-lbl">Target</div>
            </div>
            <div class="price-box">
              <div class="p-val" style="color:var(--accent)">{len(history)}</div>
              <div class="p-lbl">Checks</div>
            </div>
          </div>
          <div><a class="url-link" href="{product.url}" target="_blank">🔗 Product page</a></div>
          {chart_html}
        </div>""")

        if current_price:
            comparison_data.append({
                "name": product.name, "price": current_price, "threshold": product.threshold
            })

        for h in reversed(history[-20:]):
            stock_icon = "✅" if h.in_stock else "❌"
            all_history_rows.append(
                f"<tr><td>{product.name}</td><td>{h.price:,.2f}</td>"
                f"<td>{stock_icon}</td><td>{h.recorded_at.strftime('%d.%m.%Y %H:%M')}</td></tr>"
            )

    comp_chart_html = ""
    if comparison_data:
        cp = plot_price_comparison(comparison_data)
        comp_chart_html = f'<div class="section-title">📊 Price vs target</div>{_img_tag(cp)}'

    html = HTML_TEMPLATE.format(
        generated_at     = datetime.now().strftime("%d.%m.%Y %H:%M"),
        total_products   = len(products),
        opportunity_count= opportunity_count,
        total_checks     = total_checks,
        out_of_stock     = out_of_stock,
        comparison_chart = comp_chart_html,
        products_html    = "\n".join(products_html_parts) or "<p style='color:var(--muted)'>No products yet.</p>",
        history_rows     = "\n".join(all_history_rows) or "<tr><td colspan='4' style='text-align:center;color:var(--muted)'>No history</td></tr>",
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info(f"Report written: {out_path}")
    return out_path
