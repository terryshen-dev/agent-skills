# Marketing Frame of Reference Detection

## FOR Type Classification

### 1. Category FOR
**Definition:** Product positioned within traditional category boundaries based on specifications

**Characteristics:**
- Focus on technical specs and features
- Professional, feature-centric language
- Comparison within category (not across categories)
- Emphasis on performance metrics

**Indicators:**
- Keywords: specifications, performance, capacity, technical, professional, industrial, commercial
- Tone: Informative, factual, specification-driven
- Title structure: "[Category Name] + [Key Specs]"
- Bullets focus: Feature lists, technical details

**Examples:**
- "Professional 5000mAh Power Bank with Fast Charging"
- "Commercial-Grade Blender 1200W Stainless Steel"
- "Industrial LED Work Light 5000 Lumens"

**Detection Logic:**
```python
def detect_category_for(product):
    signals = {
        'title_has_specs': bool(re.search(r'\d+\s*(mAh|W|lumens|Hz|V)', product['title'])),
        'bullets_feature_focused': count_feature_bullets(product['bullets']) / len(product['bullets']) > 0.7,
        'has_technical_details': bool(product.get('technical_details')),
        'professional_keywords': has_keywords(product, ['professional', 'commercial', 'industrial', 'grade']),
    }
    return sum(signals.values()) >= 3
```

### 2. Goal-Based FOR
**Definition:** Product positioned as a means to achieve a desired outcome or lifestyle

**Characteristics:**
- Focus on end result, not features
- Aspirational, benefit-driven language
- Emotional appeals (experience, transformation)
- Lifestyle imagery (even in text descriptions)

**Indicators:**
- Keywords: experience, enjoy, achieve, transform, lifestyle, home, office, travel, adventure
- Tone: Aspirational, inspirational, benefit-focused
- Title structure: "[Desired Outcome] + [for/prefix] + [Target Use Case]"
- Bullets focus: Benefits, outcomes, use cases

**Examples:**
- "Café-Quality Lattes at Home"
- "Transform Your Morning Routine"
- "Freedom to Work Anywhere"

**Detection Logic:**
```python
def detect_goal_based_for(product):
    signals = {
        'title_has_outcome': bool(re.search(r'(experience|enjoy|achieve|transform|freedom)', product['title'], re.I)),
        'bullets_benefit_focused': count_benefit_bullets(product['bullets']) / len(product['bullets']) > 0.6,
        'lifestyle_keywords': has_keywords(product, ['lifestyle', 'home', 'office', 'travel', 'adventure', 'routine']),
        'emotional_language': has_emotional_words(product['description']),
    }
    return sum(signals.values()) >= 3
```

### 3. Competitor-Based FOR
**Definition:** Product positioned relative to a competitor or market leader

**Characteristics:**
- Direct or indirect comparison to other products/brands
- Value proposition: "better than" or "alternative to"
- Price or value focus
- Mention of competitor names or product categories

**Indicators:**
- Keywords: vs, versus, alternative, better than, unlike, compare, save, value, affordable
- Tone: Comparative, value-conscious
- Title structure: "[Adjective] + [Category] + [comparative phrase]"
- Bullets focus: Advantages over competitors, cost savings

**Examples:**
- "Affordable Alternative to Brand X"
- "Better Than Expensive Coffee Makers"
- "Half the Price, Same Quality"

**Detection Logic:**
```python
def detect_competitor_based_for(product):
    signals = {
        'title_has_comparison': bool(re.search(r'(vs|versus|alternative|better than|unlike)', product['title'], re.I)),
        'price_keywords': has_keywords(product, ['affordable', 'value', 'save', 'budget', 'cheap', 'half the price']),
        'competitive_phrases': count_competitive_phrases(product['bullets']) > 0,
        'explicit_comparison': has_explicit_comparison(product['description']),
    }
    return sum(signals.values()) >= 2
```

## Multi-Stage Detection Algorithm

```python
def determine_marketing_for(product, category_baseline, llm):
    """
    Three-stage FOR detection:
    1. Rule-based classification (fast)
    2. Contextual analysis (medium)
    3. LLM validation (slow but accurate)
    """

    # Stage 1: Rule-based
    rule_based = {
        'category': detect_category_for(product),
        'goal_based': detect_goal_based_for(product),
        'competitor_based': detect_competitor_based_for(product)
    }

    # Stage 2: Contextual analysis
    context_scores = analyze_context(product, category_baseline)

    # Stage 3: LLM synthesis
    if sum(rule_based.values()) == 0:  # No clear rule-based match
        prompt = f"""
        Analyze this product's positioning:

        Title: {product['title']}
        Bullets: {product['bullets']}
        Price: ${product['price']} (category median: ${category_baseline['price_median']})

        Determine the Marketing Frame of Reference:
        1. Category FOR: Specs-focused, professional
        2. Goal-Based FOR: Outcome-focused, aspirational
        3. Competitor-Based FOR: Comparison-focused, value-driven

        Output: FOR_TYPE | RATIONALE
        """
        response = llm.invoke([HumanMessage(content=prompt)])
        return parse_llm_for_response(response.content)

    # Combine rule-based and contextual
    final_for = combine_classifications(rule_based, context_scores)
    return final_for
```

