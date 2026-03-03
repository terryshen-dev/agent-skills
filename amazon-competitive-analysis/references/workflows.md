# Multi-Agent Workflow Orchestration

## 4-Agent Pipeline Architecture

### Agent 1: Scraper Agent (Data Extraction)
**Purpose:** Extract and normalize raw product data from CSV

**Input:** CSV file with Amazon product data
**Output:** Structured product dictionaries

```python
# Already implemented in DataProcessor
processor.load_csv('products.csv')
processor.clean_data()
```

**Key Operations:**
- Standardize column names (title, price, rating, reviews, bullets, etc.)
- Extract text fields (description, bullet points)
- Handle missing/null values
- Sample products for analysis (max 50 for token efficiency)

### Agent 2: Feature Extraction Agent
**Purpose:** Identify and categorize product attributes/features

**Input:** Product dictionary (title, bullets, description, technical specs)
**Output:** Structured feature taxonomy

```python
from langchain_openai import ChatOpenAI

def extract_features(product, llm):
    prompt = f"""
    Analyze this Amazon product and extract:

    PRODUCT DATA:
    Title: {product.get('title')}
    Bullet Points: {product.get('bullets', [])}
    Description: {product.get('description', '')}
    Technical Details: {product.get('technical_details', {})}

    Categorize into:
    1. ATTRIBUTES: Hard specs (battery capacity, material, dimensions, weight)
    2. FEATURES: Functional capabilities (fast charging, waterproof, wireless)
    3. UNIQUE FEATURES: Proprietary/differentiating features (patented tech, exclusive design)

    For each item, provide:
    - Name: Clear identifier
    - Value: Specific spec or capability
    - Source: Where found (title/bullet/description/technical)
    - Confidence: High/Medium/Low

    Format as JSON.
    """

    response = llm.invoke([HumanMessage(content=prompt)])
    return parse_json(response.content)
```

**Output Schema:**
```json
{
  "attributes": [
    {"name": "Battery", "value": "5000mAh", "source": "technical_details", "confidence": "High"},
    {"name": "Material", "value": "Stainless Steel", "source": "bullets", "confidence": "High"}
  ],
  "features": [
    {"name": "Fast Charging", "value": "50% in 30 min", "source": "bullets", "confidence": "High"},
    {"name": "Waterproof", "value": "IPX7 rating", "source": "description", "confidence": "Medium"}
  ],
  "unique_features": [
    {"name": "Mag-Lock", "value": "Patented magnetic attachment", "source": "title", "confidence": "High"}
  ]
}
```

### Agent 3: Sentiment/Value Agent
**Purpose:** Map features to customer outcomes via review analysis

**Input:** Feature taxonomy + Customer reviews
**Output:** Feature-to-Value mappings with validation

```python
def map_feature_to_value(features, reviews, llm):
    prompt = f"""
    For each feature, identify the VALUE provided to customers.

    FEATURES:
    {format_features(features)}

    CUSTOMER REVIEWS:
    {format_reviews(reviews)}

    For each feature:
    1. Identify the HUMAN BENEFIT (what problem does it solve?)
    2. Validate against REVIEWS (do customers actually mention/care?)
    3. Rate validation strength: Strong/Mixed/Weak/None

    Example:
    Feature: "Ergonomic Handle"
    Value: "Reduces wrist fatigue during extended use"
    Validation: "Strong - 78% of reviews mention comfort during long sessions"

    Format as JSON mapping feature → value with validation data.
    """

    response = llm.invoke([HumanMessage(content=prompt)])
    return parse_f2v_mappings(response.content)
```

**Output Schema:**
```json
{
  "feature_value_mappings": [
    {
      "feature": "Fast Charging",
      "value": "Never wait for power - quick top-ups during busy day",
      "validation_strength": "Strong",
      "evidence": "94% positive reviews mention charging speed",
      "review_excerpts": ["Charges incredibly fast", "Back to full in no time"]
    },
    {
      "feature": "Ergonomic Handle",
      "value": "Reduced wrist fatigue for long-term use",
      "validation_strength": "Weak",
      "evidence": "Only 12% of reviews mention comfort",
      "review_excerpts": []
    }
  ]
}
```

