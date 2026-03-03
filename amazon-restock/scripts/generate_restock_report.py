#!/usr/bin/env python3
"""
Generate Amazon FBA Restock Report

Analyzes current stock from FBA reports, fetches sales data from database,
queries existing purchase orders from Feishu Bitable, and generates a
comprehensive restock plan in markdown format.
"""

import polars as pl
from pathlib import Path
from datetime import date, datetime
import os
import sys
import json
import urllib.request
import urllib.error

sys.path.insert(0, str(Path(__file__).parent))
from calculate_restock import calculate_restock, RestockConfig

STOCK_REPORT_DIR = Path(
    "/Users/terryshen/Development/postgres/ods_data/amazon_ops_fba_stock_report"
)
OUTPUT_DIR = Path(__file__).parent.parent / "outputs"

FEISHU_BASE_URL = "https://open.feishu.cn/open-apis"


def get_feishu_bitable_config():
    """Get Feishu Bitable configuration from environment variables."""
    app_token = os.getenv("FEISHU_BITABLE_APP_TOKEN")
    if not app_token:
        raise ValueError("FEISHU_BITABLE_APP_TOKEN environment variable is required")

    return {
        "app_token": app_token,
        "purchase_order_table_id": os.getenv(
            "FEISHU_BITABLE_PURCHASE_ORDER_TABLE_ID", "tbl6sHazL0O6vmzY"
        ),
        "product_table_id": os.getenv(
            "FEISHU_BITABLE_PRODUCT_TABLE_ID", "tblRHRkEweCEvNY0"
        ),
    }


FEISHU_BITABLE_CONFIG = None  # Will be loaded dynamically

DEFAULT_CONFIG = RestockConfig(
    target_coverage_days=90,
    growth_factor=0.0,
    holiday_days=0,
    production_days=25,
    shipment_days=45,
    safety_days=15,
)


def get_feishu_access_token() -> str:
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")

    if not app_id or not app_secret:
        return None

    url = f"{FEISHU_BASE_URL}/auth/v3/tenant_access_token/internal"
    data = json.dumps({"app_id": app_id, "app_secret": app_secret}).encode("utf-8")

    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode("utf-8"))
        if result.get("code") == 0:
            return result.get("tenant_access_token")
    return None


def get_user_access_token() -> str:
    return os.getenv("FEISHU_USER_ACCESS_TOKEN")


