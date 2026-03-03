#!/usr/bin/env python3
"""
Amazon FBA Restocking Calculator

Calculates order quantity so that when stock arrives at FBA (after lead time),
the inventory supports 90 days of sales.

Key insight: If stock runs out during lead time, those sales are lost (no recovery).
The order quantity ensures 90 days coverage AFTER new stock arrives.
"""

import sys
from dataclasses import dataclass
from typing import Literal


@dataclass
class RestockConfig:
    """Configuration for restock calculation."""

    target_coverage_days: int = 90
    growth_factor: float = 0.0
    holiday_days: int = 0
    production_days: int = 25
    shipment_days: int = 45
    safety_days: int = 15

    @property
    def lead_time_days(self) -> int:
        """Total lead time = holiday + production + shipment."""
        return self.holiday_days + self.production_days + self.shipment_days


@dataclass
class RestockResult:
    """Results from restock calculation."""

    sku: str
    current_stock: int
    daily_sales: float
    config: RestockConfig

    adjusted_daily_sales: float
    days_of_stock_remaining: float
    stock_after_lead_time: float
    stockout_days: int
    reorder_point: float
    recommended_order_qty: float
    urgency_level: Literal["CRITICAL", "HIGH", "MEDIUM", "OK"]
    order_immediately: bool

    def format_output(self) -> str:
        """Format the result as a readable string."""
        urgency_emojis = {"CRITICAL": "🔴", "HIGH": "🟡", "MEDIUM": "🟢", "OK": "✅"}
        emoji = urgency_emojis[self.urgency_level]

        output = []
        output.append("=" * 60)
        output.append("Amazon FBA 补货计算结果")
        output.append("=" * 60)
        output.append(f"\n📦 产品信息:")
        output.append(f"   SKU: {self.sku}")
        output.append(f"   当前库存: {self.current_stock:,}")
        output.append(f"   7日销量: {self.daily_sales * 7:.0f}")
        output.append(f"   日均销量: {self.daily_sales:.2f}")
        if self.config.growth_factor > 0:
            output.append(f"   增长因子: {self.config.growth_factor * 100:.0f}%")
            output.append(f"   调整后日均: {self.adjusted_daily_sales:.2f}")

        output.append(f"\n⚙️  计算配置:")
        output.append(f"   目标库存覆盖: {self.config.target_coverage_days} 天")
        output.append(f"   假期天数: {self.config.holiday_days} 天")
        output.append(f"   生产时间: {self.config.production_days} 天")
        output.append(f"   运输时间: {self.config.shipment_days} 天")
        output.append(f"   安全库存: {self.config.safety_days} 天")
        output.append(f"   总提前期: {self.config.lead_time_days} 天")

        output.append(f"\n📊 库存分析:")
        output.append(f"   当前库存可维持: {self.days_of_stock_remaining:.1f} 天")
        lead_consumption = self.adjusted_daily_sales * self.config.lead_time_days
        output.append(f"   提前期消耗: {lead_consumption:.0f} 单位")

        if self.stockout_days > 0:
            output.append(f"   ⚠️  预计缺货天数: {self.stockout_days} 天 (不可恢复)")
        output.append(f"   到货时剩余库存: {self.stock_after_lead_time:.0f} 单位")

        output.append(f"\n💡 补货建议:")
        output.append(f"   补货点 (ROP): {self.reorder_point:,.0f} 单位")
        output.append(f"   紧急程度: {emoji} {self.urgency_level}")
        output.append(f"   建议订货量: {self.recommended_order_qty:,.0f} 单位")
        final_stock = max(0, self.stock_after_lead_time) + self.recommended_order_qty
        output.append(
            f"   到货后总库存: {final_stock:.0f} 单位 ({self.config.target_coverage_days}天覆盖)"
        )
        output.append(f"   需要立即下单: {'是' if self.order_immediately else '否'}")

        output.append("=" * 60)

        return "\n".join(output)


