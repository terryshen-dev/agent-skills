#!/usr/bin/env python3
"""
Feature-to-Value Mapper for Amazon Product Analysis

Extracts features from product data and maps them to customer value propositions
with validation against review sentiment.
"""

import re
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class Feature:
    """Represents a product feature"""
    name: str
    value: str
    source: str
    confidence: str
    feature_type: str  # "attribute", "feature", "unique_feature"


@dataclass
class ValueMapping:
    """Represents a feature-to-value mapping"""
    feature: str
    value_proposition: str
    job_to_be_done: str
    validation_strength: str
    mention_percentage: float
    sentiment_score: float
    evidence: List[str]


class FeatureValueMapper:
    """Extract and map product features to customer values"""

    def __init__(self, llm=None):
        self.llm = llm
        self.feature_patterns = self._load_feature_patterns()

    def _load_feature_patterns(self) -> Dict[str, List[str]]:
        """Load regex patterns for common feature types"""
        return {
            'battery': [r'(\d+)\s*mAh', r'(\d+)\s*hour', r'battery'],
            'charging': [r'fast.*charg', r'quick.*charg', r'wireless.*charg'],
            'material': [r'stainless.*steel', r'aluminum', r'plastic', r'glass'],
            'waterproof': [r'IPX?\d+', r'water.*resist', r'waterproof'],
            'wireless': [r'wireless', r'bluetooth', r'wi-fi', r'wifi'],
            'size': [r'(\d+(?:\.\d+)?)\s*inch', r'(\d+(?:\.\d+)?)\s*["”"]'],
            'weight': [r'(\d+(?:\.\d+)?)\s*(?:oz|lb|pound|kg|gram)'],
            'capacity': [r'(\d+(?:\.\d+)?)\s*(?:cup|liter|gallon|ml)'],
        }

    def extract_features(self, product: Dict[str, Any]) -> Dict[str, List[Feature]]:
        """
        Extract features from product data

        Args:
            product: Product dictionary with title, bullets, description, etc.

        Returns:
            Dictionary with 'attributes', 'features', 'unique_features' lists
        """
        features = {
            'attributes': [],
            'features': [],
            'unique_features': []
        }

        # Extract from title
        title_features = self._extract_from_text(product.get('title', ''), 'title')
        features['attributes'].extend(title_features)

        # Extract from bullets
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]

        for bullet in bullets:
            bullet_features = self._extract_from_text(bullet, 'bullets')
            features['features'].extend(bullet_features)

        # Extract from description
        desc_features = self._extract_from_text(
            product.get('description', ''), 'description'
        )
        features['features'].extend(desc_features)

        # Extract from technical details
        tech_details = product.get('technical_details', {})
        if isinstance(tech_details, dict):
            for key, value in tech_details.items():
                features['attributes'].append(Feature(
                    name=key,
                    value=str(value),
                    source='technical_details',
                    confidence='High',
                    feature_type='attribute'
                ))

        # Identify unique features (vs. category baseline)
        # This requires category context - simplified version here
        features['unique_features'] = self._identify_unique_features(
            features['attributes'] + features['features']
        )

        return features

    def _extract_from_text(self, text: str, source: str) -> List[Feature]:
        """Extract features from text using pattern matching"""
        if not text:
            return []

        features = []
        text_lower = text.lower()

        # Check each feature pattern
        for feature_type, patterns in self.feature_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    feature_value = match.group(0) if match.groups() else match.group(0)

                    # Determine if this is an attribute or feature
                    feature_type_cat = 'attribute' if feature_type in [
                        'battery', 'material', 'size', 'weight', 'capacity'
                    ] else 'feature'

                    features.append(Feature(
                        name=feature_type,
                        value=feature_value,
                        source=source,
                        confidence='Medium',
                        feature_type=feature_type_cat
                    ))

        return features

    def _identify_unique_features(
        self, features: List[Feature]
    ) -> List[Feature]:
        """
        Identify unique/differentiating features
        Simplified version - full version requires category baseline
        """
        unique_indicators = ['patent', 'proprietary', 'exclusive', 'first',
                           'only', 'unique', 'innovative', 'breakthrough']

        unique_features = []
        for feature in features:
            feature_lower = feature.value.lower()
            if any(indicator in feature_lower for indicator in unique_indicators):
                unique_features.append(Feature(
                    name=feature.name,
                    value=feature.value,
                    source=feature.source,
                    confidence='High',
                    feature_type='unique_feature'
                ))

        return unique_features

    def map_feature_to_value(
        self,
        feature: Feature,
        reviews: List[str],
        use_llm: bool = True
    ) -> ValueMapping:
        """
        Map a feature to its customer value proposition

        Args:
            feature: Feature object
            reviews: List of customer review texts
            use_llm: Whether to use LLM for sophisticated mapping

        Returns:
            ValueMapping object
        """
        if use_llm and self.llm:
            return self._llm_feature_mapping(feature, reviews)
        else:
            return self._rule_based_mapping(feature, reviews)

    def _llm_feature_mapping(self, feature: Feature, reviews: List[str]) -> ValueMapping:
        """Use LLM to map feature to value proposition"""
        prompt = f"""
        Analyze this product feature and identify the VALUE it provides to customers:

        FEATURE: {feature.name}
        VALUE: {feature.value}

        CUSTOMER REVIEWS (sample):
        {chr(10).join(reviews[:20])}

        Identify:
        1. VALUE PROPOSITION: What human benefit or problem does this feature solve?
        2. JOB TO BE DONE: What "job" is the customer hiring this feature to do?

        Examples:
        - Feature: "Ergonomic Handle"
          Value: "Reduced wrist fatigue during extended use"
          Job: "Use tool comfortably for long periods"

        - Feature: "Fast Charging"
          Value: "Never wait for power - quick top-ups during busy day"
          Job: "Maintain productivity without interruption"

        Format as JSON:
        {{
          "value_proposition": "...",
          "job_to_be_done": "..."
        }}
        """

        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            result = json.loads(response.content)

            # Validate against reviews
            validation = self._validate_mapping(feature, result['value_proposition'], reviews)

            return ValueMapping(
                feature=feature.name,
                value_proposition=result['value_proposition'],
                job_to_be_done=result['job_to_be_done'],
                validation_strength=validation['strength'],
                mention_percentage=validation['percentage'],
                sentiment_score=validation['sentiment'],
                evidence=validation['evidence']
            )
        except Exception as e:
            print(f"LLM mapping failed: {e}, falling back to rule-based")
            return self._rule_based_mapping(feature, reviews)

    def _rule_based_mapping(self, feature: Feature, reviews: List[str]) -> ValueMapping:
        """Rule-based feature-to-value mapping"""
        # Simple mapping rules for common features
        value_map = {
            'battery': {
                'value': 'Extended use without recharging',
                'job': 'Power devices throughout the day'
            },
            'fast charging': {
                'value': 'Quick top-ups during busy day',
                'job': 'Minimize downtime waiting for power'
            },
            'wireless': {
                'value': 'Freedom from cables and tangles',
                'job': 'Use device anywhere without restrictions'
            },
            'waterproof': {
                'value': 'Use in wet conditions without worry',
                'job': 'Protect device from water damage'
            },
            'ergonomic': {
                'value': 'Comfortable use during extended periods',
                'job': 'Reduce fatigue and strain'
            }
        }

        feature_lower = feature.name.lower()
        default_mapping = {
            'value': f'Benefit from {feature.name}',
            'job': f'Task requiring {feature.name}'
        }

        mapping = value_map.get(feature_lower, default_mapping)

        # Validate against reviews
        validation = self._validate_mapping(feature, mapping['value'], reviews)

        return ValueMapping(
            feature=feature.name,
            value_proposition=mapping['value'],
            job_to_be_done=mapping['job'],
            validation_strength=validation['strength'],
            mention_percentage=validation['percentage'],
            sentiment_score=validation['sentiment'],
            evidence=validation['evidence']
        )

    def _validate_mapping(
        self, feature: Feature, value_proposition: str, reviews: List[str]
    ) -> Dict[str, Any]:
        """Validate feature-to-value mapping against reviews"""
        feature_keywords = feature.name.lower().split()
        value_keywords = value_proposition.lower().split()[:5]  # First 5 words

        mention_count = 0
        sentiment_scores = []
        evidence = []

        for review in reviews[:100]:  # Sample 100 reviews
            review_lower = review.lower()

            # Check if feature is mentioned
            if any(keyword in review_lower for keyword in feature_keywords):
                mention_count += 1

                # Extract evidence
                if len(evidence) < 5:  # Keep up to 5 examples
                    # Find sentence with feature mention
                    sentences = review.split('.')
                    for sentence in sentences:
                        if any(keyword in sentence.lower() for keyword in feature_keywords):
                            evidence.append(sentence.strip())
                            break

                # Simple sentiment (positive/negative words)
                positive_words = ['great', 'excellent', 'love', 'perfect', 'amazing', 'good']
                negative_words = ['bad', 'poor', 'terrible', 'hate', 'worst', 'awful']

                review_words = review_lower.split()
                positive_count = sum(1 for word in review_words if word in positive_words)
                negative_count = sum(1 for word in review_words if word in negative_words)

                if positive_count > negative_count:
                    sentiment_scores.append(1.0)
                elif negative_count > positive_count:
                    sentiment_scores.append(-1.0)
                else:
                    sentiment_scores.append(0.0)

        # Calculate validation metrics
        total_reviews = len(reviews)
        mention_percentage = (mention_count / total_reviews * 100) if total_reviews > 0 else 0

        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0.0

        # Determine validation strength
        if mention_percentage > 50:
            strength = "Strong"
        elif mention_percentage > 20:
            strength = "Mixed"
        elif mention_percentage > 5:
            strength = "Weak"
        else:
            strength = "None"

        return {
            'strength': strength,
            'percentage': mention_percentage,
            'sentiment': avg_sentiment,
            'evidence': evidence
        }

    def extract_all_mappings(
        self, product: Dict[str, Any], reviews: List[str], use_llm: bool = True
    ) -> List[ValueMapping]:
        """
        Extract all feature-to-value mappings for a product

        Args:
            product: Product dictionary
            reviews: List of customer reviews
            use_llm: Whether to use LLM for mapping

        Returns:
            List of ValueMapping objects
        """
        # Extract features
        features_dict = self.extract_features(product)

        # Combine all features
        all_features = (
            features_dict['attributes'] +
            features_dict['features'] +
            features_dict['unique_features']
        )

        # Map each feature to value
        mappings = []
        for feature in all_features:
            mapping = self.map_feature_to_value(feature, reviews, use_llm)
            mappings.append(mapping)

        # Sort by validation strength
        strength_order = {"Strong": 0, "Mixed": 1, "Weak": 2, "None": 3}
        mappings.sort(key=lambda m: strength_order.get(m.validation_strength, 4))

        return mappings


def main():
    """CLI interface for feature-to-value mapping"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python feature_value_mapper.py <product.json> [reviews.json]")
        sys.exit(1)

    # Load product data
    with open(sys.argv[1], 'r') as f:
        product = json.load(f)

    # Load reviews if provided
    reviews = []
    if len(sys.argv) >= 3:
        with open(sys.argv[2], 'r') as f:
            reviews_data = json.load(f)
            reviews = [r.get('text', '') for r in reviews_data]

    # Extract mappings
    mapper = FeatureValueMapper()
    mappings = mapper.extract_all_mappings(product, reviews, use_llm=False)

    # Output results
    print(json.dumps([asdict(m) for m in mappings], indent=2))


if __name__ == '__main__':
    main()
