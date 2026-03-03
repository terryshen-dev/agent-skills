---
name: amazon-competitive-analysis
description: Advanced Amazon competitive analysis using multi-agent workflow for feature extraction, sentiment analysis, and marketing positioning. Use when analyzing Amazon products from CSV data for competitive intelligence, feature-to-value mapping, marketing frame of reference determination, product performance benchmarking, customer sentiment gap analysis, or batch portfolio analysis. Integrates with existing LangGraph agents in amazon_product_analyze_agent project.
---

# Amazon Competitive Analysis Skill

Multi-agent workflow for deep Amazon competitive intelligence beyond surface-level product data reading.

## Quick Start

Analyze Amazon products with feature-to-value mapping:

```python
from amazon_product_analyze_agent.core.agent import AmazonProductAnalyzer
from amazon_product_analyze_agent.data.processor import DataProcessor

# Load and process CSV
processor = DataProcessor()
processor.load_csv('products.csv')
processor.clean_data()
analysis_data = processor.extract_analysis_data()

# Run competitive analysis
analyzer = AmazonProductAnalyzer(openai_api_key=os.getenv('OPENAI_API_KEY'))
result = analyzer.analyze(analysis_data)

# Output includes:
# - Feature-to-value mappings
# - Marketing frame of reference
# - Sentiment gap analysis
# - Competitive positioning
```

## Core Workflow: Multi-Agent Pipeline

The competitive analysis uses a **4-agent agentic workflow** (not single-prompt analysis):

1. **Scraper Agent** → Extracts raw data from CSV (titles, bullets, descriptions, reviews)
2. **Feature Extraction Agent** → Identifies hard attributes and soft features
3. **Sentiment/Value Agent** → Analyzes reviews for "Jobs to be Done"
4. **Strategist Agent** → Maps to Marketing Frame of Reference (FOR)

See [references/workflows.md](references/workflows.md) for detailed agent orchestration.

## Feature-to-Value (F2V) Framework

The core intelligence: mapping features → customer outcomes.

**Example:**
- Feature: "Ergonomic handle"
- Value: "Reduced wrist fatigue for long-term use"
- Validation: Check reviews for actual customer perception

Use [scripts/feature_value_mapper.py](scripts/feature_value_mapper.py) to extract and map features from product data.

## Analysis Output Schema

| Category | Description | Source |
|----------|-------------|--------|
| **Attributes** | Static specs (5000mAh, Stainless Steel) | Technical Details |
| **Features** | Functional capabilities (Fast Charging) | Bullet Points/Description |
| **Unique Features** | Proprietary tech (Patented Mag-Lock) | Category Baseline Comparison |
| **Value Mapping** | Feature → Human benefit | AI Analysis + Review Validation |
| **Frame of Reference** | Competitive category positioning | Category Path + Keywords |

Full schema: [references/data_schema.md](references/data_schema.md)

## Marketing Frame of Reference (FOR)

Determine how competitors position themselves:

### FOR Types

**Category FOR:** "Premium coffee maker" (specs-focused)
- Keywords: technical, specifications, performance metrics
- Tone: professional, feature-centric

**Goal-Based FOR:** "Café-quality lattes at home" (lifestyle-focused)
- Keywords: experience, result, transformation
- Tone: aspirational, benefit-driven

**Competitor-Based FOR:** "Affordable alternative to [Top Brand]" (price/value)
- Keywords: vs, alternative, better than, save
- Tone: comparative, value-focused

### FOR Detection Logic

```python
def analyze_frame_of_reference(product_data, reviews):
    """
    Determines Marketing FOR by analyzing:
    1. Tone: professional/rugged/luxury
    2. Keywords: cheap/professional grade/experience
    3. Synthesis: Positioning statement
    """
    # Use Strategist Agent with FOR prompt
    # See references/for_detection.md
```

**Output Format:**
"[Product] is a [Category] that provides [Unique Value] for [Target Audience] unlike [Main Rival]"

## Use Cases

### Individual Product Analysis
Deep dive into single product positioning:

```python
# Single ASIN analysis
product = analysis_data['products'][0]
f2v_mapping = extract_feature_value_map(product)
for_statement = determine_frame_of_reference(product)
sentiment_gap = analyze_sentiment_gap(product['reviews'])
```

### Competitor Comparison
Side-by-side analysis of 2-5 products:

```python
# Compare specific ASINs
competitors = [p for p in analysis_data['products']
               if p['asin'] in ['ASIN1', 'ASIN2', 'ASIN3']]
comparison = comparative_analysis(competitors)
# Returns positioning matrix, feature gaps, FOR conflicts
```