def calculate_restock(
    sku: str, current_stock: int, daily_sales: float, config: RestockConfig
) -> RestockResult:
    """Calculate reorder point and recommended order quantity.

    Key insight: If stock runs out during lead time, those sales are LOST.
    The order quantity ensures 90 days coverage AFTER new stock arrives.

    Formulas:
    - Adjusted Daily Sales = Daily Sales × (1 + Growth Factor)
    - Stock After Lead Time = Current Stock - (Adjusted Sales × Lead Time)
    - Stockout Days = max(0, Lead Time - Days of Stock Remaining)
    - Reorder Point = Adjusted Sales × (Lead Time + Safety Days)
    - Order Quantity = (Adjusted Sales × 90) - Stock After Lead Time

    Note: Stock After Lead Time can be negative (stockout). This correctly
    increases the order quantity to ensure 90 days coverage after arrival.

    Args:
        sku: Product identifier
        current_stock: Current inventory level
        daily_sales: 7-day moving average daily sales
        config: Restock configuration

    Returns:
        RestockResult with all calculated values
    """
    adjusted_daily_sales = daily_sales * (1 + config.growth_factor)

    if adjusted_daily_sales <= 0:
        return RestockResult(
            sku=sku,
            current_stock=current_stock,
            daily_sales=daily_sales,
            config=config,
            adjusted_daily_sales=0,
            days_of_stock_remaining=float("inf"),
            stock_after_lead_time=float(current_stock),
            stockout_days=0,
            reorder_point=0,
            recommended_order_qty=0,
            urgency_level="OK",
            order_immediately=False,
        )

    days_of_stock_remaining = current_stock / adjusted_daily_sales
    lead_time_consumption = adjusted_daily_sales * config.lead_time_days
    stock_after_lead_time = current_stock - lead_time_consumption
    stockout_days = max(0, int(config.lead_time_days - days_of_stock_remaining))

    reorder_point = adjusted_daily_sales * (config.lead_time_days + config.safety_days)
    target_inventory = adjusted_daily_sales * config.target_coverage_days
    recommended_order_qty = max(0, int(round(target_inventory - stock_after_lead_time)))

    if current_stock <= 0:
        urgency_level = "CRITICAL"
        order_immediately = True
    elif stock_after_lead_time <= 0:
        urgency_level = "CRITICAL"
        order_immediately = True
    elif current_stock < reorder_point:
        urgency_level = "HIGH"
        order_immediately = True
    elif days_of_stock_remaining < config.lead_time_days:
        urgency_level = "HIGH"
        order_immediately = True
    elif days_of_stock_remaining < config.target_coverage_days * 0.8:
        urgency_level = "MEDIUM"
        order_immediately = False
    else:
        urgency_level = "OK"
        order_immediately = False

    return RestockResult(
        sku=sku,
        current_stock=current_stock,
        daily_sales=daily_sales,
        config=config,
        adjusted_daily_sales=adjusted_daily_sales,
        days_of_stock_remaining=days_of_stock_remaining,
        stock_after_lead_time=stock_after_lead_time,
        stockout_days=stockout_days,
        reorder_point=reorder_point,
        recommended_order_qty=recommended_order_qty,
        urgency_level=urgency_level,
        order_immediately=order_immediately,
    )


def main():
    """Command-line interface for the restock calculator."""
    if len(sys.argv) < 4:
        print("Usage: python calculate_restock.py <sku> <current_stock> <daily_sales>")
        print("Example: python calculate_restock.py JM-004 590 9")
        sys.exit(1)

    sku = sys.argv[1]
    try:
        current_stock = int(sys.argv[2])
        daily_sales = float(sys.argv[3])
    except ValueError:
        print(
            "Error: current_stock must be an integer and daily_sales must be a number"
        )
        sys.exit(1)

    print("\n⚙️  请提供补货计算配置:")

    try:
        target_days = input("目标库存覆盖天数 (默认 90): ").strip()
        target_days = int(target_days) if target_days else 90

        growth = input("增长因子 % (默认 0): ").strip()
        growth = float(growth) / 100 if growth else 0

        holiday_days = input("假期天数 (默认 0): ").strip()
        holiday_days = int(holiday_days) if holiday_days else 0

        production_days = input("生产时间天数 (默认 25): ").strip()
        production_days = int(production_days) if production_days else 25

        shipment_days = input("运输天数 (默认 45): ").strip()
        shipment_days = int(shipment_days) if shipment_days else 45

        safety_days = input("安全库存天数 (默认 15): ").strip()
        safety_days = int(safety_days) if safety_days else 15
    except ValueError:
        print("Error: All configuration values must be numbers")
        sys.exit(1)

    config = RestockConfig(
        target_coverage_days=target_days,
        growth_factor=growth,
        holiday_days=holiday_days,
        production_days=production_days,
        shipment_days=shipment_days,
        safety_days=safety_days,
    )

    result = calculate_restock(sku, current_stock, daily_sales, config)
    print("\n" + result.format_output())


if __name__ == "__main__":
    main()
