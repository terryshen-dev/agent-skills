# Amazon Product Field Mappings

This document maps each required field to its location on the Amazon product page and the CSS selectors used to extract it.

## Field Mappings

| Field | CSS Selector | Location | Notes |
|-------|-------------|----------|-------|
| **title** | `#productTitle` | Main product area | Stripped of whitespace |
| **description** | `#productDescription` | Below features | Full product description |
| **bullets** | `#feature-bullets li span` | Top of page | Feature bullets, joined with " \| " separator |
| **sales_rank** | `#productDetails_detailBullets_sections1` | Product details | Regex: `#([\d,]+) in ([^\n]+)`, multiple ranks joined with "; " |
| **review_count** | `#acrCustomerReviewText` | Reviews section | Extracts number with regex `([\d,]+)` |
| **rating** | `#averageReviews` | Reviews section | Extracts from "title" attribute using regex `([\d.]+)` |
| **price** | `.a-price .a-offscreen` or `#priceblock_ourprice` or `#priceblock_dealprice` | Price area | Tries multiple selectors for price |
| **url** | N/A | Constructed | `https://www.amazon.com/dp/{ASIN}` |
| **asin** | N/A | Input | Provided by user |
| **image_url** | `#landingImage` | Main image | Prefers `data-old-hires`, falls back to `src` |
| **category** | `#wayfinding-breadcrumbs_container a` | Breadcrumbs | All breadcrumb links joined with " > " |
| **sales_quantity** | N/A | N/A | **Not available** - Amazon doesn't publicly show sales volume |
| **item_dimensions** | `#productDetails_techSpec_section_1` | Product details | Parsed from table, looks for "Item Dimensions" |
| **package_dimensions** | `#productDetails_techSpec_section_1` | Product details | Parsed from table, looks for "Package Dimensions" |
| **item_weight** | `#productDetails_techSpec_section_1` | Product details | Parsed from table, looks for "Item Weight" |
| **package_weight** | `#productDetails_techSpec_section_1` | Product details | Parsed from table, looks for "Package Weight" |
| **dimensions** | N/A | N/A | Alias for primary dimensions (can be added) |
| **ship_from** | `#merchant-info` | Buy box | Currently left empty, can be enhanced |
| **sold_by** | `#merchant-info` | Buy box | Extracted from merchant info text |
| **reviews** | N/A | N/A | Individual reviews (not implemented in current script) |

## Selector Fallback Strategy

Many fields use multiple selectors with fallback logic:

1. **Price**: Tries 3 different selectors in order
2. **Image**: Prefers high-res version, falls back to standard
3. **Dimensions**: Parses from product details table text

## Data Cleaning

- All text fields are stripped of leading/trailing whitespace
- Numbers (review count, rating, sales rank) are extracted using regex patterns
- Multiple values (sales rank, bullets) are joined with separators

## CAPTCHA Detection

The script detects CAPTCHAs using multiple selectors:

- `form[action*='/captcha']`
- `#captcha-form`
- `.captcha`
- `[data-captcha]`
- Text: "Type the characters you see in this image"
- URL check: "captcha" in page URL

When detected, user has 5 minutes to solve CAPTCHA manually in browser window.

## Rate Limiting

- 2 second delay between requests
- Random delays can be added for more natural behavior
- Headless mode disabled by default to allow CAPTCHA solving