def feishu_api_request(
    endpoint: str, body: dict = None, access_token: str = None
) -> dict:
    url = f"{FEISHU_BASE_URL}{endpoint}"
    headers = {
        "Content-Type": "application/json",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    if body:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    else:
        req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        return {"code": e.code, "msg": error_body}


def get_product_sku_mapping(access_token: str) -> dict:
    config = get_feishu_bitable_config()
    app_token = config["app_token"]
    table_id = config["product_table_id"]

    endpoint = f"/bitable/v1/apps/{app_token}/tables/{table_id}/records/search"
    body = {"field_names": ["SKU"], "page_size": 500}

    result = feishu_api_request(endpoint, body, access_token)

    sku_to_record_id = {}
    if result.get("code") == 0:
        for item in result.get("data", {}).get("items", []):
            record_id = item.get("record_id")
            fields = item.get("fields", {})
            sku_value = fields.get("SKU", [])
            if sku_value and isinstance(sku_value, list) and len(sku_value) > 0:
                sku_text = (
                    sku_value[0].get("text", "")
                    if isinstance(sku_value[0], dict)
                    else str(sku_value[0])
                )
                if sku_text:
                    sku_to_record_id[sku_text] = record_id

    return sku_to_record_id


def get_recent_purchase_orders(access_token: str) -> dict:
    config = get_feishu_bitable_config()
    app_token = config["app_token"]
    table_id = config["purchase_order_table_id"]

    endpoint = f"/bitable/v1/apps/{app_token}/tables/{table_id}/records/search"
    body = {
        "field_names": ["商品", "SKU", "申购日期", "申购数量", "是否已下单"],
        "page_size": 500,
        "sort": [{"field_name": "申购日期", "desc": True}],
    }

    result = feishu_api_request(endpoint, body, access_token)

    sku_to_po = {}
    if result.get("code") == 0:
        for item in result.get("data", {}).get("items", []):
            fields = item.get("fields", {})

            sku_value = fields.get("SKU", [])
            if not sku_value:
                continue
            sku_text = (
                sku_value[0].get("text", "")
                if isinstance(sku_value[0], dict)
                else str(sku_value[0])
            )
            if not sku_text:
                continue

            if sku_text in sku_to_po:
                continue

            order_date = fields.get("申购日期", 0)
            order_qty = fields.get("申购数量", 0)
            is_ordered = fields.get("是否已下单", False)

            if order_date:
                date_str = datetime.fromtimestamp(order_date / 1000).strftime(
                    "%Y-%m-%d"
                )
            else:
                date_str = ""

            sku_to_po[sku_text] = {
                "order_qty": int(order_qty) if order_qty else 0,
                "order_date": date_str,
                "is_ordered": is_ordered,
            }

    return sku_to_po


def get_most_recent_stock_report() -> Path:
    files = list(STOCK_REPORT_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {STOCK_REPORT_DIR}")
    return max(files, key=lambda f: f.stat().st_mtime)


def read_stock_data(csv_path: Path) -> pl.DataFrame:
    df = pl.read_csv(csv_path, encoding="utf8-lossy")
    df = df.select(
        [
            pl.col("sku").alias("sku"),
            pl.col("afn-total-quantity").alias("current_stock"),
        ]
    )
    df = df.filter(pl.col("sku").is_not_null() & (pl.col("current_stock") > 0))
    return df


def get_sales_data_from_db() -> pl.DataFrame:
    import psycopg

    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    conn_string = f"host={db_host} port={db_port} dbname={db_name} user={db_user}"
    if db_password:
        conn_string += f" password={db_password}"

    query = """
    WITH recent_orders AS (
        SELECT
            sku,
            quantity,
            DATE(purchase_date_pdt) as order_date
        FROM dw_jms_ods.s_trd_orders_df
        WHERE purchase_date_pdt >= CURRENT_DATE - INTERVAL '7 days'
          AND order_status = 'Shipped'
    ),
    sku_metrics AS (
        SELECT
            sku,
            SUM(quantity) AS total_quantity,
            COUNT(DISTINCT order_date) AS days_with_orders
        FROM recent_orders
        GROUP BY sku
    )
    SELECT
        sku,
        ROUND(total_quantity::numeric / 7, 2) AS avg_daily_qty
    FROM sku_metrics
    ORDER BY sku;
    """

    with psycopg.connect(conn_string) as conn:
        result = conn.execute(query)
        rows = result.fetchall()

    return pl.DataFrame(
        {
            "sku": [row[0] for row in rows],
            "avg_daily_qty": [float(row[1]) for row in rows],
        }
    )


def generate_markdown_report(
    results: list[dict], config: RestockConfig, holiday_info: str, output_path: Path
) -> None:
    today = date.today().strftime("%Y-%m-%d")

    urgent_items = [r for r in results if r["urgency"] in ["CRITICAL", "HIGH"]]
    critical = [r for r in results if r["urgency"] == "CRITICAL"]
    high = [r for r in results if r["urgency"] == "HIGH"]
    medium = [r for r in results if r["urgency"] == "MEDIUM"]
    ok = [r for r in results if r["urgency"] == "OK"]

    stockout_items = [r for r in results if r["stockout_days"] > 0]
    total_stockout_days = sum(r["stockout_days"] for r in stockout_items)

    lines = [
        f"# Amazon FBA Restock Report - {today}",
        "",
        "## Summary",
        "",
        f"- **Total SKUs analyzed**: {len(results)}",
        f"- **Urgent items (CRITICAL + HIGH)**: {len(urgent_items)}",
        f"- **Items requiring immediate action**: {len([r for r in results if r['order_immediately']])}",
        f"- **SKUs with stockout risk**: {len(stockout_items)}",
        f"- **Total stockout days**: {total_stockout_days} days",
        "",
        "## Configuration",
        "",
        f"- **Target Coverage (after stock arrives)**: {config.target_coverage_days} days",
        f"- **Lead Time** (Holiday + Production + Shipment): {config.lead_time_days} days",
        f"- **Safety Stock**: {config.safety_days} days",
        "",
        "## Calculation Logic",
        "",
        "Order quantity is calculated so that **when stock arrives at FBA** (after lead time),",
        "the inventory supports the target coverage period (90 days).",
        "",
        "**Important**: If stock runs out during lead time, those sales are LOST (not recoverable).",
        "",
        "```",
        "Stock After Lead Time = Current Stock - (Daily Sales × Lead Time)",
        "Stockout Days = max(0, Lead Time - Days of Stock Remaining)",
        "Order Qty = (Daily Sales × 90) - Stock After Lead Time",
        "```",
        "",
        "## Holiday Buffer",
        "",
        holiday_info if holiday_info else "*No holiday buffer applied*",
        "",
        "## Stockout Risk Items",
        "",
    ]

    if stockout_items:
        sorted_stockout = sorted(stockout_items, key=lambda x: -x["stockout_days"])
        lines.extend(
            [
                "| SKU | Stock | Daily Sales | Days Left | Stockout Days | Order Qty | Last PO Date | Last PO Qty |",
                "|-----|-------|-------------|-----------|---------------|-----------|--------------|-------------|",
            ]
        )
        for r in sorted_stockout:
            days_str = (
                f"{r['days_stock_remaining']:.1f}"
                if r["days_stock_remaining"] != float("inf")
                else "∞"
            )
            po_date = r.get("last_po_date", "-")
            po_qty = r.get("last_po_qty", "-")
            lines.append(
                f"| {r['sku']} | {r['current_stock']} | {r['daily_sales']:.2f} | "
                f"{days_str} | **{r['stockout_days']}** | {r['recommended_order_qty']:.0f} | {po_date} | {po_qty} |"
            )
    else:
        lines.append("*No stockout risk items*")

    lines.extend(
        [
            "",
            "## Urgent Items (sorted by days remaining)",
            "",
        ]
    )

    if urgent_items:
        sorted_urgent = sorted(urgent_items, key=lambda x: x["days_stock_remaining"])
        lines.extend(
            [
                "| SKU | Stock | Daily Sales | Days Left | Stockout | ROP | Order Qty | Last PO | Urgency |",
                "|-----|-------|-------------|-----------|----------|-----|-----------|---------|---------|",
            ]
        )
        for r in sorted_urgent[:20]:
            days_str = (
                f"{r['days_stock_remaining']:.1f}"
                if r["days_stock_remaining"] != float("inf")
                else "∞"
            )
            stockout_str = (
                f"**{r['stockout_days']}**" if r["stockout_days"] > 0 else "0"
            )
            po_date = r.get("last_po_date", "-")
            po_qty = r.get("last_po_qty", 0)
            po_info = f"{po_date} ({po_qty})" if po_date != "-" else "-"
            lines.append(
                f"| {r['sku']} | {r['current_stock']} | {r['daily_sales']:.2f} | "
                f"{days_str} | {stockout_str} | {r['reorder_point']:.0f} | {r['recommended_order_qty']:.0f} | {po_info} | {r['urgency']} |"
            )
    else:
        lines.append("*No urgent items*")

    lines.append("")

    def add_section(title: str, items: list[dict], emoji: str):
        lines.extend(["", f"## {emoji} {title}", ""])
        if not items:
            lines.append("*None*")
            return

        for r in sorted(items, key=lambda x: x["days_stock_remaining"]):
            days_str = (
                f"{r['days_stock_remaining']:.1f}"
                if r["days_stock_remaining"] != float("inf")
                else "∞"
            )
            stock_after = r["stock_after_lead_time"]
            final_stock = max(0, stock_after) + r["recommended_order_qty"]
            po_date = r.get("last_po_date", "-")
            po_qty = r.get("last_po_qty", 0)
            lines.extend(
                [
                    f"### {r['sku']}",
                    f"- Current Stock: {r['current_stock']}",
                    f"- Daily Sales: {r['daily_sales']:.2f}",
                    f"- Days Remaining: {days_str}",
                ]
            )
            if r["stockout_days"] > 0:
                lines.append(
                    f"- ⚠️ **Stockout Days: {r['stockout_days']}** (lost sales)"
                )
            lines.extend(
                [
                    f"- Stock After Lead Time: {stock_after:.0f}",
                    f"- Reorder Point (ROP): {r['reorder_point']:.0f}",
                    f"- Recommended Order Quantity: **{r['recommended_order_qty']:.0f}**",
                    f"- Stock After Arrival: {final_stock:.0f} (90 days coverage)",
                ]
            )
            if po_date != "-":
                lines.append(f"- Last Purchase Order: {po_date}, Qty: {po_qty}")
            lines.append("")

    add_section("CRITICAL", critical, "🔴")
    add_section("HIGH", high, "🟡")
    add_section("MEDIUM", medium, "🟢")
    add_section("OK", ok, "✅")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines))


