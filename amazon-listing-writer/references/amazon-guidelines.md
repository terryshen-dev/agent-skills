# Amazon Listing Guidelines Reference

Complete reference for Amazon product listing requirements, formatting rules, and best practices.

## Character Limits

| Component | Maximum | Recommended |
|-----------|----------|-------------|
| Title | 200 characters | 190-200 (utilize space) |
| Bullet Points | 255 each | 240-253 (allow room) |
| Description | 2,000 characters | 1,900-1,999 (utilize space) |
| Search Terms | 250 characters | 240-249 (utilize space) |

## Title Requirements

### Format
- **Character limit**: Maximum 200 characters
- **Case**: Title Case (capitalize first letter of each word)
- **Punctuation**: No ending period
- **Content**: Must include brand name, product type, key features

### Mobile Optimization
- First 80 characters are critical (appear in mobile search results)
- Place most important keywords (model numbers, key features) early
- Example: "Jamini Side Mount Toilet Handle Compatible with TOTO THU068#CP" = 72 chars ✅

### Prohibited
- No promotional phrases ("Free shipping", "Best seller", etc.)
- No subjective claims ("Amazing", "Perfect", etc.)
- No competitor brand names
- No prohibited special characters (™, ®, ©, etc.)

## Bullet Points Requirements

### Format
- **Quantity**: Exactly 5 bullet points (required)
- **Character limit**: 10-255 characters each
- **Header**: ALL CAPS followed by colon (e.g., "PREMIUM MATERIAL:")
- **Body**: Sentence fragments (no complete sentences)
- **Punctuation**: No ending period
- **Spacing**: Space between numbers and units (e.g., "9.25 inches" not "9.25inches")

### Structure Pattern
```
HEADER WITH COLON: Benefit statement; feature description; technical detail; practical application
```

### Prohibited
- No ASIN numbers (model numbers like "THU068#CP" should be in title/search terms only)
- No ending punctuation (periods, exclamation marks, question marks)
- No prohibited special characters
- No competitor comparisons
- No guarantee claims ("guaranteed", "lifetime warranty")

## Description Requirements

### Format
- **Character limit**: Maximum 2,000 characters
- **Line breaks**: Use `<br>` tags only (no actual line breaks)
- **Paragraphs**: Separate with `<br><br>`
- **HTML**: Only `<br>` tags supported (no bold, italic, etc.)

### Structure
```
Product Name<br><br>Introduction paragraph<br><br>FEATURE HEADER<br>Feature details<br><br>SPECIFICATIONS<br>- Spec 1<br>- Spec 2<br><br>Installation steps<br><br>Upgrade to [Brand] today
```

### Content Guidelines
- Focus on key features and benefits
- Include technical specifications
- Add compatibility information
- Provide installation guidance
- Include "What's Included" section
- End with call-to-action

### Prohibited
- No HTML except `<br>` tags
- No promotional language
- No competitor brand names
- No prohibited special characters
- No external links

## Search Terms (Backend Keywords)

### Format
- **Character limit**: Maximum 250 characters
- **Format**: Space-separated phrases
- **Content**: High-intent keywords, synonyms, use cases
- **Repetition**: Avoid words already in title

### Best Practices
- Include long-tail keywords
- Add model variations (CW844RB, CW864B, etc.)
- Include use cases ("broken handle", "stuck lever")
- Add feature keywords ("brass", "stainless steel", "chrome")
- Include problem-solving terms ("won't flush", "DIY repair")

### Stop Words to Avoid
a, an, the, and, or, but, for, with, on, in, at, to, of

## Compliance Checklist

### Title
- [ ] Under 200 characters
- [ ] Title Case used
- [ ] No ending period
- [ ] Brand in first 30 characters
- [ ] No prohibited characters
- [ ] No promotional phrases
- [ ] No competitor brands

