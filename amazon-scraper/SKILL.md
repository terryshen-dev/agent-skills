---
name: amazon-scraper
description: Scrape detailed product information from Amazon US (amazon.com) including title, description, bullets, sales rank, reviews, ratings, price, images, customer reviews, technical specs, variations, brand, availability, categories, dimensions, weight, and more. Use when user wants to extract comprehensive product data from Amazon using ASINs or product URLs. Handles batch processing of multiple ASINs with CSV output, CAPTCHA detection/prompts, and rate limiting.
---

# Amazon Product Scraper (Enhanced)

Scrape comprehensive product information from Amazon US using ASINs. Extracts 30+ product fields including customer reviews, multiple images, technical specifications, product variations, and more.

## Quick Start

### Scrape Single Product

```bash
python scripts/scrape_amazon.py B08N5WRWNW
```

### Scrape Multiple Products

```bash
python scripts/scrape_amazon.py B08N5WRWNW B075H6BWD2 B09XKLQZJN
```

Output: `amazon_products_YYYYMMDD_HHMMSS.csv`

## Extracted Fields

### Core Product Information
- **asin** - Amazon Standard Identification Number
- **url** - Product page URL
- **title** - Product name
- **brand** - Product brand/manufacturer
- **description** - Full product description
- **bullets** - Feature bullet points (separated by " | ")

### Pricing & Availability
- **price** - Current price (with currency symbol)
- **availability** - Stock availability status
- **sales_quantity** - Empty (not publicly available)

### Ratings & Reviews
- **rating** - Average star rating (e.g., "4.3")
- **review_count** - Total number of customer reviews
- **customer_reviews** - **[NEW]** Top 5 customer reviews with:
  - Review title
  - Star rating
  - Author name
  - Review date
  - Review body (first 500 characters)
  - Helpful votes
  - Verified purchase status (Yes/No)
  - Format: JSON array in CSV cell

### Images
- **image_url** - Main product image URL (high-resolution)
- **all_images** - **[NEW]** All product images from gallery (up to 10+ images)
  - Format: JSON array of URLs in CSV cell
  - Includes alternate angles, lifestyle shots, detail views

### Product Details
- **category** - Product category path from breadcrumbs (e.g., "Home & Kitchen > Bathroom Fixtures")
- **sales_rank** - Best Sellers Rank (multiple categories separated by "; ")
- **variations** - **[NEW]** Product options and variations:
  - Color options
  - Size options
  - Style options
  - Quantity options
  - Format: JSON object in CSV cell

### Technical Specifications
- **technical_specs** - **[NEW]** Complete technical specifications table:
  - Material, finish, dimensions
  - Weight, size measurements
  - Included components
  - Manufacturer details
  - All available specs from product details table
  - Format: JSON object in CSV cell

### Shipping & Dimensions
- **item_dimensions** - Product dimensions
- **package_dimensions** - Shipping package dimensions
- **item_weight** - Product weight
- **package_weight** - Shipping package weight
- **dimensions** - Alias for primary dimensions
- **ship_from** - Shipping origin
- **sold_by** - Seller information

## Data Format Examples

### Customer Reviews (JSON in CSV)
```json
[
  {
    "title": "Great product, works perfectly",
    "rating": "5.0 out of 5 stars",
    "author": "John Doe",
    "date": "Reviewed in the United States on January 15, 2024",
    "body": "This product exceeded my expectations. Easy to install and works great...",
    "helpful_votes": "12 people found this helpful",
    "verified_purchase": "Yes"
  }
]
```

### All Images (JSON in CSV)
```json
[
  "https://m.media-amazon.com/images/I/61Example1.jpg",
  "https://m.media-amazon.com/images/I/61Example2.jpg",
  "https://m.media-amazon.com/images/I/61Example3.jpg"
]
```

### Technical Specifications (JSON in CSV)
```json
{
  "Material": "Brass, Stainless Steel",
  "Color": "Chrome",
  "Item Weight": "4.2 ounces",
  "Product Dimensions": "2\"L x 1\"W",
  "Included Components": "Brass lever, Chrome handle, Nut"
}
```

### Variations (JSON in CSV)
```json
{
  "Color": ["Chrome", "Brushed Nickel", "Oil-Rubbed Bronze"],
  "Size": ["Standard", "Large"],
  "Quantity": ["1 Pack", "2 Pack", "3 Pack"]
}
```

## Reading JSON Fields from CSV

When reading the CSV in Python, parse JSON fields:

```python
import csv
import json

with open('amazon_products.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        # Parse JSON fields
        all_images = json.loads(row['all_images']) if row['all_images'] else []
        customer_reviews = json.loads(row['customer_reviews']) if row['customer_reviews'] else []
        technical_specs = json.loads(row['technical_specs']) if row['technical_specs'] else {}
        variations = json.loads(row['variations']) if row['variations'] else {}

        print(f"Product: {row['title']}")
        print(f"Images: {len(all_images)}")
        print(f"Reviews: {len(customer_reviews)}")
```

## CAPTCHA Handling

When Amazon presents a CAPTCHA:
1. Script pauses and prompts you to solve it
2. Browser window stays open for manual solving
3. Waits up to 5 minutes for CAPTCHA resolution
4. Automatically continues once CAPTCHA is solved

