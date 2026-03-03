# Competitive Analysis Data Schema

## Complete Output Structure

```typescript
interface CompetitiveAnalysisResult {
  analysis_metadata: AnalysisMetadata;
  products: ProductAnalysis[];
  category_baseline: CategoryBaseline;
  competitive_insights: CompetitiveInsights;
}

interface AnalysisMetadata {
  timestamp: string;
  total_products_analyzed: number;
  sample_size: number;  // if sampled from larger dataset
  analysis_version: string;
  model_used: string;
}

interface ProductAnalysis {
  asin: string;
  title: string;
  brand: string;
  price: number;
  feature_taxonomy: FeatureTaxonomy;
  feature_value_mappings: FeatureValueMapping[];
  marketing_for: MarketingFOR;
  sentiment_analysis: SentimentAnalysis;
  positioning: Positioning;
}

interface FeatureTaxonomy {
  attributes: Attribute[];
  features: Feature[];
  unique_features: UniqueFeature[];
}

interface Attribute {
  name: string;           // e.g., "Battery Capacity"
  value: string;          // e.g., "5000mAh"
  source: string;         // "title" | "bullets" | "description" | "technical_details"
  confidence: "High" | "Medium" | "Low";
}

interface Feature {
  name: string;           // e.g., "Fast Charging"
  value: string;          // e.g., "50% in 30 minutes"
  source: string;
  confidence: "High" | "Medium" | "Low";
}

interface UniqueFeature {
  name: string;           // e.g., "Mag-Lock Technology"
  value: string;          // e.g., "Patented magnetic attachment system"
  source: string;
  confidence: "High" | "Medium" | "Low";
  differentiation_type: "Proprietary Tech" | "Rare Combination" | "Premium Variation";
}

interface FeatureValueMapping {
  feature: string;        // From feature taxonomy
  value_proposition: string;  // Human benefit
  job_to_be_done: string;     // What problem does it solve?
  validation_strength: "Strong" | "Mixed" | "Weak" | "None";
  evidence: {
    mention_percentage: number;  // % of reviews mentioning this
    sentiment_score: number;      // -1.0 to 1.0
    review_excerpts: string[];
    common_phrases: string[];
  };
}

interface MarketingFOR {
  for_type: "Category" | "Goal-Based" | "Competitor-Based";
  for_statement: string;  // "[Product] is a [Category] that provides [Unique Value] for [Target Audience] unlike [Main Rival]"
  tone_analysis: {
    tone: "Professional" | "Rugged" | "Luxury" | "Practical" | "Aspirational";
    keywords: string[];
    confidence: number;   // 0-1
  };
  target_audience: string;
  main_rival: string;
  rationale: string;
}

interface SentimentAnalysis {
  sentiment_gap: SentimentGap;
  claimed_benefits: ClaimedBenefit[];
  customer_realities: CustomerReality[];
}

interface SentimentGap {
  overpromised_features: FeatureGap[];
  missed_opportunities: FeatureGap[];
  validated_benefits: FeatureGap[];
}

interface FeatureGap {
  feature: string;
  claim: string;         // What marketing says
  reality: string;       // What customers say
  gap_type: "Overpromised" | "Undermarketed" | "Validated";
  evidence: {
    one_star_complaints: number;
    five_star_praises: number;
    common_phrases: string[];
  };
}

interface ClaimedBenefit {
  claim: string;
  source: string;        // "title" | "bullets" | "description"
  validation_status: "Validated" | "Partially Validated" | "Not Validated";
}

interface CustomerReality {
  benefit: string;
  source: "reviews";     // From 4-5 star reviews
  marketing_status: "Marketed" | "Not Marketed";  // Is this promoted?
}

interface Positioning {
  quadrant: "Premium Leaders" | "Aspirational" | "Value Plays" | "Budget Options";
  price_position: "High" | "Medium" | "Low";  // Relative to category
  quality_position: "High" | "Medium" | "Low";  // Based on rating/reviews
  competitive_advantages: string[];
  competitive_disadvantages: string[];
  white_space_opportunities: string[];
}

interface CategoryBaseline {
  total_products_analyzed: number;
  common_attributes: CommonAttribute[];
  common_features: CommonFeature[];
  feature_frequencies: FeatureFrequency[];
  price_distribution: {
    min: number;
    max: number;
    median: number;
    percentiles: { [key: string]: number };
  };
}

interface CommonAttribute {
  name: string;
  presence_percentage: number;  // % of products with this attribute
  typical_values: string[];
}

interface CommonFeature {
  name: string;
  presence_percentage: number;
  typical_values: string[];
}

interface FeatureFrequency {
  feature: string;
  count: number;
  percentage: number;
}

interface CompetitiveInsights {
  market_segments: MarketSegment[];
  for_clusters: FORCluster[];
  opportunity_gaps: OpportunityGap[];
}

interface MarketSegment {
  name: string;
  size_estimate: number;  // Estimated market share
  characteristics: string[];
  typical_for: string;
  price_range: [number, number];
}

interface FORCluster {
  for_type: string;
  count: number;
  representative_products: string[];  // ASINs
  common_keywords: string[];
  price_range: [number, number];
}

interface OpportunityGap {
  gap_type: "Positioning" | "Feature" | "Price" | "Audience";
  description: string;
  evidence: string;
  potential_products: string[];  // ASINs that could fill this gap
}
```

