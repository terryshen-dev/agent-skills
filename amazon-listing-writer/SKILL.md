---
name: amazon-listing-writer
description: Amazon product listing optimization specialist for creating compliant, SEO-optimized listings. Use for creating new Amazon listings, optimizing existing listings for character compliance, validating listings against Amazon requirements, or scraping competitor data for competitive analysis. Triggers when user needs Amazon product listing creation/optimization, character count validation for Amazon listings, Amazon SEO optimization, competitor data scraping for Amazon products, or material specification verification for listings.
---

# Amazon Listing Writer

Specialized skill for creating and optimizing Amazon product listings that comply with all Amazon requirements while maximizing SEO performance.

## Quick Start

For creating a new Amazon listing from scratch:

```bash
# 1. Scrape competitor data (optional)
python scripts/scrape_amazon_product.py <ASIN>

# 2. Validate listing
python scripts/validate_amazon_listing.py
```

For validating an existing listing, edit the `listing` dictionary in `scripts/validate_amazon_listing.py` with your title, bullets, description, and search terms, then run the validator.

## When to Use This Skill

- Creating new Amazon product listings
- Optimizing existing listings for character compliance
- Validating listings before uploading to Seller Central
- Analyzing competitor Amazon listings
- Scraping Amazon product data (ASINs, search results)
- Fixing material specification errors in listings
- Generating Amazon-compliant descriptions with `<br>` tags

## Character Limits (Critical)

| Component | Limit | Target Range |
|-----------|-------|--------------|
| Title | 200 | 190-200 |
| Bullet Points | 255 each | 240-253 |
| Description | 2,000 | 1,900-1,999 |
| Search Terms | 250 | 240-249 |

**These limits are strictly enforced by Amazon.**

## Core Workflow

### Step 1: Gather Product Information

1. **Collect product specifications** from manufacturer/supplier
   - Materials (handle, lever, chain, finish)
   - Dimensions and measurements
   - Compatibility list (model numbers)
   - Testing data (if available)
   - Package contents

2. **Scrape competitor data** (optional but recommended)
   - Use `crawl4ai` skill to scrape Amazon search results
   - Use `agent-browser` skill to scrape individual product pages
   - Extract: title, price, rating, reviews, features, ASIN

### Step 2: Analyze Competitive Positioning

Review competitor data to identify:
- **Gaps**: What competitors don't emphasize (materials, testing, specificity)
- **Keywords**: Model numbers with high search volume
- **Pricing**: Competitive price points
- **Weaknesses**: What customers complain about in reviews

**Key positioning strategies**:
- Premium materials at same price
- Complete kit vs competitor's partial kit
- Testing proof vs competitor's no testing
- Specific compatibility vs generic claims

### Step 3: Create Title (200 chars max)

**Title structure**:
```
[Brand] [Product Type/Name], [Key Feature] for [Value Add/Specific Use Case], [Key Differentiators], [Key Problems Solved]
```

**Title optimization**:
- Place brand in first 30 characters
- Include high-volume model numbers in first 80 characters (mobile)
- Use Title Case
- No ending period
- Focus on differentiators (brass, stainless steel, testing)

**Example**:
```
Jamini Side Mount Toilet Handle Replacement Kit for TOTO THU068#CP(St743S), Zinc Alloy Handle with Brass Lever and Stainless Steel Chain, Universal Fit for CW844RB CW864B, Adjustable 3-Hole Arm Flush Tank Lever
```

**Mobile check**: First 80 chars = "Jamini Side Mount Toilet Handle Replacement Kit for TOTO THU068#CP(St743S)"

### Step 4: Write 5 Bullet Points (255 chars each)

**Bullet structure**:
```
ALL CAPS HEADER WITH COLON: Benefit statement; feature description; technical detail; practical application
```

**Bullet guidelines**:
- Exactly 5 bullets required
- ALL CAPS header followed by colon
- No ending punctuation
- Sentence fragments (not complete sentences)
- Space between numbers and units (e.g., "9.25 inches")
- No ASIN numbers in bullets (use generic "trip lever" instead)
- Emphasize differentiators in each bullet
- Elaborate on the benefits of each feature and its practical application
- Organize bullets by importance to US customers

**Example pattern**:
```
PREMIUM ZINC ALLOY HANDLE WITH BRASS LEVER WITH CHROME FINISH: Zinc alloy handle provides superior strength while brass lever adds alloy; chrome plating prevents corrosion in bathrooms; withstands daily use; polished finish matches fixtures; ensures long-lasting performance for TOTO toilets
```

**Bullet topics to cover**:
1. Materials/Construction quality
2. Durability testing (if applicable)
3. Compatibility (model numbers)
4. Installation/Ease of use
5. Package contents/What's included