**Tips:**
- Keep browser window visible (headless=False by default)
- Solve CAPTCHA promptly to avoid timeout
- Script continues with remaining ASINs after CAPTCHA

## Error Handling

- **Invalid ASINs**: Logged and skipped
- **Unavailable products**: Logged and skipped
- **Network errors**: Logged with error message
- **Timeouts**: Logged and skipped
- **Missing fields**: Empty string (graceful degradation)

Failed ASINs are listed at the end with error details. Successful scrapes are saved to CSV.

## Rate Limiting

- 2-second delay between requests
- Prevents IP blocking
- Mimics human browsing behavior
- Respects Amazon's terms of service

## Using agent-browser Skill

For interactive browser-based scraping with Claude:

1. Navigate to product page using agent-browser skill
2. Use CSS selectors from [field-mappings.md](references/field-mappings.md)
3. Extract fields individually as needed
4. Handle CAPTCHAs interactively

Example selectors for enhanced fields:
- Title: `#productTitle`
- Brand: `#bylineInfo`
- Price: `.a-price .a-offscreen`
- Rating: `[data-hook='average-star-rating']`
- Availability: `#availability`
- All Images: `#altImages img`
- Customer Reviews: `[data-hook='review']`
- Technical Specs: `#productDetails_techSpec_section_1 tr`
- Variations: `.a-native-dropdown, .swatchOption`

## Output Format

CSV with headers matching field names above. File named with timestamp to prevent overwriting.

**Enhanced fields contain JSON data:**
- `all_images` → JSON array of URLs
- `customer_reviews` → JSON array of review objects
- `technical_specs` → JSON object of key-value pairs
- `variations` → JSON object of option names and values

## Troubleshooting

### Script Won't Run
```bash
# Install dependencies
pip install playwright
playwright install chromium
```

### All ASINs Failing
- Check internet connection
- Verify ASINs are valid (10-character alphanumeric)
- Try single ASIN first to test
- Check if Amazon is blocking your IP

### Frequent CAPTCHAs
- Increase delay between requests in script
- Use different IP/VPN
- Reduce concurrent requests
- Take longer breaks between batches

### Missing Fields
- Some fields may not exist for all product types
- Books, electronics, and clothing have different page structures
- JSON fields may be empty arrays `{}` or `[]`
- See [amazon-page-structure.md](references/amazon-page-structure.md) for variations

### JSON Fields Not Parsing
- Ensure CSV is read with UTF-8 encoding
- Use `json.loads()` to parse JSON strings
- Handle empty strings before parsing
- Check for malformed JSON in rare edge cases

## Advanced Usage

### Modify Delay Time

Edit `scrape_amazon.py`, change the delay in `scrape_asin()` method:
```python
await asyncio.sleep(5)  # Increase from 2 to 5 seconds
```

### Change Number of Reviews Extracted

Edit the `_extract_customer_reviews()` method:
```python
for i, review_el in enumerate(review_elements[:10]):  # Change from 5 to 10
```

### Extract All Available Images

The script already extracts all images from the gallery. To limit the number:
```python
# In _extract_all_images() method
return images[:7]  # Limit to first 7 images
```

### Parse JSON in Pandas

```python
import pandas as pd
import json

df = pd.read_csv('amazon_products.csv')

# Parse JSON columns
df['all_images'] = df['all_images'].apply(lambda x: json.loads(x) if x else [])
df['customer_reviews'] = df['customer_reviews'].apply(lambda x: json.loads(x) if x else [])
df['technical_specs'] = df['technical_specs'].apply(lambda x: json.loads(x) if x else {})

# Access parsed data
print(df.loc[0, 'customer_reviews'][0]['title'])
```

### Batch Large Lists

For very large ASIN lists (100+), consider:
1. Split into batches of 50
2. Take breaks between batches
3. Use different IPs if possible
4. Save intermediate results

## Reference Documentation

- **Field Mappings**: See [field-mappings.md](references/field-mappings.md) for complete selector list and extraction logic
- **Page Structure**: See [amazon-page-structure.md](references/amazon-page-structure.md) for Amazon page layout and variations
- **Maintenance**: Amazon changes page structure regularly; update selectors if extractions fail

## Requirements

- Python 3.7+
- playwright Python package
- Chromium browser (installed via playwright)

```bash
pip install playwright
playwright install chromium
```

## Legal Notice

Web scraping should comply with Amazon's Terms of Service and robots.txt. Use responsibly and consider using official Amazon Product Advertising API for large-scale operations.

## What's New

### Version 2.0 - Enhanced Data Extraction

**New Fields:**
- ✨ **brand** - Extract product brand/manufacturer
- ✨ **availability** - Real-time stock availability
- ✨ **all_images** - Complete image gallery (JSON array)
- ✨ **customer_reviews** - Top 5 detailed reviews (JSON array)
- ✨ **technical_specs** - Full specifications table (JSON object)
- ✨ **variations** - Product options and variations (JSON object)

**Improvements:**
- Enhanced rating extraction (multiple selectors)
- Better brand text cleaning
- Improved image resolution detection
- Structured review data (author, date, helpful votes, verified purchase)
- Complete technical specifications parsing
- Product variation detection (color, size, quantity)

**Data Quality:**
- All JSON fields properly escaped for CSV
- Graceful degradation for missing fields
- Warning messages for extraction failures
- Maintains backward compatibility