### Batch Portfolio Analysis
Analyze 50+ products for patterns:

```python
# Full portfolio analysis
portfolio_results = batch_analyze(analysis_data['products'])
# Returns market segments, FOR clusters, opportunity gaps
```

## Integration with Existing System

This skill extends the existing `amazon_product_analyze_agent` LangGraph workflow:

**Current nodes:** validate_data → analyze_market → extract_pros_cons → analyze_performance → generate_report

**Enhanced nodes** (use this skill):
- `analyze_market` → Adds Feature-to-Value mapping
- `extract_pros_cons` → Adds Sentiment Gap Analysis
- `analyze_performance` → Adds Marketing FOR determination

Modify agent prompts in `amazon_product_analyze_agent/core/agent.py` to include:

```python
# In _analyze_market node
market_prompt += """
ADDITIONAL REQUIREMENTS:
- Perform Feature-to-Value mapping for all products
- Identify Unique Features vs. Category Baseline
- Map each feature to customer outcome
"""

# In _extract_pros_cons node
pros_cons_prompt += """
ADDITIONAL REQUIREMENTS:
- Sentiment Gap Analysis: Compare marketing claims vs. review sentiment
- Identify recurring complaints in 1-3 star reviews
- Validate claimed benefits against actual customer experience
"""

# In _analyze_performance node
performance_prompt += """
ADDITIONAL REQUIREMENTS:
- Determine Marketing Frame of Reference for each product
- Map products on positioning grid (Price vs. Quality)
- Identify positioning white space
"""
```

## Advanced Features

### Sentiment Gap Analysis
Compare brand claims vs. customer reality:

```python
# Marketing claims from bullets
claims = extract_claims(product['bullet_points'])

# Customer sentiment from reviews
sentiment = analyze_reviews(product['reviews'])

# Gap identification
gaps = identify_sentiment_gaps(claims, sentiment)
# Returns: overpromised_features, missing_values, validated_benefits
```

### Competitive Positioning Matrix
Map products on 2x2 grid:

```
High Quality │ Premium Leaders   │ Aspirational
─────────────┼──────────────────┼────────────────
Low Quality  │ Budget Options    │ Value Plays
             ───────────────────┼────────────────
             Low Price           │ High Price
```

Generate with [scripts/positioning_matrix.py](scripts/positioning_matrix.py).

### Category Baseline Detection
Identify what's "unique" vs. "standard":

```python
# Build category baseline from all products
baseline = extract_category_baseline(analysis_data['products'])

# Compare each product to baseline
for product in analysis_data['products']:
    unique_features = identify_unique_features(product, baseline)
    # Returns: proprietary tech, rare combinations, premium variations
```

## Output Formats

### Markdown Report (Default)
Generated by `_generate_report` node in existing workflow. Enhanced sections:

```markdown
## Competitive Positioning

### Marketing Frames of Reference
| Product | FOR Type | Positioning Statement |
|---------|----------|----------------------|
| ASIN123 | Goal-Based | "Premium coffee maker for home baristas" |

### Feature-to-Value Mapping
| Feature | Value Proposition | Customer Validation |
|---------|-------------------|---------------------|
| Fast Charging | 50% charge in 30 min | ✅ 94% positive mentions |
| Ergonomic Handle | Reduced fatigue | ⚠️ Only 12% mention this |

### Sentiment Gap Analysis
**Claimed Benefits vs. Customer Reality:**
- ✅ **Validated:** Long battery life (claimed 48h, actual 46h per reviews)
- ❌ **Overpromised:** "Easy to clean" (top complaint: hard to clean)
- ⚠️ **Missed Opportunity:** Durability (customers love, not marketed)
```

### JSON/Structured Data
For programmatic use:

```python
result = {
    "products": [...],
    "feature_value_mappings": {...},
    "marketing_fors": {...},
    "sentiment_gaps": {...},
    "positioning_matrix": {...}
}
```

## Reference Guides

- **[workflows.md](references/workflows.md)** - Multi-agent orchestration patterns
- **[data_schema.md](references/data_schema.md)** - Complete output schema definitions
- **[for_detection.md](references/for_detection.md)** - Frame of Reference detection logic
- **[prompt_templates.md](references/prompt_templates.md)** - Agent prompt templates

## Scripts

- **[feature_value_mapper.py](scripts/feature_value_mapper.py)** - Extract and categorize features
- **[sentiment_analyzer.py](scripts/sentiment_analyzer.py)** - Review sentiment gap analysis
- **[for_detector.py](scripts/for_detector.py)** - Marketing FOR determination
- **[positioning_matrix.py](scripts/positioning_matrix.py)** - Competitive positioning visualization