def main():
    holiday_info = ""
    config = DEFAULT_CONFIG

    print("📦 Amazon FBA Restock Report Generator")
    print("=" * 60)

    print("\n📂 Finding most recent stock report...")
    stock_report_path = get_most_recent_stock_report()
    print(f"   Using: {stock_report_path.name}")

    print("\n📊 Reading stock data...")
    stock_df = read_stock_data(stock_report_path)
    print(f"   Found {len(stock_df)} SKUs with stock")

    print("\n📈 Fetching 7-day moving average sales from database...")
    try:
        sales_df = get_sales_data_from_db()
        print(f"   Found sales data for {len(sales_df)} SKUs")
    except Exception as e:
        print(f"   ❌ Error fetching sales data: {e}")
        print("   Please ensure database environment variables are set:")
        print("   DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD")
        sys.exit(1)

    purchase_orders = {}
    print("\n📋 Fetching purchase orders from Feishu...")
    access_token = get_user_access_token() or get_feishu_access_token()
    if access_token:
        try:
            purchase_orders = get_recent_purchase_orders(access_token)
            print(f"   Found purchase orders for {len(purchase_orders)} SKUs")
        except Exception as e:
            print(f"   ⚠️  Could not fetch purchase orders: {e}")
    else:
        print("   ⚠️  Feishu credentials not set, skipping purchase order lookup")

    print("\n🔄 Merging stock and sales data...")
    combined_df = stock_df.join(sales_df, on="sku", how="inner")
    print(f"   {len(combined_df)} SKUs with both stock and sales data")

    print(f"\n⚙️  Calculating restock quantities...")
    print(f"   Target Coverage (after arrival): {config.target_coverage_days} days")
    print(f"   Lead Time: {config.lead_time_days} days")
    print(f"   Safety Stock: {config.safety_days} days")

    results = []
    for row in combined_df.iter_rows(named=True):
        result_obj = calculate_restock(
            sku=row["sku"],
            current_stock=int(row["current_stock"]),
            daily_sales=row["avg_daily_qty"],
            config=config,
        )

        po_info = purchase_orders.get(row["sku"], {})

        results.append(
            {
                "sku": row["sku"],
                "current_stock": int(row["current_stock"]),
                "daily_sales": row["avg_daily_qty"],
                "days_stock_remaining": result_obj.days_of_stock_remaining,
                "stock_after_lead_time": result_obj.stock_after_lead_time,
                "stockout_days": result_obj.stockout_days,
                "reorder_point": result_obj.reorder_point,
                "recommended_order_qty": result_obj.recommended_order_qty,
                "urgency": result_obj.urgency_level,
                "order_immediately": result_obj.order_immediately,
                "last_po_date": po_info.get("order_date", "-"),
                "last_po_qty": po_info.get("order_qty", 0),
                "last_po_ordered": po_info.get("is_ordered", False),
            }
        )

    today = date.today().strftime("%Y-%m-%d")
    output_path = OUTPUT_DIR / f"restock_{today}.md"

    print(f"\n📝 Generating report...")
    generate_markdown_report(results, config, holiday_info, output_path)

    print(f"\n✅ Report saved to: {output_path}")

    urgent_count = len([r for r in results if r["urgency"] in ["CRITICAL", "HIGH"]])
    stockout_count = len([r for r in results if r["stockout_days"] > 0])
    total_stockout = sum(r["stockout_days"] for r in results)

    print(f"\n📊 Summary:")
    print(f"   Total SKUs: {len(results)}")
    print(f"   Urgent items: {urgent_count}")
    print(f"   SKUs with stockout risk: {stockout_count}")
    print(f"   Total stockout days: {total_stockout}")

    urgency_counts = {}
    for r in results:
        urgency_counts[r["urgency"]] = urgency_counts.get(r["urgency"], 0) + 1
    print("\n   Urgency breakdown:")
    for level in ["CRITICAL", "HIGH", "MEDIUM", "OK"]:
        if level in urgency_counts:
            print(f"      {level}: {urgency_counts[level]}")


if __name__ == "__main__":
    main()