### Step 5: Create Description (2,000 chars max)

**Description format**:
- Use `<br>` tags for line breaks (not actual line breaks)
- Use `<br><br>` for paragraph separation
- No HTML except `<br>` tags
- No prohibited characters
- Professional tone, no promotional language

**Description structure**:
```
Product Name<br><br>Introduction paragraph (what it is, key benefit)<br><br>FEATURE HEADER<br>Feature description<br><br>SPECIFICATIONS<br>- Primary Fit: ...<br>- Also Compatible: ...<br>- Materials: ...<br>- Dimensions: ...<br><br>INSTALLATION<br>Step 1: ...<br>Step 2: ...<br><br>Upgrade to [Brand] today
```

**Key sections to include**:
- Product introduction with key differentiators
- Feature highlights (materials, testing, compatibility)
- Technical specifications (measurements, materials)
- What's included in the package
- Installation steps (simplified)
- Common problems solved
- Blend key search terms into the description for SEO optimization

### Step 6: Generate Search Terms (250 chars max)

**Search terms format**:
- Space-separated phrases
- No repetition from title/bullets
- No stop words (a, an, the, and, for, with, etc.)
- Include model variations, use cases, problem keywords

**Example**:
```
TOTO trip lever St743S toilet handle replacement side mount tank brass universal CW844RB CW864B Kohler repair kit adjustable arm chrome flush handle stainless steel chain heavy duty durable rust resistant easy install broken stuck won't flush DIY bathroom
```

