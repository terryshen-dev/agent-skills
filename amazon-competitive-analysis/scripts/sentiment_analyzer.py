#!/usr/bin/env python3
"""
Sentiment Gap Analyzer for Amazon Product Reviews

Compares marketing claims from product listings with customer sentiment from reviews
to identify gaps, overpromises, and missed opportunities.
"""

import re
import json
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass
from collections import Counter


@dataclass
class ClaimedBenefit:
    """A benefit claimed in marketing materials"""
    claim: str
    source: str  # "title", "bullets", "description"
    validation_status: str  # "Validated", "Partially Validated", "Not Validated"


@dataclass
class CustomerReality:
    """A benefit customers actually experience"""
    benefit: str
    source: str  # "reviews"
    sentiment_score: float  # -1.0 to 1.0
    marketing_status: str  # "Marketed", "Not Marketed"


@dataclass
class SentimentGap:
    """Represents a gap between claims and reality"""
    feature: str
    claim: str
    reality: str
    gap_type: str  # "Overpromised", "Undermarketed", "Validated"
    evidence: Dict[str, Any]


class SentimentGapAnalyzer:
    """Analyze sentiment gaps between marketing claims and customer reality"""

    def __init__(self, llm=None):
        self.llm = llm
        self.positive_words = self._load_sentiment_words('positive')
        self.negative_words = self._load_sentiment_words('negative')

    def _load_sentiment_words(self, sentiment_type: str) -> set:
        """Load sentiment word lists"""
        if sentiment_type == 'positive':
            return {
                'great', 'excellent', 'love', 'perfect', 'amazing', 'good',
                'awesome', 'fantastic', 'wonderful', 'best', 'happy',
                'pleased', 'satisfied', 'impressed', 'recommend', 'works',
                'easy', 'convenient', 'helpful', 'useful', 'quality'
            }
        else:  # negative
            return {
                'bad', 'poor', 'terrible', 'hate', 'worst', 'awful',
                'disappointed', 'waste', 'useless', 'broken', 'cheap',
                'difficult', 'frustrating', 'annoying', 'problem', 'issue',
                'fail', 'doesn\'t work', 'didn\'t work', 'return', 'refund'
            }

    def extract_claims(self, product: Dict[str, Any]) -> List[ClaimedBenefit]:
        """Extract claimed benefits from product marketing materials"""
        claims = []

        # Extract from title
        title = product.get('title', '')
        title_claims = self._extract_claims_from_text(title, 'title')
        claims.extend(title_claims)

        # Extract from bullets
        bullets = product.get('bullets', [])
        if isinstance(bullets, str):
            bullets = [bullets]

        for bullet in bullets:
            bullet_claims = self._extract_claims_from_text(bullet, 'bullets')
            claims.extend(bullet_claims)

        # Extract from description
        description = product.get('description', '')
        desc_claims = self._extract_claims_from_text(description, 'description')
        claims.extend(desc_claims)

        return claims

    def _extract_claims_from_text(self, text: str, source: str) -> List[ClaimedBenefit]:
        """Extract benefit claims from text"""
        if not text:
            return []

        claims = []

        # Pattern: Benefit claim indicators
        benefit_patterns = [
            r'(?:easy|simple|quick|fast|rapid)\s+(\w+)',
            r'(\w+(?:\s+\w+)?(?:\s+\w+)?)\s+(?:feature|benefit|advantage)',
            r'(?:provides|offers|delivers|gives)\s+(\w+(?:\s+\w+)?)',
            r'(?:helps|enables|allows)\s+(?:you\s+)?(\w+(?:\s+\w+)?)',
        ]

        for pattern in benefit_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                claim = match.group(0)
                claims.append(ClaimedBenefit(
                    claim=claim,
                    source=source,
                    validation_status="Unknown"
                ))

        # Extract adjectives + nouns as potential claims
        adj_noun_pattern = r'(\w+)\s+(\w+)'
        for match in re.finditer(adj_noun_pattern, text):
            adj, noun = match.groups()
            if len(adj) > 3 and len(noun) > 3:  # Filter short words
                claims.append(ClaimedBenefit(
                    claim=f"{adj} {noun}",
                    source=source,
                    validation_status="Unknown"
                ))

        return claims

    def analyze_reviews(
        self, reviews: List[str], claims: List[ClaimedBenefit]
    ) -> Tuple[List[CustomerReality], Dict[str, Dict]]:
        """Analyze customer reviews for sentiment and realities"""
        customer_realities = []
        claim_validation = {claim.claim: {'mentions': 0, 'sentiment_scores': []}
                          for claim in claims}

        for review in reviews:
            # Extract customer realities from review
            realities = self._extract_customer_realities(review)
            customer_realities.extend(realities)

            # Validate claims against this review
            for claim in claims:
                validation = self._validate_claim_in_review(claim, review)
                if validation['mentioned']:
                    claim_validation[claim.claim]['mentions'] += 1
                    if validation['sentiment'] is not None:
                        claim_validation[claim.claim]['sentiment_scores'].append(
                            validation['sentiment']
                        )

        # Update claim validation status
        for claim in claims:
            data = claim_validation[claim.claim]
            if data['mentions'] > 0:
                avg_sentiment = sum(data['sentiment_scores']) / len(data['sentiment_scores'])
                if avg_sentiment > 0.3:
                    claim.validation_status = "Validated"
                elif avg_sentiment < -0.3:
                    claim.validation_status = "Not Validated"
                else:
                    claim.validation_status = "Partially Validated"
            else:
                claim.validation_status = "Not Validated"

        return customer_realities, claim_validation

    def _extract_customer_realities(self, review: str) -> List[CustomerReality]:
        """Extract what customers actually experience from reviews"""
        realities = []

        # Look for feature mentions + sentiment
        sentences = review.split('.')
        for sentence in sentences:
            # Check for positive sentiment
            if any(word in sentence.lower() for word in self.positive_words):
                sentiment = self._calculate_sentiment(sentence)
                if sentiment > 0.2:
                    # Extract the subject/feature
                    words = sentence.split()
                    for i, word in enumerate(words):
                        if word.istitle() and len(word) > 3:  # Potential feature
                            feature = ' '.join(words[i:min(i+3, len(words))])
                            realities.append(CustomerReality(
                                benefit=feature,
                                source='reviews',
                                sentiment_score=sentiment,
                                marketing_status='Unknown'
                            ))

            # Check for negative sentiment
            if any(word in sentence.lower() for word in self.negative_words):
                sentiment = self._calculate_sentiment(sentence)
                if sentiment < -0.2:
                    words = sentence.split()
                    for i, word in enumerate(words):
                        if word.istitle() and len(word) > 3:
                            feature = ' '.join(words[i:min(i+3, len(words))])
                            realities.append(CustomerReality(
                                benefit=feature,
                                source='reviews',
                                sentiment_score=sentiment,
                                marketing_status='Unknown'
                            ))

        return realities

    def _validate_claim_in_review(
        self, claim: ClaimedBenefit, review: str
    ) -> Dict[str, Any]:
        """Check if a claim is mentioned in a review"""
        review_lower = review.lower()
        claim_words = claim.claim.lower().split()

        # Check if claim words appear in review
        mentioned = any(word in review_lower for word in claim_words if len(word) > 3)

        sentiment = None
        if mentioned:
            sentiment = self._calculate_sentiment(review)

        return {
            'mentioned': mentioned,
            'sentiment': sentiment
        }

    def _calculate_sentiment(self, text: str) -> float:
        """Calculate sentiment score for text (-1.0 to 1.0)"""
        words = text.lower().split()
        positive_count = sum(1 for word in words if word in self.positive_words)
        negative_count = sum(1 for word in words if word in self.negative_words)

        total = positive_count + negative_count
        if total == 0:
            return 0.0

        return (positive_count - negative_count) / total

    def identify_gaps(
        self,
        claims: List[ClaimedBenefit],
        customer_realities: List[CustomerReality],
        claim_validation: Dict[str, Dict]
    ) -> List[SentimentGap]:
        """Identify sentiment gaps between claims and realities"""
        gaps = []

        # Identify overpromised features
        for claim in claims:
            data = claim_validation[claim.claim]
            if data['mentions'] > 0:
                avg_sentiment = sum(data['sentiment_scores']) / len(data['sentiment_scores'])
                if avg_sentiment < -0.3:
                    # Find what customers actually say
                    reality = self._find_reality_for_claim(claim, customer_realities)

                    gaps.append(SentimentGap(
                        feature=claim.claim,
                        claim=claim.claim,
                        reality=reality if reality else "Doesn't work as advertised",
                        gap_type="Overpromised",
                        evidence={
                            'claim_source': claim.source,
                            'negative_mentions': data['mentions'],
                            'avg_sentiment': avg_sentiment
                        }
                    ))

        # Identify undermarketed features (realities not in claims)
        claimed_benefits = set(claim.claim.lower() for claim in claims)

        for reality in customer_realities:
            if reality.sentiment_score > 0.5:  # Strongly positive
                # Check if this is marketed
                is_marketed = any(
                    claimed in reality.benefit.lower()
                    for claimed in claimed_benefits
                )

                if not is_marketed:
                    reality.marketing_status = "Not Marketed"

                    gaps.append(SentimentGap(
                        feature=reality.benefit,
                        claim="Not mentioned in marketing",
                        reality=reality.benefit,
                        gap_type="Undermarketed",
                        evidence={
                            'positive_sentiment': reality.sentiment_score,
                            'source': 'customer reviews'
                        }
                    ))

        # Identify validated benefits
        for claim in claims:
            if claim.validation_status == "Validated":
                gaps.append(SentimentGap(
                    feature=claim.claim,
                    claim=claim.claim,
                    reality=f"Customers confirm: {claim.claim}",
                    gap_type="Validated",
                    evidence={
                        'claim_source': claim.source,
                        'positive_mentions': claim_validation[claim.claim]['mentions']
                    }
                ))

        return gaps

    def _find_reality_for_claim(
        self, claim: ClaimedBenefit, realities: List[CustomerReality]
    ) -> str:
        """Find what customers actually say about a claimed feature"""
        claim_words = set(claim.claim.lower().split())

        for reality in realities:
            reality_words = set(reality.benefit.lower().split())
            overlap = claim_words & reality_words
            if len(overlap) > 0:
                return reality.benefit

        return "Not mentioned in positive reviews"

    def analyze_complaints(
        self, reviews: List[str], star_ratings: List[int] = None
    ) -> Dict[str, Any]:
        """Analyze 1-3 star reviews for recurring complaints"""
        if star_ratings is None:
            star_ratings = [1] * len(reviews)  # Assume all are complaints

        complaints = []

        for review, rating in zip(reviews, star_ratings):
            if rating <= 3:
                # Extract complaints
                complaint_patterns = [
                    r'(?:problem|issue|concern)\s+(?:with|is)\s+(\w+(?:\s+\w+)?)',
                    r'(?:hard|difficult|impossible)\s+to\s+(\w+)',
                    r'(?:doesn\'t|won\'t|didn\'t)\s+(\w+)',
                    r'(?:broken|defective|failed)\s+(\w+)',
                ]

                for pattern in complaint_patterns:
                    matches = re.finditer(pattern, review, re.IGNORECASE)
                    for match in matches:
                        complaints.append(match.group(0))

        # Count most common complaints
        complaint_counts = Counter(complaints)

        return {
            'total_complaints': len(complaints),
            'top_complaints': complaint_counts.most_common(10),
            'complaint_percentage': len(complaints) / len(reviews) * 100 if reviews else 0
        }


