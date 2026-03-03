---
name: amazon-restock
description: Calculate optimal restock quantities for Amazon FBA products. Order quantity is calculated so that when stock arrives at FBA (after lead time), the inventory supports 90 days of sales. Reports stockout days during lead time (lost sales, not recoverable). Fetches latest purchase orders from Feishu Bitable for reference. Use when user needs to determine how much inventory to order based on sales velocity, current stock levels, and lead times. Supports fetching 7-day moving average sales from PostgreSQL database (dw_jms_ods.s_trd_orders_df), reading inventory from FBA stock reports, urgency assessment, and generating markdown restock reports. Essential for inventory planning and stock management decisions.
---

# Amazon FBA Restocking Calculator

Calculates order quantity so that **when stock arrives at FBA** (after lead time), the inventory supports 90 days of sales.

**Important**: If stock runs out during lead time, those sales are LOST (not recoverable).

## Quick Start

```bash
cd ~/.claude/skills/amazon-restock/scripts

# Required: Database credentials
export DB_HOST=db.pg-duckdb.orb.local
export DB_PORT=5432
export DB_NAME=postgres
export DB_USER=postgres

# Optional: Feishu credentials for purchase order lookup
export FEISHU_APP_ID=your_app_id
export FEISHU_APP_SECRET=your_app_secret

uv run --with polars --with "psycopg[binary]" python3 generate_restock_report.py
```

Report saved to: `outputs/restock_{YYYY-MM-DD}.md`

## Calculation Logic

```
Stock After Lead Time = Current Stock - (Daily Sales × Lead Time)
Stockout Days = max(0, Lead Time - Days of Stock Remaining)
Target Inventory = Daily Sales × 90 days
Order Quantity = Target Inventory - Stock After Lead Time
```

**Key Insight**: Negative `Stock After Lead Time` = stockout. These days of sales are lost forever. The formula correctly increases order quantity to ensure 90 days coverage AFTER arrival.

## Feishu Integration

The report fetches the most recent purchase order (申购单) for each SKU from Feishu Bitable:
- **Base**: `CpohbVU8EaL9tWsK0rlcONlwnkf`
- **Table**: `tbl6sHazL0O6vmzY` (申购单管理)
- **Fields**: SKU, 申购日期, 申购数量, 是否已下单

Report columns include:
- **Last PO Date**: Date of most recent purchase order
- **Last PO Qty**: Quantity ordered

## Default Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| Target Coverage | 90 days | Inventory coverage after stock arrives |
| Production Days | 25 | Manufacturing/processing time |
| Shipment Days | 45 | Shipping to Amazon warehouse |
| Safety Days | 15 | Safety stock for ROP calculation |
| Holiday Days | 0 | Upcoming holiday period |
| **Lead Time** | 70 days | Production + Shipment + Holiday |

## Report Sections

1. **Summary** - Total SKUs, urgent items, stockout risk count
2. **Stockout Risk Items** - SKUs that will run out during lead time (with last PO info)
3. **Urgent Items** - Sorted by days remaining (with last PO info)
4. **Detailed Analysis** - By urgency level with stockout days and PO history

## Urgency Levels

| Level | Condition | Action |
|-------|-----------|--------|
| 🔴 CRITICAL | Stock ≤ 0 or stockout during lead time | Order immediately |
| 🟡 HIGH | Stock < ROP | Order immediately |
| 🟢 MEDIUM | Days remaining < 72 (80% of target) | Plan restock |
| ✅ OK | Sufficient for 90+ days | No action needed |

## Data Sources

### Stock Levels
- **Location**: `/Users/terryshen/Development/postgres/ods_data/amazon_ops_fba_stock_report/`
- **Key Column**: `afn-total-quantity`
- Uses most recent file by modification time

### Sales Data
- **Table**: `dw_jms_ods.s_trd_orders_df`
- **Metric**: 7-day moving average, `order_status = 'Shipped'` only

### Purchase Orders (Feishu)
- **Base URL**: https://bcn1tgz2hd7f.feishu.cn/base/CpohbVU8EaL9tWsK0rlcONlwnkf
- Queries most recent 申购单 by SKU

## Authentication

### Database
```bash
export DB_HOST=db.pg-duckdb.orb.local
export DB_PORT=5432
export DB_NAME=postgres
export DB_USER=postgres
```

### Feishu (Optional)
```bash
export FEISHU_APP_ID=your_app_id
export FEISHU_APP_SECRET=your_app_secret
```

## Individual SKU Calculation

```bash
python3 calculate_restock.py <sku> <current_stock> <daily_sales>
```
