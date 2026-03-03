#!/usr/bin/env python3
"""
Competitive Positioning Matrix Generator

Maps products on a 2x2 Price vs. Quality grid to identify competitive positioning
and white space opportunities.
"""

import json
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass


@dataclass
class PositioningData:
    """Product positioning data"""
    asin: str
    title: str
    price: float
    price_position: str  # "Low", "Medium", "High"
    quality_score: float
    quality_position: str  # "Low", "Medium", "High"
    quadrant: str


class PositioningMatrix:
    """Generate competitive positioning matrix"""

    def __init__(self):
        self.quadrants = {
            'Premium Leaders': ('High', 'High'),
            'Aspirational': ('High', 'Low'),
            'Value Plays': ('Low', 'Low'),
            'Budget Options': ('Low', 'High')
        }

    def calculate_quality_score(
        self, product: Dict[str, Any], category_baseline: Dict[str, Any] = None
    ) -> float:
        """
        Calculate quality score based on rating, reviews, and features

        Returns: Score from 0.0 to 1.0
        """
        score = 0.0

        # Rating component (40% weight)
        rating = float(product.get('rating', 0))
        if rating > 0:
            score += (rating / 5.0) * 0.4

        # Review count component (20% weight - logarithmic scale)
        reviews = int(product.get('reviews', 0))
        if reviews > 0:
            review_score = min(0.2, (reviews ** 0.3) * 0.02)
            score += review_score

        # Features component (20% weight)
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]
        feature_count = len(bullets)
        if feature_count > 0:
            feature_score = min(0.2, feature_count * 0.02)
            score += feature_score

        # Price competitiveness (20% weight)
        price = float(product.get('price', 0))
        if category_baseline and price > 0:
            median_price = category_baseline.get('price_median', price)
            if median_price > 0:
                price_ratio = price / median_price
                # Lower price than median = higher quality score
                if price_ratio < 0.8:
                    score += 0.2
                elif price_ratio < 1.0:
                    score += 0.15
                elif price_ratio < 1.2:
                    score += 0.1

        return min(1.0, score)

    def determine_position(
        self, value: float, baseline_median: float, baseline_pctiles: Dict[str, float]
    ) -> str:
        """
        Determine if value is Low, Medium, or High relative to baseline

        Args:
            value: The value to classify
            baseline_median: Median of baseline
            baseline_pctiles: Dictionary with '25', '75' percentile values

        Returns: "Low", "Medium", or "High"
        """
        if not baseline_median:
            return "Medium"

        if value < baseline_pctiles.get('25', baseline_median * 0.7):
            return "Low"
        elif value > baseline_pctiles.get('75', baseline_median * 1.3):
            return "High"
        else:
            return "Medium"

    def analyze_positioning(
        self,
        products: List[Dict[str, Any]],
        category_baseline: Dict[str, Any] = None
    ) -> Tuple[List[PositioningData], Dict[str, Any]]:
        """
        Analyze competitive positioning for all products

        Returns:
            Tuple of (positioning_data_list, market_insights)
        """
        # Calculate baseline if not provided
        if not category_baseline:
            category_baseline = self._calculate_baseline(products)

        # Position each product
        positioning_data = []

        for product in products:
            price = float(product.get('price', 0))
            quality_score = self._calculate_quality_score(product, category_baseline)

            # Determine price position
            price_position = self.determine_position(
                price,
                category_baseline.get('price_median'),
                category_baseline.get('price_percentiles', {})
            )

            # Determine quality position
            quality_position = self.determine_position(
                quality_score,
                category_baseline.get('quality_median', 0.5),
                category_baseline.get('quality_percentiles', {})
            )

            # Determine quadrant
            quadrant = self._determine_quadrant(price_position, quality_position)

            positioning_data.append(PositioningData(
                asin=product.get('asin', 'unknown'),
                title=product.get('title', 'Unknown'),
                price=price,
                price_position=price_position,
                quality_score=quality_score,
                quality_position=quality_position,
                quadrant=quadrant
            ))

        # Generate market insights
        insights = self._generate_insights(positioning_data)

        return positioning_data, insights

    def _calculate_baseline(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate category baseline from products"""
        prices = [float(p.get('price', 0)) for p in products if p.get('price')]
        prices = [p for p in prices if p > 0]

        quality_scores = [
            self._calculate_quality_score(p)
            for p in products
        ]

        if not prices:
            return {}

        prices.sort()
        quality_scores.sort()

        n = len(prices)
        price_percentiles = {
            '25': prices[n // 4],
            '75': prices[3 * n // 4]
        }

        nq = len(quality_scores)
        quality_percentiles = {
            '25': quality_scores[nq // 4],
            '75': quality_scores[3 * nq // 4]
        }

        return {
            'price_median': prices[n // 2],
            'price_percentiles': price_percentiles,
            'quality_median': quality_scores[nq // 2],
            'quality_percentiles': quality_percentiles
        }

    def _determine_quadrant(self, price_position: str, quality_position: str) -> str:
        """Determine which quadrant a product is in"""
        # Invert price position (High price = bad value, Low price = good value)
        price_inverted = {'High': 'Low', 'Medium': 'Medium', 'Low': 'High'}[price_position]

        for quadrant, (qual, price) in self.quadrants.items():
            if quality_position == qual and price_inverted == price:
                return quadrant

        return "Unknown"

    def _generate_insights(
        self, positioning_data: List[PositioningData]
    ) -> Dict[str, Any]:
        """Generate market insights from positioning data"""
        quadrant_counts = {}
        for data in positioning_data:
            quadrant_counts[data.quadrant] = quadrant_counts.get(data.quadrant, 0) + 1

        # Identify white space opportunities
        white_space = []
        total = len(positioning_data)

        for quadrant, ideal_count in {
            'Premium Leaders': 0.15,
            'Aspirational': 0.35,
            'Value Plays': 0.35,
            'Budget Options': 0.15
        }.items():
            actual_count = quadrant_counts.get(quadrant, 0)
            actual_pct = actual_count / total if total > 0 else 0

            if actual_pct < ideal_count * 0.5:
                white_space.append({
                    'quadrant': quadrant,
                    'gap': ideal_count - actual_pct,
                    'description': f"Only {actual_pct:.1%} of products in {quadrant} vs ideal {ideal_count:.1%}"
                })

        return {
            'quadrant_distribution': quadrant_counts,
            'total_products': total,
            'white_space_opportunities': white_space,
            'most_crowded_quadrant': max(quadrant_counts, key=quadrant_counts.get) if quadrant_counts else None,
            'least_crowded_quadrant': min(quadrant_counts, key=quadrant_counts.get) if quadrant_counts else None
        }

    def generate_matrix_visualization(
        self, positioning_data: List[PositioningData]
    ) -> str:
        """Generate ASCII visualization of positioning matrix"""
        # Group products by quadrant
        quadrant_products = {q: [] for q in self.quadrants.keys()}
        for data in positioning_data:
            if data.quadrant in quadrant_products:
                quadrant_products[data.quadrant].append(data)

        # Build matrix
        visualization = """
        COMPETITIVE POSITIONING MATRIX

        High Quality │ Premium Leaders   │ Aspirational
        ─────────────┼───────────────────┼────────────────
        Low Quality  │ Budget Options    │ Value Plays
                     ────────────────────┼────────────────
                     Low Price           │ High Price
        """

        visualization += "\n\nQuadrant Details:\n\n"

        for quadrant in ['Premium Leaders', 'Aspirational', 'Budget Options', 'Value Plays']:
            products = quadrant_products.get(quadrant, [])
            visualization += f"**{quadrant}** ({len(products)} products)\n"

            # Show top 3 products in this quadrant
            for product in products[:3]:
                visualization += f"  - {product.title[:50]}... (${product.price:.2f})\n"

            if len(products) > 3:
                visualization += f"  ... and {len(products) - 3} more\n"

            visualization += "\n"

        return visualization


def main():
    """CLI interface for positioning matrix"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python positioning_matrix.py <products.json> [baseline.json]")
        sys.exit(1)

    # Load products
    with open(sys.argv[1], 'r') as f:
        products = json.load(f)

    # Load baseline if provided
    category_baseline = None
    if len(sys.argv) >= 3:
        with open(sys.argv[2], 'r') as f:
            category_baseline = json.load(f)

    # Analyze positioning
    matrix = PositioningMatrix()
    positioning_data, insights = matrix.analyze_positioning(products, category_baseline)

    # Generate output
    result = {
        'positioning_data': [
            {
                'asin': p.asin,
                'title': p.title,
                'price': p.price,
                'price_position': p.price_position,
                'quality_score': p.quality_score,
                'quality_position': p.quality_position,
                'quadrant': p.quadrant
            }
            for p in positioning_data
        ],
        'insights': insights,
        'visualization': matrix.generate_matrix_visualization(positioning_data)
    }

    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