def main():
    """CLI interface for sentiment gap analysis"""
    import sys

    if len(sys.argv) < 3:
        print("Usage: python sentiment_analyzer.py <product.json> <reviews.json>")
        sys.exit(1)

    # Load product data
    with open(sys.argv[1], 'r') as f:
        product = json.load(f)

    # Load reviews
    with open(sys.argv[2], 'r') as f:
        reviews_data = json.load(f)
        reviews = [r.get('text', '') for r in reviews_data]
        star_ratings = [r.get('rating', 1) for r in reviews_data]

    # Analyze
    analyzer = SentimentGapAnalyzer()

    # Extract claims
    claims = analyzer.extract_claims(product)

    # Analyze reviews
    customer_realities, claim_validation = analyzer.analyze_reviews(reviews, claims)

    # Identify gaps
    gaps = analyzer.identify_gaps(claims, customer_realities, claim_validation)

    # Analyze complaints
    complaints = analyzer.analyze_complaints(reviews, star_ratings)

    # Output results
    result = {
        'claimed_benefits': [
            {
                'claim': c.claim,
                'source': c.source,
                'validation_status': c.validation_status
            }
            for c in claims
        ],
        'sentiment_gaps': [
            {
                'feature': g.feature,
                'claim': g.claim,
                'reality': g.reality,
                'gap_type': g.gap_type,
                'evidence': g.evidence
            }
            for g in gaps
        ],
        'complaints': complaints
    }

    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
