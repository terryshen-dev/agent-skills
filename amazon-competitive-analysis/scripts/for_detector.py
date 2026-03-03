#!/usr/bin/env python3
"""
Marketing Frame of Reference (FOR) Detector

Determines how products position themselves: Category-based, Goal-based, or Competitor-based
"""

import re
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass


@dataclass
class MarketingFOR:
    """Marketing Frame of Reference analysis"""
    for_type: str  # "Category", "Goal-Based", "Competitor-Based"
    for_statement: str
    tone_analysis: Dict[str, Any]
    target_audience: str
    main_rival: str
    rationale: str
    confidence: float


class FORDetector:
    """Detect Marketing Frame of Reference for products"""

    def __init__(self, llm=None):
        self.llm = llm
        self.indicators = self._load_indicators()

    def _load_indicators(self) -> Dict[str, Dict]:
        """Load FOR type indicators"""
        return {
            'category': {
                'keywords': [
                    'specifications', 'specs', 'technical', 'professional',
                    'industrial', 'commercial', 'grade', 'capacity',
                    'performance', 'power', 'rated', 'heavy-duty'
                ],
                'patterns': [
                    r'\d+\s*(?:mAh|W|Hz|V|lumens|amps)',  # Technical specs
                    r'(?:professional|commercial|industrial)\s+\w+',
                ],
                'tones': ['professional', 'factual', 'informative']
            },
            'goal_based': {
                'keywords': [
                    'experience', 'enjoy', 'achieve', 'transform',
                    'lifestyle', 'home', 'office', 'travel', 'adventure',
                    'routine', 'freedom', 'convenience', 'comfort'
                ],
                'patterns': [
                    r'(?:transform|revolutionize)\s+your',
                    r'(?:experience|enjoy)\s+\w+',
                    r'\w+\s+(?:at\s+home|on\s+the\s+go|anywhere)',
                ],
                'tones': ['aspirational', 'inspirational', 'emotional']
            },
            'competitor_based': {
                'keywords': [
                    'vs', 'versus', 'alternative', 'better than', 'unlike',
                    'save', 'value', 'affordable', 'budget', 'cheap',
                    'half the price', 'fraction of the cost'
                ],
                'patterns': [
                    r'(?:vs|versus|alternative\s+to)\s+\w+',
                    r'better\s+than\s+\w+',
                    r'(?:save|budget|affordable)',
                ],
                'tones': ['comparative', 'value-conscious', 'competitive']
            }
        }

    def detect_for(
        self,
        product: Dict[str, Any],
        category_baseline: Dict[str, Any] = None,
        use_llm: bool = True
    ) -> MarketingFOR:
        """
        Detect Marketing Frame of Reference

        Args:
            product: Product dictionary
            category_baseline: Category context (optional)
            use_llm: Whether to use LLM for final determination

        Returns:
            MarketingFOR object
        """
        # Stage 1: Rule-based classification
        rule_based_scores = self._rule_based_classification(product)

        # Stage 2: Contextual analysis
        context_scores = self._contextual_analysis(product, category_baseline)

        # Combine scores
        combined_scores = {}
        for for_type in ['category', 'goal_based', 'competitor_based']:
            combined_scores[for_type] = (
                rule_based_scores[for_type] * 0.6 +
                context_scores[for_type] * 0.4
            )

        # Determine FOR type
        max_score = max(combined_scores.values())
        if max_score < 0.5 and use_llm and self.llm:
            # Low confidence - use LLM
            return self._llm_classification(product, category_baseline)
        else:
            # Use rule-based result
            for_type = max(combined_scores, key=combined_scores.get)
            return self._generate_for_statement(product, for_type, category_baseline)

    def _rule_based_classification(self, product: Dict[str, Any]) -> Dict[str, float]:
        """Rule-based FOR classification"""
        scores = {'category': 0.0, 'goal_based': 0.0, 'competitor_based': 0.0}

        # Analyze title
        title = product.get('title', '').lower()
        title_signals = self._analyze_text(title)
        for for_type, signal in title_signals.items():
            scores[for_type] += signal * 1.5  # Title has higher weight

        # Analyze bullets
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]

        for bullet in bullets:
            bullet_signals = self._analyze_text(bullet.lower())
            for for_type, signal in bullet_signals.items():
                scores[for_type] += signal * 1.0

        # Analyze description
        description = product.get('description', '').lower()
        desc_signals = self._analyze_text(description)
        for for_type, signal in desc_signals.items():
            scores[for_type] += signal * 0.8

        # Normalize scores
        total = sum(scores.values())
        if total > 0:
            scores = {k: v / total for k, v in scores.items()}

        return scores

    def _analyze_text(self, text: str) -> Dict[str, float]:
        """Analyze text for FOR signals"""
        signals = {'category': 0.0, 'goal_based': 0.0, 'competitor_based': 0.0}

        if not text:
            return signals

        # Check keywords
        for for_type, indicators in self.indicators.items():
            keyword_count = sum(
                1 for keyword in indicators['keywords']
                if keyword in text
            )
            signals[for_type] += keyword_count * 0.3

            # Check patterns
            pattern_count = sum(
                1 for pattern in indicators['patterns']
                if re.search(pattern, text)
            )
            signals[for_type] += pattern_count * 0.5

        return signals

    def _contextual_analysis(
        self, product: Dict[str, Any], category_baseline: Dict[str, Any] = None
    ) -> Dict[str, float]:
        """Analyze product in competitive context"""
        scores = {'category': 0.0, 'goal_based': 0.0, 'competitor_based': 0.0}

        if not category_baseline:
            return scores

        price = product.get('price', 0)
        median_price = category_baseline.get('price_median', 0)

        if median_price > 0:
            price_ratio = price / median_price

            # Premium pricing (>1.5x median) suggests category or goal-based
            if price_ratio > 1.5:
                scores['category'] += 0.3
                scores['goal_based'] += 0.2

            # Budget pricing (<0.7x median) suggests competitor-based
            elif price_ratio < 0.7:
                scores['competitor_based'] += 0.4

        # Brand positioning
        brand = product.get('brand', '').lower()
        if any(brand_name in brand for brand_name in
               ['premier', 'elite', 'pro', 'professional', 'plus']):
            scores['category'] += 0.2

        return scores

    def _llm_classification(
        self, product: Dict[str, Any], category_baseline: Dict[str, Any] = None
    ) -> MarketingFOR:
        """Use LLM for FOR classification"""
        prompt = f"""
        Act as a Senior Brand Strategist. Determine the Marketing Frame of Reference.

        PRODUCT:
        Title: {product.get('title')}
        Brand: {product.get('brand')}
        Price: ${product.get('price')}
        Bullets: {product.get('bullets', [])[:3]}

        Determine the Marketing Frame of Reference:

        1. CATEGORY FOR: Specs-focused, professional positioning
           Example: "Professional 5000mAh Power Bank with Fast Charging"

        2. GOAL-BASED FOR: Outcome-focused, aspirational positioning
           Example: "Café-Quality Lattes at Home"

        3. COMPETITOR-BASED FOR: Comparison-focused, value positioning
           Example: "Affordable Alternative to Expensive Brands"

        Analyze:
        - TONE: What is the communication style?
        - KEYWORDS: What terms define the positioning?
        - TARGET AUDIENCE: Who is this for?
        - MAIN RIVAL: What does it compete with?

        Output as JSON:
        {{
          "for_type": "Category|Goal-Based|Competitor-Based",
          "rationale": "Why this FOR was chosen",
          "tone": "...",
          "target_audience": "...",
          "main_rival": "..."
        }}
        """

        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            result = json.loads(response.content)

            # Generate positioning statement
            for_statement = self._format_for_statement(
                product, result['for_type'], result['target_audience'],
                result['main_rival']
            )

            return MarketingFOR(
                for_type=result['for_type'],
                for_statement=for_statement,
                tone_analysis={'tone': result['tone']},
                target_audience=result['target_audience'],
                main_rival=result['main_rival'],
                rationale=result['rationale'],
                confidence=0.8
            )
        except Exception as e:
            print(f"LLM classification failed: {e}")
            # Fallback to rule-based
            return self._generate_for_statement(product, 'category', category_baseline)

    def _generate_for_statement(
        self, product: Dict[str, Any], for_type: str,
        category_baseline: Dict[str, Any] = None
    ) -> MarketingFOR:
        """Generate FOR statement based on type"""
        title = product.get('title', 'Product')
        category = product.get('category', 'product')

        # Infer target audience
        audience = self._infer_target_audience(product, category_baseline)

        # Infer main rival
        rival = self._infer_main_rival(product, for_type)

        # Generate statement
        for_statement = self._format_for_statement(
            product, for_type, audience, rival
        )

        return MarketingFOR(
            for_type=for_type.replace('_', '-').title(),
            for_statement=for_statement,
            tone_analysis=self._analyze_tone(product),
            target_audience=audience,
            main_rival=rival,
            rationale=f"Positioning based on {for_type} indicators",
            confidence=0.7
        )

    def _format_for_statement(
        self, product: Dict[str, Any], for_type: str,
        audience: str, rival: str
    ) -> str:
        """Format FOR statement"""
        title = product.get('title', 'Product')
        category = product.get('category', 'product')

        if for_type == "Category":
            primary_spec = self._extract_primary_spec(product)
            return f"{title} is a {category} that delivers {primary_spec} for {audience} unlike lower-spec alternatives"

        elif for_type == "Goal-Based":
            outcome = self._extract_outcome(product)
            return f"{title} is a {category} that enables {outcome} for {audience} unlike {rival}"

        else:  # Competitor-Based
            key_benefit = self._extract_key_benefit(product)
            price_advantage = self._calculate_price_advantage(product)
            return f"{title} is a {category} that provides {key_benefit} at {price_advantage} for {audience} unlike {rival}"

    def _infer_target_audience(
        self, product: Dict[str, Any], category_baseline: Dict[str, Any] = None
    ) -> str:
        """Infer target audience from price and positioning"""
        price = product.get('price', 0)
        title = product.get('title', '').lower()

        if category_baseline:
            median_price = category_baseline.get('price_median', 0)
            if median_price > 0:
                price_ratio = price / median_price
                if price_ratio > 1.5:
                    return "premium buyers who prioritize quality"
                elif price_ratio < 0.7:
                    return "value-conscious shoppers"

        # Check title for explicit audience signals
        if any(word in title for word in ['professional', 'commercial', 'industrial']):
            return "professional users"
        elif any(word in title for word in ['home', 'family', 'personal']):
            return "home consumers"

        return "general consumers"

    def _infer_main_rival(self, product: Dict[str, Any], for_type: str) -> str:
        """Infer main competitive rival"""
        category = product.get('category', 'category')

        if for_type == "Goal-Based":
            # Map common goals to current solutions
            goal_rivals = {
                'coffee': 'coffee shop lattes ($5-6 per cup)',
                'exercise': 'gym memberships',
                'cooking': 'restaurant meals',
                'cleaning': 'professional cleaning services'
            }

            title = product.get('title', '').lower()
            for goal, rival in goal_rivals.items():
                if goal in title:
                    return rival

            return "traditional solutions"

        elif for_type == "Competitor-Based":
            return f"expensive {category} brands"

        else:  # Category
            return f"lower-spec {category} alternatives"

    def _extract_primary_spec(self, product: Dict[str, Any]) -> str:
        """Extract primary technical spec"""
        title = product.get('title', '')

        # Look for spec patterns
        spec_match = re.search(r'(\d+\s*(?:mAh|W|Hz|V|lumens|amps))', title)
        if spec_match:
            return spec_match.group(1)

        return "high-performance specs"

    def _extract_outcome(self, product: Dict[str, Any]) -> str:
        """Extract desired outcome from product"""
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]

        # Look for outcome indicators
        for bullet in bullets[:3]:
            if any(word in bullet.lower() for word in
                   ['transform', 'experience', 'enjoy', 'achieve']):
                return bullet.split(' ', 1)[0] if ' ' in bullet else bullet

        return "better results"

    def _extract_key_benefit(self, product: Dict[str, Any]) -> str:
        """Extract key competitive benefit"""
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]

        # Return first bullet as key benefit
        if bullets:
            return bullets[0][:50]

        return "great value"

    def _calculate_price_advantage(self, product: Dict[str, Any]) -> str:
        """Calculate price positioning"""
        price = product.get('price', 0)

        if price < 20:
            return "budget-friendly prices"
        elif price < 50:
            return "affordable prices"
        else:
            return "competitive prices"

    def _analyze_tone(self, product: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze communication tone"""
        title = product.get('title', '').lower()
        bullets = str(product.get('bullets', [])).lower()

        text = title + ' ' + bullets

        tone_indicators = {
            'Professional': ['professional', 'commercial', 'industrial', 'spec'],
            'Luxury': ['premium', 'elite', 'luxury', 'platinum'],
            'Practical': ['practical', 'useful', 'convenient', 'easy'],
            'Aspirational': ['experience', 'enjoy', 'transform', 'lifestyle']
        }

        tone_scores = {}
        for tone, indicators in tone_indicators.items():
            score = sum(1 for ind in indicators if ind in text)
            tone_scores[tone] = score

        dominant_tone = max(tone_scores, key=tone_scores.get) if tone_scores else 'Neutral'

        return {'tone': dominant_tone}


def main():
    """CLI interface for FOR detection"""
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python for_detector.py <product.json> [category_baseline.json]")
        sys.exit(1)

    # Load product
    with open(sys.argv[1], 'r') as f:
        product = json.load(f)

    # Load category baseline if provided
    category_baseline = None
    if len(sys.argv) >= 3:
        with open(sys.argv[2], 'r') as f:
            category_baseline = json.load(f)

    # Detect FOR
    detector = FORDetector()
    for_result = detector.detect_for(product, category_baseline, use_llm=False)

    # Output
    result = {
        'for_type': for_result.for_type,
        'for_statement': for_result.for_statement,
        'tone_analysis': for_result.tone_analysis,
        'target_audience': for_result.target_audience,
        'main_rival': for_result.main_rival,
        'rationale': for_result.rationale,
        'confidence': for_result.confidence
    }

    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