**Keyword categories to include**:
- Primary keywords (product type, brand)
- Model numbers (all variations)
- Features (materials, finishes, type)
- Use cases (replacement, repair, DIY)
- Problems solved (broken, stuck, won't flush)

### Step 7: Validate with Python Script

Edit `scripts/validate_amazon_listing.py` to include your listing:

```python
current_listing = {
    'title': 'Your title here',
    'bullets': [
        'Bullet 1',
        'Bullet 2',
        'Bullet 3',
        'Bullet 4',
        'Bullet 5'
    ],
    'description': 'Your description here',
    'search_terms': 'Your search terms here'
}
```

Run validation:
```bash
python scripts/validate_amazon_listing.py
```

The script will:
- Check all character counts
- Validate formatting requirements
- Identify prohibited content
- Provide detailed report
- Auto-optimize if over limits

### Step 8: Generate Output Files

Create multiple output formats for different use cases:

**Main listing file**: `JAMINI_LISTING_FULLY_COMPLIANT.md`
- Title, bullets, description, search terms
- Copy-paste ready sections
- Character count validation

**Amazon-compliant description**: `description_amazon_compliant.md`
- Uses `<br>` tags for line breaks
- Ready to paste directly into Seller Central

**Final corrected version**: `JAMINI_LISTING_CORRECTED_FINAL.md`
- All components with accurate material specs
- Fully validated
- Copy-paste ready

## Material Specifications Best Practices

**Common Issue**: Incorrect material specifications
- Wrong: "Solid brass lever" when actually "Zinc alloy handle with brass lever"
- Wrong: "Brass handle" when actually "Zinc alloy handle with brass lever"

**Accurate Specification Pattern**:
```
Handle: [material] (zinc alloy, brass, plastic)
Lever: [material] (brass, copper, zinc alloy)
Chain: [material] (stainless steel, plated metal)
Finish: [finish] (chrome, polished chrome, brushed nickel)
```

**Verification Steps**:
1. Check manufacturer/supplier specifications
2. Verify from product data sheets
3. Cross-reference with competitor listings
4. Update ALL sections consistently
5. Validate final listing with script

## Formatting Requirements Summary

### Title
- Title Case ✅
- No ending period ✅
- Brand in first 30 chars ✅
- Under 200 characters ✅

### Bullets
- Exactly 5 bullets ✅
- ALL CAPS header with colon ✅
- No ending punctuation ✅
- Space between numbers and units ✅
- No ASIN numbers ✅
- Under 255 characters each ✅

### Description
- Under 2,000 characters ✅
- Uses `<br>` tags for line breaks ✅
- No prohibited characters ✅
- No competitor brands ✅

### Search Terms
- Under 250 characters ✅
- Space-separated ✅
- No repetition from title ✅
- No stop words ✅

## Troubleshooting Common Issues

### Title exceeds 200 characters
**Symptoms**: Validator reports title over limit
**Solutions**:
- Remove "Replacement Kit" (16 chars)
- Remove redundant words
- Shorten product name
- Remove less critical features from end

### Bullets exceed 255 characters
**Symptoms**: One or more bullets over limit
**Solutions**:
- Remove ending punctuation
- Remove phrases like "for superior durability"
- Combine redundant statements
- Use ampersand (&) sparingly

### Description exceeds 2,000 characters
**Symptoms**: Validator reports description over limit
**Solutions**:
- Convert to `<br>` format (saves characters)
- Remove redundant sections
- Combine specification lists
- Shorten installation steps
- Remove "Why Choose" subsection headers

### ASIN detected in bullets
**Symptoms**: Validator flags model numbers as ASINs
**Solutions**:
- Keep model numbers in title and search terms
- Replace in bullets with generic terms:
  - "THU068#CP" → "trip lever"
  - Keep "St743S" (recognized as model, not ASIN)

### Material specification errors
**Symptoms**: Customer feedback or review reveals incorrect specs
**Solutions**:
1. Verify actual product specifications
2. Update all sections consistently
3. Re-run validation script
4. Check title, bullets, description, specs
5. Regenerate output files

## Advanced: Competitor Scraping

### Using crawl4ai skill
For scraping Amazon search results:

```python
# Import crawl4ai
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

async def scrape_amazon_search():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url="https://www.amazon.com/s?k=St743S",
            config=CrawlerRunConfig(
                page_timeout=30000,
                wait_for="css:.s-result-item"
            )
        )
        return result
```

### Using agent-browser skill
For scraping individual product pages:

```bash
agent-browser open https://www.amazon.com/dp/B0BHKMCM8P
agent-browser snapshot -i
agent-browser evaluate "document.querySelector('#productTitle').textContent"
```

## Output File Organization

Create JM-XXX folder structure:

```
JM-XXX_listing_optimization/
├── product_B0XXXXXXXXX_details.json  # Competitor data
├── st743s_products.json              # Search results
├── JAMINI_LISTING_FULLY_COMPLIANT.md  # Main listing
├── JAMINI_LISTING_CORRECTED_FINAL.md  # Final version
├── description_amazon_compliant.md     # Description with <br>
├── validate_amazon_listing.py          # Validator script
├── SCRAPE_SUMMARY.md                  # Research notes
└── README.md                           # Project docs
```

## Validation Checklist

Before uploading to Seller Central:

- [ ] Title: 200/200 characters or less
- [ ] Title: Title Case used
- [ ] Title: No ending period
- [ ] Title: Brand in first 30 characters
- [ ] Title: Key keywords in first 80 characters
- [ ] Bullets: Exactly 5 bullets
- [ ] Bullets: All 10-255 characters
- [ ] Bullets: ALL CAPS headers with colons
- [ ] Bullets: No ending punctuation
- [ ] Bullets: Spaces between numbers and units
- [ ] Bullets: No ASIN numbers
- [ ] Bullets: Unique info in each
- [ ] Description: Under 2,000 characters
- [ ] Description: Uses `<br>` tags for line breaks
- [ ] Description: No prohibited characters
- [ ] Search Terms: Under 250 characters
- [ ] Search Terms: No repetition from title
- [ ] Search Terms: No stop words
- [ ] Material specs: Accurate and consistent
- [ ] All sections: Cross-referenced for accuracy

## Reference Materials

For complete Amazon guidelines, see:
- `references/amazon-guidelines.md` - Complete requirements reference
- `scripts/validate_amazon_listing.py` - Validation script with examples

## Tips for Success

1. **Start with validation** - Run validator early to identify issues
2. **Focus on mobile** - First 80 characters of title are critical
3. **Be specific** - Include exact model numbers (THU068#CP, St743S, etc.)
4. **Emphasize differentiators** - What makes your product better?
5. **Validate material specs** - Triple-check handle/lever/chain materials
6. **Use Python validator** - Don't guess, validate before uploading
7. **Save versions** - Keep JM-XXX folder with all iterations
8. **Learn from competitors** - Scrape and analyze competitor listings
9. **Optimize for SEO** - Blend key search terms into bullets and descriptions for better visibility
10. **Character Count Validation**:
    - Use Python validator to ensure character count is within limits
    - Validate character count for each section (title, bullets, description, search terms)

## Common Mistakes to Avoid

1. **Exceeding character limits** - Amazon will reject your listing
2. **Wrong material specs** - Customers will complain, returns will increase
3. **ASINs in bullets** - Amazon may suppress your listing
4. **Ending punctuation in bullets** - Unprofessional, violates guidelines
5. **Repetition in search terms** - Wastes valuable character space
6. **Mobile-unfriendly title** - Most users shop on mobile devices
7. **Vague compatibility** - Be specific with model numbers
8. **No competitive differentiation** - Why should customers choose you?