### Agent 4: Strategist Agent (FOR Determination)
**Purpose:** Determine Marketing Frame of Reference

**Input:** All previous agents' outputs + product positioning signals
**Output:** Marketing FOR statement

```python
def determine_marketing_for(product, f2v_mappings, competitive_context, llm):
    prompt = f"""
    Act as a Senior Brand Strategist. Determine the Marketing Frame of Reference.

    PRODUCT:
    Title: {product['title']}
    Price: ${product['price']}
    Brand: {product['brand']}

    FEATURE-TO-VALUE MAPPINGS:
    {format_f2v_mappings(f2v_mappings)}

    COMPETITIVE CONTEXT:
    {format_competitors(competitive_context)}

    Analyze:
    1. TONE: professional/rugged/luxury/practical
    2. KEYWORDS: What terms define the positioning?
    3. TARGET AUDIENCE: Who is this for?
    4. MAIN RIVAL: What product category does it compete with?

    Determine FOR TYPE:
    - Category FOR: "Premium [category]" (specs-focused)
    - Goal-Based FOR: "Way to [achieve outcome]" (lifestyle-focused)
    - Competitor-Based FOR: "Affordable alternative to [Brand]" (value-focused)

    OUTPUT FORMAT:
    "[Product] is a [Category] that provides [Unique Value] for [Target Audience] unlike [Main Rival]"

    Include analysis of WHY this FOR was chosen.
    """

    response = llm.invoke([HumanMessage(content=prompt)])
    return parse_for_statement(response.content)
```

**Output Schema:**
```json
{
  "for_type": "Goal-Based",
  "for_statement": "Premium coffee maker for home baristas seeking café-quality lattes without the coffee shop price",
  "tone_analysis": {
    "tone": "Aspirational",
    "keywords": ["barista", "café-quality", "home", "premium"],
    "confidence": "High"
  },
  "target_audience": "Home coffee enthusiasts who value quality over convenience",
  "main_rival": "Coffee shop lattes ($5-6 per cup)",
  "rationale": "Focuses on outcome (café-quality at home) rather than specs or price"
}
```

## Orchestrating the Workflow

### Sequential Execution (Current LangGraph)
```python
# Already implemented in agent.py
workflow.add_node("validate_data", scraper_agent)
workflow.add_node("analyze_market", feature_extraction_agent)
workflow.add_node("extract_pros_cons", sentiment_value_agent)
workflow.add_node("analyze_performance", strategist_agent)
workflow.add_node("generate_report", report_generator)
```

### Parallel Execution Optimization
For large datasets (50+ products), run Agents 2-3 in parallel per product:

```python
from concurrent.futures import ThreadPoolExecutor

def analyze_product_parallel(product, llm):
    """Run feature extraction and sentiment analysis in parallel"""
    with ThreadPoolExecutor(max_workers=2) as executor:
        future_features = executor.submit(extract_features, product, llm)
        future_sentiment = executor.submit(analyze_sentiment, product['reviews'], llm)

        features = future_features.result()
        sentiment = future_sentiment.result()

    # Agent 4 depends on both 2 and 3
    for_statement = determine_marketing_for(product, features, sentiment, llm)

    return {
        'features': features,
        'sentiment': sentiment,
        'for_statement': for_statement
    }
```

## Error Handling

Each agent should include error handling:

```python
def extract_features(product, llm):
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        return parse_json(response.content)
    except Exception as e:
        logger.error(f"Feature extraction failed for {product.get('asin')}: {e}")
        return {
            "attributes": [],
            "features": [],
            "unique_features": [],
            "error": str(e)
        }
```

## Workflow Visualization

```
CSV Input
    ↓
[Agent 1: Scraper] → Structured Product Data
                         ↓
                    ┌────┴────┐
                    ↓         ↓
        [Agent 2: Feature Extraction]  [Agent 3: Sentiment] (can be parallel)
                    │         │
                    └────┬────┘
                         ↓
              [Agent 4: Strategist] → Marketing FOR
                         ↓
                   Report Generation → Markdown Output
```
