#!/usr/bin/env python3
"""
Batch calculate restock recommendations for all SKUs in inventory CSV.
"""

import polars as pl
from pathlib import Path
import sys
sys.path.insert(0, str(Path.home() / '.claude' / 'skills' / 'amazon-restock' / 'scripts'))

from calculate_restock import calculate_restock, RestockConfig

# Custom parameters from user
config = RestockConfig(
    holiday_days=30,
    production_days=25,
    shipment_days=45,
    buffer_days=30
)

# Read inventory CSV
inventory_df = pl.read_csv('data/inventory_2026-01-28.csv')

# Output directory
output_dir = Path('outputs')
output_dir.mkdir(exist_ok=True)

# Filter SKUs with sales data
inventory_with_sales = inventory_df.filter(
    pl.col('avg_daily_qty').is_not_null() & (pl.col('avg_daily_qty') > 0)
)

print(f"📦 Calculating restock for {len(inventory_with_sales)} SKUs with sales data\n")
print("=" * 80)

results = []

for row in inventory_with_sales.iter_rows(named=True):
    sku = row['product_id']
    current_stock = row['current_inventory']
    daily_sales = row['avg_daily_qty']

    try:
        result = calculate_restock(
            sku=sku,
            current_stock=current_stock,
            daily_sales=daily_sales,
            config=config
        )

        # Collect results for CSV export
        results.append({
            'sku': sku,
            'current_stock': current_stock,
            'daily_sales': daily_sales,
            'days_stock_remaining': result.days_of_stock_remaining,
            'post_holiday_inventory': result.inventory_after_holiday,
            'restock_quantity': result.restock_quantity,
            'urgency': result.urgency_level,
            'order_immediately': result.order_immediately
        })

        # Print formatted output
        print(result.format_output())
        print("=" * 80)

    except Exception as e:
        print(f"❌ Error calculating for {sku}: {e}")
        print("=" * 80)

# Save results to CSV
results_df = pl.DataFrame(results)
output_file = output_dir / 'restock_recommendations.csv'
results_df.write_csv(output_file)

# Also save the updated inventory CSV
inventory_df.write_csv(output_dir / 'inventory_with_sales_data.csv')

print(f"\n✅ Results saved to {output_file}")
print(f"✅ Updated inventory saved to {output_dir / 'inventory_with_sales_data.csv'}")
print(f"📊 Summary: {len(results_df)} SKUs processed")

# Urgency breakdown
urgency_counts = results_df.group_by('urgency').agg(
    pl.len().alias('count')
).sort('count', descending=True)
print("\n🚨 Urgency Breakdown:")
for row in urgency_counts.iter_rows(named=True):
    print(f"   {row['urgency']}: {row['count']} SKUs")

# Items needing immediate attention
immediate = results_df.filter(pl.col('order_immediately') == True)
print(f"\n⚠️  Items requiring immediate action: {len(immediate)}")
if len(immediate) > 0:
    print("\nTop 10 urgent items (sorted by days of stock remaining):")
    top_urgent = immediate.sort('days_stock_remaining').head(10)
    for row in top_urgent.iter_rows(named=True):
        print(f"   {row['sku']}: {row['days_stock_remaining']:.1f} days remaining, "
              f"order {row['restock_quantity']:.0f} units")