## Positioning Statement Generation

### Template Library

**Category FOR Template:**
```
"[Product] is a [Category] that delivers [Key Specs] for [Professional Use Case] unlike [Lower-Spec Alternative]"
```

**Goal-Based FOR Template:**
```
"[Product] is a [Category] that enables [Desired Outcome] for [Target Audience] unlike [Current Solution that's expensive/inconvenient]"
```

**Competitor-Based FOR Template:**
```
"[Product] is a [Category] that provides [Competitor's Key Benefit] at [Price Advantage] for [Value-Conscious Buyers] unlike [Expensive Brand Name]"
```

### Generation Logic

```python
def generate_for_statement(product, for_type, competitive_context):
    """Generate positioning statement based on FOR type"""

    if for_type == "Category":
        primary_spec = get_dominant_spec(product)
        use_case = infer_use_case(product['bullets'])
        alternative = find_lower_spec_alternative(competitive_context)

        return f"{product['title']} is a {product['category']} that delivers {primary_spec} for {use_case} unlike {alternative}"

    elif for_type == "Goal-Based":
        outcome = extract_desired_outcome(product['bullets'])
        audience = infer_target_audience(product['title'], product['price'])
        current_solution = identify_current_solution(outcome)

        return f"{product['title']} is a {product['category']} that enables {outcome} for {audience} unlike {current_solution}"

    elif for_type == "Competitor-Based":
        key_benefit = extract_key_benefit(product['bullets'])
        price_advantage = calculate_price_advantage(product, competitive_context)
        audience = "value-conscious buyers"

        return f"{product['title']} is a {product['category']} that provides {key_benefit} at {price_advantage} for {audience} unlike {competitive_context['premium_leader']}"
```

## Target Audience Detection

```python
def infer_target_audience(title, price, category_baseline):
    """Infer target audience from price and positioning signals"""

    price_tier = classify_price_tier(price, category_baseline)

    audience_map = {
        'premium': {
            'keywords': ['professional', 'expert', 'enthusiast', 'connoisseur'],
            'default': 'discerning buyers who prioritize quality'
        },
        'mid': {
            'keywords': ['home', 'family', 'everyday', 'practical'],
            'default': 'practical consumers seeking balance'
        },
        'budget': {
            'keywords': ['value', 'budget', 'affordable', 'savings'],
            'default': 'value-conscious shoppers'
        }
    }

    # Check title for explicit audience signals
    title_lower = title.lower()
    for keyword in audience_map[price_tier]['keywords']:
        if keyword in title_lower:
            return f"{price_tier} {keyword}s"

    return audience_map[price_tier]['default']
```

## Main Rival Identification

```python
def identify_main_rival(product, for_type, competitive_context):
    """Identify what product/category is the main rival"""

    if for_type == "Category":
        # Rival is next product in category spec hierarchy
        return find_next_tier_product(product, competitive_context)

    elif for_type == "Goal-Based":
        # Rival is the current solution to the problem
        outcome = extract_desired_outcome(product['bullets'])
        return {
            'café-quality lattes': 'coffee shop lattes ($5-6 per cup)',
            'work from anywhere': 'office-based work',
            'home gym': 'gym memberships'
        }.get(outcome, 'traditional solutions')

    elif for_type == "Competitor-Based":
        # Rival is explicitly mentioned or implied premium brand
        return find_premium_leader(competitive_context)
```

## FOR Validation

```python
def validate_for_statement(for_statement, product, reviews):
    """Validate FOR statement against customer perception"""

    prompt = f"""
    Given this FOR statement: "{for_statement}"

    And these customer reviews:
    {format_reviews(reviews[:50])}

    Do customers perceive the product this way?
    Rate agreement: 1-5 scale

    If low agreement (<3), explain the gap between intended and actual positioning.
    """

    response = llm.invoke([HumanMessage(content=prompt)])
    return parse_validation(response.content)
```

## FOR Clustering (Portfolio Analysis)

For batch analysis of 50+ products, cluster by FOR:

```python
def cluster_by_for(products):
    """Identify FOR clusters in portfolio"""

    for_clusters = defaultdict(list)

    for product in products:
        for_type = product['marketing_for']['for_type']
        for_clusters[for_type].append(product)

    # Analyze each cluster
    cluster_analysis = {}
    for for_type, products_in_cluster in for_clusters.items():
        cluster_analysis[for_type] = {
            'count': len(products_in_cluster),
            'price_range': (
                min(p['price'] for p in products_in_cluster),
                max(p['price'] for p in products_in_cluster)
            ),
            'common_keywords': extract_common_keywords(products_in_cluster),
            'representative_asins': [p['asin'] for p in products_in_cluster[:5]]
        }

    return cluster_analysis
```