### Bullet Points
- [ ] Exactly 5 bullets
- [ ] All 10-255 characters
- [ ] ALL CAPS headers with colons
- [ ] No ending punctuation
- [ ] Spaces between numbers and units
- [ ] No prohibited characters
- [ ] No ASIN numbers
- [ ] Unique information in each
- [ ] No competitor comparisons

### Description
- [ ] Under 2,000 characters
- [ ] Uses `<br>` for line breaks
- [ ] No prohibited characters
- [ ] No competitor brands
- [ ] No external links
- [ ] Professional tone

### Search Terms
- [ ] Under 250 characters
- [ ] No repetition from title
- [ ] Space-separated
- [ ] No competitor brands
- [ ] High-intent keywords included

## Material Specifications Accuracy

### Common Product Components
For toilet handles and similar products:
- **Handle**: Zinc alloy, brass, plastic
- **Lever**: Brass, copper, zinc alloy
- **Chain**: Stainless steel, plated metal
- **Finish**: Chrome, polished chrome, brushed nickel

### Documentation Best Practices
- Always verify material specifications from product data
- Be precise: "Zinc alloy handle with brass lever" not "Solid brass lever"
- Update all sections consistently (title, bullets, description, specs)
- Cross-reference with manufacturer specifications

## SEO Optimization

### A9 Algorithm Factors
1. **Title relevance**: Exact keyword matches in title
2. **Sales velocity**: Recent sales performance
3. **Conversion rate**: Click-to-purchase ratio
4. **Customer satisfaction**: Reviews and ratings

### Mobile Optimization
- First 80 characters critical for mobile
- Model numbers early in title
- Key features prominent
- Avoid truncation of important info

### Keyword Strategy
- **Primary keywords**: In title first 80 chars
- **Secondary keywords**: In bullets and description
- **Long-tail keywords**: In search terms
- **Model-specific**: THU068#CP, St743S, CW844RB, etc.

## File Organization

### Project Structure
```
JM-XXX_listing_optimization/
├── product_B0XXXXXXXXX_details.json  # Competitor research
├── JAMINI_LISTING_FULLY_COMPLIANT.md  # Main listing
├── JAMINI_LISTING_CORRECTED_FINAL.md  # Final version
├── description_amazon_compliant.md  # Description with <br> tags
├── validate_amazon_listing.py  # Validator script
├── README.md  # Project documentation
└── SCRAPE_SUMMARY.md  # Research summary
```

### Naming Conventions
- Main listing: `JAMINI_LISTING_FULLY_COMPLIANT.md`
- Final version: `JAMINI_LISTING_CORRECTED_FINAL.md`
- Description only: `description_amazon_compliant.md`
- Validator: `validate_amazon_listing.py`

## Common Issues and Solutions

### Issue: Title Over 200 Characters
**Solution**: Remove less critical words from end, shorten product name

### Issue: Bullets Over 255 Characters
**Solution**: Remove ending punctuation, simplify phrases, remove redundancy

### Issue: Description Over 2,000 Characters
**Solution**:
1. Use `<br>` format instead of line breaks
2. Remove redundant sections
3. Combine specifications into lists
4. Shorten installation steps

### Issue: ASIN Detection in Bullets
**Solution**: Replace specific model numbers with generic references
- "THU068#CP" → "trip lever"
- "St743S" → Keep (appears in title, recognized as model)

### Issue: Material Specification Errors
**Solution**:
1. Verify from product specifications
2. Update all sections consistently
3. Use precise language: "Zinc alloy handle with brass lever"

## Competitive Positioning

### Key Differentiators to Highlight
1. **Material superiority**: Brass lever vs zinc alloy
2. **Complete kit**: Chain included vs competitor partial kit
3. **Testing proof**: 50,000 flushes vs no testing
4. **Specific compatibility**: 7+ models vs generic "compatible"
5. **Precise measurements**: Exact dimensions vs approximate

### Competitor Analysis Framework
- Price comparison at same quality
- Feature comparison (materials, testing, compatibility)
- Review gap analysis (what competitors lack)
- Keyword gap analysis (what competitors don't target)