## Markdown Report Schema

```markdown
# Amazon Competitive Analysis Report

## Executive Summary
[Brief overview of key findings]

## Market Overview
- Total Products Analyzed: N
- Price Range: $X - $Y
- Market Segments: [list]

## Marketing Frames of Reference

### Category-Based FOR
| ASIN | Product | Positioning Statement |
|------|---------|---------------------|
| B0... | Product | "Premium coffee maker for enthusiasts" |

### Goal-Based FOR
[Similar table]

### Competitor-Based FOR
[Similar table]

## Feature-to-Value Mapping Analysis

### Most Validated Features
| Feature | Value Proposition | Validation | % Reviews |
|---------|-------------------|------------|-----------|
| Fast Charging | Quick top-ups during busy day | ✅ Strong | 94% |

### Overpromised Features
| Feature | Claim | Reality | Gap Type |
|---------|-------|---------|----------|
| Easy to Clean | "Simple maintenance" | Top complaint: hard to clean | ❌ Overpromised |

### Missed Opportunities
| Feature | Customer Love | Marketing Status |
|---------|---------------|------------------|
| Durability | "Built to last" in 87% reviews | ⚠️ Not marketed |

## Sentiment Gap Analysis
[Detailed breakdown of claims vs. reality]

## Competitive Positioning Matrix
[2x2 grid visualization]

## Recommendations
[Actionable insights]
```

## JSON Export Schema

```json
{
  "analysis_metadata": {...},
  "products": [
    {
      "asin": "B0...",
      "feature_taxonomy": {...},
      "feature_value_mappings": [...],
      "marketing_for": {...},
      "sentiment_analysis": {...},
      "positioning": {...}
    }
  ],
  "category_baseline": {...},
  "competitive_insights": {...}
}
```

## CSV Export Schema

For spreadsheet analysis:

```csv
ASIN,Title,Brand,Price,Rating,Reviews,FOR_Type,FOR_Statement,Primary_Feature,Primary_Value,Validation_Strength,Quadrant,Price_Position,Quality_Position
B0...,Product Name,Brand,29.99,4.5,1234,Goal-Based,"Premium coffee maker for home baristas",Fast Charging,Quick top-ups,Strong,Premium Leaders,High,High
```

## Validation Rules

- `validation_strength` must be one of: "Strong" (>70% mentions), "Mixed" (30-70%), "Weak" (<30%), "None" (0%)
- `for_type` must be one of: "Category", "Goal-Based", "Competitor-Based"
- `quadrant` must be one of: "Premium Leaders", "Aspirational", "Value Plays", "Budget Options"
- `mention_percentage` must be between 0 and 100
- `sentiment_score` must be between -1.0 and 1.0
